"""
outcome_detector.py
--------------------
Dataset-independent outcome / target detection layer.

Purpose:
    Detect whether an uploaded dataset likely contains a meaningful
    outcome variable that can be used for business analysis.

Design principles:
    - Rule-based only
    - Dataset-independent
    - No Streamlit
    - No domain-specific assumptions
    - Uses semantic naming + structural evidence
    - Avoids treating ordinary binary features as outcomes
    - Handles binary, categorical, and numeric outcome candidates
    - Handles one-hot encoded columns
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Set, Tuple

import pandas as pd

from data_profiler import ProfileType, profile_dataset


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Generic words that commonly indicate an outcome.
# These are intentionally broad enough to work across business datasets.
OUTCOME_KEYWORDS = {
    "target",
    "label",
    "outcome",
    "response",
    "prediction",
    "predicted",
    "churn",
    "fraud",
    "default",
    "survived",
    "survival",
    "mortality",
    "expire",
    "expired",
    "death",
    "readmission",
    "risk",
    "attrition",
    "cancel",
    "cancellation",
    "conversion",
    "converted",
    "retained",
    "retention",
    "complaint",
    "complained",
    "satisfaction",
    "satisfied",
    "failure",
    "failed",
    "success",
    "successful",
    "late",
    "delay",
    "delayed",
    "returned",
    "return",
    "renewed",
    "renewal",
    "approved",
    "approval",
    "accepted",
    "acceptance",
    "closed",
    "closure",
}


# Words that frequently identify ordinary features rather than outcomes.
# This helps prevent columns such as Gender, Dependents, or SeniorCitizen
# from being automatically selected just because they are binary.
NON_OUTCOME_KEYWORDS = {
    "gender",
    "sex",
    "age",
    "senior",
    "seniorcitizen",
    "dependent",
    "dependents",
    "partner",
    "married",
    "marital",
    "education",
    "tenure",
    "region",
    "country",
    "state",
    "city",
    "zip",
    "zipcode",
    "postal",
    "department",
    "job",
    "jobrole",
    "role",
    "occupation",
    "position",
    "level",
    "category",
    "type",
    "plan",
    "service",
    "internet",
    "payment",
    "contract",
    "method",
    "device",
    "product",
    "productcategory",
}


# Score components
EXPLICIT_KEYWORD_SCORE = 0.55
BINARY_STRUCTURE_SCORE = 0.25
LOW_CARDINALITY_SCORE = 0.15
LAST_COLUMN_SCORE = 0.05
NUMERIC_BINARY_SCORE = 0.20

NON_OUTCOME_PENALTY = 0.25
DUMMY_PENALTY = 0.40


# Candidate thresholds
MIN_CANDIDATE_CONFIDENCE = 0.20
MIN_PRIMARY_CONFIDENCE = 0.45

MAX_CANDIDATES_RETURNED = 10

ONE_HOT_MUTUAL_EXCLUSIVITY_THRESHOLD = 0.90


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _tokenize_column_name(name: str) -> List[str]:
    """
    Split column names into meaningful tokens.

    Examples:
        Employee_Attrition
        -> employee, attrition

        CustomerChurn
        -> customer, churn

        TotalCharges
        -> total, charges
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


def _matched_keywords(tokens: List[str]) -> List[str]:
    """Return outcome-related tokens found in a column name."""

    return [
        token
        for token in tokens
        if token in OUTCOME_KEYWORDS
    ]


def _matched_non_outcome_keywords(
    tokens: List[str]
) -> List[str]:
    """Return feature-like tokens found in a column name."""

    return [
        token
        for token in tokens
        if token in NON_OUTCOME_KEYWORDS
    ]


def _normalize_value(value: Any) -> str:
    """Normalize values for structural comparison."""

    if isinstance(value, bool):
        return "true" if value else "false"

    if isinstance(value, float) and value.is_integer():
        return str(int(value))

    return str(value).strip().lower()


def _is_binary_value_set(values: Set[str]) -> bool:
    """
    Determine whether normalized values represent a binary variable.
    """

    binary_sets = [
        {"0", "1"},
        {"true", "false"},
        {"yes", "no"},
        {"y", "n"},
        {"t", "f"},
    ]

    return any(
        values.issubset(binary_set)
        for binary_set in binary_sets
    )


def _is_binary_series(series: pd.Series) -> bool:
    """Check whether a series contains two or fewer binary-style values."""

    values = series.dropna()

    if values.empty:
        return False

    normalized = {
        _normalize_value(value)
        for value in values.unique()
    }

    if len(normalized) > 2:
        return False

    return _is_binary_value_set(normalized)


