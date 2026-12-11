"""
business_metrics.py
-------------------

Business intelligence layer for StatGlimpse.

Pipeline:

    Cleaning -> Validation -> Quality -> Data Profiler
        -> Statistics Engine -> Business Metrics
        -> Insights Engine -> Visualization Engine

Responsibilities:
    - Numeric metric summaries
    - Category and binary summaries
    - Category x numeric metric comparisons
    - Group sizes and relative differences
    - Top categories by frequency
    - Top categories by total metric value
    - Business relevance metadata

Design principles:
    - Dataset-independent
    - No domain-specific rules
    - No hard-coded dataset names
    - Uses semantic roles from data_profiler.py
    - Separates calculability from business usefulness
    - Avoids constant and low-variation metrics
    - Avoids high-cardinality grouping noise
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

# Dimensions above this cardinality are not suitable for
# automatic category x metric comparisons.
MAX_DIMENSION_CARDINALITY_FOR_BREAKDOWN: int = 50

# Extremely low-variation numeric metrics are not meaningful
# for comparative business analysis.
MIN_METRIC_VARIATION_RATIO: float = 0.01

# Very small groups are excluded from comparison calculations.
MIN_GROUP_SIZE: int = 10

# A category dimension with only one value cannot support
# a comparison.
MIN_GROUPS_FOR_COMPARISON: int = 2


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


def _profile_column_lookup(
    profile: Dict[str, Any]
) -> Dict[str, Dict[str, Any]]:
    """
    Build a lookup of profiler metadata by column name.
    """

    lookup = {}

    for column in profile.get(
        "columns",
        []
    ):

        if not isinstance(
            column,
            dict
        ):
            continue

        name = column.get(
            "column"
        )

        if name is not None:

            lookup[
                name
            ] = column

    return lookup


def _numeric_variation_ratio(
    series: pd.Series
) -> float:
    """
    Calculate a scale-independent variation ratio.

    Uses:

        standard deviation / absolute mean

    This helps identify numeric fields that contain effectively
    no useful variation.
    """

    numeric_series = pd.to_numeric(
        series,
        errors="coerce"
    ).dropna()

    if len(numeric_series) <= 1:
        return 0.0

    mean_value = float(
        numeric_series.mean()
    )

    std_value = float(
        numeric_series.std(
            ddof=1
        )
    )

    if mean_value == 0:

        if std_value == 0:
            return 0.0

        # A non-zero standard deviation with a zero mean is
        # genuinely variable.
        return 1.0

    return abs(
        std_value
    ) / abs(
        mean_value
    )


def _is_meaningful_numeric_metric(
    series: pd.Series
) -> bool:
    """
    Determine whether a numeric column has enough variation
    to be useful for business analysis.

    Constant and effectively constant metrics are excluded.
    """

    numeric_series = pd.to_numeric(
        series,
        errors="coerce"
    ).dropna()

    if numeric_series.empty:
        return False

    if numeric_series.nunique() <= 1:
        return False

    variation_ratio = _numeric_variation_ratio(
        numeric_series
    )

    if (
        variation_ratio
        < MIN_METRIC_VARIATION_RATIO
    ):
        return False

    return True


def _dimension_cardinality(
    series: pd.Series
) -> int:
    """
    Return the number of unique non-null category values.
    """

    try:

        return int(
            series
            .dropna()
            .nunique()
        )

    except Exception:

        return 0


# -------------------------------------------------------------------
# Numeric metric summaries
# -------------------------------------------------------------------

def _numeric_metric_summary(
    series: pd.Series
) -> Dict[str, Any]:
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
            "unique_values": 0,
            "variation_ratio": 0.0,
            "is_constant": True,
            "is_meaningful_metric": False,
        }

    variation_ratio = _numeric_variation_ratio(
        non_null
    )

    is_constant = (
        non_null.nunique() <= 1
    )

    is_meaningful = (
        not is_constant
        and variation_ratio
        >= MIN_METRIC_VARIATION_RATIO
    )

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

        "unique_values": int(
            non_null.nunique()
        ),

        "variation_ratio": _round(
            variation_ratio
        ),

        "is_constant":
            is_constant,

        "is_meaningful_metric":
            is_meaningful,

    }


def _build_numeric_metrics(
    df: pd.DataFrame,
    numeric_cols: List[str]
) -> Dict[str, Dict[str, Any]]:
    """
    Build summaries for all profiler-approved numeric metrics.

    Constant and effectively constant metrics remain represented in
    the output for transparency, but downstream business analysis
    can recognize that they are not meaningful metrics.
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

    The output is computational only. It contains enough information
    for the insights layer to decide whether the comparison is
    meaningful.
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

    # ---------------------------------------------------------------
    # Do not compare metrics with no meaningful variation.
    # ---------------------------------------------------------------

    if not _is_meaningful_numeric_metric(
        subset[metric_col]
    ):
        return None

    # ---------------------------------------------------------------
    # Remove placeholder category values.
    # ---------------------------------------------------------------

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

    normalized_dimension = (
        subset[dimension_col]
        .astype(str)
        .str.strip()
        .str.lower()
    )

    subset = subset[
        ~normalized_dimension.isin(
            ignored_values
        )
    ]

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

    # ---------------------------------------------------------------
    # Keep groups large enough for a stable comparison.
    # ---------------------------------------------------------------

    valid_categories = [
        category
        for category in averages.index
        if int(
            counts.loc[
                category
            ]
        ) >= MIN_GROUP_SIZE
    ]

    if len(valid_categories) < MIN_GROUPS_FOR_COMPARISON:
        return None

    averages = averages.loc[
        valid_categories
    ]

    totals = totals.loc[
        valid_categories
    ]

    counts = counts.loc[
        valid_categories
    ]

    if len(averages) < MIN_GROUPS_FOR_COMPARISON:
        return None

    # ---------------------------------------------------------------
    # Highest / lowest groups.
    # ---------------------------------------------------------------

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
    # Overall metric average.
    # ---------------------------------------------------------------

    overall_metric_average = float(
        subset[metric_col].mean()
    )

    # ---------------------------------------------------------------
    # Average by category.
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
    # Total by category.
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

    # ---------------------------------------------------------------
    # Group balance.
    #
    # This is useful downstream because a difference caused by a
    # tiny group should receive less priority.
    # ---------------------------------------------------------------

    smallest_group = int(
        counts.min()
    )

    largest_group = int(
        counts.max()
    )

    group_balance_ratio = (
        smallest_group
        / max(
            largest_group,
            1
        )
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

        "overall_metric_average":
            _round(
                overall_metric_average
            ),

        "group_count":
            int(
                len(averages)
            ),

        "smallest_group_size":
            smallest_group,

        "largest_group_size":
            largest_group,

        "group_balance_ratio":
            _round(
                group_balance_ratio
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
    metric_cols: List[str],
    profile: Optional[Dict[str, Any]] = None
) -> Dict[str, Dict[str, Any]]:
    """
    Build category-to-metric comparisons.

    Only meaningful profiler-approved dimensions are considered.

    High-cardinality dimensions are excluded.

    Constant and effectively constant metrics are excluded.
    """

    breakdown = {}

    profile_lookup = (
        _profile_column_lookup(
            profile
        )
        if isinstance(
            profile,
            dict
        )
        else {}
    )

    # ---------------------------------------------------------------
    # Identify meaningful metrics first.
    # ---------------------------------------------------------------

    meaningful_metrics = []

    for metric_col in metric_cols:

        if metric_col not in df.columns:
            continue

        if _is_meaningful_numeric_metric(
            df[metric_col]
        ):

            meaningful_metrics.append(
                metric_col
            )

    if not meaningful_metrics:
        return breakdown

    # ---------------------------------------------------------------
    # Build dimension x metric comparisons.
    # ---------------------------------------------------------------

    for dimension_col in dimension_cols:

        if dimension_col not in df.columns:
            continue

        dimension_profile = (
            profile_lookup.get(
                dimension_col,
                {}
            )
        )

        # -----------------------------------------------------------
        # Never use identifiers, free text, dates, or geographic
        # coordinates as ordinary grouping dimensions.
        # -----------------------------------------------------------

        profile_type = (
            dimension_profile.get(
                "profile_type"
            )
        )

        if profile_type in {
            ProfileType.IDENTIFIER,
            ProfileType.FREE_TEXT,
            ProfileType.DATE,
            ProfileType.GEO_LOCATION,
        }:
            continue

        # -----------------------------------------------------------
        # Respect profiler high-cardinality detection.
        # -----------------------------------------------------------

        if dimension_profile.get(
            "high_cardinality",
            False
        ):
            continue

        unique_count = (
            _dimension_cardinality(
                df[dimension_col]
            )
        )

        if (
            unique_count
            < MIN_GROUPS_FOR_COMPARISON
        ):
            continue

        if (
            unique_count
            > MAX_DIMENSION_CARDINALITY_FOR_BREAKDOWN
        ):
            continue

        metric_results = {}

        for metric_col in meaningful_metrics:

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

    Semantic roles are determined by data_profiler.py.

    This layer calculates information; it does not generate
    narrative business statements.
    """

    if not isinstance(
        df,
        pd.DataFrame
    ):

        return {
            "numeric_metrics": {},
            "categories": {},
            "binary_flags": {},
            "category_metric_breakdown": {},
        }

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
            metric_cols=numeric_cols,
            profile=profile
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