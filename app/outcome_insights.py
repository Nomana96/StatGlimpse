"""
outcome_insights.py
-------------------

Outcome relationship intelligence layer.

Purpose:
Analyze variables related to a detected outcome column.

Consumes:
- outcome_detector output
- data_profiler output
- dataset

Produces:
Structured insights about:
- category outcome differences
- numeric metric differences
- variables worth exploring

Rules only.
No AI/API calls.
No Streamlit.
Dataset independent.


Pipeline:

Insights Engine
        |
Outcome Detector
        |
Outcome Insights
        |
Recommendation Engine
"""


from __future__ import annotations


from typing import Any, Dict, List, Optional


import pandas as pd


from data_profiler import (
    ProfileType,
    profile_dataset
)



# ------------------------------------------------------------
# Constants
# ------------------------------------------------------------


MIN_GROUP_SIZE = 5


RATE_DIFFERENCE_THRESHOLD = 0.15


MEAN_DIFFERENCE_THRESHOLD = 0.20

MAX_INSIGHTS = 15

LEAKAGE_SIMILARITY_THRESHOLD = 0.95




# ------------------------------------------------------------
# Insight Types
# ------------------------------------------------------------


class OutcomeInsightType:

    CATEGORY_OUTCOME = (
        "outcome_category_relationship"
    )


    NUMERIC_OUTCOME = (
        "outcome_numeric_relationship"
    )


    OUTCOME_STRUCTURE = (
        "outcome_structure"
    )





# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------


def _make_insight(
    insight: str,
    insight_type: str,
    columns: List[str],
    priority: str = "high"
):

    return {

        "type": insight_type,

        "insight": insight,

        "related_columns": columns,

        "priority": priority

    }



def _get_outcome_column(
    outcome_result: Dict[str, Any]
):

    if not outcome_result:

        return None


    if not outcome_result.get(
        "has_outcome",
        False
    ):

        return None


    return outcome_result.get(
        "primary_outcome"
    )


def _binary_rate(series):

    """
    Converts binary outcome into positive rate.
    """

    if series.empty:

        return None


    values = series.dropna()


    if values.empty:

        return None



    normalized = (

        values
        .astype(str)
        .str.lower()
        .str.strip()

    )


    positive_values = {

        "1",
        "true",
        "yes",
        "y",
        "t"

    }


    return float(
        normalized.isin(
            positive_values
        ).mean()
    )


def _is_possible_target_leakage(
    df,
    feature_column,
    outcome_column
):
    """
    Detect variables that may directly encode the outcome.
    """

    try:

        comparison = (
            pd.crosstab(
                df[feature_column],
                df[outcome_column]
            )
        )

        if comparison.empty:
            return False


        purity = (
            comparison.max(axis=1)
            /
            comparison.sum(axis=1)
        )


        return (
            purity.mean()
            >= LEAKAGE_SIMILARITY_THRESHOLD
        )


    except Exception:

        return False


def _numeric_columns(profile):

    return [

        c["column"]

        for c in profile.get(
            "columns",
            []
        )

        if c.get(
            "profile_type"
        )
        ==
        ProfileType.NUMERIC_METRIC

    ]





def _category_columns(profile):

    return [

        c["column"]

        for c in profile.get(
            "columns",
            []
        )

        if c.get(
            "profile_type"
        )
        in [

            ProfileType.CATEGORY,

            ProfileType.BINARY_FLAG

        ]

    ]
# ------------------------------------------------------------
# Category Relationship Analysis
# ------------------------------------------------------------


def _analyze_category_relationships(
    df: pd.DataFrame,
    outcome_column: str,
    category_columns: List[str]
):

    """
    Analyze relationships between categorical variables
    and the detected outcome.

    Generates business-style insights.
    """

    insights = []

    readable_outcome = outcome_column.replace(
        "_",
        " "
    ).title()


    for column in category_columns:

        if column == outcome_column:
            continue
        if _is_possible_target_leakage(
        df,
        column,
        outcome_column
    ):
          continue


        readable_column = column.replace(
            "_",
            " "
        ).title()


        try:

            grouped = (
                df
                .groupby(column)[outcome_column]
                .apply(_binary_rate)
            )

        except Exception:

            continue


        grouped = grouped.dropna()


        if len(grouped) < 2:
            continue



        highest_group = grouped.idxmax()
        lowest_group = grouped.idxmin()

        highest_rate = grouped.max()
        lowest_rate = grouped.min()


        difference = (
            highest_rate -
            lowest_rate
        )



        if difference >= RATE_DIFFERENCE_THRESHOLD:


            insights.append(

                _make_insight(

                    (
                        f"{readable_column} shows a strong "
                        f"relationship with {readable_outcome}. "
                        f"{highest_group} has the highest "
                        f"{readable_outcome} rate "
                        f"({highest_rate:.1%}), while "
                        f"{lowest_group} has the lowest "
                        f"({lowest_rate:.1%}). "
                        f"This variable may be an important "
                        f"factor associated with {readable_outcome}."
                    ),

                    OutcomeInsightType.CATEGORY_OUTCOME,

                    [
                        column,
                        outcome_column
                    ],

                    "high"

                )

            )


    return insights





