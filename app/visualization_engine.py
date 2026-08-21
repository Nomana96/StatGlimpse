"""
visualization_engine.py
-----------------------
StatGlimpse automated BI visualization engine.

Creates meaningful charts from any uploaded CSV using:
- semantic roles from data_profiler
- statistical properties of the data
- effect-size filtering
- redundancy detection
- leakage awareness
- aggregation inference
- skew-aware distribution selection
- logarithmic histogram binning
- multi-metric time-series comparison

Dataset independent:
No dataset names, dataset-specific column names, or industry-specific
assumptions are used.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from data_profiler import ProfileType, profile_dataset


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

    ax.tick_params(
        colors=AXIS_COLOR,
        labelsize=9
    )

    ax.title.set_color(TITLE_COLOR)
    ax.title.set_fontsize(12)
    ax.title.set_fontweight("bold")

    ax.xaxis.label.set_color(AXIS_COLOR)
    ax.yaxis.label.set_color(AXIS_COLOR)


def _format_label(name: str) -> str:
    """Convert technical column names into readable labels."""

    text = str(name).replace("_", " ").strip()

    return text.title()


def _with_agg_verb(
    verb: str,
    metric: str
) -> str:
    """Prevent duplicated aggregation words in labels."""

    if metric.lower().startswith(verb.lower()):
        return metric

    return f"{verb} {metric}"


def _truncate(
    text: str,
    max_length: int = 60
) -> str:
    """Prevent oversized chart titles."""

    if len(text) <= max_length:
        return text

    return text[: max_length - 1].rstrip() + "…"


ChartList = List[Tuple[str, plt.Figure]]


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

MAX_CHARTS = 10

MAX_NUMERIC_DISTRIBUTIONS = 3
MAX_CATEGORY_METRIC_CHARTS = 4
MAX_TREND_CHARTS = 2

MAX_CATEGORY_VALUES = 15
MAX_BAR_CATEGORIES = 10

MAX_DATE_COLUMNS = 2
MAX_METRICS_PER_DATE = 2

MIN_NUMERIC_COLUMNS_FOR_HEATMAP = 3

LOW_CARDINALITY_NUMERIC_THRESHOLD = 10

# Effect-size filtering
MIN_EFFECT_SIZE = 0.02

MAX_CATEGORY_CANDIDATES = 12
MAX_METRIC_CANDIDATES = 8

# Leakage detection
MIN_EFFECT_SIZE_TO_CHECK_LEAKAGE = 0.15
NON_OVERLAP_RATIO_FOR_LEAKAGE = 0.75

# Outlier handling
OUTLIER_RATIO_FOR_TRIM = 0.01
OUTLIER_RATIO_FOR_BOXPLOT = 0.05
MAX_ROWS_FOR_BOXPLOT = 10000

# Severe skew handling
SEVERE_SKEW_THRESHOLD = 3.0
VERY_SEVERE_SKEW_THRESHOLD = 5.0

# Numeric redundancy
CORRELATION_DUPLICATE_THRESHOLD = 0.98

# Aggregation inference
INTEGER_TOLERANCE = 1e-9

CV_LOW = 0.4
CV_HIGH = 1.5

SKEW_LOW = 0.5
SKEW_HIGH = 2.5

CONCENTRATION_LOW = 0.15
CONCENTRATION_HIGH = 0.50

# Correlation heatmap readability
MAX_HEATMAP_ANNOTATIONS = 12

# ---------------------------------------------------------------------------
# Uniformity screening
# ---------------------------------------------------------------------------

# Continuous variables that are statistically consistent with a uniform
# distribution can be synthetic/random features with limited analytical
# value. They are skipped from automated distribution generation.
UNIFORMITY_PVALUE_THRESHOLD = 0.05

# Avoid running the statistical test on extremely large datasets where
# the result can become overly sensitive to tiny deviations.
MAX_ROWS_FOR_UNIFORMITY_TEST = 50000

# Require enough distinct values before considering the uniformity test.
MIN_UNIFORMITY_UNIQUE_VALUES = 10


# Generic indicators for identifier/key columns.
# These are intentionally generic and are combined with high-cardinality
# and integer/sequential checks to avoid excluding legitimate measures.
IDENTIFIER_KEYWORDS = (
    "id",
    "identifier",
    "key",
)

IDENTIFIER_SUFFIXES = (
    "number",
    "no",
    "num",
)

# Generic semantic indicators for rate/ratio metrics.
# These are intentionally generic and not dataset-specific.
RATE_RATIO_KEYWORDS = (
    "rate",
    "ratio",
    "percentage",
    "percent",
    "proportion",
    "share",
    "margin",
    "conversion",
    "utilization",
    "utilisation",
    "growth",
    "change",
)


# ---------------------------------------------------------------------------
# Column selection
# ---------------------------------------------------------------------------

def _looks_like_identifier(
    series: pd.Series,
    column_name: str
) -> bool:
    """
    Detect likely identifier/key columns that should not be visualized.

    The check intentionally combines naming and statistical signals so that
    legitimate continuous numeric measures are not removed merely because
    they contain many unique values.
    """

    data = series.dropna()

    if data.empty:
        return False

    name = str(column_name).strip().lower()

    normalized = (
        name.replace("_", "")
        .replace("-", "")
        .replace(" ", "")
    )

    unique_ratio = (
        data.nunique(dropna=True)
        / len(data)
    )

    # Strong semantic identifier names.
    if any(
        keyword in normalized
        for keyword in IDENTIFIER_KEYWORDS
    ):
        return unique_ratio >= 0.80

    # Common identifier suffixes such as EmployeeNumber or CustomerNumber.
    if any(
        normalized.endswith(suffix)
        for suffix in IDENTIFIER_SUFFIXES
    ):
        if unique_ratio >= 0.80:
            return True

    # High-cardinality integer sequences are often surrogate/index keys.
    if (
        unique_ratio >= 0.95
        and
        _is_effectively_integer(data)
    ):
        sorted_values = np.sort(
            data.astype(float).unique()
        )

        if len(sorted_values) >= 3:
            differences = np.diff(sorted_values)

            if np.allclose(
                differences,
                differences[0]
            ):
                return True

    return False


def _select_columns(
    profile: dict,
    df: pd.DataFrame
) -> Tuple[List[str], List[str], List[str]]:
    """
    Select columns eligible for visualization.

    Eligible:
        Numeric Metric
        Category
        Date

    Ignored:
        Identifier
        Binary Flag
        Free Text
        Obvious numeric ID/key columns
    """

    numeric_columns: List[str] = []
    category_columns: List[str] = []
    date_columns: List[str] = []

    for column in profile.get("columns", []):

        profile_type = column.get("profile_type")
        unique_values = column.get("unique_values", 0)
        column_name = column.get("column")

        if not column_name:
            continue

        if profile_type == ProfileType.NUMERIC_METRIC:

            if column_name not in df.columns:
                continue

            if _looks_like_identifier(
                df[column_name],
                column_name
            ):
                continue

            numeric_columns.append(column_name)

        elif (
            profile_type == ProfileType.CATEGORY
            and 1 < unique_values <= MAX_CATEGORY_VALUES
        ):
            category_columns.append(column_name)

        elif profile_type == ProfileType.DATE:
            date_columns.append(column_name)

    return (
        numeric_columns,
        category_columns,
        date_columns
    )


def _remove_redundant_numeric_columns(
    df: pd.DataFrame,
    numeric_columns: List[str]
) -> List[str]:
    """
    Remove numeric columns carrying almost identical information.

    Keeps the first representative metric when two metrics have
    extremely high correlation.
    """

    if len(numeric_columns) <= 1:
        return numeric_columns

    correlation = (
        df[numeric_columns]
        .corr()
        .abs()
    )

    keep: List[str] = []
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
# Aggregation inference
# ---------------------------------------------------------------------------

def _is_effectively_integer(
    series: pd.Series
) -> bool:
    """Detect integer-like numeric columns."""

    series = series.dropna()

    if series.empty:
        return False

    if pd.api.types.is_integer_dtype(series):
        return True

    if not pd.api.types.is_float_dtype(series):
        return False

    return bool(
        (series % 1)
        .abs()
        .lt(INTEGER_TOLERANCE)
        .all()
    )


def _coefficient_of_variation(
    series: pd.Series
) -> Optional[float]:
    """Calculate coefficient of variation."""

    series = series.dropna()

    if series.empty:
        return None

    mean = series.mean()

    if abs(mean) < INTEGER_TOLERANCE:
        return None

    return float(
        series.std(ddof=0) / abs(mean)
    )


def _top_decile_concentration(
    series: pd.Series
) -> Optional[float]:
    """
    Estimate whether a small number of records dominate
    the total value.
    """

    series = series.dropna()

    if len(series) < 10:
        return None

    total = series.sum()

    if abs(total) < INTEGER_TOLERANCE:
        return None

    top_count = max(
        1,
        len(series) // 10
    )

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
    """Convert a value into a bounded aggregation vote."""

    if high == low:
        return vote_low

    position = (
        (value - low)
        / (high - low)
    )

    position = max(
        0,
        min(1, position)
    )

    return (
        vote_low
        + position * (vote_high - vote_low)
    )


def _looks_like_rate_or_ratio(
    series: pd.Series,
    column_name: str
) -> bool:
    """
    Detect generic rate, percentage, ratio, proportion, or share metrics.

    This prevents metrics representing relative quantities from being
    incorrectly summed across categories.
    """

    series = series.dropna()

    if series.empty:
        return False

    name = str(column_name).strip().lower()

    if any(
        keyword in name
        for keyword in RATE_RATIO_KEYWORDS
    ):
        return True

    minimum = series.min()
    maximum = series.max()

    # A continuous numeric metric bounded between 0 and 1 is often
    # a proportion, probability, or normalized rate.
    if (
        minimum >= 0
        and maximum <= 1
        and not _is_effectively_integer(series)
    ):
        return True

    return False


def _aggregation_score(
    series: pd.Series
) -> float:
    """
    Positive score:
        mean is more appropriate.

    Negative score:
        sum is more appropriate.

    This remains a statistical fallback. Semantic rate/ratio detection
    is handled separately by _infer_aggregation().
    """

    series = series.dropna()

    if series.empty:
        return -1

    score = 0.0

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


def _infer_aggregation(
    series: pd.Series,
    column_name: Optional[str] = None
) -> Tuple[str, str]:
    """
    Infer whether a metric should be aggregated by mean or sum.

    Semantic rate/ratio detection takes priority over the statistical
    fallback because rates and percentages should generally not be
    summed across groups.

    Otherwise, statistical characteristics determine whether mean or
    sum is more appropriate.
    """

    if column_name is not None:
        if _looks_like_rate_or_ratio(
            series,
            column_name
        ):
            return "mean", "Average"

    if _aggregation_score(series) > 0:
        return "mean", "Average"

    return "sum", "Total"


# ---------------------------------------------------------------------------
# Effect size
# ---------------------------------------------------------------------------

def _eta_squared(
    df: pd.DataFrame,
    category_col: str,
    metric_col: str
) -> Optional[float]:
    """
    Estimate how much variation in a numeric metric is associated
    with a categorical grouping.
    """

    subset = (
        df[[category_col, metric_col]]
        .dropna()
    )

    if subset.empty:
        return None

    group_sizes = (
        subset
        .groupby(category_col)[metric_col]
        .size()
    )

    valid_groups = group_sizes[
        group_sizes >= 2
    ].index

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
        sizes
        * (means - overall_mean) ** 2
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


# ---------------------------------------------------------------------------
# Leakage detection
# ---------------------------------------------------------------------------

def _looks_derived_from_metric(
    df: pd.DataFrame,
    category_col: str,
    metric_col: str
) -> bool:
    """
    Detect category columns that appear to be created directly
    from ranges of a numeric metric.
    """

    subset = (
        df[[category_col, metric_col]]
        .dropna()
    )

    if subset.empty:
        return False

    ranges = (
        subset
        .groupby(category_col)[metric_col]
        .agg(["min", "max"])
        .sort_values("min")
    )

    if len(ranges) < 2:
        return False

    comparisons = len(ranges) - 1

    if comparisons <= 0:
        return False

    non_overlapping = 0

    for index in range(comparisons):

        current_max = ranges["max"].iloc[index]
        next_min = ranges["min"].iloc[index + 1]

        if next_min >= current_max:
            non_overlapping += 1

    ratio = (
        non_overlapping
        / comparisons
    )

    return ratio >= NON_OVERLAP_RATIO_FOR_LEAKAGE


def _rank_category_metric_pairs(
    df: pd.DataFrame,
    category_columns: List[str],
    numeric_columns: List[str]
) -> List[Tuple[float, str, str]]:
    """Rank category/metric relationships by effect size."""

    candidates: List[
        Tuple[float, str, str]
    ] = []

    for category in category_columns[
        :MAX_CATEGORY_CANDIDATES
    ]:

        for metric in numeric_columns[
            :MAX_METRIC_CANDIDATES
        ]:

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
        key=lambda item: item[0],
        reverse=True
    )

    return candidates


# ---------------------------------------------------------------------------
# Uniformity screening
# ---------------------------------------------------------------------------

def _is_uniform_distribution(
    data: pd.Series
) -> bool:
    """
    Detect continuous variables that are statistically consistent
    with a uniform distribution.

    A uniformity test is used only as a screening signal. It is not
    intended to prove that a feature is synthetic. The purpose is to
    avoid spending automated visualization space on variables whose
    distribution contains little useful structure.
    """

    data = data.dropna()

    if len(data) < 20:
        return False

    if data.nunique() < MIN_UNIFORMITY_UNIQUE_VALUES:
        return False

    if not pd.api.types.is_numeric_dtype(data):
        return False

    # scipy is intentionally imported locally so the rest of the
    # visualization engine remains usable when scipy is unavailable.
    try:
        from scipy.stats import kstest

    except ImportError:
        return False

    if len(data) > MAX_ROWS_FOR_UNIFORMITY_TEST:
        data = data.sample(
            MAX_ROWS_FOR_UNIFORMITY_TEST,
            random_state=42
        )

    minimum = float(data.min())
    maximum = float(data.max())

    if not np.isfinite(minimum) or not np.isfinite(maximum):
        return False

    if maximum <= minimum:
        return False

    standardized = (
        (data.astype(float) - minimum)
        / (maximum - minimum)
    )

    try:
        _, p_value = kstest(
            standardized,
            "uniform"
        )

    except Exception:
        return False

    return bool(
        p_value > UNIFORMITY_PVALUE_THRESHOLD
    )


# ---------------------------------------------------------------------------
# Numeric distribution charts
# ---------------------------------------------------------------------------

def _outlier_ratio(
    data: pd.Series
) -> float:
    """Calculate the proportion of Tukey-fence outliers."""

    data = data.dropna()

    if data.empty:
        return 0.0

    q1 = data.quantile(0.25)
    q3 = data.quantile(0.75)

    iqr = q3 - q1

    if iqr <= 0:
        return 0.0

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
) -> Tuple[str, plt.Figure]:
    """Create a count chart for low-cardinality numeric data."""

    counts = (
        data
        .value_counts()
        .sort_index()
    )

    fig, ax = plt.subplots(
        figsize=(8, 5)
    )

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
    ax.set_ylabel("Number of Records")

    _apply_clean_style(ax)

    plt.tight_layout()

    title = f"Distribution: {label}"

    plt.close(fig)

    return title, fig


def _histogram_chart(
    data: pd.Series,
    label: str,
    outlier_ratio: float,
    skewness: Optional[float] = None
) -> Tuple[str, plt.Figure]:
    """
    Create a numeric distribution histogram.

    Severe positive skew:
        Uses a logarithmic x-axis AND logarithmically spaced bins.

    Severe skew with zero/negative values:
        Uses a percentile-trimmed histogram.
    """

    data = data.dropna()

    if data.empty:
        raise ValueError(
            "Cannot create a histogram from empty data."
        )

    absolute_skew = (
        abs(float(skewness))
        if skewness is not None
        and pd.notna(skewness)
        else 0.0
    )

    use_log_scale = (
        absolute_skew >= SEVERE_SKEW_THRESHOLD
        and data.min() > 0
    )

    use_trimmed_view = (
        not use_log_scale
        and (
            outlier_ratio > OUTLIER_RATIO_FOR_TRIM
            or absolute_skew >= SEVERE_SKEW_THRESHOLD
        )
    )

    plot_data = data

    if use_log_scale:

        label_title = (
            f"Distribution of {label} "
            "(log scale)"
        )

    elif use_trimmed_view:

        low, high = data.quantile(
            [0.01, 0.99]
        )

        plot_data = data[
            (data >= low)
            & (data <= high)
        ]

        label_title = (
            f"Distribution of {label} "
            "(1st-99th percentile)"
        )

    else:

        label_title = (
            f"Distribution of {label}"
        )

    if use_log_scale:

        positive_data = plot_data[
            plot_data > 0
        ]

        if positive_data.empty:
            return _histogram_chart(
                data,
                label,
                outlier_ratio,
                skewness=0.0
            )

        minimum = positive_data.min()
        maximum = positive_data.max()

        if minimum == maximum:

            bins = 8

        else:

            bin_count = min(
                30,
                max(
                    10,
                    int(
                        np.sqrt(
                            positive_data.nunique()
                        )
                    )
                )
            )

            bins = np.logspace(
                np.log10(minimum),
                np.log10(maximum),
                num=bin_count + 1
            )

    else:

        bins = min(
            30,
            max(
                8,
                int(plot_data.nunique() ** 0.5)
            )
        )

    fig, ax = plt.subplots(
        figsize=(8, 5)
    )

    ax.hist(
        plot_data,
        bins=bins,
        color=CHART_COLOR,
        edgecolor="white"
    )

    if use_log_scale:
        ax.set_xscale("log")

    ax.set_title(
        _truncate(label_title)
    )

    ax.set_xlabel(label)
    ax.set_ylabel("Number of Records")

    _apply_clean_style(ax)

    plt.tight_layout()

    plt.close(fig)

    return (
        f"Distribution: {label}",
        fig
    )


def _boxplot_chart(
    data: pd.Series,
    label: str
) -> Tuple[str, plt.Figure]:
    """
    Create a boxplot for moderate-sized, non-severely-skewed data.

    Outlier markers use transparency to reduce visual clutter when
    many observations overlap.
    """

    fig, ax = plt.subplots(
        figsize=(5, 5)
    )

    ax.boxplot(
        data,
        flierprops={
            "marker": "o",
            "markersize": 4,
            "markerfacecolor": CHART_COLOR,
            "markeredgecolor": CHART_COLOR,
            "alpha": 0.4,
        }
    )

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
    """
    Generate a limited number of useful numeric distributions.

    Distribution selection considers:
    - cardinality
    - outlier ratio
    - skewness
    - dataset size
    - whether the values are low-cardinality integers
    - whether the feature is statistically uniform
    """

    charts: ChartList = []

    ranked = sorted(
        numeric_columns,
        key=lambda column:
            df[column]
            .dropna()
            .nunique(),
        reverse=True
    )

    for column in ranked:

        data = df[column].dropna()

        if data.empty:
            continue

        if data.nunique() < 2:
            continue

        # Skip continuous variables that provide little distributional
        # structure. Low-cardinality integer variables are intentionally
        # handled before this check.
        if not (
            _is_effectively_integer(data)
            and
            data.nunique()
            <= LOW_CARDINALITY_NUMERIC_THRESHOLD
        ):

            if _is_uniform_distribution(data):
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

            skewness = data.skew()

            severe_skew = (
                pd.notna(skewness)
                and abs(float(skewness))
                >= SEVERE_SKEW_THRESHOLD
            )

            if (
                ratio > OUTLIER_RATIO_FOR_BOXPLOT
                and
                len(data) < MAX_ROWS_FOR_BOXPLOT
                and
                not severe_skew
            ):

                charts.append(
                    _boxplot_chart(
                        data,
                        label
                    )
                )

            else:

                charts.append(
                    _histogram_chart(
                        data,
                        label,
                        ratio,
                        skewness
                    )
                )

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
    """Generate the strongest category/metric comparisons."""

    charts: ChartList = []

    ranked_pairs = _rank_category_metric_pairs(
        df,
        category_columns,
        numeric_columns
    )

    used_categories = set()
    used_metrics = set()

    for _, category, metric in ranked_pairs:

        if category in used_categories:
            continue

        if metric in used_metrics:
            continue

        aggregation, verb = _infer_aggregation(
            df[metric],
            metric
        )

        grouped = (
            df
            .groupby(category)[metric]
            .agg(aggregation)
            .dropna()
            .sort_values(
                ascending=False
            )
            .head(MAX_BAR_CATEGORIES)
        )

        if len(grouped) < 2:
            continue

        category_label = _format_label(
            category
        )

        metric_label = _format_label(
            metric
        )

        display_metric = _with_agg_verb(
            verb,
            metric_label
        )

        fig, ax = plt.subplots(
            figsize=(8, 5)
        )

        bars = ax.bar(
            grouped.index.astype(str),
            grouped.values,
            color=CHART_COLOR
        )

        ax.set_title(
            _truncate(
                f"{display_metric} by {category_label}"
            )
        )

        ax.set_xlabel(category_label)
        ax.set_ylabel(display_metric)

        plt.setp(
            ax.get_xticklabels(),
            rotation=45,
            ha="right"
        )

        # -----------------------------------------------------------
        # Direct numerical labels
        #
        # Labels are placed above each bar so viewers can read the
        # actual aggregated value without estimating from the axis.
        # -----------------------------------------------------------

        ax.bar_label(
            bars,
            fmt=lambda value: (
                f"{value:,.2f}"
                if not float(value).is_integer()
                else f"{value:,.0f}"
            ),
            padding=3,
            fontsize=9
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

        used_categories.add(category)
        used_metrics.add(metric)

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
    Rank metrics for time-series analysis.

    Sum-oriented metrics are preferred before mean-oriented metrics.
    Rate/ratio metrics are therefore naturally placed in the mean group.
    """

    sum_metrics: List[str] = []
    mean_metrics: List[str] = []

    for column in numeric_columns:

        aggregation, _ = _infer_aggregation(
            df[column],
            column
        )

        if aggregation == "sum":
            sum_metrics.append(column)

        else:
            mean_metrics.append(column)

    return sum_metrics + mean_metrics


