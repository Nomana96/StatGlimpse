"""
recommendation_engine.py
-------------------------

Dataset-independent recommendation engine.

Purpose:
Suggest useful next analysis steps based on:
- column semantics from data_profiler
- statistical patterns from business_metrics
- data quality signals from profiler

Rules only. No AI/API calls.

Pipeline position:

Cleaning
 -> Validation
 -> Quality
 -> Data Profiler
 -> Statistics
 -> Business Metrics
 -> Insights
 -> Recommendation Engine
 -> Charts


Returns:
List[Dict]
"""


from __future__ import annotations


import re
from typing import Any, Dict, List, Optional


from data_profiler import ProfileType



# ------------------------------------------------------------
# Recommendation Types
# ------------------------------------------------------------

class RecommendationType:

    CATEGORY_METRIC = (
        "category_metric_comparison"
    )

    HIGH_VARIATION = (
        "high_variation_investigation"
    )

    TIME_TREND = (
        "time_trend_analysis"
    )

    CATEGORY_CARDINALITY = (
        "category_performance_comparison"
    )

    OUTCOME_RELATIONSHIP = (
        "outcome_relationship_exploration"
    )

    DATA_QUALITY = (
        "data_quality_investigation"
    )

    TEXT_ANALYSIS = (
        "text_analysis_opportunity"
    )



_PRIORITY_RANK = {

    "high": 0,
    "medium": 1,
    "low": 2

}



_DEFAULT_PRIORITY = {

    RecommendationType.OUTCOME_RELATIONSHIP:
        "high",

    RecommendationType.CATEGORY_METRIC:
        "high",

    RecommendationType.DATA_QUALITY:
        "high",

    RecommendationType.TIME_TREND:
        "medium",

    RecommendationType.HIGH_VARIATION:
        "medium",

    RecommendationType.TEXT_ANALYSIS:
        "medium",

    RecommendationType.CATEGORY_CARDINALITY:
        "low"

}



HIGH_VARIATION_CV_THRESHOLD = 0.5

MANY_CATEGORIES_THRESHOLD = 8

MISSING_VALUE_THRESHOLD = 20

MAX_RECOMMENDATIONS = 8



# ------------------------------------------------------------
# Generic outcome detection
# ------------------------------------------------------------

OUTCOME_KEYWORDS = frozenset({

    "churn",
    "target",
    "label",
    "outcome",
    "response",
    "fraud",
    "default",
    "prediction",
    "predicted",
    "converted",
    "conversion",
    "claim",
    "mortality",
    "expired",
    "survived",
    "readmission",
    "risk"

})


WEAK_OUTCOME_KEYWORDS = frozenset({

    "status",
    "flag"

})


# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------


def _tokenize_column_name(name: str):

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



def _is_meaningful_category(value: Any) -> bool:

    if value is None:
        return False


    value = str(value).strip().lower()


    ignored = {

        "",
        "-",
        "unknown",
        "n/a",
        "none",
        "nan"

    }


    if value in ignored:
        return False


    if value.replace(".", "", 1).isdigit():
        return False


    return True



def _columns_of_type(
    profile,
    profile_type
):

    return [

        col["column"]

        for col in profile.get(
            "columns",
            []
        )

        if col.get(
            "profile_type"
        ) == profile_type

    ]



def _make_recommendation(
    recommendation,
    reason,
    rec_type,
    related_columns
):

    return {

        "recommendation":
            recommendation,

        "reason":
            reason,

        "type":
            rec_type,

        "related_columns":
            related_columns,

        "priority":
            _DEFAULT_PRIORITY.get(
                rec_type,
                "low"
            )

    }



def _extract_insight_texts(
    insights
):

    if not insights:
        return []


    if isinstance(insights, list):

        return [

            str(x)

            for x in insights

            if isinstance(
                x,
                str
            )

        ]


    return []



def _already_covered(
    columns,
    insights
):

    if not columns or not insights:
        return False


    for insight in insights:

        text = insight.lower()


        if all(
            col.lower() in text

            for col in columns
        ):

            return True


    return False
# ------------------------------------------------------------
# Rule 1
# Category vs Numeric Metric
# ------------------------------------------------------------


