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

    CATEGORY_METRIC = "category_metric_comparison"

    HIGH_VARIATION = "high_variation_investigation"

    TIME_TREND = "time_trend_analysis"

    CATEGORY_CARDINALITY = "category_performance_comparison"

    OUTCOME_RELATIONSHIP = "outcome_relationship_exploration"

    DATA_QUALITY = "data_quality_investigation"

    TEXT_ANALYSIS = "text_analysis_opportunity"

    TARGET_LEAKAGE = "possible_target_leakage"


_PRIORITY_RANK = {
    "high": 0,
    "medium": 1,
    "low": 2,
}


_DEFAULT_PRIORITY = {
    RecommendationType.OUTCOME_RELATIONSHIP: "high",
    RecommendationType.CATEGORY_METRIC: "high",
    RecommendationType.DATA_QUALITY: "high",
    RecommendationType.TIME_TREND: "medium",
    RecommendationType.HIGH_VARIATION: "medium",
    RecommendationType.TEXT_ANALYSIS: "medium",
    RecommendationType.CATEGORY_CARDINALITY: "low",
    RecommendationType.TARGET_LEAKAGE: "high",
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
    "risk",

})


# ------------------------------------------------------------
# Semantic terms
# ------------------------------------------------------------

HIGH_VALUE_DIMENSION_TERMS = frozenset({

    "job",
    "title",
    "role",
    "position",
    "profession",
    "occupation",

    "department",
    "team",

    "product",
    "service",
    "category",
    "segment",

    "region",
    "territory",
    "market",

    "channel",
    "campaign",

    "program",
    "course",
    "class",

    "condition",
    "diagnosis",

    "plan",
    "account",

    "vendor",
    "supplier",

    "facility",
    "branch",
    "specialty",

    "admission",
    "type",

})


LOW_VALUE_DIMENSION_TERMS = frozenset({

    "name",
    "first",
    "last",
    "middle",

    "id",
    "code",
    "number",
    "phone",

    "gender",
    "sex",
    "ethnicity",
    "race",

    "address",
    "email",

})


HIGH_VALUE_METRIC_TERMS = frozenset({

    "salary",
    "pay",
    "wage",
    "income",

    "revenue",
    "sales",
    "profit",
    "margin",

    "amount",
    "cost",
    "price",
    "expense",
    "billing",
    "bill",

    "score",
    "grade",
    "rating",

    "performance",
    "quantity",
    "units",
    "volume",

    "hours",
    "time",
    "duration",

    "rate",
    "value",
    "balance",
    "spend",

    "conversion",
    "attendance",
    "length",

})


LOW_VALUE_METRIC_TERMS = frozenset({

    "id",
    "code",
    "number",
    "flag",
    "indicator",
    "index",
    "sequence",

})


# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------

def _tokenize_column_name(name: str) -> List[str]:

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


def _semantic_score(
    column_name: str,
    preferred_terms,
    low_value_terms,
) -> float:

    tokens = set(
        _tokenize_column_name(
            column_name
        )
    )

    score = 0.0

    score += sum(
        1.0
        for token in tokens
        if token in preferred_terms
    )

    score -= sum(
        1.0
        for token in tokens
        if token in low_value_terms
    )

    return score


def _is_meaningful_category(
    value: Any,
) -> bool:

    if value is None:
        return False

    value = str(value).strip().lower()

    ignored = {
        "",
        "-",
        "unknown",
        "n/a",
        "none",
        "nan",
    }

    if value in ignored:
        return False

    if value.replace(".", "", 1).isdigit():
        return False

    return True


def _columns_of_type(
    profile: Dict[str, Any],
    profile_type,
) -> List[str]:

    return [
        col["column"]
        for col in profile.get(
            "columns",
            [],
        )
        if col.get(
            "profile_type"
        ) == profile_type
    ]


def _get_profile_column(
    profile: Dict[str, Any],
    column_name: str,
) -> Optional[Dict[str, Any]]:

    for column in profile.get(
        "columns",
        [],
    ):

        if column.get(
            "column"
        ) == column_name:

            return column

    return None


def _is_high_cardinality_column(
    profile: Dict[str, Any],
    column_name: str,
) -> bool:

    column = _get_profile_column(
        profile,
        column_name,
    )

    if not column:
        return False

    return bool(
        column.get(
            "high_cardinality",
            False,
        )
    )


def _is_analysis_candidate(
    profile: Dict[str, Any],
    column_name: str,
) -> bool:

    column = _get_profile_column(
        profile,
        column_name,
    )

    if not column:
        return True

    return column.get(
        "is_analysis_candidate",
        True,
    )


