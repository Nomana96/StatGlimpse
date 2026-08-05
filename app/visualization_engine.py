"""
visualization_engine.py
------------------------
FirstInsight — automated BI chart generation engine.

Creates meaningful charts from any uploaded CSV using:
- semantic roles from data_profiler
- statistical properties of the data
- variance and effect-size filtering
- leakage awareness

Dataset independent:
No column names, dataset names, or industry assumptions are used.
"""

from typing import List, Optional, Tuple

import matplotlib.pyplot as plt
import pandas as pd

from data_profiler import profile_dataset, ProfileType


# ---------------------------------------------------------------------------
# Style
# ---------------------------------------------------------------------------

CHART_COLOR = "#0F8B8D"
AXIS_COLOR = "#5B6478"
GRID_COLOR = "#D3D8E0"
TITLE_COLOR = "#10182B"


def _apply_clean_style(ax: plt.Axes) -> None:
    """Apply consistent dashboard-style formatting."""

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
    """Convert column names into readable labels."""

    return str(name).replace("_", " ").strip()


def _with_agg_verb(verb: str, metric: str) -> str:
    """
    Avoid titles like:
    Total Total Sales

    Example:
    Total + Sales -> Total Sales
    Total + Total Sales -> Total Sales
    """

    if metric.lower().startswith(verb.lower()):
        return metric

    return f"{verb} {metric}"


def _truncate(text: str, max_length: int = 60) -> str:
    """Prevent oversized chart titles."""

    if len(text) <= max_length:
        return text

    return text[:max_length - 1].rstrip() + "…"


ChartList = List[Tuple[(str, plt.Figure)]]


# ---------------------------------------------------------------------------
# Thresholds
# ---------------------------------------------------------------------------

MAX_CHARTS = 10


# Chart budgets
MAX_NUMERIC_DISTRIBUTIONS = 3
MAX_CATEGORY_METRIC_CHARTS = 4
MAX_TREND_CHARTS = 2


MAX_CATEGORY_VALUES = 15
MAX_BAR_CATEGORIES = 10

MAX_DATE_COLUMNS = 2
MAX_METRICS_PER_DATE = 2

MIN_NUMERIC_COLUMNS_FOR_HEATMAP = 3


# ---------------------------------------------------------------------------
# Statistical filtering
# ---------------------------------------------------------------------------

# Ignore category relationships that explain almost nothing.
MIN_EFFECT_SIZE = 0.02

MAX_CATEGORY_CANDIDATES = 12
MAX_METRIC_CANDIDATES = 8


# Leakage protection
#
# Used only for strong relationships.
# We do NOT remove all strong relationships because legitimate
# business relationships can also have high effect size.

MIN_EFFECT_SIZE_TO_CHECK_LEAKAGE = 0.15
NON_OVERLAP_RATIO_FOR_LEAKAGE = 0.75


# Low-cardinality numeric values:
# Example:
# Quantity = 1,2,3,4
#
# These should be bar charts, not histograms.

LOW_CARDINALITY_NUMERIC_THRESHOLD = 10


# --- Outlier handling ---------------------------------------------------------
# Standard Tukey fences: Q1 - 1.5*IQR, Q3 + 1.5*IQR.
OUTLIER_RATIO_FOR_TRIM = 0.01
OUTLIER_RATIO_FOR_BOXPLOT = 0.05

# Large datasets make boxplots unreadable because thousands of outlier points
# create visual noise. For large tables, percentile-trimmed histograms are
# more informative.
MAX_ROWS_FOR_BOXPLOT = 10000

# Highly correlated metrics often represent duplicate information.
# Example:
# "Order Profit Per Order" and "Benefit per order"
# Showing both creates redundant charts.
CORRELATION_DUPLICATE_THRESHOLD = 0.98

# ---------------------------------------------------------------------------
# Aggregation inference
# ---------------------------------------------------------------------------

INTEGER_TOLERANCE = 1e-9

CV_LOW = 0.4
CV_HIGH = 1.5

SKEW_LOW = 0.5
SKEW_HIGH = 2.5

CONCENTRATION_LOW = 0.15
CONCENTRATION_HIGH = 0.50



# ---------------------------------------------------------------------------
# Column selection
# ---------------------------------------------------------------------------

