"""
data_profiler.py
----------------
Semantic intelligence layer for the BI Platform.

The profiler identifies the likely semantic role of each column
without making dataset-specific assumptions.

Output is consumed by:
- statistics_engine
- visualization_engine
- insights_engine
- outcome detection logic

Main function:
    profile_dataset(df)
"""

from __future__ import annotations

import re
import warnings
from typing import Any, Dict, FrozenSet, List, Optional

import pandas as pd


# ============================================================
# Profile Types
# ============================================================

class ProfileType:

    IDENTIFIER = "Identifier"

    NUMERIC_METRIC = "Numeric Metric"

    BINARY_FLAG = "Binary Flag"

    CATEGORY = "Category"

    DATE = "Date"

    FREE_TEXT = "Free Text"

    GEO_LOCATION = "Geographic Coordinate"


SUMMARY_KEYS = {

    ProfileType.IDENTIFIER: "identifiers",

    ProfileType.NUMERIC_METRIC: "numeric_metrics",

    ProfileType.BINARY_FLAG: "binary_flags",

    ProfileType.CATEGORY: "categories",

    ProfileType.DATE: "dates",

    ProfileType.GEO_LOCATION: "geo_locations",

    ProfileType.FREE_TEXT: "free_text",

}


# ============================================================
# Keyword Rules
# ============================================================

# Strong identifier signals.
#
# These are intentionally generic. We do NOT add dataset-specific
# names such as "EmployeeNumber" alone.
ID_KEYWORDS: FrozenSet[str] = frozenset({

    "id",
    "identifier",
    "uuid",
    "guid",
    "key",

})


# Words commonly associated with identifier/code fields.
NUMERIC_CODE_KEYWORDS: FrozenSet[str] = frozenset({

    "zip",
    "zipcode",
    "postal",
    "postcode",
    "postalcode",
    "phone",
    "account",
    "accountnumber",
    "productcode",
    "storecode",
    "branchcode",
    "customercode",
    "transactioncode",
    "ordernumber",
    "transactionnumber",
    "customernumber",
    "employeenumber",
    "recordnumber",
    "rownumber",

})


# Words that strongly suggest an actual business metric.
NUMERIC_METRIC_KEYWORDS: FrozenSet[str] = frozenset({

    "salary",
    "pay",
    "gross",
    "net",
    "income",
    "revenue",
    "sales",
    "profit",
    "price",
    "cost",
    "amount",
    "expense",
    "budget",
    "age",
    "score",
    "rate",
    "total",
    "regular",
    "overtime",
    "bonus",
    "balance",
    "quantity",
    "count",
    "duration",
    "distance",
    "hours",
    "hoursworked",
    "monthly",
    "weekly",
    "daily",
    "yearly",

})


GEO_KEYWORDS = frozenset({

    "latitude",
    "longitude",
    "lat",
    "lon",
    "lng",
    "coordinates",
    "coordinate",

})


TEXT_KEYWORDS: FrozenSet[str] = frozenset({

    "comment",
    "comments",
    "description",
    "notes",
    "note",
    "feedback",
    "review",
    "message",
    "text",

})


# ============================================================
# Binary Values
# ============================================================

BINARY_SETS = [

    frozenset({"0", "1"}),

    frozenset({"true", "false"}),

    frozenset({"yes", "no"}),

    frozenset({"y", "n"}),

    frozenset({"t", "f"}),

]


# ============================================================
# Thresholds
# ============================================================

DATE_THRESHOLD = 0.85

IDENTIFIER_THRESHOLD = 0.95

FREE_TEXT_LENGTH = 40

NUMERIC_LIKE_THRESHOLD = 0.85

# A categorical column with this many unique values relative
# to the dataset is considered high-cardinality.
CATEGORY_UNIQUE_RATIO = 0.50


# ============================================================
# Helpers
# ============================================================

def _tokenize_column_name(name: str) -> List[str]:
    """
    Convert common naming styles into searchable tokens.

    Examples:
        Employee_ID       -> ["employee", "id"]
        Job Title         -> ["job", "title"]
        employeeNumber    -> ["employee", "number"]
        MonthlyCharges    -> ["monthly", "charges"]
    """

    spaced = re.sub(
        r"(?<=[a-z0-9])(?=[A-Z])",
        " ",
        str(name),
    )

    tokens = re.split(
        r"[^a-zA-Z0-9]+",
        spaced,
    )

    return [
        token.lower()
        for token in tokens
        if token
    ]


def _normalize_value(value: Any) -> str:

    if isinstance(value, bool):
        return "true" if value else "false"

    if isinstance(value, float):

        if value.is_integer():
            return str(int(value))

    return str(value).strip().lower()


def _safe_ratio(a, b):

    if b == 0:
        return 0

    return a / b


