"""
insights_engine.py
------------------

Purpose:
    Convert structured business analysis and relationship candidates
    into concise, meaningful, readable business insights.

Design principles:
    - Dataset-independent
    - Defensive against unusual CSV structures
    - No hard-coded industries or dataset names
    - Prefer meaningful business relationships
    - Rank relationships using statistical AND semantic signals
    - Ignore constant and code-like fields
    - Avoid weak statistical differences
    - Avoid high-cardinality grouping noise
    - Works with or without an outcome variable
    - Select only a small number of strongest findings
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Set, Tuple

import pandas as pd


# -------------------------------------------------------------------
# Configuration
# -------------------------------------------------------------------

MAX_NUMERIC_DESCRIPTIVE_INSIGHTS = 4
MAX_CATEGORY_INSIGHTS = 3
MAX_RELATIONSHIP_INSIGHTS = 2
MAX_TOTAL_INSIGHTS = 8

MIN_GROUP_SIZE = 10

MIN_DIFFERENCE_PERCENT = 5.0
MIN_RELATIVE_SPREAD = 0.03

MAX_GROUPS_FOR_INSIGHT = 50

MIN_METRIC_VARIATION_RATIO = 0.01

MIN_GROUP_SHARE = 0.02


# -------------------------------------------------------------------
# Generic semantic vocabulary
# -------------------------------------------------------------------

DIMENSION_PRIORITY_TERMS = {
    "title",
    "job",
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
    "status",
    "type",
    "plan",
    "account",
    "customer",
    "vendor",
    "supplier",
    "location",
    "branch",
    "facility",
    "specialty",
    "admission",
    "travel",
    "overtime",
    "attrition",
}

METRIC_PRIORITY_TERMS = {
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
}

LOW_PRIORITY_DIMENSION_TERMS = {
    "gender",
    "sex",
    "ethnicity",
    "race",
    "age",
    "name",
    "first",
    "last",
    "middle",
}

LOW_PRIORITY_METRIC_TERMS = {
    "id",
    "code",
    "number",
    "flag",
    "indicator",
    "index",
    "row",
    "sequence",
}


# -------------------------------------------------------------------
# Helpers
# -------------------------------------------------------------------

def safe_format_number(
    value: Any,
    decimals: int = 2
) -> str:
    """Safely format a numeric value."""

    if value is None:
        return "N/A"

    try:
        if pd.isna(value):
            return "N/A"

        return f"{float(value):,.{decimals}f}"

    except (TypeError, ValueError):
        return "N/A"


def _readable_name(
    name: Any
) -> str:
    """Convert technical column names into readable labels."""

    text = str(name).strip()
    text = text.replace("_", " ")

    return text.title()


def _tokens(
    name: Any
) -> Set[str]:
    """Convert a name into normalized word tokens."""

    text = str(name).strip().lower()

    for character in (
        "_",
        "-",
        "/",
        "\\",
        "(",
        ")",
        "[",
        "]",
        ",",
        ".",
        ":",
    ):
        text = text.replace(
            character,
            " "
        )

    return {
        token
        for token in text.split()
        if token
    }


def _semantic_score(
    name: Any,
    preferred_terms: Set[str],
    low_priority_terms: Set[str]
) -> float:
    """Calculate generic semantic relevance."""

    tokens = _tokens(name)

    if not tokens:
        return 0.0

    preferred_matches = len(
        tokens.intersection(
            preferred_terms
        )
    )

    low_priority_matches = len(
        tokens.intersection(
            low_priority_terms
        )
    )

    return (
        preferred_matches * 12.0
        - low_priority_matches * 5.0
    )


def _is_valid_number(
    value: Any
) -> bool:
    """Check whether a value can safely be treated as numeric."""

    if value is None:
        return False

    try:
        return not pd.isna(value)

    except Exception:
        return False


def _normalize_text(
    value: Any
) -> str:
    """Normalize text for comparison."""

    return (
        str(value)
        .strip()
        .lower()
    )


def _is_ignored_category(
    value: Any
) -> bool:
    """Identify placeholder or unusable category values."""

    ignored_values = {
        "",
        "-",
        "unknown",
        "n/a",
        "na",
        "none",
        "nan",
        "null",
        "missing",
        "not available",
        "not applicable",
    }

    return (
        _normalize_text(value)
        in ignored_values
    )


def _looks_like_code(
    value: Any
) -> bool:
    """Identify values that are likely codes."""

    if value is None:
        return True

    text = str(value).strip()

    if not text:
        return True

    try:
        float(text)
        return True

    except (TypeError, ValueError):
        pass

    return False


def _is_meaningful_metric(
    metric: str,
    results: Dict[str, Any]
) -> bool:
    """Determine whether a metric has enough variation."""

    if not isinstance(
        results,
        dict
    ):
        return False

    averages = results.get(
        "average_by_category",
        []
    )

    if not isinstance(
        averages,
        list
    ):
        return False

    numeric_values = []

    for item in averages:

        if not isinstance(
            item,
            dict
        ):
            continue

        average = item.get(
            "average"
        )

        if _is_valid_number(
            average
        ):
            numeric_values.append(
                float(average)
            )

    if len(numeric_values) < 2:
        return False

    minimum = min(
        numeric_values
    )

    maximum = max(
        numeric_values
    )

    spread = (
        maximum
        - minimum
    )

    denominator = max(
        abs(maximum),
        abs(minimum),
        1e-9
    )

    variation_ratio = (
        spread
        / denominator
    )

    return (
        variation_ratio
        >= MIN_METRIC_VARIATION_RATIO
    )


def _group_balance_score(
    groups: List[Dict[str, Any]]
) -> float:
    """Score whether comparison groups are reasonably balanced."""

    counts = []

    for item in groups:

        count = item.get(
            "count"
        )

        if _is_valid_number(
            count
        ):

            count_float = float(
                count
            )

            if count_float > 0:
                counts.append(
                    count_float
                )

    if len(counts) < 2:
        return 0.0

    minimum = min(counts)
    maximum = max(counts)

    if maximum <= 0:
        return 0.0

    ratio = (
        minimum
        / maximum
    )

    if ratio >= 0.50:
        return 10.0

    if ratio >= 0.25:
        return 6.0

    if ratio >= 0.10:
        return 2.0

    return -4.0


def _category_quality_score(
    category: str,
    metric: str,
    valid_groups: List[Dict[str, Any]],
    difference_percent: float
) -> float:
    """Rank category × metric relationships."""

    score = 0.0

    score += min(
        difference_percent,
        100.0
    )

    score += _semantic_score(
        category,
        DIMENSION_PRIORITY_TERMS,
        LOW_PRIORITY_DIMENSION_TERMS
    )

    score += _semantic_score(
        metric,
        METRIC_PRIORITY_TERMS,
        LOW_PRIORITY_METRIC_TERMS
    )

    group_count = len(
        valid_groups
    )

    if group_count <= 5:
        score += 12

    elif group_count <= 10:
        score += 10

    elif group_count <= 20:
        score += 6

    elif group_count <= 35:
        score += 2

    score += _group_balance_score(
        valid_groups
    )

    meaningful_value_count = 0
    code_value_count = 0

    for item in valid_groups:

        value = item.get(
            "category"
        )

        if _is_ignored_category(
            value
        ):
            continue

        if _looks_like_code(
            value
        ):
            code_value_count += 1

        else:
            meaningful_value_count += 1

    if meaningful_value_count > code_value_count:
        score += 8

    elif code_value_count == len(
        valid_groups
    ):
        score -= 20

    dimension_tokens = _tokens(
        category
    )

    low_priority_matches = len(
        dimension_tokens.intersection(
            LOW_PRIORITY_DIMENSION_TERMS
        )
    )

    score -= (
        low_priority_matches
        * 4.0
    )

    return score


# -------------------------------------------------------------------
# Numeric insights
# -------------------------------------------------------------------

def _generate_numeric_insights(
    numeric_metrics: Dict[str, Any]
) -> Tuple[List[str], Optional[str]]:

    insights: List[str] = []

    variation_candidates = []

    for column, values in numeric_metrics.items():

        if not isinstance(
            values,
            dict
        ):
            continue

        if values.get(
            "is_constant",
            False
        ):
            continue

        if values.get(
            "is_meaningful_metric",
            True
        ) is False:
            continue

        average = values.get(
            "average"
        )

        minimum = values.get(
            "minimum"
        )

        maximum = values.get(
            "maximum"
        )

        std = values.get(
            "std_dev"
        )

        if not (
            _is_valid_number(
                average
            )
            and _is_valid_number(
                minimum
            )
            and _is_valid_number(
                maximum
            )
        ):
            continue

        average_float = float(
            average
        )

        minimum_float = float(
            minimum
        )

        maximum_float = float(
            maximum
        )

        if minimum_float == maximum_float:
            continue

        readable_column = _readable_name(
            column
        )

        insights.append(
            f"{readable_column} has an average value of "
            f"{safe_format_number(average)} and ranges from "
            f"{safe_format_number(minimum)} to "
            f"{safe_format_number(maximum)}."
        )

        if (
            _is_valid_number(std)
            and average_float != 0
        ):

            try:

                coefficient_variation = (
                    abs(
                        float(std)
                    )
                    / abs(
                        average_float
                    )
                )

                variation_candidates.append(
                    (
                        coefficient_variation,
                        readable_column
                    )
                )

            except (
                TypeError,
                ValueError,
                ZeroDivisionError
            ):
                pass

    highest_variation = None

    if variation_candidates:

        variation_candidates.sort(
            key=lambda item: item[0],
            reverse=True
        )

        highest_variation = (
            variation_candidates[0][1]
        )

    return (
        insights,
        highest_variation
    )


# -------------------------------------------------------------------
# Category → Numeric insights
# -------------------------------------------------------------------

def _generate_category_insights(
    breakdown: Dict[str, Any]
) -> List[Dict[str, Any]]:

    findings: List[Dict[str, Any]] = []

    if not isinstance(
        breakdown,
        dict
    ):
        return findings

    for category, metrics in breakdown.items():

        if not isinstance(
            metrics,
            dict
        ):
            continue

        category_name = _readable_name(
            category
        )

        category_tokens = _tokens(
            category
        )

        if category_tokens.intersection(
            {
                "id",
                "identifier",
                "uuid",
                "email",
                "phone",
            }
        ):
            continue

        for metric, results in metrics.items():

            if not isinstance(
                results,
                dict
            ):
                continue

            average_values = results.get(
                "average_by_category",
                []
            )

            if not isinstance(
                average_values,
                list
            ):
                continue

            if len(
                average_values
            ) < 2:
                continue

            if len(
                average_values
            ) > MAX_GROUPS_FOR_INSIGHT:
                continue

            if not _is_meaningful_metric(
                metric,
                results
            ):
                continue

            valid_groups = []

            for item in average_values:

                if not isinstance(
                    item,
                    dict
                ):
                    continue

                average = item.get(
                    "average"
                )

                count = item.get(
                    "count"
                )

                category_value = item.get(
                    "category"
                )

                if not _is_valid_number(
                    average
                ):
                    continue

                if _is_ignored_category(
                    category_value
                ):
                    continue

                if (
                    count is not None
                    and _is_valid_number(
                        count
                    )
                    and float(
                        count
                    ) < MIN_GROUP_SIZE
                ):
                    continue

                valid_groups.append(
                    item
                )

            if len(
                valid_groups
            ) < 2:
                continue

            meaningful_categories = [
                item
                for item in valid_groups
                if not _looks_like_code(
                    item.get(
                        "category"
                    )
                )
            ]

            if not meaningful_categories:
                continue

            comparison_groups = (
                meaningful_categories
                if len(
                    meaningful_categories
                ) >= 2
                else valid_groups
            )

            if len(
                comparison_groups
            ) < 2:
                continue

            highest_group = max(
                comparison_groups,
                key=lambda item:
                float(
                    item["average"]
                )
            )

            lowest_group = min(
                comparison_groups,
                key=lambda item:
                float(
                    item["average"]
                )
            )

            highest_average = float(
                highest_group[
                    "average"
                ]
            )

            lowest_average = float(
                lowest_group[
                    "average"
                ]
            )

            denominator = max(
                abs(
                    highest_average
                ),
                abs(
                    lowest_average
                ),
                1e-9
            )

            difference_percent = (
                abs(
                    highest_average
                    - lowest_average
                )
                / denominator
            ) * 100

            overall_average = (
                sum(
                    float(
                        item["average"]
                    )
                    for item
                    in comparison_groups
                )
                / len(
                    comparison_groups
                )
            )

            practical_denominator = max(
                abs(
                    overall_average
                ),
                1e-9
            )

            relative_spread = (
                abs(
                    highest_average
                    - lowest_average
                )
                / practical_denominator
            )

            if (
                difference_percent
                < MIN_DIFFERENCE_PERCENT
            ):
                continue

            if (
                relative_spread
                < MIN_RELATIVE_SPREAD
            ):
                continue

            highest_category = (
                highest_group.get(
                    "category"
                )
            )

            if highest_category is None:
                continue

            if _is_ignored_category(
                highest_category
            ):
                continue

            metric_name = _readable_name(
                metric
            )

            quality_score = (
                _category_quality_score(
                    category_name,
                    metric_name,
                    comparison_groups,
                    difference_percent
                )
            )

            text = (
                f"{highest_category} has the highest average "
                f"{metric_name} among {category_name} groups "
                f"({safe_format_number(highest_average)})."
            )

            findings.append(
                {
                    "text": text,
                    "category": category_name,
                    "metric": metric_name,
                    "difference_percent": (
                        difference_percent
                    ),
                    "relative_spread": (
                        relative_spread
                    ),
                    "quality_score": (
                        quality_score
                    ),
                    "group_count": (
                        len(comparison_groups)
                    ),
                }
            )

    findings.sort(
        key=lambda item: (
            item.get(
                "quality_score",
                0
            ),
            item.get(
                "difference_percent",
                0
            ),
            item.get(
                "relative_spread",
                0
            ),
        ),
        reverse=True
    )

    return findings


# -------------------------------------------------------------------
# Category → Category relationship insights
# -------------------------------------------------------------------

def _relationship_quality_score(
    relationship: Dict[str, Any]
) -> float:
    """
    Convert relationship-engine signals into an executive-summary
    ranking score.
    """

    strongest = relationship.get(
        "strongest_finding",
        {}
    )

    association_strength = relationship.get(
        "association_strength",
        0.0
    )

    prevalence_difference = strongest.get(
        "prevalence_difference",
        0.0
    )

    dimension = relationship.get(
        "dimension",
        ""
    )

    related_dimension = relationship.get(
        "related_dimension",
        ""
    )

    score = (
        float(
            association_strength
        ) * 100
    )

    score += (
        float(
            prevalence_difference
        ) * 100
    )

    score += _semantic_score(
        dimension,
        DIMENSION_PRIORITY_TERMS,
        LOW_PRIORITY_DIMENSION_TERMS
    )

    score += _semantic_score(
        related_dimension,
        DIMENSION_PRIORITY_TERMS,
        LOW_PRIORITY_DIMENSION_TERMS
    )

    group_count = relationship.get(
        "group_count",
        0
    )

    if group_count <= 5:
        score += 8

    elif group_count <= 10:
        score += 5

    return score


def _generate_relationship_insights(
    relationship_result: Optional[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Convert structured category→category relationships into concise
    business findings.

    The relationship engine performs the statistical analysis.
    This function only ranks and explains the strongest candidates.
    """

    findings: List[Dict[str, Any]] = []

    if not isinstance(
        relationship_result,
        dict
    ):
        return findings

    relationships = relationship_result.get(
        "category_category",
        []
    )

    if not isinstance(
        relationships,
        list
    ):
        return findings

    for relationship in relationships:

        if not isinstance(
            relationship,
            dict
        ):
            continue

        strongest = relationship.get(
            "strongest_finding"
        )

        if not isinstance(
            strongest,
            dict
        ):
            continue

        dimension = relationship.get(
            "dimension"
        )

        related_dimension = relationship.get(
            "related_dimension"
        )

        group = strongest.get(
            "group"
        )

        associated_category = strongest.get(
            "associated_category"
        )

        group_prevalence = strongest.get(
            "group_prevalence"
        )

        overall_prevalence = strongest.get(
            "overall_prevalence"
        )

        group_size = strongest.get(
            "group_size"
        )

        if not all(
            value is not None
            for value in (
                dimension,
                related_dimension,
                group,
                associated_category,
                group_prevalence,
                overall_prevalence,
            )
        ):
            continue

        try:

            prevalence_difference = (
                float(
                    group_prevalence
                )
                - float(
                    overall_prevalence
                )
            )

            if (
                prevalence_difference
                < 0.10
            ):
                continue

        except (
            TypeError,
            ValueError
        ):
            continue

        readable_dimension = _readable_name(
            dimension
        )

        readable_related_dimension = _readable_name(
            related_dimension
        )

        prevalence_percent = (
            float(
                group_prevalence
            ) * 100
        )

        overall_percent = (
            float(
                overall_prevalence
            ) * 100
        )

        text = (
            f"{group} has a higher prevalence of "
            f"{associated_category} within {readable_dimension}, "
            f"at {prevalence_percent:.1f}% compared with "
            f"{overall_percent:.1f}% overall."
        )

        findings.append(
            {
                "text": text,
                "dimension": readable_dimension,
                "related_dimension": (
                    readable_related_dimension
                ),
                "group": group,
                "associated_category": (
                    associated_category
                ),
                "prevalence_difference": (
                    prevalence_difference
                ),
                "association_strength": (
                    relationship.get(
                        "association_strength",
                        0.0
                    )
                ),
                "group_size": group_size,
                "quality_score": (
                    _relationship_quality_score(
                        relationship
                    )
                ),
            }
        )

    findings.sort(
        key=lambda item: (
            item.get(
                "quality_score",
                0.0
            ),
            item.get(
                "association_strength",
                0.0
            ),
            item.get(
                "prevalence_difference",
                0.0
            ),
        ),
        reverse=True
    )

    return findings