def _select_columns(
    profile: dict
) -> Tuple[List[str], List[str], List[str]]:
    """
    Select columns eligible for visualization.

    Uses profiler semantic roles:
    - NUMERIC_METRIC
    - CATEGORY
    - DATE

    Ignores:
    - identifiers
    - binary flags
    - free text
    """

    numeric_columns = []
    category_columns = []
    date_columns = []


    for column in profile["columns"]:

        profile_type = column["profile_type"]
        unique_values = column["unique_values"]


        if profile_type == ProfileType.NUMERIC_METRIC:
            numeric_columns.append(column["column"])


        elif (
            profile_type == ProfileType.CATEGORY
            and 1 < unique_values <= MAX_CATEGORY_VALUES
        ):
            category_columns.append(column["column"])


        elif profile_type == ProfileType.DATE:
            date_columns.append(column["column"])


    return numeric_columns, category_columns, date_columns

def _remove_redundant_numeric_columns(
    df: pd.DataFrame,
    numeric_columns: List[str]
) -> List[str]:
    """
    Removes numeric columns carrying almost identical information.

    Prevents duplicate charts and improves heatmap readability.
    Keeps the first representative metric when correlation exceeds
    the configured threshold.
    """

    if len(numeric_columns) <= 1:
        return numeric_columns

    correlation = (
        df[numeric_columns]
        .corr()
        .abs()
    )

    keep = []
    removed = set()

    for column in numeric_columns:

        if column in removed:
            continue

        keep.append(column)

        duplicates = correlation.index[
            correlation[column] >= CORRELATION_DUPLICATE_THRESHOLD
        ]

        for duplicate in duplicates:
            if duplicate != column:
                removed.add(duplicate)

    return keep



# ---------------------------------------------------------------------------
# Aggregation helper functions
# ---------------------------------------------------------------------------

def _is_effectively_integer(series: pd.Series) -> bool:
    """
    Detect integer-like numeric columns.

    Handles:
    1,2,3
    and
    1.0,2.0,3.0
    """

    if pd.api.types.is_integer_dtype(series):
        return True


    if not pd.api.types.is_float_dtype(series):
        return False


    return bool(
        (series.dropna() % 1)
        .abs()
        .lt(INTEGER_TOLERANCE)
        .all()
    )



def _coefficient_of_variation(series: pd.Series) -> Optional[float]:

    mean = series.mean()

    if abs(mean) < INTEGER_TOLERANCE:
        return None

    return float(
        series.std(ddof=0) / abs(mean)
    )