def _is_grouping_candidate(
    profile: Dict[str, Any],
    column_name: str,
) -> bool:

    column = _get_profile_column(
        profile,
        column_name,
    )

    if not column:
        return True

    return column.get(
        "is_grouping_candidate",
        True,
    )


def _make_recommendation(
    recommendation: str,
    reason: str,
    rec_type: str,
    related_columns: List[str],
) -> Dict[str, Any]:

    return {
        "recommendation": recommendation,
        "reason": reason,
        "type": rec_type,
        "related_columns": related_columns,
        "priority": _DEFAULT_PRIORITY.get(
            rec_type,
            "low",
        ),
    }


def _extract_insight_texts(
    insights: Optional[Any],
) -> List[str]:

    if not insights:
        return []

    if isinstance(
        insights,
        list,
    ):

        return [
            str(x)
            for x in insights
            if isinstance(
                x,
                str,
            )
        ]

    return []


def _already_covered(
    columns: List[str],
    insights: List[str],
) -> bool:

    if not columns or not insights:
        return False

    for insight in insights:

        text = insight.lower()

        if all(
            str(column).lower() in text
            for column in columns
        ):
            return True

    return False


def _is_low_value_category(
    column_name: str,
) -> bool:

    tokens = set(
        _tokenize_column_name(
            column_name
        )
    )

    low_value_terms = {
        "name",
        "first",
        "last",
        "middle",
        "id",
        "code",
        "number",
        "phone",
        "address",
        "email",
    }

    return bool(
        tokens.intersection(
            low_value_terms
        )
    )


def _is_meaningful_numeric_metric(
    metric_name: str,
    result: Optional[Dict[str, Any]] = None,
) -> bool:

    if result:

        if result.get(
            "is_constant",
            False,
        ):
            return False

        if result.get(
            "is_meaningful_metric",
            True,
        ) is False:
            return False

    score = _semantic_score(
        metric_name,
        HIGH_VALUE_METRIC_TERMS,
        LOW_VALUE_METRIC_TERMS,
    )

    if score < 0:
        return False

    return True


# ------------------------------------------------------------
# Rule 1
# Category vs Numeric Metric
# ------------------------------------------------------------

def _recommend_category_metric_analysis(
    profile: Dict[str, Any],
    business_metrics: Dict[str, Any],
) -> List[Dict[str, Any]]:

    recommendations = []

    breakdown = business_metrics.get(
        "category_metric_breakdown",
        {},
    )

    for category, metrics in breakdown.items():

        if _is_low_value_category(
            category
        ):
            continue

        if not _is_grouping_candidate(
            profile,
            category,
        ):
            continue

        if _is_high_cardinality_column(
            profile,
            category,
        ):
            continue

        category_tokens = set(
            _tokenize_column_name(
                category
            )
        )

        if category_tokens.intersection({
            "churn",
            "target",
            "outcome",
            "label",
            "flag",
            "result",
        }):
            continue

        dimension_score = _semantic_score(
            category,
            HIGH_VALUE_DIMENSION_TERMS,
            LOW_VALUE_DIMENSION_TERMS,
        )

        if dimension_score < 0:
            continue

        for metric, result in metrics.items():

            if not _is_meaningful_numeric_metric(
                metric,
                result,
            ):
                continue

            average_values = result.get(
                "average_by_category",
                [],
            )

            if len(average_values) < 2:
                continue

            highest = result.get(
                "highest_category",
                {},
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
                        metric,
                    ],

                )
            )

    return recommendations


# ------------------------------------------------------------
# Rule 2
# High variation metrics
# ------------------------------------------------------------

def _recommend_high_variation(
    profile: Dict[str, Any],
    business_metrics: Dict[str, Any],
) -> List[Dict[str, Any]]:

    recommendations = []

    metrics = business_metrics.get(
        "numeric_metrics",
        {},
    )

    for column, values in metrics.items():

        if not _is_analysis_candidate(
            profile,
            column,
        ):
            continue

        if not _is_meaningful_numeric_metric(
            column,
            values,
        ):
            continue

        average = values.get(
            "average"
        )

        std = values.get(
            "std_dev"
        )

        if average is None or std is None:
            continue

        if abs(
            float(average)
        ) < 1e-12:
            continue

        cv = float(std) / abs(
            float(average)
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
                        column,
                    ],

                )
            )

    return recommendations


# ------------------------------------------------------------
# Rule 3
# Time trend analysis
# ------------------------------------------------------------

