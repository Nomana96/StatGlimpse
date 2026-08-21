"""
business_metrics.py
--------------------
Business intelligence layer for StatGlimpse.

Pipeline:

    Cleaning -> Validation -> Quality -> Data Profiler
        -> Statistics Engine -> Business Metrics
        -> Insights Engine -> Visualization Engine

This module calculates business-oriented metrics from the semantic
roles identified by data_profiler.py.

Responsibilities:
    - Numeric metric summaries
    - Category and binary summaries
    - Category x numeric metric comparisons
    - Group sizes and relative differences
    - Top categories by frequency
    - Top categories by total metric value

This module is purely computational:
    - No English/narrative text generation
    - No charts
    - No Streamlit code
    - No dataset-specific rules
    - No hard-coded dataset names

Column roles come from data_profiler.profile_dataset().

Identifier, Free Text, and Date columns are ignored.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import pandas as pd

from data_profiler import ProfileType, profile_dataset


# -------------------------------------------------------------------
# Thresholds
# -------------------------------------------------------------------

TOP_CATEGORIES_LIMIT: int = 10

TOP_BY_TOTAL_LIMIT: int = 10

# High-cardinality dimensions are still summarized, but are excluded
# from the full metric breakdown to prevent enormous outputs.
MAX_DIMENSION_CARDINALITY_FOR_BREAKDOWN: int = 50


# -------------------------------------------------------------------
# Small helpers
# -------------------------------------------------------------------

def _to_native(
    value: Any
) -> Any:
    """
    Convert pandas/numpy values into native Python values where possible.
    """

    if hasattr(value, "item"):

        try:
            return value.item()

        except (ValueError, AttributeError):
            pass

    if isinstance(
        value,
        pd.Timestamp
    ):

        return value.isoformat()

    return value


def _round(
    value: Any,
    digits: int = 2
) -> Optional[float]:
    """
    Safely round a numeric value.
    """

    if value is None:
        return None

    try:

        if pd.isna(value):
            return None

        return round(
            float(value),
            digits
        )

    except (
        TypeError,
        ValueError
    ):

        return None


def _columns_of_type(
    profile: Dict[str, Any],
    profile_type: str
) -> List[str]:
    """
    Extract column names matching a profiler role.
    """

    return [
        column["column"]
        for column in profile.get(
            "columns",
            []
        )
        if column.get(
            "profile_type"
        ) == profile_type
    ]


# -------------------------------------------------------------------
# Numeric metric summaries
# -------------------------------------------------------------------

def _numeric_metric_summary(
    series: pd.Series
) -> Dict[str, Optional[float]]:
    """
    Calculate descriptive and business-oriented statistics
    for one numeric metric.
    """

    numeric_series = pd.to_numeric(
        series,
        errors="coerce"
    )

    non_null = numeric_series.dropna()

    if non_null.empty:

        return {
            "total": None,
            "average": None,
            "median": None,
            "minimum": None,
            "maximum": None,
            "std_dev": None,
            "count": 0,
        }

    return {

        "total": _round(
            non_null.sum()
        ),

        "average": _round(
            non_null.mean()
        ),

        "median": _round(
            non_null.median()
        ),

        "minimum": _round(
            non_null.min()
        ),

        "maximum": _round(
            non_null.max()
        ),

        "std_dev": (
            _round(
                non_null.std(
                    ddof=1
                )
            )
            if len(non_null) > 1
            else 0.0
        ),

        "count": int(
            non_null.count()
        ),

    }


def _build_numeric_metrics(
    df: pd.DataFrame,
    numeric_cols: List[str]
) -> Dict[str, Dict[str, Any]]:
    """
    Build summaries for all numeric metrics.
    """

    results = {}

    for column in numeric_cols:

        if column not in df.columns:
            continue

        results[column] = (
            _numeric_metric_summary(
                df[column]
            )
        )

    return results


# -------------------------------------------------------------------
# Category / Binary Flag summaries
# -------------------------------------------------------------------

def _category_summary(
    series: pd.Series,
    top_n: int = TOP_CATEGORIES_LIMIT
) -> Dict[str, Any]:
    """
    Calculate distribution information for a category.
    """

    non_null = series.dropna()

    if non_null.empty:

        return {
            "unique_values": 0,
            "most_common": None,
            "top_categories": [],
            "count": 0,
        }

    value_counts = (
        non_null
        .value_counts()
    )

    total_count = len(
        non_null
    )

    top_categories = []

    for value, count in value_counts.head(
        top_n
    ).items():

        count = int(
            count
        )

        top_categories.append(
            {
                "value": _to_native(
                    value
                ),
                "count": count,
                "percentage": _round(
                    (count / total_count) * 100
                ),
            }
        )

    most_common_value = (
        value_counts.index[0]
    )

    most_common_count = int(
        value_counts.iloc[0]
    )

    return {

        "unique_values": int(
            non_null.nunique()
        ),

        "count": int(
            total_count
        ),

        "most_common": {

            "value": _to_native(
                most_common_value
            ),

            "count": most_common_count,

            "percentage": _round(
                (
                    most_common_count
                    / total_count
                ) * 100
            ),

        },

        "top_categories":
            top_categories,

    }


def _build_category_summaries(
    df: pd.DataFrame,
    columns: List[str]
) -> Dict[str, Dict[str, Any]]:
    """
    Build summaries for category columns.
    """

    results = {}

    for column in columns:

        if column not in df.columns:
            continue

        results[column] = (
            _category_summary(
                df[column]
            )
        )

    return results


# -------------------------------------------------------------------
# Category x Numeric Metric comparison
# -------------------------------------------------------------------

def _category_metric_crosstab(
    df: pd.DataFrame,
    dimension_col: str,
    metric_col: str,
    top_n_total: int = TOP_BY_TOTAL_LIMIT
) -> Optional[Dict[str, Any]]:
    """
    Compare a numeric metric across categories.

    Provides:
        - average by category
        - total by category
        - group size
        - group percentage
        - highest category
        - lowest category
        - absolute difference
        - relative difference
        - top categories by total

    This information allows downstream insight logic to determine
    whether a comparison is strong enough to report.
    """

    if (
        dimension_col not in df.columns
        or metric_col not in df.columns
    ):
        return None

    subset = df[
        [
            dimension_col,
            metric_col
        ]
    ].copy()

    # Convert metric safely.
    subset[metric_col] = pd.to_numeric(
        subset[metric_col],
        errors="coerce"
    )

    subset = subset.dropna(
        subset=[
            dimension_col,
            metric_col
        ]
    )

    if subset.empty:
        return None

    grouped = (
        subset
        .groupby(
            dimension_col
        )[metric_col]
    )

    averages = (
        grouped
        .mean()
        .sort_values(
            ascending=False
        )
    )

    totals = (
        grouped
        .sum()
        .sort_values(
            ascending=False
        )
    )

    counts = (
        grouped
        .count()
    )

    total_rows = len(
        subset
    )

    if averages.empty:
        return None

    highest_idx = (
        averages.index[0]
    )

    lowest_idx = (
        averages.index[-1]
    )

    highest_average = float(
        averages.iloc[0]
    )

    lowest_average = float(
        averages.iloc[-1]
    )

    absolute_difference = (
        highest_average
        - lowest_average
    )

    denominator = max(
        abs(highest_average),
        abs(lowest_average),
        1e-9
    )

    relative_difference = (
        abs(
            absolute_difference
        )
        / denominator
    ) * 100

    # ---------------------------------------------------------------
    # Average by category
    # ---------------------------------------------------------------

    average_by_category = []

    for category, average in averages.items():

        count = int(
            counts.loc[
                category
            ]
        )

        average_by_category.append(
            {

                "category":
                    _to_native(
                        category
                    ),

                "average":
                    _round(
                        average
                    ),

                "count":
                    count,

                "percentage":
                    _round(
                        (
                            count
                            / total_rows
                        ) * 100
                    ),

            }
        )

    # ---------------------------------------------------------------
    # Total by category
    # ---------------------------------------------------------------

    total_by_category = []

    for category, total in totals.items():

        total_by_category.append(
            {

                "category":
                    _to_native(
                        category
                    ),

                "total":
                    _round(
                        total
                    ),

                "count":
                    int(
                        counts.loc[
                            category
                        ]
                    ),

            }
        )

    return {

        "average_by_category":
            average_by_category,

        "total_by_category":
            total_by_category,

        "highest_category": {

            "category":
                _to_native(
                    highest_idx
                ),

            "average":
                _round(
                    highest_average
                ),

            "count":
                int(
                    counts.loc[
                        highest_idx
                    ]
                ),

            "percentage":
                _round(
                    (
                        counts.loc[
                            highest_idx
                        ]
                        / total_rows
                    ) * 100
                ),

        },

        "lowest_category": {

            "category":
                _to_native(
                    lowest_idx
                ),

            "average":
                _round(
                    lowest_average
                ),

            "count":
                int(
                    counts.loc[
                        lowest_idx
                    ]
                ),

            "percentage":
                _round(
                    (
                        counts.loc[
                            lowest_idx
                        ]
                        / total_rows
                    ) * 100
                ),

        },

        "absolute_difference":
            _round(
                absolute_difference
            ),

        "relative_difference_percent":
            _round(
                relative_difference
            ),

        "top_by_total": [

            {
                "category":
                    _to_native(
                        category
                    ),

                "total":
                    _round(
                        total
                    ),

                "count":
                    int(
                        counts.loc[
                            category
                        ]
                    ),

            }

            for category, total
            in totals.head(
                top_n_total
            ).items()

        ],

    }


# -------------------------------------------------------------------
# Build category x metric breakdown
# -------------------------------------------------------------------

def _build_category_metric_breakdown(
    df: pd.DataFrame,
    dimension_cols: List[str],
    metric_cols: List[str]
) -> Dict[str, Dict[str, Any]]:
    """
    Build category-to-metric comparisons.

    High-cardinality dimensions are excluded from the full
    cross-tab calculation to keep arbitrary datasets manageable.
    """

    breakdown = {}

    for dimension_col in dimension_cols:

        if dimension_col not in df.columns:
            continue

        unique_count = (
            df[
                dimension_col
            ]
            .dropna()
            .nunique()
        )

        if (
            unique_count == 0
            or unique_count
            > MAX_DIMENSION_CARDINALITY_FOR_BREAKDOWN
        ):
            continue

        metric_results = {}

        for metric_col in metric_cols:

            if metric_col not in df.columns:
                continue

            result = (
                _category_metric_crosstab(
                    df,
                    dimension_col,
                    metric_col
                )
            )

            if result is not None:

                metric_results[
                    metric_col
                ] = result

        if metric_results:

            breakdown[
                dimension_col
            ] = metric_results

    return breakdown


# -------------------------------------------------------------------
# Public API
# -------------------------------------------------------------------

def compute_business_metrics(
    df: pd.DataFrame,
    profile: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Compute business-level metrics for an arbitrary CSV dataset.

    The semantic profiler determines which columns are appropriate
    for each calculation.
    """

    if profile is None:

        profile = profile_dataset(
            df
        )

    numeric_cols = (
        _columns_of_type(
            profile,
            ProfileType.NUMERIC_METRIC
        )
    )

    category_cols = (
        _columns_of_type(
            profile,
            ProfileType.CATEGORY
        )
    )

    binary_cols = (
        _columns_of_type(
            profile,
            ProfileType.BINARY_FLAG
        )
    )

    # ---------------------------------------------------------------
    # Numeric metrics
    # ---------------------------------------------------------------

    numeric_metrics = (
        _build_numeric_metrics(
            df,
            numeric_cols
        )
    )

    # ---------------------------------------------------------------
    # Category summaries
    # ---------------------------------------------------------------

    categories = (
        _build_category_summaries(
            df,
            category_cols
        )
    )

    binary_flags = (
        _build_category_summaries(
            df,
            binary_cols
        )
    )

    # ---------------------------------------------------------------
    # Category x metric comparisons
    # ---------------------------------------------------------------

    category_metric_breakdown = (
        _build_category_metric_breakdown(
            df,
            dimension_cols=(
                category_cols
                + binary_cols
            ),
            metric_cols=numeric_cols
        )
    )

    return {

        "numeric_metrics":
            numeric_metrics,

        "categories":
            categories,

        "binary_flags":
            binary_flags,

        "category_metric_breakdown":
            category_metric_breakdown,

    }