def _is_numeric_like(
    series: pd.Series,
    threshold: float = NUMERIC_LIKE_THRESHOLD,
) -> bool:
    """
    Determine whether an object/string column mostly contains
    numeric values.

    Handles examples such as:
        "$1,200"
        "100"
        "384.07"
        "-"
    """

    cleaned = (
        series
        .dropna()
        .astype(str)
        .str.replace(",", "", regex=False)
        .str.replace("$", "", regex=False)
        .replace("-", None)
    )

    converted = pd.to_numeric(
        cleaned,
        errors="coerce",
    )

    if len(cleaned) == 0:
        return False

    return (
        converted.notna().sum() / len(cleaned)
    ) >= threshold


def _average_string_length(series: pd.Series) -> float:

    values = (
        series
        .dropna()
        .astype(str)
    )

    if len(values) == 0:
        return 0

    return float(values.str.len().mean())


def _sample_values(
    series: pd.Series,
    n: int = 3,
) -> List[Any]:

    values = (
        series
        .dropna()
        .unique()[:n]
    )

    cleaned = []

    for value in values:

        if hasattr(value, "item"):

            try:
                value = value.item()

            except Exception:
                pass

        cleaned.append(value)

    return cleaned


def _has_keyword(
    tokens: List[str],
    keywords: FrozenSet[str],
) -> bool:

    return any(
        token in keywords
        for token in tokens
    )


# ============================================================
# Pattern Detection
# ============================================================

def _is_binary_flag(series: pd.Series) -> bool:
    """
    Detect common two-state columns.

    Examples:
        Yes / No
        True / False
        0 / 1
        Y / N

    This is deliberately value-based rather than name-based,
    so it works across different datasets.
    """

    values = series.dropna()

    if values.empty:
        return False

    normalized = {
        _normalize_value(value)
        for value in values.unique()
    }

    if len(normalized) > 2:
        return False

    return any(
        normalized.issubset(binary)
        for binary in BINARY_SETS
    )


def _is_date(series: pd.Series) -> bool:
    """
    Detect genuine date-like columns without assuming a
    particular column name.
    """

    if pd.api.types.is_datetime64_any_dtype(series):
        return True

    if not (
        pd.api.types.is_object_dtype(series)
        or pd.api.types.is_string_dtype(series)
    ):
        return False

    values = series.dropna()

    if values.empty:
        return False

    with warnings.catch_warnings():

        warnings.simplefilter("ignore")

        parsed = pd.to_datetime(
            values,
            errors="coerce",
        )

    success = parsed.notna().sum()

    return (
        success / len(values)
    ) >= DATE_THRESHOLD


def _looks_like_identifier(
    series: pd.Series,
    tokens: List[str],
    unique_ratio: float,
) -> bool:
    """
    Generic identifier detection.

    Uses several independent signals rather than relying on
    one specific dataset.
    """

    # Explicit identifier naming.
    if _has_keyword(tokens, ID_KEYWORDS):
        return True

    # Generic numeric code / number fields.
    if _has_keyword(tokens, NUMERIC_CODE_KEYWORDS):
        return True

    # High-cardinality integer fields are often IDs even when
    # the column name is not obvious.
    if (
        len(series) >= 50
        and pd.api.types.is_integer_dtype(series)
        and unique_ratio >= IDENTIFIER_THRESHOLD
    ):
        return True

    return False


# ============================================================
# Numeric Classification
# ============================================================

def _classify_numeric_column(
    series: pd.Series,
    tokens: List[str],
    unique_ratio: float,
):
    """
    Classify a numeric column by semantic meaning.

    Important:
    Numeric columns with a small number of unique values are
    still kept as numeric here. The visualization layer can
    decide whether they should be shown as discrete categories.

    This separation prevents the profiler from making
    visualization decisions.
    """

    # Geographic coordinates
    if _has_keyword(tokens, GEO_KEYWORDS):

        return ProfileType.GEO_LOCATION

    # Binary numeric variables
    if _is_binary_flag(series):

        return ProfileType.BINARY_FLAG

    # Identifier / code fields
    if _looks_like_identifier(
        series,
        tokens,
        unique_ratio,
    ):

        return ProfileType.IDENTIFIER

    # Explicit business metrics
    if _has_keyword(
        tokens,
        NUMERIC_METRIC_KEYWORDS,
    ):

        return ProfileType.NUMERIC_METRIC

    # High-cardinality integer identifiers without useful
    # column names.
    if (
        len(series) >= 50
        and pd.api.types.is_integer_dtype(series)
        and unique_ratio >= IDENTIFIER_THRESHOLD
    ):

        return ProfileType.IDENTIFIER

    # Safe default:
    # unknown numeric columns are treated as metrics.
    return ProfileType.NUMERIC_METRIC


# ============================================================
# Text Classification
# ============================================================