def _date_priority(
    column_name: str,
) -> float:

    tokens = set(
        _tokenize_column_name(
            column_name
        )
    )

    score = 0.0

    if tokens.intersection({
        "date",
        "time",
        "timestamp",
    }):
        score += 1.0

    if tokens.intersection({
        "admission",
        "start",
        "started",
        "created",
        "purchase",
        "transaction",
        "order",
        "hire",
        "hired",
        "application",
        "enrollment",
        "arrival",
    }):
        score += 3.0

    if tokens.intersection({
        "discharge",
        "term",
        "termination",
        "end",
        "ended",
        "closed",
        "completion",
        "completed",
    }):
        score -= 1.0

    if tokens.intersection({
        "dob",
        "birth",
        "birthday",
    }):
        score -= 4.0

    return score


def _recommend_time_trend(
    profile: Dict[str, Any],
) -> List[Dict[str, Any]]:

    recommendations = []

    date_columns = _columns_of_type(
        profile,
        ProfileType.DATE,
    )

    if not date_columns:
        return recommendations

    candidates = []

    for column in date_columns:

        profile_column = _get_profile_column(
            profile,
            column,
        )

        if not profile_column:
            continue

        missing_percent = profile_column.get(
            "missing_percent",
            0,
        )

        if missing_percent >= 80:
            continue

        score = _date_priority(
            column
        )

        candidates.append(
            (
                score,
                column,
                missing_percent,
            )
        )

    if not candidates:
        return recommendations

    candidates.sort(
        key=lambda item: (
            -item[0],
            item[2],
            item[1].lower(),
        )
    )

    selected = candidates[0]

    column = selected[1]

    recommendations.append(
        _make_recommendation(

            "Analyze trends over time.",

            (
                f"{column} is the most suitable date field "
                "for a default time-series analysis."
            ),

            RecommendationType.TIME_TREND,

            [
                column,
            ],

        )
    )

    return recommendations


# ------------------------------------------------------------
# Rule 4
# Category cardinality
# ------------------------------------------------------------

def _recommend_category_cardinality(
    profile: Dict[str, Any],
    business_metrics: Dict[str, Any],
) -> List[Dict[str, Any]]:

    recommendations = []

    categories = business_metrics.get(
        "categories",
        {},
    )

    for column, values in categories.items():

        if _is_low_value_category(
            column
        ):
            continue

        if not _is_grouping_candidate(
            profile,
            column,
        ):
            continue

        if _is_high_cardinality_column(
            profile,
            column,
        ):
            continue

        count = values.get(
            "unique_values",
            0,
        )

        if (
            count >= MANY_CATEGORIES_THRESHOLD
            and count <= 50
        ):

            recommendations.append(
                _make_recommendation(

                    "Review category distribution and grouping.",

                    (
                        f"{column} contains "
                        f"{count} unique values "
                        "which may benefit from grouping."
                    ),

                    RecommendationType.CATEGORY_CARDINALITY,

                    [
                        column,
                    ],

                )
            )

    return recommendations


# ------------------------------------------------------------
# Rule 5
# Possible outcome / target detection
# ------------------------------------------------------------

def _recommend_outcome_analysis(
    profile: Dict[str, Any],
) -> List[Dict[str, Any]]:

    recommendations = []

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
        "country",

    }

    for column in profile.get(
        "columns",
        [],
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
            ProfileType.NUMERIC_METRIC,

        ]:
            continue

        tokens = _tokenize_column_name(
            name
        )

        if any(
            token in ignored_outcome_tokens
            for token in tokens
        ):
            continue

        strong_match = any(
            token in OUTCOME_KEYWORDS
            for token in tokens
        )

        if not strong_match:
            continue

        unique_values = column.get(
            "unique_values",
            None,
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
                    name,
                ],

            )
        )

    return recommendations


# ------------------------------------------------------------
# Rule 6
# Data quality recommendations
# ------------------------------------------------------------

def _recommend_quality_checks(
    profile: Dict[str, Any],
) -> List[Dict[str, Any]]:

    recommendations = []

    for column in profile.get(
        "columns",
        [],
    ):

        missing_percent = column.get(
            "missing_percent",
            0,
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
                        column["column"],
                    ],

                )
            )

    return recommendations


# ------------------------------------------------------------
# Rule 7
# Free text analysis
# ------------------------------------------------------------

def _recommend_text_analysis(
    profile: Dict[str, Any],
) -> List[Dict[str, Any]]:

    recommendations = []

    text_columns = _columns_of_type(
        profile,
        ProfileType.FREE_TEXT,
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
                    column,
                ],

            )
        )

    return recommendations


# ------------------------------------------------------------
# Rule 8
# Possible target leakage
# ------------------------------------------------------------

