"""
visualization_engine.py
------------------------
Automatically generates BI-ready charts from any uploaded CSV, using
data_profiler's semantic column roles rather than raw pandas dtypes.

Generates:
    - Numeric distributions (histograms)
    - Category x Numeric Metric comparisons (bar charts)
    - Time trends (line charts)
    - Correlation heatmap (only when there's enough varying numeric data
      for it to be meaningful)

Ignores: Identifiers, Binary Flags, Free Text, and high-cardinality
categories — none of these make a meaningful standalone chart.

Dataset-independent: every decision here is driven by column role and
data shape (cardinality, variance, non-null count), never by specific
column names or values.
"""

from typing import List, Optional, Tuple

import matplotlib.pyplot as plt
import pandas as pd

from data_profiler import profile_dataset, ProfileType


# ---------------------------------------------------------------------------
# Style
# ---------------------------------------------------------------------------
CHART_COLOR = "#0F8B8D"       # matches the app's "signal" accent color
AXIS_COLOR = "#5B6478"
GRID_COLOR = "#D3D8E0"
TITLE_COLOR = "#10182B"


def _apply_clean_style(ax: plt.Axes) -> None:
    """Applies a consistent, minimal look shared by every chart, matching
    the dashboard's visual language instead of matplotlib's defaults."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(GRID_COLOR)
    ax.spines["bottom"].set_color(GRID_COLOR)
    ax.tick_params(colors=AXIS_COLOR, labelsize=9)
    ax.title.set_color(TITLE_COLOR)
    ax.title.set_fontsize(12)
    ax.title.set_fontweight("bold")
    ax.xaxis.label.set_color(AXIS_COLOR)
    ax.yaxis.label.set_color(AXIS_COLOR)


def _format_label(name: str) -> str:
    """'Annual_Salary' -> 'Annual Salary' for readable titles/axis labels."""
    return str(name).replace("_", " ").strip()


def _truncate(text: str, max_length: int = 45) -> str:
    """Keeps long column names from overflowing chart titles."""
    return text if len(text) <= max_length else text[: max_length - 1].rstrip() + "…"


# ---------------------------------------------------------------------------
# Thresholds
# ---------------------------------------------------------------------------
MAX_CHARTS = 10

MAX_CATEGORY_VALUES = 15          # category columns above this are too granular to chart
MAX_NUMERIC_DISTRIBUTIONS = 4
MAX_CATEGORY_DIMENSIONS = 5
MAX_METRICS_PER_CATEGORY = 2
MAX_BAR_CATEGORIES = 10           # top-N categories shown per bar chart
MAX_DATE_COLUMNS = 2
MAX_METRICS_PER_DATE = 2
MIN_NUMERIC_COLUMNS_FOR_HEATMAP = 3

# --- Aggregation-method inference (sum vs. mean) -----------------------------
# There's no column-name check here on purpose. Instead we look at how the
# *values themselves* behave:
#
#   - Whole-number values (integers, or floats with no fractional part) read
#     as counts/attributes (age, rating, quantity-per-record) rather than
#     currency-style amounts, which are almost always stored with decimals.
#   - Low relative spread (coefficient of variation = std / mean) reads as a
#     bounded per-record attribute (age clusters in a human range) rather
#     than a skewed cumulative amount (revenue/sales swing wildly between
#     records — a few big transactions dominate the total).
#
# A metric is treated as an "attribute" (default aggregation = mean) only
# when BOTH signals agree; otherwise it defaults to sum, since "total X by
# category" is the safer, more common expectation for an unclear metric.
INTEGER_TOLERANCE = 1e-9
CV_THRESHOLD_FOR_MEAN = 0.75      # below this coefficient of variation = "tightly clustered"



ChartList = List[Tuple[str, plt.Figure]]


# ---------------------------------------------------------------------------
# Column selection
# ---------------------------------------------------------------------------
def _select_columns(profile: dict) -> Tuple[List[str], List[str], List[str]]:
    """Splits profiled columns into numeric/category/date lists eligible
    for charting. Identifiers, Binary Flags, and Free Text are excluded;
    high-cardinality or single-valued categories are excluded too, since
    neither makes a readable or meaningful comparison chart."""
    numeric_columns, category_columns, date_columns = [], [], []

    for column in profile["columns"]:
        profile_type = column["profile_type"]
        unique_values = column["unique_values"]

        if profile_type == ProfileType.NUMERIC_METRIC:
            numeric_columns.append(column["column"])
        elif profile_type == ProfileType.CATEGORY and 1 < unique_values <= MAX_CATEGORY_VALUES:
            category_columns.append(column["column"])
        elif profile_type == ProfileType.DATE:
            date_columns.append(column["column"])

    return numeric_columns, category_columns, date_columns


# ---------------------------------------------------------------------------
# Aggregation-method inference (dataset-independent — no column-name checks)
# ---------------------------------------------------------------------------
def _is_effectively_integer(non_null: pd.Series) -> bool:
    """True if every value is a whole number (covers int dtype, and float
    columns like 25.0, 30.0 that are integers stored as floats)."""
    if pd.api.types.is_integer_dtype(non_null):
        return True
    if not pd.api.types.is_float_dtype(non_null):
        return False
    return bool((non_null.dropna() % 1).abs().lt(INTEGER_TOLERANCE).all())


def _coefficient_of_variation(non_null: pd.Series) -> Optional[float]:
    """std / |mean|. None if undefined (mean is ~0, e.g. a balanced
    positive/negative metric), which we treat as "can't tell" rather than
    forcing a false low-variability reading."""
    mean = non_null.mean()
    if abs(mean) < INTEGER_TOLERANCE:
        return None
    return float(non_null.std(ddof=0) / abs(mean))


def _infer_aggregation(series: pd.Series) -> Tuple[str, str]:
    """Chooses 'mean' or 'sum' for a numeric metric based on its value
    shape, and returns (pandas_agg_name, display_verb) e.g. ('mean',
    'Average') or ('sum', 'Total').

    Mean is chosen only when the values look like a bounded, whole-number,
    per-record attribute (e.g. age, rating, item count) — i.e. both the
    "whole numbers" and "tightly clustered" signals agree. Everything
    else — including any metric we're genuinely unsure about — defaults
    to sum, since that's the more common and safer default for an
    unfamiliar numeric column in a BI context.
    """
    non_null = series.dropna()
    if non_null.empty:
        return "sum", "Total"

    is_whole_numbers = _is_effectively_integer(non_null)
    cv = _coefficient_of_variation(non_null)
    is_tightly_clustered = cv is not None and cv < CV_THRESHOLD_FOR_MEAN

    if is_whole_numbers and is_tightly_clustered:
        return "mean", "Average"
    return "sum", "Total"


# ---------------------------------------------------------------------------
# 1. Numeric distributions
# ---------------------------------------------------------------------------
def _numeric_distribution_charts(df: pd.DataFrame, numeric_columns: List[str]) -> ChartList:
    charts: ChartList = []

    for column in numeric_columns[:MAX_NUMERIC_DISTRIBUTIONS]:
        data = df[column].dropna()
        if data.empty or data.nunique() < 2:
            continue  # nothing to show a distribution of

        bins = min(20, max(5, data.nunique()))
        label = _format_label(column)

        fig, ax = plt.subplots(figsize=(8, 5))
        ax.hist(data, bins=bins, color=CHART_COLOR, edgecolor="white")
        ax.set_title(_truncate(f"Distribution of {label}"))
        ax.set_xlabel(label)
        ax.set_ylabel("Number of Records")
        _apply_clean_style(ax)
        plt.tight_layout()

        charts.append((_truncate(f"Distribution: {label}"), fig))
        plt.close(fig)

    return charts


# ---------------------------------------------------------------------------
# 2. Category x Numeric Metric comparisons
# ---------------------------------------------------------------------------
def _category_metric_charts(
    df: pd.DataFrame, category_columns: List[str], numeric_columns: List[str]
) -> ChartList:
    charts: ChartList = []

    for category in category_columns[:MAX_CATEGORY_DIMENSIONS]:
        for metric in numeric_columns[:MAX_METRICS_PER_CATEGORY]:
            agg_func, agg_verb = _infer_aggregation(df[metric])

            grouped = (
                df.groupby(category)[metric]
                .agg(agg_func)
                .dropna()
                .sort_values(ascending=False)
                .head(MAX_BAR_CATEGORIES)
            )
            if len(grouped) < 2 or grouped.max() == grouped.min():
                continue  # not enough groups, or every group looks the same

            category_label = _format_label(category)
            metric_label = _format_label(metric)

            fig, ax = plt.subplots(figsize=(8, 5))
            grouped.plot(kind="bar", ax=ax, color=CHART_COLOR)
            ax.set_title(_truncate(f"{agg_verb} {metric_label} by {category_label}"))
            ax.set_xlabel(category_label)
            ax.set_ylabel(f"{agg_verb} {metric_label}")
            plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
            _apply_clean_style(ax)
            plt.tight_layout()

            charts.append((_truncate(f"{metric_label} by {category_label}"), fig))
            plt.close(fig)

    return charts


# ---------------------------------------------------------------------------
# 3. Time trends
# ---------------------------------------------------------------------------
def _time_trend_charts(
    df: pd.DataFrame, date_columns: List[str], numeric_columns: List[str]
) -> ChartList:
    charts: ChartList = []

    for date_column in date_columns[:MAX_DATE_COLUMNS]:
        parsed_dates = pd.to_datetime(df[date_column], errors="coerce")
        if parsed_dates.notna().sum() < 2:
            continue  # not enough valid dates to plot a trend

        months = parsed_dates.dt.to_period("M").astype(str)
        date_label = _format_label(date_column)

        for metric in numeric_columns[:MAX_METRICS_PER_DATE]:
            agg_func, agg_verb = _infer_aggregation(df[metric])

            trend = (
                pd.DataFrame({"_month": months, metric: df[metric]})
                .dropna()
                .groupby("_month")[metric]
                .agg(agg_func)
            )
            if len(trend) < 2:
                continue  # a single point isn't a trend

            metric_label = _format_label(metric)

            fig, ax = plt.subplots(figsize=(8, 5))
            ax.plot(trend.index, trend.values, color=CHART_COLOR, marker="o", linewidth=2)
            ax.set_title(_truncate(f"{metric_label} Over Time"))
            ax.set_xlabel(f"Month ({date_label})")
            ax.set_ylabel(f"{agg_verb} {metric_label}")
            plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
            _apply_clean_style(ax)
            plt.tight_layout()

            charts.append((_truncate(f"Trend: {metric_label}"), fig))
            plt.close(fig)

    return charts


# ---------------------------------------------------------------------------
# 4. Correlation heatmap
# ---------------------------------------------------------------------------
def _correlation_heatmap(df: pd.DataFrame, numeric_columns: List[str]) -> Optional[Tuple[str, plt.Figure]]:
    # A correlation view is only meaningful with several *varying* metrics —
    # constant columns produce undefined (NaN) correlations and just noise.
    usable_columns = [c for c in numeric_columns if df[c].std(skipna=True) > 0]
    if len(usable_columns) < MIN_NUMERIC_COLUMNS_FOR_HEATMAP:
        return None

    correlation = df[usable_columns].corr()
    labels = [_format_label(c) for c in usable_columns]
    n = len(usable_columns)

    fig, ax = plt.subplots(figsize=(max(6, n * 0.9), max(5, n * 0.8)))
    image = ax.imshow(correlation, cmap="RdBu_r", vmin=-1, vmax=1)
    fig.colorbar(image, ax=ax, label="Correlation")

    for i in range(n):
        for j in range(n):
            value = correlation.iloc[i, j]
            text_color = "white" if abs(value) > 0.5 else TITLE_COLOR
            ax.text(j, i, f"{value:.2f}", ha="center", va="center", fontsize=8, color=text_color)

    ax.set_xticks(range(n))
    ax.set_xticklabels(labels, rotation=90)
    ax.set_yticks(range(n))
    ax.set_yticklabels(labels)
    ax.set_title("Correlation Between Numeric Metrics")
    ax.title.set_color(TITLE_COLOR)
    ax.title.set_fontweight("bold")
    plt.tight_layout()

    chart = ("Correlation Heatmap", fig)
    plt.close(fig)
    return chart


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def generate_charts(df):
    """
    Automatically generates BI-ready charts for any uploaded CSV, using
    semantic profiling to decide what's worth charting.

    Generates (in order, capped at MAX_CHARTS total):
        - Numeric distributions
        - Category x Numeric Metric comparisons
        - Time trends
        - Correlation heatmap

    Ignores: Identifiers, Binary Flags, Free Text, and high-cardinality
    categories, since none of these produce a meaningful standalone chart.

    Args:
        df: The cleaned/validated DataFrame.

    Returns:
        A list of (title, matplotlib.figure.Figure) tuples, ready to pass
        to st.pyplot(fig) for each entry.
    """
    profile = profile_dataset(df)
    numeric_columns, category_columns, date_columns = _select_columns(profile)

    charts: ChartList = []
    charts.extend(_numeric_distribution_charts(df, numeric_columns))
    charts.extend(_category_metric_charts(df, category_columns, numeric_columns))
    charts.extend(_time_trend_charts(df, date_columns, numeric_columns))

    heatmap = _correlation_heatmap(df, numeric_columns)
    if heatmap is not None:
        charts.append(heatmap)

    return charts[:MAX_CHARTS]