def _recommend_category_metric_analysis(
    business_metrics
):

    recommendations = []


    breakdown = (
        business_metrics
        .get(
            "category_metric_breakdown",
            {}
        )
    )


    for category, metrics in breakdown.items():


       if _is_low_value_category(category):

         continue


       if category.lower() in [
           "churn",
           "target",
           "outcome",
           "label",
           "flag",
            "result"
          ]:

        continue



        for metric, result in metrics.items():


            average_values = result.get(
                "average_by_category",
                []
            )


            if len(average_values) < 2:

                continue



            highest = result.get(
                "highest_category",
                {}
            )


            if not highest:

                continue



            category_value = highest.get(
                "category"
            )


            if not _is_meaningful_category(
                category_value
            ):

                continue



            recommendations.append(

                _make_recommendation(

                    "Analyze metric differences across categories.",


                    (
                        f"{metric} differs across "
                        f"{category}. "
                        f"Highest group: "
                        f"{category_value}."
                    ),


                    RecommendationType.CATEGORY_METRIC,


                    [
                        category,
                        metric
                    ]

                )

            )


    return recommendations




# ------------------------------------------------------------
# Rule 2
# High variation metrics
# ------------------------------------------------------------


def _recommend_high_variation(
    business_metrics
):

    recommendations = []


    metrics = (
        business_metrics
        .get(
            "numeric_metrics",
            {}
        )
    )


    for column, values in metrics.items():

        average = values.get(
            "average"
        )

        std = values.get(
            "std_dev"
        )


        if not average or std is None:
            continue


        cv = std / abs(
            average
        )


        if cv >= HIGH_VARIATION_CV_THRESHOLD:

            recommendations.append(

                _make_recommendation(

                    "Investigate drivers of variation in this metric.",

                    (
                        f"{column} has high variation "
                        f"(variation ratio {cv:.2f})."
                    ),

                    RecommendationType.HIGH_VARIATION,

                    [
                        column
                    ]

                )

            )


    return recommendations





# ------------------------------------------------------------
# Rule 3
# Time trend analysis
# ------------------------------------------------------------


def _recommend_time_trend(
    profile
):

    recommendations = []

    date_columns = _columns_of_type(
        profile,
        ProfileType.DATE
    )

    seen_columns = set()


    for column in date_columns:

        if column in seen_columns:
            continue

        seen_columns.add(column)


        recommendations.append(

            _make_recommendation(

                "Analyze trends over time.",

                (
                    f"{column} is a date column "
                    "suitable for time-series analysis."
                ),

                RecommendationType.TIME_TREND,

                [
                    column
                ]

            )

        )


    return recommendations





# ------------------------------------------------------------
# Rule 4
# High-cardinality categories
# ------------------------------------------------------------


def _recommend_category_cardinality(
    business_metrics
):

    recommendations = []


    categories = (

        business_metrics
        .get(
            "categories",
            {}
        )

    )


    for column, values in categories.items():


        # Ignore useless identifier-like categories
        if _is_low_value_category(column):

            continue



        count = values.get(
            "unique_values",
            0
        )


        if count >= MANY_CATEGORIES_THRESHOLD:


            recommendations.append(

                _make_recommendation(

                    "Review category distribution and grouping.",


                    (
                        f"{column} contains "
                        f"{count} unique values "
                        "which may require deeper comparison."
                    ),


                    RecommendationType.CATEGORY_CARDINALITY,


                    [
                        column
                    ]

                )

            )


    return recommendations





# ------------------------------------------------------------
# Rule 5
# Possible outcome / target detection
# ------------------------------------------------------------