def _recommend_target_leakage(
    outcome_result: Optional[Dict[str, Any]],
) -> List[Dict[str, Any]]:

    recommendations = []

    if not outcome_result:
        return recommendations

    outcome_column = outcome_result.get(
        "outcome_column"
    )

    leakage_columns = outcome_result.get(
        "potential_leakage_columns",
        []
    )

    for column in leakage_columns:

        recommendations.append(
            _make_recommendation(

                "Review possible target leakage before modeling.",

                (
                    f"{column} may directly encode "
                    f"{outcome_column} and should be reviewed."
                ),

                RecommendationType.TARGET_LEAKAGE,

                [
                    column,
                    outcome_column,
                ],

            )
        )

    return recommendations


# ------------------------------------------------------------
# Group similar recommendations
# ------------------------------------------------------------

def _group_recommendations(
    recommendations: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:

    grouped = {}

    for rec in recommendations:

        if rec["type"] == RecommendationType.CATEGORY_METRIC:

            columns = rec["related_columns"]

            if columns:

                category = columns[0]

                key = (
                    rec["type"],
                    category,
                )

                if key not in grouped:

                    grouped[key] = dict(rec)

                else:

                    existing = grouped[key]

                    for column in columns:

                        if column not in existing[
                            "related_columns"
                        ]:

                            existing[
                                "related_columns"
                            ].append(
                                column
                            )

            else:

                grouped[
                    (
                        rec["type"],
                        rec["recommendation"],
                    )
                ] = rec

        else:

            key = (
                rec["type"],
                tuple(
                    rec["related_columns"]
                ),
            )

            if key not in grouped:
                grouped[key] = rec

    return list(
        grouped.values()
    )


# ------------------------------------------------------------
# Public Function
# ------------------------------------------------------------

def generate_recommendations(
    profile: Dict[str, Any],
    business_metrics: Dict[str, Any],
    insights: Optional[Any] = None,
    outcome_result: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:

    """
    Generate dataset-independent recommendations.

    Returns:
        List of recommendation dictionaries.
    """

    profile = profile or {}

    business_metrics = business_metrics or {}

    recommendations = []

    # --------------------------------------------------------
    # Target leakage
    # --------------------------------------------------------

    recommendations.extend(
        _recommend_target_leakage(
            outcome_result
        )
    )

    # --------------------------------------------------------
    # Outcome exploration
    # --------------------------------------------------------

    if (
        not outcome_result
        or not outcome_result.get(
            "has_outcome",
            False,
        )
    ):

        recommendations.extend(
            _recommend_outcome_analysis(
                profile
            )
        )

    # --------------------------------------------------------
    # Category × metric analysis
    # --------------------------------------------------------

    recommendations.extend(
        _recommend_category_metric_analysis(
            profile,
            business_metrics,
        )
    )

    # --------------------------------------------------------
    # High variation
    # --------------------------------------------------------

    recommendations.extend(
        _recommend_high_variation(
            profile,
            business_metrics,
        )
    )

    # --------------------------------------------------------
    # Time trend
    # --------------------------------------------------------

    recommendations.extend(
        _recommend_time_trend(
            profile
        )
    )

    # --------------------------------------------------------
    # Category cardinality
    # --------------------------------------------------------

    recommendations.extend(
        _recommend_category_cardinality(
            profile,
            business_metrics,
        )
    )

    # --------------------------------------------------------
    # Data quality
    # --------------------------------------------------------

    recommendations.extend(
        _recommend_quality_checks(
            profile
        )
    )

    # --------------------------------------------------------
    # Free text
    # --------------------------------------------------------

    recommendations.extend(
        _recommend_text_analysis(
            profile
        )
    )

    # --------------------------------------------------------
    # Remove duplicates and recommendations already
    # covered by Business Insights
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
            ),
        )

        if key in seen:
            continue

        seen.add(key)

        if _already_covered(
            rec["related_columns"],
            insight_texts,
        ):
            continue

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
    # Priority ordering
    # --------------------------------------------------------

    filtered.sort(
        key=lambda x: (
            _PRIORITY_RANK.get(
                x["priority"],
                99,
            ),
            x["recommendation"],
        )
    )

    # --------------------------------------------------------
    # Explicit semantic ordering
    # --------------------------------------------------------

    priority_types = [

        RecommendationType.TARGET_LEAKAGE,

        RecommendationType.OUTCOME_RELATIONSHIP,

        RecommendationType.CATEGORY_METRIC,

        RecommendationType.DATA_QUALITY,

        RecommendationType.HIGH_VARIATION,

        RecommendationType.TIME_TREND,

        RecommendationType.TEXT_ANALYSIS,

        RecommendationType.CATEGORY_CARDINALITY,

    ]

    ordered = []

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