# -------------------------------------------------------------------
# Outcome context
# -------------------------------------------------------------------

def _generate_outcome_context(
    outcome_result: Optional[Dict[str, Any]]
) -> Optional[str]:

    if not isinstance(
        outcome_result,
        dict
    ):
        return None

    outcome_column = (
        outcome_result.get(
            "outcome_column"
        )
        or
        outcome_result.get(
            "primary_outcome"
        )
    )

    if not outcome_column:
        return None

    readable_outcome = _readable_name(
        outcome_column
    )

    return (
        f"Outcome-focused analysis was performed using "
        f"{readable_outcome} as the primary outcome variable."
    )


# -------------------------------------------------------------------
# Public API
# -------------------------------------------------------------------

def generate_insights(
    business_metrics: Optional[Dict[str, Any]],
    outcome_result: Optional[Dict[str, Any]] = None,
    relationship_result: Optional[Dict[str, Any]] = None,
) -> List[str]:
    """
    Generate concise, dataset-independent business insights.

    Inputs:
        business_metrics:
            Numeric metrics and category→numeric comparisons.

        outcome_result:
            Optional detected outcome information.

        relationship_result:
            Optional structured relationships from relationship_engine.py.

    Returns:
        A short list of executive-level business insights.
    """

    if not isinstance(
        business_metrics,
        dict
    ):

        return [
            "No meaningful statistical insights were identified "
            "for this dataset."
        ]

    insights: List[str] = []

    # ----------------------------------------------------------------
    # Context
    # ----------------------------------------------------------------

    outcome_context = _generate_outcome_context(
        outcome_result
    )

    if outcome_context:

        insights.append(
            outcome_context
        )

    else:

        insights.append(
            "Descriptive analysis and metric profiling were "
            "performed on the dataset."
        )

    # ----------------------------------------------------------------
    # Numeric metrics
    # ----------------------------------------------------------------

    numeric_metrics = business_metrics.get(
        "numeric_metrics",
        {}
    )

    highest_variation = None

    if (
        isinstance(
            numeric_metrics,
            dict
        )
        and numeric_metrics
    ):

        numeric_insights, highest_variation = (
            _generate_numeric_insights(
                numeric_metrics
            )
        )

        insights.extend(
            numeric_insights[
                :MAX_NUMERIC_DESCRIPTIVE_INSIGHTS
            ]
        )

        if (
            highest_variation
            and len(insights)
            < MAX_TOTAL_INSIGHTS
        ):

            insights.append(
                f"{highest_variation} shows the highest relative "
                "variability among analyzed metrics and may require "
                "further investigation."
            )

    # ----------------------------------------------------------------
    # Category → Numeric comparisons
    # ----------------------------------------------------------------

    breakdown = business_metrics.get(
        "category_metric_breakdown",
        {}
    )

    category_findings = (
        _generate_category_insights(
            breakdown
        )
    )

    used_categories: Set[str] = set()
    used_metrics: Set[str] = set()

    category_count = 0

    for finding in category_findings:

        category = finding[
            "category"
        ]

        metric = finding[
            "metric"
        ]

        if category in used_categories:
            continue

        if metric in used_metrics:
            continue

        if len(
            insights
        ) >= MAX_TOTAL_INSIGHTS:
            break

        insights.append(
            finding["text"]
        )

        used_categories.add(
            category
        )

        used_metrics.add(
            metric
        )

        category_count += 1

        if (
            category_count
            >= MAX_CATEGORY_INSIGHTS
        ):
            break

    # ----------------------------------------------------------------
    # Category → Category relationships
    # ----------------------------------------------------------------
    #
    # These are deliberately added after the existing numeric and
    # category→metric findings. The relationship engine is allowed
    # to discover candidates, but the Insights Engine decides whether
    # they deserve executive-summary space.
    # ----------------------------------------------------------------

    relationship_findings = (
        _generate_relationship_insights(
            relationship_result
        )
    )

    used_relationship_pairs: Set[Tuple[str, str]] = set()

    relationship_count = 0

    for finding in relationship_findings:

        pair = (
            finding["dimension"],
            finding["related_dimension"],
        )

        reverse_pair = (
            finding["related_dimension"],
            finding["dimension"],
        )

        if pair in used_relationship_pairs:
            continue

        if reverse_pair in used_relationship_pairs:
            continue

        if len(
            insights
        ) >= MAX_TOTAL_INSIGHTS:
            break

        insights.append(
            finding["text"]
        )

        used_relationship_pairs.add(
            pair
        )

        relationship_count += 1

        if (
            relationship_count
            >= MAX_RELATIONSHIP_INSIGHTS
        ):
            break

    # ----------------------------------------------------------------
    # Final fallback
    # ----------------------------------------------------------------

    if len(
        insights
    ) == 1:

        insights.append(
            "The dataset contains limited numeric or categorical "
            "patterns suitable for automatic business insight "
            "generation."
        )

    return insights[
        :MAX_TOTAL_INSIGHTS
    ]