def _recommend_outcome_analysis(
    profile
):

    recommendations = []


    for column in profile.get(
        "columns",
        []
    ):

        name = column.get(
            "column"
        )


        profile_type = column.get(
            "profile_type"
        )


        if profile_type not in [

            ProfileType.BINARY_FLAG,
            ProfileType.CATEGORY,
            ProfileType.NUMERIC_METRIC

        ]:

            continue



        tokens = _tokenize_column_name(
            name
        )



        # ------------------------------------------------------------
        # Ignore common descriptive attributes
        # These describe the entity but are usually not outcomes
        # ------------------------------------------------------------

        ignored_outcome_tokens = {

            "gender",
            "sex",
            "male",
            "female",
            "married",
            "elected",
            "official",
            "senior",
            "citizen",
            "age",
            "region",
            "state",
            "department",
            "name",
            "lastname",
            "firstname",
            "address",
            "city",
            "country"

        }


        if any(
            token in ignored_outcome_tokens
            for token in tokens
        ):

            continue



        # ------------------------------------------------------------
        # Only accept strong target/outcome meanings
        # ------------------------------------------------------------

        strong_match = any(
            token in OUTCOME_KEYWORDS
            for token in tokens
        )


        if not strong_match:

            continue



        # ------------------------------------------------------------
        # Additional validation:
        # Outcome variables usually have limited categories
        # ------------------------------------------------------------

        unique_values = column.get(
            "unique_values",
            None
        )


        if (
            profile_type == ProfileType.CATEGORY
            and unique_values is not None
            and unique_values > 10
        ):

            continue



        recommendations.append(

            _make_recommendation(

                "Explore relationships between this outcome and other variables.",


                (
                    f"{name} appears to represent "
                    "a possible outcome or target field."
                ),


                RecommendationType.OUTCOME_RELATIONSHIP,


                [
                    name
                ]

            )

        )


    return recommendations
# ------------------------------------------------------------
# Rule 6
# Data quality recommendations
# ------------------------------------------------------------


def _recommend_quality_checks(
    profile
):

    recommendations = []


    for column in profile.get(
        "columns",
        []
    ):


        missing_percent = column.get(
            "missing_percent",
            0
        )


        if missing_percent >= MISSING_VALUE_THRESHOLD:


            recommendations.append(

                _make_recommendation(

                    "Investigate missing values before analysis.",


                    (
                        f"{column['column']} contains "
                        f"{missing_percent}% missing values."
                    ),


                    RecommendationType.DATA_QUALITY,


                    [
                        column["column"]
                    ]

                )

            )


    return recommendations





# ------------------------------------------------------------
# Rule 7
# Free text analysis opportunity
# ------------------------------------------------------------


def _recommend_text_analysis(
    profile
):

    recommendations = []


    text_columns = _columns_of_type(
        profile,
        ProfileType.FREE_TEXT
    )


    for column in text_columns:


        recommendations.append(

            _make_recommendation(

                "Analyze text fields for additional insights.",


                (
                    f"{column} contains free text "
                    "which may require text analysis."
                ),


                RecommendationType.TEXT_ANALYSIS,


                [
                    column
                ]

            )

        )


    return recommendations
# ------------------------------------------------------------
# Group similar recommendations
# ------------------------------------------------------------


def _group_recommendations(
    recommendations
):

    """
    Reduce repetitive recommendations.

    Example:
    Instead of showing:

    MonthlyCharges differs across gender
    TotalCharges differs across gender
    tenure differs across gender

    keep one grouped recommendation.
    """


    grouped = {}



    for rec in recommendations:


        if rec["type"] == RecommendationType.CATEGORY_METRIC:


            columns = rec["related_columns"]


            if len(columns) >= 1:

                category = columns[0]


                key = (
                    rec["type"],
                    category
                )


                if key not in grouped:

                    grouped[key] = rec


                else:

                    grouped[key]["related_columns"].extend(
                        columns
                    )


            else:

                grouped[
                    (
                        rec["type"],
                        rec["recommendation"]
                    )
                ] = rec


        else:

            grouped[
                (
                    rec["type"],
                    tuple(rec["related_columns"])
                )
            ] = rec



    return list(
        grouped.values()
    )

def _is_low_value_category(column_name: str):
    """
    Removes categories that usually do not provide business value.
    """

    name = column_name.lower()

    ignored_patterns = [
        "name",
        "id",
        "code",
        "number",
        "phone",
        "account",
        "customer_id",
        "last_name",
        "first_name"
    ]


    return any(
        pattern in name
        for pattern in ignored_patterns
    )



# ------------------------------------------------------------
# Public Function
# ------------------------------------------------------------


