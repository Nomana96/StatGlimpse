"""
data_profiler.py
----------------
Semantic intelligence layer for StatGlimpse.

The profiler identifies the likely semantic role of each column
without making dataset-specific assumptions.

Output is consumed by:
- statistics_engine
- visualization_engine
- insights_engine
- outcome detection logic
- AI interpretation layer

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

    ProfileType.FREE_TEXT: "free_text",

    ProfileType.GEO_LOCATION: "geo_locations",

}


# ============================================================
# Keyword Rules
# ============================================================

# Strong identifier signals.
#
# These are generic semantic indicators rather than
# dataset-specific column names.
ID_KEYWORDS: FrozenSet[str] = frozenset({

    "id",
    "identifier",
    "uuid",
    "guid",
    "key",

})


# Numeric fields that commonly represent codes, keys,
# account numbers, or record numbers rather than metrics.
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


# "Number" is deliberately handled separately.
#
# A column such as "Room Number" can be identifier-like even
# when it is not nearly unique. We only apply this signal when
# the field is integer-like and has relatively low cardinality.
NUMBER_TOKEN = "number"


# Words that strongly suggest an actual measurable quantity.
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
    "percentage",
    "percent",
    "ratio",
    "weight",
    "height",
    "temperature",
    "volume",
    "size",
    "rating",
    "grade",
    "experience",
    "tenure",

})


GEO_KEYWORDS: FrozenSet[str] = frozenset({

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
    "remarks",
    "reason",
    "details",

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

# Absolute unique-value threshold for high-cardinality text.
HIGH_CARDINALITY_UNIQUE_COUNT = 50

# Numeric "number" fields with relatively few distinct integer
# values are often codes/locations/sequence-like fields rather
# than continuous measurements.
NUMBER_FIELD_MAX_UNIQUE_RATIO = 0.10
NUMBER_FIELD_MIN_UNIQUE_COUNT = 10

MIN_GROUPING_VALUES = 2

LOW_VARIATION_RATIO = 0.01

# Columns with extremely low variation provide little value for
# automated analysis.
LOW_VARIATION_RATIO = 0.01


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


def _safe_ratio(a: float, b: float) -> float:

    if b == 0:
        return 0.0

    return float(a / b)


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
        .str.strip()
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


def _to_numeric_series(series: pd.Series) -> pd.Series:
    """
    Convert numeric/numeric-like data into a numeric Series.
    """

    cleaned = (
        series
        .astype(str)
        .str.replace(",", "", regex=False)
        .str.replace("$", "", regex=False)
        .str.strip()
        .replace("-", None)
    )

    return pd.to_numeric(
        cleaned,
        errors="coerce",
    )


def _average_string_length(series: pd.Series) -> float:

    values = (
        series
        .dropna()
        .astype(str)
    )

    if len(values) == 0:
        return 0.0

    return float(
        values.str.len().mean()
    )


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


def _is_integer_like(series: pd.Series) -> bool:
    """
    Determine whether a numeric series behaves like an integer
    sequence even if pandas stores it as float.
    """

    values = series.dropna()

    if values.empty:
        return False

    numeric = pd.to_numeric(
        values,
        errors="coerce",
    ).dropna()

    if numeric.empty:
        return False

    return bool(
        (numeric.round() == numeric).all()
    )


def _is_low_variation(
    series: pd.Series,
    unique_ratio: float,
) -> bool:
    """
    Detect columns with very little variation.

    This does not automatically make the column unusable.
    It simply gives downstream engines a signal that the
    variable may have limited analytical value.
    """

    if series.dropna().empty:
        return True

    return (
        unique_ratio <= LOW_VARIATION_RATIO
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

    This is deliberately value-based rather than name-based.
    """

    values = series.dropna()

    if values.empty:
        return False

    normalized = {
        _normalize_value(value)
        for value in values.unique()
    }

    if len(normalized) != 2:
        return False

    return any(
        normalized == binary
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

    # Avoid interpreting arbitrary numeric-looking strings
    # as dates.
    if _is_numeric_like(values):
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
) -> tuple[bool, str]:
    """
    Generic identifier detection.

    Returns:
        (is_identifier, reason)
    """

    # --------------------------------------------------------
    # Explicit identifier naming
    # --------------------------------------------------------

    if _has_keyword(tokens, ID_KEYWORDS):

        return (
            True,
            "Column name contains a strong identifier signal.",
        )

    # --------------------------------------------------------
    # Generic numeric code / number fields
    # --------------------------------------------------------

    if _has_keyword(
        tokens,
        NUMERIC_CODE_KEYWORDS,
    ):

        return (
            True,
            "Column name suggests a code, key, account, or record identifier.",
        )

    # --------------------------------------------------------
    # Number-like fields with low cardinality
    #
    # Example:
    #     Room Number
    #
    # We do NOT classify every numeric "number" field as an ID.
    # The integer + low-cardinality combination is required.
    # --------------------------------------------------------

    if (
        NUMBER_TOKEN in tokens
        and _is_integer_like(series)
        and unique_ratio <= NUMBER_FIELD_MAX_UNIQUE_RATIO
        and series.nunique(dropna=True)
        >= NUMBER_FIELD_MIN_UNIQUE_COUNT
    ):

        return (
            True,
            "Integer-like number field with low cardinality is likely a code or location identifier.",
        )

    # --------------------------------------------------------
    # Near-unique integer fields
    # --------------------------------------------------------

    if (
        len(series) >= 50
        and _is_integer_like(series)
        and unique_ratio >= IDENTIFIER_THRESHOLD
    ):

        return (
            True,
            "Integer-like field is nearly unique across records.",
        )

    return (
        False,
        "",
    )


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

    The profiler identifies semantic roles but does not decide
    which visualization should be generated.
    """

    # Geographic coordinates
    if _has_keyword(
        tokens,
        GEO_KEYWORDS,
    ):

        return (
            ProfileType.GEO_LOCATION,
            "Column name indicates a geographic coordinate.",
        )

    # Binary numeric variables
    if _is_binary_flag(series):

        return (
            ProfileType.BINARY_FLAG,
            "Column contains exactly two recognized binary values.",
        )

    # Identifier / code fields
    is_identifier, reason = _looks_like_identifier(
        series,
        tokens,
        unique_ratio,
    )

    if is_identifier:

        return (
            ProfileType.IDENTIFIER,
            reason,
        )

    # Explicit measurable/business metrics
    if _has_keyword(
        tokens,
        NUMERIC_METRIC_KEYWORDS,
    ):

        return (
            ProfileType.NUMERIC_METRIC,
            "Column name contains a recognized measurable or metric-related term.",
        )

    # High-cardinality integer identifiers without useful
    # column names.
    if (
        len(series) >= 50
        and _is_integer_like(series)
        and unique_ratio >= IDENTIFIER_THRESHOLD
    ):

        return (
            ProfileType.IDENTIFIER,
            "Integer-like field has near-unique values and is likely record-level identification.",
        )

    # Safe generic default:
    # unknown numeric columns are treated as metrics.
    return (
        ProfileType.NUMERIC_METRIC,
        "Numeric field without stronger identifier, binary, geographic, or date signals.",
    )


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

        return (
            ProfileType.DATE,
            "Values are predominantly parseable as dates.",
        )

    # Binary values such as Yes/No, True/False.
    if _is_binary_flag(series):

        return (
            ProfileType.BINARY_FLAG,
            "Column contains exactly two recognized binary values.",
        )

    # ID-like text fields.
    if (
        _has_keyword(
            tokens,
            ID_KEYWORDS,
        )
        and unique_ratio >= 0.50
    ):

        return (
            ProfileType.IDENTIFIER,
            "Column name contains an identifier signal and values are sufficiently unique.",
        )

    avg_length = _average_string_length(series)

    # Long-form text.
    if (
        _has_keyword(
            tokens,
            TEXT_KEYWORDS,
        )
        or avg_length >= FREE_TEXT_LENGTH
    ):

        return (
            ProfileType.FREE_TEXT,
            "Column appears to contain descriptive or long-form text.",
        )

    # High-cardinality short text.
    if (
        len(series) >= 50
        and unique_ratio >= IDENTIFIER_THRESHOLD
        and avg_length < FREE_TEXT_LENGTH
    ):

        return (
            ProfileType.IDENTIFIER,
            "Short text values are nearly unique across records and likely represent identifiers.",
        )

    # Normal categorical/business dimension.
    return (
        ProfileType.CATEGORY,
        "Text field contains reusable categorical values.",
    )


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

    unique_count = int(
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

        numeric_series = _to_numeric_series(
            series,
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

    The returned metadata is intentionally richer than the
    basic semantic type so downstream engines and the future
    AI layer can make better decisions.
    """

    name = (
        column_name
        if column_name is not None
        else series.name
    )

    missing = int(
        series.isna().sum()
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

    profile_type, semantic_reason = _classify_column(
        series,
        name,
    )

    high_cardinality = (
        profile_type == ProfileType.CATEGORY
        and (
            unique_ratio >= CATEGORY_UNIQUE_RATIO
            or unique_values >= HIGH_CARDINALITY_UNIQUE_COUNT
        )
    )

    low_variation = _is_low_variation(
        series,
        unique_ratio,
    )

    # Fields that should normally participate in automated
    # metric/chart/insight generation.
    #
    # Identifier, free-text, and geographic coordinate fields
    # are intentionally excluded from the default analytical
    # candidate pool.
    is_analysis_candidate = (
        profile_type
        in {
            ProfileType.NUMERIC_METRIC,
            ProfileType.CATEGORY,
            ProfileType.BINARY_FLAG,
            ProfileType.DATE,
        }
        and not (
            profile_type == ProfileType.CATEGORY
            and high_cardinality
        )
        and not low_variation
    )

    # High-cardinality categories remain useful metadata even
    # though they are not default chart candidates.
    is_grouping_candidate = (
    profile_type
    in {
        ProfileType.CATEGORY,
        ProfileType.BINARY_FLAG,
    }
    and unique_values >= MIN_GROUPING_VALUES
    and not high_cardinality
    and not low_variation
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

        "high_cardinality": high_cardinality,

        "low_variation": low_variation,

        "is_analysis_candidate": is_analysis_candidate,

        "is_grouping_candidate": is_grouping_candidate,

        "semantic_reason": semantic_reason,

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

    It provides semantic metadata that downstream intelligence
    layers can use to make those decisions.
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

    # --------------------------------------------------------
    # Semantic lists
    # --------------------------------------------------------

    identifiers = [
        column["column"]
        for column in columns
        if column["profile_type"]
        == ProfileType.IDENTIFIER
    ]

    numeric_metrics = [
        column["column"]
        for column in columns
        if (
            column["profile_type"]
            == ProfileType.NUMERIC_METRIC
            and column["is_analysis_candidate"]
        )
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
        if (
            column["profile_type"]
            == ProfileType.CATEGORY
            and not column["high_cardinality"]
        )
    ]

    high_cardinality_categories = [
        column["column"]
        for column in columns
        if (
            column["profile_type"]
            == ProfileType.CATEGORY
            and column["high_cardinality"]
        )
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

    low_variation_columns = [
        column["column"]
        for column in columns
        if column["low_variation"]
    ]

    analysis_candidates = [
        column["column"]
        for column in columns
        if column["is_analysis_candidate"]
    ]

    grouping_candidates = [
        column["column"]
        for column in columns
        if column["is_grouping_candidate"]
    ]

    return {

        "columns": columns,

        "summary": summary,

        "identifiers": identifiers,

        "numeric_metrics": numeric_metrics,

        "binary_flags": binary_flags,

        "categories": categories,

        "high_cardinality_categories":
            high_cardinality_categories,

        "dates": dates,

        "free_text": free_text,

        "geo_locations": geo_locations,

        "low_variation_columns":
            low_variation_columns,

        "analysis_candidates":
            analysis_candidates,

        "grouping_candidates":
            grouping_candidates,

    }