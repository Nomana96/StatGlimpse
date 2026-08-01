"""
outcome_detector.py
--------------------
Independent module that detects whether an uploaded dataset likely
contains an outcome/target variable.

Design constraints:
    - Rule-based only. No AI/LLM API calls.
    - Dataset-independent.
    - No Streamlit.
    - No domain-specific logic.

Uses:
    - column semantics from data_profiler
    - generic naming patterns
    - structural characteristics
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Set, Tuple

import pandas as pd

from data_profiler import ProfileType, profile_dataset


# ---------------------------------------------------------------------------
# Thresholds & scoring weights
# ---------------------------------------------------------------------------

# Generic outcome naming patterns only.
# Removed:
#   status
#   flag
#   class
#
# because they create false positives in columns like:
# marital_status_SINGLE
# gender_class
# feature_flag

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
    "late",
    "delivery",
    "delay",
    "delayed",
    "attrition",
    "cancel",
    "cancellation",
}

BINARY_BASE_SCORE: float = 0.35

KEYWORD_BONUS: float = 0.35

LAST_COLUMN_BONUS: float = 0.05


# Increased because one-hot encoded columns should be strongly discounted.
DUMMY_GROUP_PENALTY: float = 0.35



CATEGORY_CARDINALITY_SCORES: Dict[int, float] = {

    2: 0.25,

    3: 0.20,

    4: 0.15,

    5: 0.10

}



MIN_CANDIDATE_CONFIDENCE: float = 0.20


# Increased to reduce false outcome detection.
MIN_PRIMARY_CONFIDENCE: float = 0.35



MAX_CANDIDATES_RETURNED: int = 10



ONE_HOT_MUTUAL_EXCLUSIVITY_THRESHOLD: float = 0.9



# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _tokenize_column_name(
    name: str
) -> List[str]:

    """
    Splits column names into tokens.

    Examples:
        hospital_expire_flag
        ->
        hospital, expire, flag

        TotalCharges
        ->
        total, charges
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



def _matched_keywords(
    tokens: List[str]
) -> List[str]:

    return [
        token
        for token in tokens
        if token in OUTCOME_KEYWORDS
    ]



def _is_truthy(
    value: Any
) -> bool:

    """
    Converts binary style values into boolean.

    Handles:
        1/0
        True/False
        Yes/No
        Y/N
    """

    if isinstance(value, bool):

        return value


    text = str(value).strip().lower()


    return text in {
        "1",
        "true",
        "yes",
        "y",
        "t"
    }
# ---------------------------------------------------------------------------
# Outcome scoring logic
# ---------------------------------------------------------------------------


def _is_possible_encoded_feature(
    column_name: str,
    dummy_columns: Set[str]
) -> bool:
    """
    Checks whether a column belongs to detected one-hot encoded features.

    Example:
        gender_M
        gender_F

    These should not become separate outcomes.
    """

    return column_name in dummy_columns


# ---------------------------------------------------------------------------
# One-hot / dummy encoded group detection
# ---------------------------------------------------------------------------

def _detect_one_hot_groups(
    df: Optional[pd.DataFrame],
    profile: Dict[str, Any]
) -> Set[str]:

    """
    Detect columns that are likely one-hot encoded features.

    Examples:
        gender_M
        gender_F

        internet_service_Fiber
        internet_service_DSL

    These should not be treated as independent outcomes.
    """

    binary_columns = [

        col["column"]

        for col in profile.get(
            "columns",
            []
        )

        if col.get(
            "profile_type"
        )
        ==
        ProfileType.BINARY_FLAG

    ]


    prefix_groups = {}


    for column in binary_columns:

        prefix, separator, suffix = (
            str(column).rpartition("_")
        )


        if separator and prefix:

            prefix_groups.setdefault(
                prefix,
                []
            ).append(
                column
            )


    dummy_columns = set()



    for prefix, columns in prefix_groups.items():


        # Need at least two columns
        # to represent one-hot encoding

        if len(columns) < 2:

            continue



        # If dataframe is unavailable,
        # rely on naming pattern

        if df is None:

            dummy_columns.update(
                columns
            )

            continue



        try:

            encoded = (

                df[columns]
                .fillna(0)
                .astype(str)
                .apply(
                    lambda x:
                    x.str.lower()
                    .isin(
                        [
                            "1",
                            "true",
                            "yes",
                            "y",
                            "t"
                        ]
                    )
                )

            )


            row_sum = encoded.sum(
                axis=1
            )


            exclusivity = (

                row_sum
                <= 1

            ).mean()



            if exclusivity >= ONE_HOT_MUTUAL_EXCLUSIVITY_THRESHOLD:

                dummy_columns.update(
                    columns
                )


        except Exception:

            continue



    return dummy_columns


