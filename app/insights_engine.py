"""
insights_engine.py
------------------


Purpose:
    Convert business metrics and outcome analysis into concise,
    meaningful, readable business insights.

Design principles:
    - Dataset-independent
    - Defensive against unusual CSV structures
    - No domain-specific rules
    - No hard-coded dataset names
    - Avoids repetitive or weak findings
    - Works with or without an outcome variable
    - Prefers meaningful comparisons over raw statistical repetition
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Set

import pandas as pd


# -------------------------------------------------------------------
# Configuration
# -------------------------------------------------------------------

MAX_NUMERIC_DESCRIPTIVE_INSIGHTS = 4
MAX_CATEGORY_INSIGHTS = 3
MAX_TOTAL_INSIGHTS = 8

MIN_GROUP_SIZE = 10
MIN_DIFFERENCE_PERCENT = 5.0


# -------------------------------------------------------------------
# Helpers
# -------------------------------------------------------------------

def safe_format_number(
    value: Any,
    decimals: int = 2
) -> str:
    """
    Safely format a numeric value.

    Returns N/A when the value cannot be represented as a number.
    """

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
    """
    Convert technical column names into readable labels.

    Examples:
        monthly_charges -> Monthly Charges
        total_amount -> Total Amount
        MonthlyCharges -> Monthlycharges
    """

    text = str(name).strip()

    text = text.replace("_", " ")

    return text.title()


def _is_valid_number(
    value: Any
) -> bool:
    """
    Check whether a value can safely be treated as numeric.
    """

    if value is None:
        return False

    try:

        return not pd.isna(value)

    except Exception:

        return False


def _normalize_text(
    value: Any
) -> str:
    """
    Normalize text for comparison.
    """

    return (
        str(value)
        .strip()
        .lower()
    )


# -------------------------------------------------------------------
# Numeric insights
# -------------------------------------------------------------------

def _generate_numeric_insights(
    numeric_metrics: Dict[str, Any]
) -> tuple[List[str], Optional[str]]:
    """
    Generate concise descriptive insights from numeric metrics.

    Returns:
        insights
        highest_relative_variation_metric

    Relative variation is based on coefficient of variation:

        standard deviation / absolute mean

    This is more useful than comparing raw standard deviations
    across metrics with different units or scales.
    """

    insights: List[str] = []

    variation_candidates = []

    for column, values in numeric_metrics.items():

        if not isinstance(values, dict):
            continue

        average = values.get("average")
        minimum = values.get("minimum")
        maximum = values.get("maximum")
        std = values.get("std_dev")

        if not (
            _is_valid_number(average)
            and _is_valid_number(minimum)
            and _is_valid_number(maximum)
        ):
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

        # -----------------------------------------------------------
        # Relative variability
        # -----------------------------------------------------------

        if (
            _is_valid_number(std)
            and float(average) != 0
        ):

            try:

                coefficient_variation = (
                    abs(float(std))
                    / abs(float(average))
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
# Category comparison insights
# -------------------------------------------------------------------

def _generate_category_insights(
    breakdown: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Generate useful category-vs-metric findings.

    Weak comparisons and very small groups are ignored.

    Findings are ranked by the size of the relative difference
    between the highest and lowest group averages.
    """

    findings = []

    if not isinstance(
        breakdown,
        dict
    ):
        return findings

    ignored_values = {
        "",
        "-",
        "unknown",
        "n/a",
        "none",
        "nan",
        "null"
    }

    for category, metrics in breakdown.items():

        if not isinstance(
            metrics,
            dict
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

            if len(average_values) < 2:
                continue

            # -------------------------------------------------------
            # Keep only valid groups.
            # -------------------------------------------------------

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

                if not _is_valid_number(
                    average
                ):
                    continue

                if (
                    count is not None
                    and _is_valid_number(count)
                    and float(count) < MIN_GROUP_SIZE
                ):
                    continue

                valid_groups.append(
                    item
                )

            if len(valid_groups) < 2:
                continue

            # -------------------------------------------------------
            # Determine highest and lowest groups.
            # -------------------------------------------------------

            highest_group = max(
                valid_groups,
                key=lambda item:
                float(item["average"])
            )

            lowest_group = min(
                valid_groups,
                key=lambda item:
                float(item["average"])
            )

            highest_average = float(
                highest_group["average"]
            )

            lowest_average = float(
                lowest_group["average"]
            )

            # -------------------------------------------------------
            # Relative difference.
            # -------------------------------------------------------

            denominator = max(
                abs(highest_average),
                abs(lowest_average),
                1e-9
            )

            difference_percent = (
                abs(
                    highest_average
                    - lowest_average
                )
                / denominator
            ) * 100

            if (
                difference_percent
                < MIN_DIFFERENCE_PERCENT
            ):
                continue

            highest_category = (
                highest_group.get(
                    "category"
                )
            )

            if highest_category is None:
                continue

            if (
                _normalize_text(
                    highest_category
                )
                in ignored_values
            ):
                continue

            category_name = _readable_name(
                category
            )

            metric_name = _readable_name(
                metric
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
                    "difference_percent": difference_percent,
                }
            )

    # Strongest differences first.

    findings.sort(
        key=lambda item:
        item["difference_percent"],
        reverse=True
    )

    return findings


# -------------------------------------------------------------------
# Outcome context
# -------------------------------------------------------------------

def _generate_outcome_context(
    outcome_result: Optional[Dict[str, Any]]
) -> Optional[str]:
    """
    Generate a short context statement when an outcome
    variable is detected.

    Actual outcome findings should come from the outcome
    analysis layer rather than being invented here.
    """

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
    outcome_result: Optional[Dict[str, Any]] = None
) -> List[str]:
    """
    Generate concise, dataset-independent business insights.

    The function works whether or not an outcome variable
    is detected.
    """

    if not isinstance(
        business_metrics,
        dict
    ):

        return [
            "No meaningful statistical insights were identified for this dataset."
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
            "Descriptive analysis and metric profiling were performed "
            "on the dataset."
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

        # Do not flood the executive summary with statistics.
        insights.extend(
            numeric_insights[
                :MAX_NUMERIC_DESCRIPTIVE_INSIGHTS
            ]
        )

        # ------------------------------------------------------------
        # Relative variability
        # ------------------------------------------------------------

        if (
            highest_variation
            and len(insights) < MAX_TOTAL_INSIGHTS
        ):

            insights.append(
                f"{highest_variation} shows the highest relative "
                "variability among analyzed metrics and may require "
                "further investigation."
            )

    # ----------------------------------------------------------------
    # Category comparisons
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

        # Avoid repeating the same dimension.
        if category in used_categories:
            continue

        # Avoid reporting the same metric repeatedly.
        if metric in used_metrics:
            continue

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

        if (
            len(insights)
            >= MAX_TOTAL_INSIGHTS
        ):
            break

    # ----------------------------------------------------------------
    # Final fallback
    # ----------------------------------------------------------------

    if len(insights) == 1:

        insights.append(
            "The dataset contains limited numeric or categorical "
            "patterns suitable for automatic business insight generation."
        )

    return insights[
        :MAX_TOTAL_INSIGHTS
    ]