def _build_monthly_trend(
    df: pd.DataFrame,
    date_column: str,
    metric: str
) -> Optional[Tuple[pd.Series, str]]:
    """
    Build a monthly aggregated metric trend.

    Returns both the trend and the actual aggregation verb so the
    visualization layer never has to guess whether the values are
    totals or averages after aggregation has already happened.
    """

    dates = pd.to_datetime(
        df[date_column],
        errors="coerce"
    )

    if dates.notna().sum() < 2:
        return None

    aggregation, verb = _infer_aggregation(
        df[metric],
        metric
    )

    month_values = (
        dates
        .dt
        .to_period("M")
        .astype(str)
    )

    trend = (
        pd.DataFrame(
            {
                "_month": month_values,
                metric: df[metric]
            }
        )
        .dropna()
        .groupby("_month")[metric]
        .agg(aggregation)
    )

    if len(trend) < 2:
        return None

    if trend.max() == trend.min():
        return None

    return trend, verb


def _set_data_driven_ylim(
    ax: plt.Axes,
    values: pd.Series
) -> None:
    """
    Apply a robust data-driven y-axis range.

    The limits always contain the actual data. A small padding is added
    so the line does not touch or clip against the plot boundary.

    Zero is included whenever the data contains both positive and
    negative values.
    """

    values = pd.Series(values).dropna()

    if values.empty:
        return

    minimum = float(values.min())
    maximum = float(values.max())

    if not np.isfinite(minimum) or not np.isfinite(maximum):
        return

    if np.isclose(minimum, maximum):
        padding = max(
            abs(minimum) * 0.10,
            1.0
        )

        ax.set_ylim(
            minimum - padding,
            maximum + padding
        )

        return

    span = maximum - minimum

    padding = span * 0.05

    lower = minimum - padding
    upper = maximum + padding

    # Keep zero visible when the metric crosses zero.
    if minimum < 0 < maximum:
        lower = min(
            lower,
            0
        )

        upper = max(
            upper,
            0
        )

    ax.set_ylim(
        lower,
        upper
    )


