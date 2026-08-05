"""
data_profiler.py
-----------------
Semantic intelligence layer for the BI Platform.

Classifies columns by business meaning instead of only pandas dtype.

Output is consumed by:
- statistics_engine
- visualization_engine
- insights_engine

Main function:
    profile_dataset(df)
"""

from __future__ import annotations

import re
import warnings
from typing import Any, Dict, FrozenSet, List, Optional

import pandas as pd


# ------------------------------------------------------------
# Profile Types
# ------------------------------------------------------------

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



# ------------------------------------------------------------
# Keyword Rules
# ------------------------------------------------------------

ID_KEYWORDS: FrozenSet[str] = frozenset({

    "id",
    "identifier",
    "uuid",
    "guid",
    "key",
    "code"

})
NUMERIC_CODE_KEYWORDS: FrozenSet[str] = frozenset({

    "zip",
    "zipcode",
    "postal",
    "postcode",
    "postalcode",
    "area",
    "phone",
    "account",
    "accountnumber",
    "productcode",
    "storecode",
    "branchcode"

})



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
    "balance"

})
GEO_KEYWORDS = frozenset({

    "latitude",
    "longitude",
    "lat",
    "lon",
    "lng",
    "coordinates",
    "coordinate"

})

TEXT_KEYWORDS: FrozenSet[str] = frozenset({

    "comment",
    "comments",
    "description",
    "notes",
    "note",
    "feedback",
    "review",
    "message"

})



BINARY_SETS = [

    frozenset({"0", "1"}),

    frozenset({"true", "false"}),

    frozenset({"yes", "no"}),

    frozenset({"y", "n"}),

    frozenset({"t", "f"})

]



# ------------------------------------------------------------
# Thresholds
# ------------------------------------------------------------

DATE_THRESHOLD = 0.85

IDENTIFIER_THRESHOLD = 0.95

FREE_TEXT_LENGTH = 40

CATEGORY_UNIQUE_RATIO = 0.5



# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------

def _tokenize_column_name(name: str) -> List[str]:

    """
    Converts:
        Employee_ID -> employee,id
        Job Title -> job,title
        camelCase -> camel,case
    """

    spaced = re.sub(
        r"(?<=[a-z0-9])(?=[A-Z])",
        " ",
        str(name)
    )

    tokens = re.split(
        r"[^a-zA-Z0-9]+",
        spaced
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

def _is_numeric_like(series, threshold=0.85):

    cleaned = (
        series
        .dropna()
        .astype(str)
        .str.replace(",", "")
        .str.replace("$", "")
        .replace("-", None)
    )

    converted = pd.to_numeric(
        cleaned,
        errors="coerce"
    )

    if len(cleaned) == 0:
        return False

    return (
        converted.notna().sum() / len(cleaned)
    ) >= threshold

def _average_string_length(series):

    values = (
        series
        .dropna()
        .astype(str)
    )


    if len(values) == 0:

        return 0


    return float(
        values.str.len().mean()
    )



def _sample_values(series, n=3):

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



# ------------------------------------------------------------
# Pattern Detection
# ------------------------------------------------------------

def _is_binary_flag(series):

    values = series.dropna()


    if values.empty:

        return False


    normalized = {

        _normalize_value(v)

        for v in values.unique()

    }


    if len(normalized) > 2:

        return False


    return any(

        normalized.issubset(binary)

        for binary in BINARY_SETS

    )



def _is_date(series):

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
            errors="coerce"
        )


    success = parsed.notna().sum()


    return (
        success / len(values)
    ) >= DATE_THRESHOLD



def _has_keyword(tokens, keywords):

    return any(
        token in keywords
        for token in tokens
    )
# ------------------------------------------------------------
# Classification Logic
# ------------------------------------------------------------