def _score_column(
    col_info: Dict[str, Any],
    is_dummy: bool
) -> Optional[Tuple[float, List[str]]]:
    """
    Scores whether a column behaves like an outcome variable.

    Signals:
        - outcome-like naming
        - binary structure
        - low-cardinality category
        - numeric target naming
        - one-hot encoding penalty
    """

    column_name = col_info.get(
        "column",
        ""
    )

    profile_type = col_info.get(
        "profile_type"
    )

    unique_values = col_info.get(
        "unique_values",
        0
    )

    tokens = _tokenize_column_name(
        column_name
    )

    matched_keywords = _matched_keywords(
        tokens
    )

    has_keyword = bool(
        matched_keywords
    )

    score = 0.0

    reasons = []

    # --------------------------------------------------------
    # Binary outcome
    # Require outcome-like naming
    # --------------------------------------------------------

    if profile_type == ProfileType.BINARY_FLAG:

        if not has_keyword:
            return None

        score += BINARY_BASE_SCORE

        reasons.append(
            "binary variable with outcome-like naming"
        )

    # --------------------------------------------------------
    # Category outcome
    # --------------------------------------------------------

    elif profile_type == ProfileType.CATEGORY:

        if unique_values <= 5:

            if not has_keyword:
                return None

            score += CATEGORY_CARDINALITY_SCORES.get(
                unique_values,
                0.10
            )

            reasons.append(
                f"low-cardinality category ({unique_values} values)"
            )

        else:

            return None

    # --------------------------------------------------------
    # Numeric outcome
    # --------------------------------------------------------

    elif profile_type == ProfileType.NUMERIC_METRIC:

        if not has_keyword:
            return None

        score += 0.25

        reasons.append(
            "numeric column with outcome-like naming"
        )

    else:

        return None

    # --------------------------------------------------------
    # Keyword bonus
    # --------------------------------------------------------

    if has_keyword:

        score += KEYWORD_BONUS

        reasons.append(
            "contains outcome keyword: "
            + ", ".join(matched_keywords)
        )

    # --------------------------------------------------------
    # One-hot encoded penalty
    # --------------------------------------------------------

    if is_dummy:

        score -= DUMMY_GROUP_PENALTY

        reasons.append(
            "detected as one-hot encoded feature"
        )

        if not has_keyword:
            return None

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
# Candidate ranking
# ---------------------------------------------------------------------------


def _rank_candidates(
    candidates: List[Dict[str, Any]]
):

    """
    Sort candidates by confidence.

    Keeps output consistent across modules.
    """

    return sorted(
        candidates,
        key=lambda x: x["confidence"],
        reverse=True
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def detect_outcome(
    df: pd.DataFrame,
    profile: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Detect whether dataset contains a likely outcome variable.

    Dataset-independent detection:
    - generic outcome keywords
    - binary structure
    - low-cardinality categories
    - one-hot encoded column handling
    - column role from profiler

    Returns:
    {
        "has_outcome": bool,
        "primary_outcome": str | None,
        "confidence": float,
        "reason": str,
        "candidate_outcomes": []
    }
    """

    if profile is None:

        profile = profile_dataset(df)



    dummy_columns = _detect_one_hot_groups(
        df,
        profile
    )


    candidates = []


    last_column = (
        df.columns[-1]
        if len(df.columns) > 0
        else None
    )



    for column_info in profile.get(
        "columns",
        []
    ):


        column_name = column_info.get(
            "column"
        )


        scored = _score_column(

            column_info,

            column_name in dummy_columns

        )


        if scored is None:

            continue



        confidence, reasons = scored



        # -------------------------------------------------------
        # Last column convention
        # Many ML datasets store target at the end
        # -------------------------------------------------------

        if column_name == last_column:

            confidence = min(
                1.0,
                confidence + LAST_COLUMN_BONUS
            )

            reasons.append(
                "last column in dataset"
            )



        candidates.append(

            {
                "column":
                    column_name,

                "confidence":
                    round(
                        confidence,
                        2
                    ),

                "reason":
                    "; ".join(
                        reasons
                    ),

                "profile_type":
                    column_info.get(
                        "profile_type"
                    )

            }

        )



    # Highest confidence first

    candidates.sort(

        key=lambda x:
            x["confidence"],

        reverse=True

    )



    candidates = candidates[
        :MAX_CANDIDATES_RETURNED
    ]



    # -------------------------------------------------------
    # Select primary outcome
    # -------------------------------------------------------

    if (

        candidates

        and

        candidates[0]["confidence"]
        >= MIN_PRIMARY_CONFIDENCE

    ):


        primary = candidates[0]


        return {


            "has_outcome":
                True,


            "primary_outcome":
                primary["column"],


            "confidence":
                primary["confidence"],


            "reason":
                primary["reason"],


            "candidate_outcomes":
                candidates

        }



    return {


        "has_outcome":
            False,


        "primary_outcome":
            None,


        "confidence":
            (
                candidates[0]["confidence"]
                if candidates
                else 0.0
            ),


        "reason":
            (
                "No strong outcome variable detected. "
                "Checked naming patterns, binary structure, "
                "category cardinality, and encoded-column patterns."
            ),


        "candidate_outcomes":
            candidates

    }