def generate_recommendations(
    profile: Dict[str, Any],
    business_metrics: Dict[str, Any],
    insights: Optional[Any] = None,
    outcome_result: Optional[Dict[str, Any]] = None
):

    """
    Generate dataset-independent recommendations.

    Returns:
        List of recommendation dictionaries.
    """


    profile = profile or {}

    business_metrics = business_metrics or {}



    recommendations = []



    # --------------------------------------------------------
    # Generate recommendations from rules
    # --------------------------------------------------------


    # Only recommend outcome exploration
    # when no outcome has already been detected.
    #
    # If outcome_detector already found an outcome,
    # outcome_insights.py handles the relationship analysis.

    if not outcome_result or not outcome_result.get(
        "has_outcome",
        False
    ):

        recommendations.extend(

            _recommend_outcome_analysis(
                profile
            )

        )



    recommendations.extend(

        _recommend_category_metric_analysis(
            business_metrics
        )

    )



    recommendations.extend(

        _recommend_high_variation(
            business_metrics
        )

    )



    recommendations.extend(

        _recommend_time_trend(
            profile
        )

    )



    recommendations.extend(

        _recommend_category_cardinality(
            business_metrics
        )

    )



    recommendations.extend(

        _recommend_quality_checks(
            profile
        )

    )



    recommendations.extend(

        _recommend_text_analysis(
            profile
        )

    )




    # --------------------------------------------------------
    # Remove duplicates
    # --------------------------------------------------------


    insight_texts = _extract_insight_texts(
        insights
    )


    filtered = []

    seen = set()



    for rec in recommendations:


        key = (

            rec["recommendation"],

            tuple(
                rec["related_columns"]
            )

        )


        if key in seen:

            continue



        seen.add(key)



        if not _already_covered(

            rec["related_columns"],

            insight_texts

        ):

            filtered.append(
                rec
            )




    # --------------------------------------------------------
    # Group repetitive recommendations
    # --------------------------------------------------------


    filtered = _group_recommendations(
        filtered
    )




    # --------------------------------------------------------
    # Prioritize recommendations
    # --------------------------------------------------------


    filtered.sort(

        key=lambda x:

        _PRIORITY_RANK.get(

            x["priority"],

            99

        )

    )




    # --------------------------------------------------------
    # Better ordering
    # --------------------------------------------------------


    ordered = []



    priority_types = [

        RecommendationType.OUTCOME_RELATIONSHIP,

        RecommendationType.CATEGORY_METRIC,

        RecommendationType.DATA_QUALITY,

        RecommendationType.HIGH_VARIATION,

        RecommendationType.TIME_TREND,

        RecommendationType.TEXT_ANALYSIS,

        RecommendationType.CATEGORY_CARDINALITY

    ]



    for rec_type in priority_types:


        for rec in filtered:


            if (

                rec["type"] == rec_type

                and rec not in ordered

            ):

                ordered.append(
                    rec
                )



    return ordered[:MAX_RECOMMENDATIONS]




    # --------------------------------------------------------
    # Remove duplicates
    # --------------------------------------------------------


    insight_texts = _extract_insight_texts(
        insights
    )


    filtered = []

    seen = set()



    for rec in recommendations:


        key = (

            rec["recommendation"],

            tuple(
                rec["related_columns"]
            )

        )


        if key in seen:

            continue



        seen.add(key)



        if not _already_covered(

            rec["related_columns"],

            insight_texts

        ):

            filtered.append(
                rec
            )




    # --------------------------------------------------------
    # Group repetitive recommendations
    # --------------------------------------------------------


    filtered = _group_recommendations(
        filtered
    )




    # --------------------------------------------------------
    # Prioritize recommendations
    # --------------------------------------------------------


    filtered.sort(

        key=lambda x:

        _PRIORITY_RANK.get(

            x["priority"],

            99

        )

    )




    # --------------------------------------------------------
    # Better ordering
    # --------------------------------------------------------


    ordered = []



    priority_types = [

        RecommendationType.OUTCOME_RELATIONSHIP,

        RecommendationType.CATEGORY_METRIC,

        RecommendationType.DATA_QUALITY,

        RecommendationType.HIGH_VARIATION,

        RecommendationType.TIME_TREND,

        RecommendationType.TEXT_ANALYSIS,

        RecommendationType.CATEGORY_CARDINALITY

    ]



    for rec_type in priority_types:


        for rec in filtered:


            if (

                rec["type"] == rec_type

                and rec not in ordered

            ):

                ordered.append(
                    rec
                )



    return ordered[:MAX_RECOMMENDATIONS]