def _classify_text_column(
    series: pd.Series,
    tokens: List[str],
    unique_ratio: float,
):
    """
    Classify object/string columns.
    """

    # Date detection must happen before generic text logic.
    if _is_date(series):

        return ProfileType.DATE

    # Binary values such as Yes/No, True/False.
    if _is_binary_flag(series):

        return ProfileType.BINARY_FLAG

    # ID-like text fields.
    if (
        _has_keyword(tokens, ID_KEYWORDS)
        and unique_ratio >= 0.50
    ):

        return ProfileType.IDENTIFIER

    avg_length = _average_string_length(series)

    # Long-form text.
    if (
        _has_keyword(tokens, TEXT_KEYWORDS)
        or avg_length >= FREE_TEXT_LENGTH
    ):

        return ProfileType.FREE_TEXT

    # High-cardinality short text.
    if (
        len(series) >= 50
        and unique_ratio >= IDENTIFIER_THRESHOLD
        and avg_length < FREE_TEXT_LENGTH
    ):

        return ProfileType.IDENTIFIER

    # Normal categorical/business dimension.
    return ProfileType.CATEGORY


# ============================================================
# Main Column Classification
# ============================================================

def _classify_column(
    series: pd.Series,
    column_name: str,
):
    """
    Determine semantic profile type for one column.
    """

    tokens = _tokenize_column_name(
        column_name,
    )

    non_null = series.dropna()

    unique_count = (
        series.nunique(
            dropna=True,
        )
    )

    unique_ratio = _safe_ratio(
        unique_count,
        len(non_null),
    )

    # --------------------------------------------------------
    # Numeric or numeric-like columns
    # --------------------------------------------------------

    if (
        pd.api.types.is_numeric_dtype(series)
        or _is_numeric_like(series)
    ):

        numeric_series = pd.to_numeric(
            series
            .astype(str)
            .str.replace(",", "", regex=False)
            .str.replace("$", "", regex=False)
            .replace("-", None),
            errors="coerce",
        )

        return _classify_numeric_column(
            numeric_series,
            tokens,
            unique_ratio,
        )

    # --------------------------------------------------------
    # Text / object columns
    # --------------------------------------------------------

    return _classify_text_column(
        series,
        tokens,
        unique_ratio,
    )


# ============================================================
# Public API
# ============================================================

def profile_column(
    series: pd.Series,
    column_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Profile a single column.
    """

    name = (
        column_name
        if column_name is not None
        else series.name
    )

    missing = int(
        series.isna().sum()
    )

    profile_type = _classify_column(
        series,
        name,
    )

    unique_values = int(
        series.nunique(
            dropna=True,
        )
    )

    non_null_count = int(
        series.notna().sum()
    )

    unique_ratio = _safe_ratio(
        unique_values,
        non_null_count,
    )

    return {

        "column": name,

        "profile_type": profile_type,

        "dtype": str(series.dtype),

        "missing_values": missing,

        "missing_percent": round(
            _safe_ratio(
                missing,
                len(series),
            ) * 100,
            2,
        ),

        "unique_values": unique_values,

        "unique_ratio": round(
            unique_ratio,
            4,
        ),

        "sample_values": _sample_values(
            series,
        ),

    }


def profile_dataset(
    df: pd.DataFrame,
) -> Dict[str, Any]:
    """
    Profile an entire dataset.

    Returns:

    {
        "columns": [...],
        "summary": {...}
    }

    The profiler intentionally does not decide:
        - which chart to create
        - which metric is most important
        - whether a dataset is "good"
        - which column is definitely a target

    Those decisions belong to downstream intelligence layers.
    """

    columns = []

    for column in df.columns:

        columns.append(
            profile_column(
                df[column],
                column,
            )
        )

    summary = {

        "identifiers": 0,

        "numeric_metrics": 0,

        "binary_flags": 0,

        "categories": 0,

        "dates": 0,

        "free_text": 0,

        "geo_locations": 0,

    }

    for column in columns:

        profile_type = column["profile_type"]

        key = SUMMARY_KEYS[
            profile_type
        ]

        summary[key] += 1

    # Useful lists for downstream modules.
    #
    # These are generic and dataset-independent.
    identifiers = [
        column["column"]
        for column in columns
        if column["profile_type"]
        == ProfileType.IDENTIFIER
    ]

    numeric_metrics = [
        column["column"]
        for column in columns
        if column["profile_type"]
        == ProfileType.NUMERIC_METRIC
    ]

    binary_flags = [
        column["column"]
        for column in columns
        if column["profile_type"]
        == ProfileType.BINARY_FLAG
    ]

    categories = [
        column["column"]
        for column in columns
        if column["profile_type"]
        == ProfileType.CATEGORY
    ]

    dates = [
        column["column"]
        for column in columns
        if column["profile_type"]
        == ProfileType.DATE
    ]

    free_text = [
        column["column"]
        for column in columns
        if column["profile_type"]
        == ProfileType.FREE_TEXT
    ]

    geo_locations = [
        column["column"]
        for column in columns
        if column["profile_type"]
        == ProfileType.GEO_LOCATION
    ]

    return {

        "columns": columns,

        "summary": summary,

        "identifiers": identifiers,

        "numeric_metrics": numeric_metrics,

        "binary_flags": binary_flags,

        "categories": categories,

        "dates": dates,

        "free_text": free_text,

        "geo_locations": geo_locations,

    }