def _top_decile_concentration(series: pd.Series) -> Optional[float]:
    """
    Measures whether a few records dominate the total.

    High concentration:
        likely cumulative metric

    Low concentration:
        likely per-record attribute
    """

    if len(series) < 10:
        return None


    total = series.sum()

    if abs(total) < INTEGER_TOLERANCE:
        return None


    top_count = max(1, len(series) // 10)

    top_sum = (
        series
        .sort_values(ascending=False)
        .head(top_count)
        .sum()
    )

    return float(top_sum / total)



def _linear_vote(
    value: float,
    low: float,
    high: float,
    vote_low: float,
    vote_high: float
) -> float:

    if high == low:
        return vote_low


    position = (value - low) / (high - low)

    position = max(0, min(1, position))


    return vote_low + position * (vote_high - vote_low)



def _aggregation_score(series: pd.Series) -> float:
    """
    Positive score:
        average/mean is likely appropriate

    Negative score:
        sum/total is likely appropriate
    """

    series = series.dropna()

    if series.empty:
        return -1


    score = 0


    # Whole numbers often represent attributes/counts
    score += (
        0.30
        if _is_effectively_integer(series)
        else -0.15
    )


    cv = _coefficient_of_variation(series)

    if cv is not None:

        score += _linear_vote(
            cv,
            CV_LOW,
            CV_HIGH,
            0.35,
            -0.35
        )


    skew = series.skew()

    if pd.notna(skew):

        score += _linear_vote(
            abs(float(skew)),
            SKEW_LOW,
            SKEW_HIGH,
            0.15,
            -0.25
        )


    concentration = _top_decile_concentration(series)

    if concentration is not None:

        score += _linear_vote(
            concentration,
            CONCENTRATION_LOW,
            CONCENTRATION_HIGH,
            0.10,
            -0.30
        )


    return score



def _infer_aggregation(series: pd.Series) -> Tuple[str, str]:

    if _aggregation_score(series) > 0:
        return "mean", "Average"

    return "sum", "Total"

# ---------------------------------------------------------------------------
# Effect size + leakage detection
# ---------------------------------------------------------------------------

def _eta_squared(
    df: pd.DataFrame,
    category_col: str,
    metric_col: str
) -> Optional[float]:
    """
    Measures how much variance in a numeric metric
    is explained by a category.

    0:
        category explains nothing

    1:
        category perfectly separates values
    """

    subset = df[[category_col, metric_col]].dropna()

    if subset.empty:
        return None


    group_sizes = (
        subset
        .groupby(category_col)[metric_col]
        .size()
    )


    valid_groups = group_sizes[group_sizes >= 2].index


    if len(valid_groups) < 2:
        return None


    subset = subset[
        subset[category_col].isin(valid_groups)
    ]


    overall_mean = subset[metric_col].mean()


    total_variance = (
        (subset[metric_col] - overall_mean) ** 2
    ).sum()


    if total_variance == 0:
        return None


    means = (
        subset
        .groupby(category_col)[metric_col]
        .mean()
    )

    sizes = (
        subset
        .groupby(category_col)[metric_col]
        .size()
    )


    explained_variance = (
        sizes *
        (means - overall_mean) ** 2
    ).sum()


    return float(
        min(
            1,
            max(
                0,
                explained_variance / total_variance
            )
        )
    )



def _looks_derived_from_metric(
    df: pd.DataFrame,
    category_col: str,
    metric_col: str
) -> bool:
    """
    Detect categories created from a numeric metric.

    Example:

    Shipping_Days:
        1-3
        4-7
        8-14

    Delivery_Status:
        Fast
        Normal
        Slow


    This relationship is technically true but not useful.
    """

    subset = (
        df[[category_col, metric_col]]
        .dropna()
    )


    ranges = (
        subset
        .groupby(category_col)[metric_col]
        .agg(["min", "max"])
        .sort_values("min")
    )


    if len(ranges) < 2:
        return False


    comparisons = len(ranges) - 1


    non_overlapping = 0


    for i in range(comparisons):

        current_max = ranges["max"].iloc[i]

        next_min = ranges["min"].iloc[i + 1]


        if next_min >= current_max:
            non_overlapping += 1


    ratio = non_overlapping / comparisons


    return ratio >= NON_OVERLAP_RATIO_FOR_LEAKAGE



def _rank_category_metric_pairs(
    df: pd.DataFrame,
    category_columns: List[str],
    numeric_columns: List[str]
) -> List[Tuple[float, str, str]]:

    candidates = []


    for category in category_columns[:MAX_CATEGORY_CANDIDATES]:

        for metric in numeric_columns[:MAX_METRIC_CANDIDATES]:

            effect = _eta_squared(
                df,
                category,
                metric
            )


            if effect is None:
                continue


            if effect < MIN_EFFECT_SIZE:
                continue


            if (
                effect >= MIN_EFFECT_SIZE_TO_CHECK_LEAKAGE
                and
                _looks_derived_from_metric(
                    df,
                    category,
                    metric
                )
            ):
                continue


            candidates.append(
                (
                    effect,
                    category,
                    metric
                )
            )


    candidates.sort(
        key=lambda x: x[0],
        reverse=True
    )


    return candidates



# ---------------------------------------------------------------------------
# Numeric distribution charts
# ---------------------------------------------------------------------------

def _outlier_ratio(
    data: pd.Series
) -> float:

    q1 = data.quantile(0.25)
    q3 = data.quantile(0.75)

    iqr = q3 - q1


    if iqr <= 0:
        return 0


    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr


    return float(
        (
            (data < lower)
            |
            (data > upper)
        ).mean()
    )



def _discrete_count_chart(
    data: pd.Series,
    label: str
):

    counts = (
        data
        .value_counts()
        .sort_index()
    )


    fig, ax = plt.subplots(figsize=(8, 5))


    ax.bar(
        counts.index.astype(str),
        counts.values,
        color=CHART_COLOR
    )


    ax.set_title(
        _truncate(
            f"Count of Records by {label}"
        )
    )

    ax.set_xlabel(label)

    ax.set_ylabel(
        "Number of Records"
    )


    _apply_clean_style(ax)

    plt.tight_layout()


    title = (
        f"Distribution: {label}"
    )


    plt.close(fig)


    return title, fig



def _histogram_chart(
    data: pd.Series,
    label: str,
    outlier_ratio: float
):

    plot_data = data


    if outlier_ratio > OUTLIER_RATIO_FOR_TRIM:

        low, high = data.quantile(
            [0.01, 0.99]
        )

        plot_data = data[
            (data >= low)
            &
            (data <= high)
        ]


        label_title = (
            f"Distribution of {label} "
            "(1st-99th percentile)"
        )

    else:

        label_title = (
            f"Distribution of {label}"
        )



    bins = min(
        20,
        max(
            5,
            plot_data.nunique()
        )
    )


    fig, ax = plt.subplots(
        figsize=(8,5)
    )


    ax.hist(
        plot_data,
        bins=bins,
        color=CHART_COLOR,
        edgecolor="white"
    )


    ax.set_title(
        _truncate(label_title)
    )


    ax.set_xlabel(label)

    ax.set_ylabel(
        "Number of Records"
    )


    _apply_clean_style(ax)

    plt.tight_layout()


    plt.close(fig)


    return (
        f"Distribution: {label}",
        fig
    )



def _boxplot_chart(data: pd.Series, label: str) -> Tuple[str, plt.Figure]:
    """
    Used only for moderate-sized datasets.
    Large datasets are handled by percentile-trimmed histograms because
    boxplots become visually unreadable with many outlier points.
    """

    fig, ax = plt.subplots(
        figsize=(5,5)
    )


    ax.boxplot(data)


    ax.set_title(
        _truncate(
            f"Distribution of {label}"
        )
    )


    ax.set_ylabel(label)

    ax.set_xticks([])


    _apply_clean_style(ax)

    plt.tight_layout()


    plt.close(fig)


    return (
        f"Distribution: {label}",
        fig
    )



def _numeric_distribution_charts(
    df: pd.DataFrame,
    numeric_columns: List[str]
) -> ChartList:


    charts = []


    ranked = sorted(
        numeric_columns,
        key=lambda c:
            df[c].dropna().nunique(),
        reverse=True
    )


    for column in ranked:

        data = df[column].dropna()


        if data.empty or data.nunique() < 2:
            continue


        label = _format_label(column)



        if (
            _is_effectively_integer(data)
            and
            data.nunique()
            <= LOW_CARDINALITY_NUMERIC_THRESHOLD
        ):

            charts.append(
                _discrete_count_chart(
                    data,
                    label
                )
            )


        else:

            ratio = _outlier_ratio(data)


        if ratio > OUTLIER_RATIO_FOR_BOXPLOT and len(data) < MAX_ROWS_FOR_BOXPLOT:
              charts.append(_boxplot_chart(data, label))
        else:
           charts.append(_histogram_chart(data, label, ratio))


        if len(charts) >= MAX_NUMERIC_DISTRIBUTIONS:
            break


    return charts



# ---------------------------------------------------------------------------
# Category x Numeric metric charts
# ---------------------------------------------------------------------------

def _category_metric_charts(
    df: pd.DataFrame,
    category_columns: List[str],
    numeric_columns: List[str]
) -> ChartList:


    charts = []


    ranked_pairs = _rank_category_metric_pairs(
        df,
        category_columns,
        numeric_columns
    )


    for _, category, metric in ranked_pairs:


        agg, verb = _infer_aggregation(
            df[metric]
        )


        grouped = (
            df
            .groupby(category)[metric]
            .agg(agg)
            .dropna()
            .sort_values(
                ascending=False
            )
            .head(MAX_BAR_CATEGORIES)
        )


        if len(grouped) < 2:
            continue



        category_label = _format_label(category)

        metric_label = _format_label(metric)


        display_metric = _with_agg_verb(
            verb,
            metric_label
        )


        fig, ax = plt.subplots(
            figsize=(8,5)
        )


        grouped.plot(
            kind="bar",
            ax=ax,
            color=CHART_COLOR
        )


        ax.set_title(
            _truncate(
                f"{display_metric} by {category_label}"
            )
        )


        ax.set_xlabel(
            category_label
        )


        ax.set_ylabel(
            display_metric
        )


        plt.setp(
            ax.get_xticklabels(),
            rotation=45,
            ha="right"
        )


        _apply_clean_style(ax)

        plt.tight_layout()


        charts.append(
            (
                f"{metric_label} by {category_label}",
                fig
            )
        )


        plt.close(fig)



        if len(charts) >= MAX_CATEGORY_METRIC_CHARTS:
            break



    return charts

# ---------------------------------------------------------------------------
# Time trend charts
# ---------------------------------------------------------------------------

def _rank_trend_metrics(
    df: pd.DataFrame,
    numeric_columns: List[str]
) -> List[str]:
    """
    Prefer cumulative metrics for time trends.

    Example:
    Total Revenue over time = useful

    Average Age over time = usually not useful
    """

    sum_metrics = []
    mean_metrics = []


    for column in numeric_columns:

        aggregation, _ = _infer_aggregation(
            df[column]
        )


        if aggregation == "sum":
            sum_metrics.append(column)

        else:
            mean_metrics.append(column)


    return sum_metrics + mean_metrics



def _time_trend_charts(
    df: pd.DataFrame,
    date_columns: List[str],
    numeric_columns: List[str]
) -> ChartList:


    charts = []


    ranked_metrics = _rank_trend_metrics(
        df,
        numeric_columns
    )


    for date_column in date_columns[:MAX_DATE_COLUMNS]:

        dates = pd.to_datetime(
            df[date_column],
            errors="coerce"
        )


        if dates.notna().sum() < 2:
            continue


        months = (
            dates
            .dt
            .to_period("M")
            .astype(str)
        )


        for metric in ranked_metrics[:MAX_METRICS_PER_DATE]:


            aggregation, verb = _infer_aggregation(
                df[metric]
            )


            trend = (
                pd.DataFrame(
                    {
                        "_month": months,
                        metric: df[metric]
                    }
                )
                .dropna()
                .groupby("_month")[metric]
                .agg(aggregation)
            )


            if len(trend) < 2:
                continue


            if trend.max() == trend.min():
                continue


            metric_label = _format_label(metric)


            fig, ax = plt.subplots(
                figsize=(8,5)
            )


            ax.plot(
                trend.index,
                trend.values,
                color=CHART_COLOR,
                marker="o",
                linewidth=2
            )


            ax.set_title(
                _truncate(
                    f"{metric_label} Over Time"
                )
            )


            ax.set_xlabel(
                _format_label(date_column)
            )


            ax.set_ylabel(
                _with_agg_verb(
                    verb,
                    metric_label
                )
            )


            plt.setp(
                ax.get_xticklabels(),
                rotation=45,
                ha="right"
            )


            _apply_clean_style(ax)

            plt.tight_layout()


            charts.append(
                (
                    f"Trend: {metric_label}",
                    fig
                )
            )


            plt.close(fig)



            if len(charts) >= MAX_TREND_CHARTS:
                return charts



    return charts



# ---------------------------------------------------------------------------
# Correlation heatmap
# ---------------------------------------------------------------------------

def _correlation_heatmap(
    df: pd.DataFrame,
    numeric_columns: List[str]
) -> Optional[Tuple[str, plt.Figure]]:


    usable_columns = [
        column
        for column in numeric_columns
        if df[column].std(skipna=True) > 0
    ]


    if len(usable_columns) < MIN_NUMERIC_COLUMNS_FOR_HEATMAP:
        return None



    correlation = (
        df[usable_columns]
        .corr()
    )


    labels = [
        _format_label(column)
        for column in usable_columns
    ]


    size = len(usable_columns)


    fig, ax = plt.subplots(
        figsize=(
            max(6, size * 0.9),
            max(5, size * 0.8)
        )
    )


    image = ax.imshow(
        correlation,
        cmap="RdBu_r",
        vmin=-1,
        vmax=1
    )


    fig.colorbar(
        image,
        ax=ax,
        label="Correlation"
    )


    for i in range(size):

        for j in range(size):

            value = correlation.iloc[i,j]

            ax.text(
                j,
                i,
                f"{value:.2f}",
                ha="center",
                va="center",
                fontsize=8
            )



    ax.set_xticks(
        range(size)
    )

    ax.set_xticklabels(
        labels,
        rotation=90
    )


    ax.set_yticks(
        range(size)
    )

    ax.set_yticklabels(
        labels
    )


    ax.set_title(
        "Correlation Between Numeric Metrics"
    )


    ax.title.set_color(
        TITLE_COLOR
    )

    ax.title.set_fontweight(
        "bold"
    )


    plt.tight_layout()


    chart = (
        "Correlation Heatmap",
        fig
    )


    plt.close(fig)


    return chart



# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_charts(df):
    """
    Generate BI-ready charts from any cleaned dataframe.

    Pipeline:

        dataframe
             |
             v
        data_profiler
             |
             v
        semantic roles
             |
             v
        visualization decisions


    Returns:

        [
            (chart title, matplotlib figure)
        ]

    """

    profile = profile_dataset(df)


    numeric_columns, category_columns, date_columns = (
        _select_columns(profile)
    )
    numeric_columns = _remove_redundant_numeric_columns(
    df,
    numeric_columns)


    charts = []


    # 1. Numeric distributions

    charts.extend(
        _numeric_distribution_charts(
            df,
            numeric_columns
        )
    )


    # 2. Category comparisons

    charts.extend(
        _category_metric_charts(
            df,
            category_columns,
            numeric_columns
        )
    )


    # 3. Time trends

    charts.extend(
        _time_trend_charts(
            df,
            date_columns,
            numeric_columns
        )
    )


    # 4. Correlation

    heatmap = _correlation_heatmap(
        df,
        numeric_columns
    )


    if heatmap is not None:
        charts.append(
            heatmap
        )


    return charts[:MAX_CHARTS]