def _is_numeric_binary(series: pd.Series) -> bool:
    """Detect numeric 0/1 style outcomes."""

    values = series.dropna()

    if values.empty:
        return False

    try:
        numeric = pd.to_numeric(
            values,
            errors="coerce"
        ).dropna()

        unique_values = set(
            numeric.unique()
        )

        return (
            len(unique_values) <= 2
            and unique_values.issubset({0, 1})
        )

    except Exception:
        return False


def _is_possible_one_hot_name(
    column_name: str
) -> bool:
    """
    Detect common one-hot naming patterns.

    Examples:
        Gender_M
        Gender_F
        Region_North
        Product_Category_A
    """

    name = str(column_name)

    return "_" in name


# ---------------------------------------------------------------------------
# One-hot / dummy detection
# ---------------------------------------------------------------------------

def _detect_one_hot_groups(
    df: Optional[pd.DataFrame],
    profile: Dict[str, Any]
) -> Set[str]:
    """
    Detect groups of mutually exclusive binary columns.

    Example:
        Gender_M
        Gender_F

    These should not independently become outcome variables.
    """

    binary_columns = [
        col["column"]
        for col in profile.get("columns", [])
        if col.get("profile_type") == ProfileType.BINARY_FLAG
    ]

    prefix_groups: Dict[str, List[str]] = {}

    for column in binary_columns:

        text = str(column)

        prefix, separator, suffix = text.rpartition("_")

        if separator and prefix and suffix:

            prefix_groups.setdefault(
                prefix.lower(),
                []
            ).append(column)

    dummy_columns: Set[str] = set()

    for prefix, columns in prefix_groups.items():

        if len(columns) < 2:
            continue

        if df is None:
            dummy_columns.update(columns)
            continue

        try:

            encoded = (
                df[columns]
                .apply(
                    lambda series:
                    series.map(
                        lambda value:
                        _normalize_value(value)
                        in {
                            "1",
                            "true",
                            "yes",
                            "y",
                            "t"
                        }
                    )
                )
            )

            row_sum = encoded.sum(axis=1)

            exclusivity = (
                row_sum <= 1
            ).mean()

            if (
                exclusivity
                >= ONE_HOT_MUTUAL_EXCLUSIVITY_THRESHOLD
            ):
                dummy_columns.update(columns)

        except Exception:
            continue

    return dummy_columns


# ---------------------------------------------------------------------------
# Candidate scoring
# ---------------------------------------------------------------------------

