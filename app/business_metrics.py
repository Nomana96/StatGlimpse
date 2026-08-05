"""
business_metrics.py
--------------------
Business intelligence layer, sitting between statistics_engine.py and
insights_engine.py:

    Cleaning -> Validation -> Quality -> Data Profiler -> Statistics Engine
        -> Business Metrics -> Insights Engine -> Visualization Engine

Where statistics_engine answers "what are the numeric properties of this
column", business_metrics answers business-shaped questions: totals and
averages per metric, category breakdowns, and metric-by-category
crosstabs (e.g. "average salary by department", "top 10 departments by
total payroll"). insights_engine then turns these numbers into English.

This module is purely computational:
    - No English/narrative text is generated.
    - No charts are generated.
    - No Streamlit code.
    - No print statements.

Column roles come from data_profiler.profile_dataset(); only columns
classified as Numeric Metric, Category, or Binary Flag are used.
Identifier, Free Text, and Date columns are ignored entirely.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import pandas as pd

from data_profiler import ProfileType, profile_dataset


# ---------------------------------------------------------------------------
# Thresholds
# ---------------------------------------------------------------------------
TOP_CATEGORIES_LIMIT: int = 10          # top-N categories by frequency (category summary)
TOP_BY_TOTAL_LIMIT: int = 10            # top-N categories by total metric value (crosstab)

# Category/Binary columns with more distinct values than this are excluded
# from the Category x Numeric Metric breakdown. Standalone category stats
# (unique_values, most_common, top_categories) are still computed for them.
# This keeps output size bounded for high-cardinality categorical columns
# without needing any dataset-specific configuration.
MAX_DIMENSION_CARDINALITY_FOR_BREAKDOWN: int = 50


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def _to_native(value: Any) -> Any:
    """Converts a numpy/pandas scalar to a native Python type so results
    are directly usable (and JSON-serializable) downstream."""
    if hasattr(value, "item"):
        try:
            return value.item()
        except (ValueError, AttributeError):
            pass
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    return value


def _round(value: float, digits: int = 2) -> float:
    return round(float(value), digits)


def _columns_of_type(profile: Dict[str, Any], profile_type: str) -> List[str]:
    """Extracts column names from a profile_dataset() report matching a
    given ProfileType (e.g. ProfileType.NUMERIC_METRIC)."""
    return [
        col["column"]
        for col in profile.get("columns", [])
        if col.get("profile_type") == profile_type
    ]


# ---------------------------------------------------------------------------
# Numeric Metric summaries
# ---------------------------------------------------------------------------
def _numeric_metric_summary(series: pd.Series) -> Dict[str, Optional[float]]:
    """Computes total/average/median/min/max/std_dev for one numeric column.

    Returns all-None values (rather than raising) if the column has no
    non-null data, so a single sparse/empty column can't break the whole
    pipeline for an arbitrary uploaded CSV.
    """
    non_null = series.dropna()
    if non_null.empty:
        return {
            "total": None, "average": None, "median": None,
            "minimum": None, "maximum": None, "std_dev": None,
        }

    return {
        "total": _round(non_null.sum()),
        "average": _round(non_null.mean()),
        "median": _round(non_null.median()),
        "minimum": _round(non_null.min()),
        "maximum": _round(non_null.max()),
        "std_dev": _round(non_null.std(ddof=1)) if len(non_null) > 1 else 0.0,
    }


def _build_numeric_metrics(df: pd.DataFrame, numeric_cols: List[str]) -> Dict[str, Dict[str, Optional[float]]]:
    return {col: _numeric_metric_summary(df[col]) for col in numeric_cols}


# ---------------------------------------------------------------------------
# Category / Binary Flag summaries
# ---------------------------------------------------------------------------
def _category_summary(series: pd.Series, top_n: int = TOP_CATEGORIES_LIMIT) -> Dict[str, Any]:
    """Computes unique-value count, most common value, and a top-N
    frequency list for one Category or Binary Flag column."""
    non_null = series.dropna()
    if non_null.empty:
        return {"unique_values": 0, "most_common": None, "top_categories": []}

    value_counts = non_null.value_counts()

    return {
        "unique_values": int(non_null.nunique()),
        "most_common": {
            "value": _to_native(value_counts.index[0]),
            "count": int(value_counts.iloc[0]),
        },
        "top_categories": [
            {"value": _to_native(value), "count": int(count)}
            for value, count in value_counts.head(top_n).items()
        ],
    }


def _build_category_summaries(df: pd.DataFrame, cols: List[str]) -> Dict[str, Dict[str, Any]]:
    return {col: _category_summary(df[col]) for col in cols}


# ---------------------------------------------------------------------------
# Category x Numeric Metric crosstabs
# ---------------------------------------------------------------------------
def _category_metric_crosstab(
    df: pd.DataFrame, dimension_col: str, metric_col: str, top_n_total: int = TOP_BY_TOTAL_LIMIT
) -> Optional[Dict[str, Any]]:
    """Computes average/total of `metric_col` grouped by `dimension_col`,
    plus the highest/lowest category by average and the top-N categories
    by total. Returns None if there's no overlapping non-null data.
    """
    subset = df[[dimension_col, metric_col]].dropna()
    if subset.empty:
        return None

    grouped = subset.groupby(dimension_col)[metric_col]
    average_by_category = grouped.mean().sort_values(ascending=False)
    total_by_category = grouped.sum().sort_values(ascending=False)

    highest_idx = average_by_category.index[0]
    lowest_idx = average_by_category.index[-1]

    return {
        "average_by_category": [
        {
            "category": _to_native(cat),
            "average": _round(val),
            "count": int(grouped.get_group(cat).count())
        }
        for cat, val in average_by_category.items()
    ],

       "total_by_category": [
        {
            "category": _to_native(cat),
            "total": _round(val)
        }
        for cat, val in total_by_category.items()
    ],

      "highest_category": {
        "category": _to_native(highest_idx),
        "average": _round(average_by_category.iloc[0]),
        "count": int(grouped.get_group(highest_idx).count())
    },

      "lowest_category": {
        "category": _to_native(lowest_idx),
        "average": _round(average_by_category.iloc[-1]),
        "count": int(grouped.get_group(lowest_idx).count())
    },
      "top_10_by_total": [
            {"category": _to_native(cat), "total": _round(val)}
            for cat, val in total_by_category.head(top_n_total).items()
        ],
    }


def _build_category_metric_breakdown(
    df: pd.DataFrame, dimension_cols: List[str], metric_cols: List[str]
) -> Dict[str, Dict[str, Any]]:
    """Builds the full Category/Binary Flag x Numeric Metric breakdown.

    Dimension columns whose cardinality exceeds
    MAX_DIMENSION_CARDINALITY_FOR_BREAKDOWN are skipped here (their
    standalone summaries are still available in `categories`/
    `binary_flags`) to keep output size bounded for arbitrary CSVs.
    """
    breakdown: Dict[str, Dict[str, Any]] = {}

    for dimension_col in dimension_cols:
        unique_count = df[dimension_col].dropna().nunique()
        if unique_count == 0 or unique_count > MAX_DIMENSION_CARDINALITY_FOR_BREAKDOWN:
            continue

        metric_results = {}
        for metric_col in metric_cols:
            result = _category_metric_crosstab(df, dimension_col, metric_col)
            if result is not None:
                metric_results[metric_col] = result

        if metric_results:
            breakdown[dimension_col] = metric_results

    return breakdown


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def compute_business_metrics(
    df: pd.DataFrame, profile: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Computes business-level metrics for an arbitrary uploaded CSV.

    This is the main entry point, called after statistics_engine and
    before insights_engine:

        profile = profile_dataset(clean_df)
        stats = statistics_engine.compute_statistics(clean_df, profile)
        business_metrics = compute_business_metrics(clean_df, profile)
        insights = insights_engine.generate_insights(business_metrics)

    Args:
        df: The cleaned/validated DataFrame.
        profile: Output of data_profiler.profile_dataset(df). If omitted,
            it's computed internally so this function can also be called
            standalone.

    Returns:
        {
            "numeric_metrics": {
                "<column>": {"total", "average", "median",
                             "minimum", "maximum", "std_dev"}, ...
            },
            "categories": {
                "<column>": {"unique_values", "most_common",
                             "top_categories"}, ...
            },
            "binary_flags": {
                "<column>": {"unique_values", "most_common",
                             "top_categories"}, ...
            },
            "category_metric_breakdown": {
                "<category_or_flag_column>": {
                    "<numeric_metric_column>": {
                        "average_by_category": [...],
                        "total_by_category": [...],
                        "highest_category": {...},
                        "lowest_category": {...},
                        "top_10_by_total": [...],
                    }, ...
                }, ...
            },
        }

    Identifier, Free Text, and Date columns (per the profiler) are not
    used anywhere in this output.
    """
    if profile is None:
        profile = profile_dataset(df)

    numeric_cols = _columns_of_type(profile, ProfileType.NUMERIC_METRIC)
    category_cols = _columns_of_type(profile, ProfileType.CATEGORY)
    binary_cols = _columns_of_type(profile, ProfileType.BINARY_FLAG)

    numeric_metrics = _build_numeric_metrics(df, numeric_cols)
    categories = _build_category_summaries(df, category_cols)
    binary_flags = _build_category_summaries(df, binary_cols)

    category_metric_breakdown = _build_category_metric_breakdown(
        df, dimension_cols=category_cols + binary_cols, metric_cols=numeric_cols
    )

    return {
        "numeric_metrics": numeric_metrics,
        "categories": categories,
        "binary_flags": binary_flags,
        "category_metric_breakdown": category_metric_breakdown,
    }