def _align_dual_axis_zero(
    ax1: plt.Axes,
    ax2: plt.Axes
) -> None:
    """
    Align the zero position of two y-axes mathematically.

    The two axes may have very different numeric ranges, but zero should
    appear at the exact same vertical position whenever both axes contain
    zero. This is especially important for comparisons such as Sales vs
    Profit where the secondary metric may contain negative values.
    """

    y1_min, y1_max = ax1.get_ylim()
    y2_min, y2_max = ax2.get_ylim()

    # Zero alignment is only meaningful when both axes contain zero.
    if not (
        y1_min < 0 < y1_max
        and
        y2_min < 0 < y2_max
    ):
        return

    span1 = y1_max - y1_min
    span2 = y2_max - y2_min

    if span1 <= 0 or span2 <= 0:
        return

    # Fraction of the axis height occupied below zero.
    zero_fraction_1 = -y1_min / span1
    zero_fraction_2 = -y2_min / span2

    # Use a common zero position that preserves both data ranges as much
    # as possible. The larger fraction requires more space below zero.
    target_fraction = max(
        zero_fraction_1,
        zero_fraction_2
    )

    # ---------------------------------------------------------------
    # Adjust primary axis
    # ---------------------------------------------------------------

    if zero_fraction_1 < target_fraction:

        new_min = y1_min

        new_max = (
            -new_min * (1 - target_fraction)
            / target_fraction
        )

        ax1.set_ylim(
            new_min,
            new_max
        )

    # ---------------------------------------------------------------
    # Adjust secondary axis
    # ---------------------------------------------------------------

    if zero_fraction_2 < target_fraction:

        new_min = y2_min

        new_max = (
            -new_min * (1 - target_fraction)
            / target_fraction
        )

        ax2.set_ylim(
            new_min,
            new_max
        )

    # ---------------------------------------------------------------
    # Recalculate after the first adjustment.
    #
    # Floating-point rounding can leave the two positions microscopically
    # different, so explicitly derive both axes from the same target
    # fraction one final time.
    # ---------------------------------------------------------------

    y1_min, y1_max = ax1.get_ylim()
    y2_min, y2_max = ax2.get_ylim()

    if (
        y1_min < 0 < y1_max
        and
        y2_min < 0 < y2_max
    ):

        span1 = y1_max - y1_min
        span2 = y2_max - y2_min

        if span1 > 0 and span2 > 0:

            zero_fraction_1 = -y1_min / span1
            zero_fraction_2 = -y2_min / span2

            final_target = max(
                zero_fraction_1,
                zero_fraction_2
            )

            if zero_fraction_1 < final_target:

                new_max = (
                    -y1_min
                    * (1 - final_target)
                    / final_target
                )

                ax1.set_ylim(
                    y1_min,
                    new_max
                )

            if zero_fraction_2 < final_target:

                new_max = (
                    -y2_min
                    * (1 - final_target)
                    / final_target
                )

                ax2.set_ylim(
                    y2_min,
                    new_max
                )