def _score_column(
    df: pd.DataFrame,
    col_info: Dict[str, Any],
    is_dummy: bool,
    is_last_column: bool
) -> Optional[Tuple[float, List[str]]]:
    """
    Score one column as a potential outcome.

    Important:
        Binary structure alone is NOT enough.

    A column needs semantic evidence, structural evidence, or both.
    """

    column_name = col_info.get(
        "column",
        ""
    )

    profile_type = col_info.get(
        "profile_type"
    )

    unique_values = int(
        col_info.get(
            "unique_values",
            0
        )
    )

    series = df[column_name]

    tokens = _tokenize_column_name(
        column_name
    )

    outcome_keywords = _matched_keywords(
        tokens
    )

    non_outcome_keywords = (
        _matched_non_outcome_keywords(tokens)
    )

    has_outcome_keyword = bool(
        outcome_keywords
    )

    has_non_outcome_keyword = bool(
        non_outcome_keywords
    )

    score = 0.0
    reasons: List[str] = []


    # -----------------------------------------------------------------------
    # Strong semantic evidence
    # -----------------------------------------------------------------------

    if has_outcome_keyword:

        score += EXPLICIT_KEYWORD_SCORE

        reasons.append(
            "contains outcome-like keyword: "
            + ", ".join(outcome_keywords)
        )


    # -----------------------------------------------------------------------
    # Penalize common feature-like names
    # -----------------------------------------------------------------------

    if (
        has_non_outcome_keyword
        and not has_outcome_keyword
    ):

        score -= NON_OUTCOME_PENALTY

        reasons.append(
            "name resembles a common feature rather than an outcome"
        )


    # -----------------------------------------------------------------------
    # Binary variables
    # -----------------------------------------------------------------------

    binary = (
        profile_type == ProfileType.BINARY_FLAG
        or _is_binary_series(series)
        or _is_numeric_binary(series)
    )

    if binary:

        if has_outcome_keyword:

            score += BINARY_STRUCTURE_SCORE

            reasons.append(
                "binary outcome structure"
            )

        elif has_non_outcome_keyword:

            # Ordinary binary feature.
            score -= 0.10

        else:

            # Unknown binary column.
            # Keep it as a weak candidate rather than assuming target.
            score += 0.05

            reasons.append(
                "binary structure"
            )


    # -----------------------------------------------------------------------
    # Low-cardinality categorical outcomes
    # -----------------------------------------------------------------------

    elif (
        profile_type == ProfileType.CATEGORY
        and 2 <= unique_values <= 5
    ):

        if has_outcome_keyword:

            score += LOW_CARDINALITY_SCORE

            reasons.append(
                f"low-cardinality categorical variable "
                f"({unique_values} values)"
            )

        else:

            score -= 0.05


    # -----------------------------------------------------------------------
    # Numeric outcomes
    # -----------------------------------------------------------------------

    elif profile_type == ProfileType.NUMERIC_METRIC:

        if has_outcome_keyword:

            score += 0.20

            reasons.append(
                "numeric variable with outcome-like naming"
            )

        else:

            # Do not treat ordinary numeric metrics as targets.
            return None


    else:

        return None


    # -----------------------------------------------------------------------
    # One-hot penalty
    # -----------------------------------------------------------------------

    if is_dummy:

        score -= DUMMY_PENALTY

        reasons.append(
            "detected as part of a one-hot encoded feature group"
        )


    # -----------------------------------------------------------------------
    # Last-column convention
    # -----------------------------------------------------------------------

    if is_last_column:

        score += LAST_COLUMN_SCORE

        reasons.append(
            "last column in dataset"
        )


    # -----------------------------------------------------------------------
    # Final confidence
    # -----------------------------------------------------------------------

    score = max(
        0.0,
        min(
            1.0,
            score
        )
    )

    if score < MIN_CANDIDATE_CONFIDENCE:
        return None

    return (
        score,
        reasons
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def detect_outcome(
    df: pd.DataFrame,
    profile: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Detect whether the dataset contains a likely outcome variable.

    Returns:

    {
        "has_outcome": bool,
        "primary_outcome": str | None,
        "confidence": float,
        "reason": str,
        "candidate_outcomes": []
    }
    """

    if df is None or df.empty:

        return {
            "has_outcome": False,
            "primary_outcome": None,
            "confidence": 0.0,
            "reason": "Dataset is empty.",
            "candidate_outcomes": []
        }


    if profile is None:

        profile = profile_dataset(df)


    dummy_columns = _detect_one_hot_groups(
        df,
        profile
    )


    last_column = (
        df.columns[-1]
        if len(df.columns) > 0
        else None
    )


    candidates: List[Dict[str, Any]] = []


    # -----------------------------------------------------------------------
    # Evaluate every profiled column
    # -----------------------------------------------------------------------

    for column_info in profile.get(
        "columns",
        []
    ):

        column_name = column_info.get(
            "column"
        )

        if column_name not in df.columns:
            continue


        scored = _score_column(
            df=df,
            col_info=column_info,
            is_dummy=(
                column_name in dummy_columns
            ),
            is_last_column=(
                column_name == last_column
            )
        )


        if scored is None:
            continue


        confidence, reasons = scored


        candidates.append(
            {
                "column": column_name,

                "confidence": round(
                    confidence,
                    2
                ),

                "reason": "; ".join(
                    reasons
                ),

                "profile_type":
                    column_info.get(
                        "profile_type"
                    )
            }
        )


    # -----------------------------------------------------------------------
    # Rank candidates
    # -----------------------------------------------------------------------

    candidates.sort(
        key=lambda item:
        item["confidence"],
        reverse=True
    )


    candidates = candidates[
        :MAX_CANDIDATES_RETURNED
    ]


    # -----------------------------------------------------------------------
    # Select primary outcome
    # -----------------------------------------------------------------------

    if (
        candidates
        and
        candidates[0]["confidence"]
        >= MIN_PRIMARY_CONFIDENCE
    ):

        primary = candidates[0]

        return {
            "has_outcome": True,

            "primary_outcome":
                primary["column"],

            "confidence":
                primary["confidence"],

            "reason":
                primary["reason"],

            "candidate_outcomes":
                candidates
        }


    # -----------------------------------------------------------------------
    # No strong outcome
    # -----------------------------------------------------------------------

    return {
        "has_outcome": False,

        "primary_outcome": None,

        "confidence": (
            candidates[0]["confidence"]
            if candidates
            else 0.0
        ),

        "reason": (
            "No strong outcome variable detected. "
            "The dataset will be analyzed using general "
            "descriptive statistics, business metrics, "
            "category comparisons, and data-quality signals."
        ),

        "candidate_outcomes": candidates
    }