# ------------------------------------------------------------
# Numeric Relationship Analysis
# ------------------------------------------------------------


# ------------------------------------------------------------
# Numeric Relationship Analysis
# ------------------------------------------------------------


def _analyze_numeric_relationships(
    df: pd.DataFrame,
    outcome_column: str,
    numeric_columns: List[str]
):

    """
    Compare numeric metrics between outcome groups.

    Generates business-friendly insights.
    """

    insights = []


    readable_outcome = outcome_column.replace(
        "_",
        " "
    ).title()


    outcome_values = (
        df[outcome_column]
        .dropna()
        .unique()
    )


    if len(outcome_values) != 2:
        return insights


    groups = df.groupby(
        outcome_column
    )


    for column in numeric_columns:


        if column == outcome_column:
            continue


        readable_column = column.replace(
            "_",
            " "
        ).title()


        try:

            means = groups[column].mean()

        except Exception:

            continue


        means = means.dropna()


        if len(means) != 2:
            continue


        highest_group = means.idxmax()

        lowest_group = means.idxmin()


        highest_value = means.max()

        lowest_value = means.min()


        if lowest_value == 0:
            continue


        difference_ratio = (
            abs(highest_value - lowest_value)
            /
            abs(lowest_value)
        )


        if difference_ratio >= MEAN_DIFFERENCE_THRESHOLD:


            insights.append(

                _make_insight(

                    (
                        f"{readable_column} differs between "
                        f"{readable_outcome} groups. "
                        f"Group {highest_group} has an average "
                        f"{readable_column.lower()} of "
                        f"{highest_value:,.2f}, compared with "
                        f"{lowest_value:,.2f} for group "
                        f"{lowest_group}. "
                        f"This metric may help identify factors "
                        f"associated with {readable_outcome}."
                    ),

                    OutcomeInsightType.NUMERIC_OUTCOME,

                    [
                        column,
                        outcome_column
                    ],

                    "high"

                )

            )


    return insights
# ------------------------------------------------------------
# Outcome Structure Insight
# ------------------------------------------------------------


def _generate_outcome_structure_insight(
    outcome_column
):

    if not outcome_column:

        return []


    return [

        _make_insight(

            (
                f"{outcome_column.replace('_', ' ')} was identified "
                "as the primary outcome variable. "
                "The analysis highlights variables associated "
                "with differences in outcome rates."
            ),

            OutcomeInsightType.OUTCOME_STRUCTURE,

            [
                outcome_column
            ],

            "medium"

        )

    ]




# ------------------------------------------------------------
# Remove Duplicate Insights
# ------------------------------------------------------------


def _remove_duplicates(
    insights
):

    filtered = []

    seen = set()



    for insight in insights:


        key = (

            insight.get(
                "type"
            ),

            tuple(

                insight.get(
                    "related_columns",
                    []
                )

            )

        )



        if key in seen:

            continue



        seen.add(key)

        filtered.append(
            insight
        )


    return filtered





# ------------------------------------------------------------
# Public Function
# ------------------------------------------------------------


def generate_outcome_insights(
    df: pd.DataFrame,
    outcome_result: Dict[str, Any],
    profile: Optional[Dict[str, Any]] = None
):

    """
    Main entry point for outcome relationship analysis.

    Returns:
        List of dictionaries:
        [
            {
                "insight": "text"
            }
        ]
    """

    if profile is None:

        profile = profile_dataset(
            df
        )


    outcome_column = _get_outcome_column(
        outcome_result
    )


    no_outcome_message = {
        "insight":
            "No clear outcome variable detected. "
            "Analysis focused on descriptive statistics, "
            "business metrics, category comparisons, "
            "and data quality signals."
    }



    if not outcome_column:

        return [
            no_outcome_message
        ]



    if outcome_column not in df.columns:

        return [
            no_outcome_message
        ]



    insights = []



    # --------------------------------------------------------
    # General outcome existence insight
    # --------------------------------------------------------

    insights.extend(

        _generate_outcome_structure_insight(
            outcome_column
        )

    )



    # --------------------------------------------------------
    # Category analysis
    # --------------------------------------------------------

    category_columns = [
    c
    for c in _category_columns(profile)
    if (
        df[c].nunique() >= 2
        and df[c].nunique() <= 20
    )
]


    insights.extend(

        _analyze_category_relationships(

            df,

            outcome_column,

            category_columns

        )

    )



    # --------------------------------------------------------
    # Numeric analysis
    # --------------------------------------------------------

    numeric_columns = _numeric_columns(
        profile
    )


    insights.extend(

        _analyze_numeric_relationships(

            df,

            outcome_column,

            numeric_columns

        )

    )



    # --------------------------------------------------------
    # Convert string outputs into dictionaries
    # --------------------------------------------------------

    formatted_insights = []


    for item in insights:

        if isinstance(item, dict):

            formatted_insights.append(
                item
            )

        else:

            formatted_insights.append(
                {
                    "insight": item
                }
            )



    formatted_insights = _remove_duplicates(
        formatted_insights
    )


    return formatted_insights[
        :MAX_INSIGHTS
    ]