def _classify_numeric_column(
    series,
    tokens,
    unique_ratio
):
    # --------------------------------------------------------
    # Geographic coordinates
    # Example:
    # Latitude
    # Longitude
    #
    # These are numeric but should not be analyzed
    # as business metrics.
    # --------------------------------------------------------

    if _has_keyword(
        tokens,
        GEO_KEYWORDS
    ):

        return ProfileType.GEO_LOCATION
    # Example:
    # Elected_Official 0/1
    if _is_binary_flag(series):

        return ProfileType.BINARY_FLAG



    # --------------------------------------------------------
    # Numeric codes / geographic identifiers
    # Example:
    # Postal Code
    # Zip Code
    # Product Code
    # Account Number
    #
    # These are numeric but should not be analyzed
    # as business metrics.
    # --------------------------------------------------------

    if _has_keyword(
        tokens,
        NUMERIC_CODE_KEYWORDS
    ):

        return ProfileType.IDENTIFIER



    # --------------------------------------------------------
    # Explicit ID names
    # Example:
    # Customer_ID
    # Employee_ID
    # Transaction_ID
    # --------------------------------------------------------

    if _has_keyword(
            tokens,
            ID_KEYWORDS
        ):
     return ProfileType.IDENTIFIER



    # --------------------------------------------------------
    # Business metrics
    # Example:
    # Sales
    # Revenue
    # Profit
    # Salary
    # Amount
    # --------------------------------------------------------

    if _has_keyword(
        tokens,
        NUMERIC_METRIC_KEYWORDS
    ):

        return ProfileType.NUMERIC_METRIC



    # --------------------------------------------------------
    # High-cardinality integer columns
    # Potential identifiers without meaningful names
    # --------------------------------------------------------

    if (
        len(series) >= 50
        and pd.api.types.is_integer_dtype(series)
        and unique_ratio >= IDENTIFIER_THRESHOLD
    ):

        return ProfileType.IDENTIFIER



    # --------------------------------------------------------
    # Default
    # --------------------------------------------------------

    return ProfileType.NUMERIC_METRIC




def _classify_text_column(
    series,
    tokens,
    unique_ratio
):

    # Date detection first
    if _is_date(series):

        return ProfileType.DATE



    # Binary text values
    if _is_binary_flag(series):

        return ProfileType.BINARY_FLAG



    # ID-like columns
    if (
        _has_keyword(tokens, ID_KEYWORDS)
        and unique_ratio >= 0.5
    ):

        return ProfileType.IDENTIFIER



    avg_length = _average_string_length(series)



    # Long descriptions/comments
    if (
        _has_keyword(tokens, TEXT_KEYWORDS)
        or avg_length >= FREE_TEXT_LENGTH
    ):

        return ProfileType.FREE_TEXT



    # High-cardinality short text
    if (
        len(series) >= 50
        and unique_ratio >= IDENTIFIER_THRESHOLD
        and avg_length < FREE_TEXT_LENGTH
    ):

        return ProfileType.IDENTIFIER



    # Normal business categories
    return ProfileType.CATEGORY





def _classify_column(
    series,
    column_name
):

    tokens = _tokenize_column_name(
        column_name
    )


    non_null = series.dropna()


    unique_count = (
        series
        .nunique(dropna=True)
    )


    unique_ratio = _safe_ratio(
        unique_count,
        len(non_null)
    )


    # --------------------------------------------------------
    # Detect true numeric columns OR numeric-like text columns
    #
    # Handles cases like:
    # "$1,200"
    # "100"
    # "384.07"
    # "-"
    #
    # before deciding whether a column is a metric/category.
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
            errors="coerce"
        )


        return _classify_numeric_column(
            numeric_series,
            tokens,
            unique_ratio
        )


    # --------------------------------------------------------
    # Text classification
    # --------------------------------------------------------

    return _classify_text_column(
        series,
        tokens,
        unique_ratio
    )




# ------------------------------------------------------------
# Public Functions
# ------------------------------------------------------------

def profile_column(
    series: pd.Series,
    column_name: Optional[str] = None
):

    name = (
        column_name
        if column_name
        else series.name
    )


    missing = int(
        series.isna().sum()
    )


    profile_type = _classify_column(
        series,
        name
    )


    return {

        "column": name,

        "profile_type": profile_type,

        "dtype": str(series.dtype),

        "missing_values": missing,

        "missing_percent":
            round(
                _safe_ratio(
                    missing,
                    len(series)
                ) * 100,
                2
            ),

        "unique_values":
            int(
                series.nunique(
                    dropna=True
                )
            ),

        "sample_values":
            _sample_values(series)

    }





def profile_dataset(df: pd.DataFrame):

    """
    Main profiler entry point.

    Returns:

    {
        columns: [],
        summary: {}
    }

    """

    columns = []


    for column in df.columns:

        columns.append(

            profile_column(
                df[column],
                column
            )

        )



    summary = {

        "identifiers": 0,

        "numeric_metrics": 0,

        "binary_flags": 0,

        "categories": 0,

        "dates": 0,

        "free_text": 0,

        "geo_locations": 0

    }



    for column in columns:

        key = SUMMARY_KEYS[
            column["profile_type"]
        ]

        summary[key] += 1



    return {

        "columns": columns,

        "summary": summary

    }