def _dual_axis_trend_chart(
    primary_trend: pd.Series,
    secondary_trend: pd.Series,
    primary_metric: str,
    secondary_metric: str,
    date_label: str,
    primary_verb: str,
    secondary_verb: str
) -> Tuple[str, plt.Figure]:
    """
    Create a dual-axis time-series chart comparing two metrics.

    Aggregation labels are passed from the actual aggregation step
    instead of being inferred again from already-aggregated values.

    Y-axis limits are calculated from the actual aggregated series,
    preventing large monthly totals from being clipped.
    """

    primary_label = _format_label(
        primary_metric
    )

    secondary_label = _format_label(
        secondary_metric
    )

    primary_display = _with_agg_verb(
        primary_verb,
        primary_label
    )

    secondary_display = _with_agg_verb(
        secondary_verb,
        secondary_label
    )

    combined = pd.concat(
        [
            primary_trend.rename("_primary"),
            secondary_trend.rename("_secondary")
        ],
        axis=1
    ).dropna()

    if len(combined) < 2:
        raise ValueError(
            "Not enough overlapping observations for dual-axis trend."
        )

    fig, ax1 = plt.subplots(
        figsize=(9, 5)
    )

    ax2 = ax1.twinx()

    ax1.plot(
        combined.index,
        combined["_primary"],
        color=CHART_COLOR,
        marker="o",
        linewidth=2,
        label=primary_display
    )

    ax2.plot(
        combined.index,
        combined["_secondary"],
        color=AXIS_COLOR,
        marker="o",
        linewidth=2,
        linestyle="--",
        label=secondary_display
    )

    ax1.set_title(
        _truncate(
            f"{primary_display} vs {secondary_display} Over Time"
        )
    )

    ax1.set_xlabel(date_label)

    ax1.set_ylabel(
        primary_display
    )

    ax2.set_ylabel(
        secondary_display
    )

    plt.setp(
        ax1.get_xticklabels(),
        rotation=45,
        ha="right"
    )

    _apply_clean_style(ax1)

    ax2.spines["top"].set_visible(False)
    ax2.tick_params(
        colors=AXIS_COLOR,
        labelsize=9
    )

    ax2.yaxis.label.set_color(
        AXIS_COLOR
    )

    # ------------------------------------------------------------------
    # Critical fix:
    # Explicitly calculate y-limits from the actual plotted data.
    # This prevents large monthly aggregates from being clipped.
    # ------------------------------------------------------------------

    _set_data_driven_ylim(
        ax1,
        combined["_primary"]
    )

    _set_data_driven_ylim(
        ax2,
        combined["_secondary"]
    )

    # ------------------------------------------------------------------
    # Synchronize zero baselines after both axes have valid,
    # data-driven limits.
    # ------------------------------------------------------------------

    _align_dual_axis_zero(
        ax1,
        ax2
    )

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()

    ax1.legend(
        lines1 + lines2,
        labels1 + labels2,
        loc="best",
        frameon=False
    )

    plt.tight_layout()

    plt.close(fig)

    return (
        f"Trend: {primary_label} vs {secondary_label}",
        fig
    )


def _single_trend_chart(
    trend: pd.Series,
    metric: str,
    date_label: str,
    aggregation_verb: str
) -> Tuple[str, plt.Figure]:
    """Create a single-metric fallback trend chart."""

    metric_label = _format_label(
        metric
    )

    display_metric = _with_agg_verb(
        aggregation_verb,
        metric_label
    )

    fig, ax = plt.subplots(
        figsize=(8, 5)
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
            f"{display_metric} Over Time"
        )
    )

    ax.set_xlabel(date_label)
    ax.set_ylabel(display_metric)

    plt.setp(
        ax.get_xticklabels(),
        rotation=45,
        ha="right"
    )

    _apply_clean_style(ax)

    # Data-driven scaling for single-metric trends as well.
    _set_data_driven_ylim(
        ax,
        trend
    )

    plt.tight_layout()

    plt.close(fig)

    return (
        f"Trend: {metric_label}",
        fig
    )


def _time_trend_charts(
    df: pd.DataFrame,
    date_columns: List[str],
    numeric_columns: List[str]
) -> ChartList:
    """
    Generate useful monthly trend charts.

    When two strong metrics are available, they are combined into one
    dual-axis chart so users can compare their movement over time.
    """

    charts: ChartList = []

    ranked_metrics = _rank_trend_metrics(
        df,
        numeric_columns
    )

    trend_metrics = ranked_metrics[
        :MAX_METRICS_PER_DATE
    ]

    for date_column in date_columns[
        :MAX_DATE_COLUMNS
    ]:

        if not trend_metrics:
            continue

        date_label = _format_label(
            date_column
        )

        trends = []

        for metric in trend_metrics:

            result = _build_monthly_trend(
                df,
                date_column,
                metric
            )

            if result is not None:

                trend, aggregation_verb = result

                trends.append(
                    (
                        metric,
                        trend,
                        aggregation_verb
                    )
                )

        if len(trends) >= 2:

            (
                primary_metric,
                primary_trend,
                primary_verb
            ) = trends[0]

            (
                secondary_metric,
                secondary_trend,
                secondary_verb
            ) = trends[1]

            try:

                charts.append(
                    _dual_axis_trend_chart(
                        primary_trend,
                        secondary_trend,
                        primary_metric,
                        secondary_metric,
                        date_label,
                        primary_verb,
                        secondary_verb
                    )
                )

            except ValueError:
                continue

        elif len(trends) == 1:

            metric, trend, aggregation_verb = trends[0]

            charts.append(
                _single_trend_chart(
                    trend,
                    metric,
                    date_label,
                    aggregation_verb
                )
            )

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
    """
    Create a correlation heatmap when enough useful metrics exist.

    Numeric annotations are shown only for reasonably sized matrices.

    The colorbar range is dynamically based on the actual correlation
    values while always preserving zero as the neutral midpoint.
    This improves contrast when a dataset contains mostly positive
    correlations and very few negative ones.
    """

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

    if correlation.empty:
        return None

    labels = [
        _format_label(column)
        for column in usable_columns
    ]

    size = len(usable_columns)

    # ------------------------------------------------------------------
    # Dynamic colorbar bounds.
    #
    # The diagonal contains +1.0 by definition, so it is not useful for
    # determining the lower bound. We use the actual off-diagonal
    # correlations when possible.
    # ------------------------------------------------------------------

    if size > 1:

        mask = ~np.eye(
            size,
            dtype=bool
        )

        off_diagonal = correlation.values[
            mask
        ]

        off_diagonal = off_diagonal[
            np.isfinite(off_diagonal)
        ]

    else:
        off_diagonal = np.array([])

    if off_diagonal.size > 0:

        actual_min = float(
            np.min(off_diagonal)
        )

        actual_max = float(
            np.max(off_diagonal)
        )

    else:

        actual_min = float(
            correlation.min().min()
        )

        actual_max = float(
            correlation.max().max()
        )

    # Always include zero so the color interpretation remains intuitive.
    actual_min = min(
        actual_min,
        0.0
    )

    actual_max = max(
        actual_max,
        0.0
    )

    # Keep the diagonal's +1.0 represented by the heatmap even though it
    # is excluded from the data-driven off-diagonal range.
    actual_max = max(
        actual_max,
        1.0
    )

    # Add a small margin to the negative side only when necessary.
    # This avoids collapsing weak negative correlations against zero.
    if actual_min < 0:
        negative_span = abs(actual_min)

        actual_min = (
            -max(
                negative_span,
                0.05
            )
        )

    # Ensure a valid range even for unusual/degenerate matrices.
    if actual_max <= actual_min:
        actual_min = -1.0
        actual_max = 1.0

    fig, ax = plt.subplots(
        figsize=(
            max(6, size * 0.9),
            max(5, size * 0.8)
        )
    )

    image = ax.imshow(
        correlation,
        cmap="RdBu_r",
        vmin=actual_min,
        vmax=actual_max
    )

    fig.colorbar(
        image,
        ax=ax,
        label="Correlation"
    )

    # Avoid unreadable annotation grids for large matrices.
    if size <= MAX_HEATMAP_ANNOTATIONS:

        for row in range(size):

            for column in range(size):

                value = correlation.iloc[
                    row,
                    column
                ]

                ax.text(
                    column,
                    row,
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

def generate_charts(
    df: pd.DataFrame
) -> ChartList:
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
        List of:
            (chart title, matplotlib figure)
    """

    if df is None or df.empty:
        return []

    profile = profile_dataset(df)

    (
        numeric_columns,
        category_columns,
        date_columns
    ) = _select_columns(
        profile,
        df
    )

    numeric_columns = (
        _remove_redundant_numeric_columns(
            df,
            numeric_columns
        )
    )

    charts: ChartList = []

    # ---------------------------------------------------------------
    # 1. Numeric distributions
    # ---------------------------------------------------------------

    charts.extend(
        _numeric_distribution_charts(
            df,
            numeric_columns
        )
    )

    # ---------------------------------------------------------------
    # 2. Category comparisons
    # ---------------------------------------------------------------

    charts.extend(
        _category_metric_charts(
            df,
            category_columns,
            numeric_columns
        )
    )

    # ---------------------------------------------------------------
    # 3. Time trends
    # ---------------------------------------------------------------

    charts.extend(
        _time_trend_charts(
            df,
            date_columns,
            numeric_columns
        )
    )

    # ---------------------------------------------------------------
    # 4. Correlation heatmap
    # ---------------------------------------------------------------

    heatmap = _correlation_heatmap(
        df,
        numeric_columns
    )

    if heatmap is not None:
        charts.append(heatmap)

    return charts[:MAX_CHARTS]