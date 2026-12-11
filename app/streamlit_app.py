import streamlit as st
import pandas as pd
import html
from pathlib import Path

from data_processing import clean_data
from data_validation import validate_data
from data_quality import assess_data_quality
from statistics_engine import calculate_statistics
from visualization_engine import generate_charts
from insights_engine import generate_insights
from data_profiler import profile_dataset
from business_metrics import compute_business_metrics
from relationship_engine import discover_relationships
from recommendation_engine import generate_recommendations
from outcome_detector import detect_outcome
from outcome_insights import generate_outcome_insights

from theme import inject_custom_css

from ui_components import (
    section_header,
    kpi_row,
    executive_summary,
    styled_stats_table,
    chart_container,
)

from export_utils import build_html_report


# ---------------------------------------------------
# Page configuration
# ---------------------------------------------------

st.set_page_config(
    page_title="StatGlimpse",
    page_icon="📊",
    layout="wide"
)

inject_custom_css()


# ---------------------------------------------------
# Helper function
# Convert statistics dictionary to dataframe
# ---------------------------------------------------

def statistics_to_dataframe(statistics):

    rows = []

    for column, values in statistics.items():

        row = {
            "Column": column,
            "Count": values["count"],
            "Mean": values["mean"],
            "Median": values["median"],
            "Minimum": values["minimum"],
            "Maximum": values["maximum"],
            "Standard Deviation": values["standard_deviation"],
        }

        rows.append(row)

    return pd.DataFrame(rows)


# ---------------------------------------------------
# Helper function
# Select meaningful statistics for executive summary
# ---------------------------------------------------

def get_meaningful_statistics(
    statistics,
    profile
):
    """
    Select numeric statistics that are meaningful enough
    for the Executive Summary.

    Constant fields and fields that the profiler does not
    consider analysis candidates remain available in the
    Statistics tab but are excluded from Key Statistics.
    """

    if not isinstance(
        statistics,
        dict
    ):
        return []

    profile_columns = profile.get(
        "columns",
        []
    )

    profile_lookup = {}

    for item in profile_columns:

        if isinstance(
            item,
            dict
        ):

            column = item.get(
                "column"
            )

            if column is not None:
                profile_lookup[column] = item

    meaningful = []

    for column, values in statistics.items():

        if not isinstance(
            values,
            dict
        ):
            continue

        metadata = profile_lookup.get(
            column,
            {}
        )

        # -----------------------------------------------------------
        # Exclude fields explicitly marked as non-analysis
        # candidates.
        # -----------------------------------------------------------

        if metadata.get(
            "is_analysis_candidate"
        ) is False:
            continue

        minimum = values.get(
            "minimum"
        )

        maximum = values.get(
            "maximum"
        )

        # -----------------------------------------------------------
        # Exclude constant variables.
        # -----------------------------------------------------------

        if (
            minimum is not None
            and maximum is not None
        ):

            try:

                if float(
                    minimum
                ) == float(
                    maximum
                ):
                    continue

            except (
                TypeError,
                ValueError
            ):
                continue

        meaningful.append(
            (
                column,
                values
            )
        )

    return meaningful


# ---------------------------------------------------
# Sidebar
# ---------------------------------------------------

def _select_sample_dataset():
    st.session_state["dataset_source"] = "sample"


def _select_uploaded_dataset():
    st.session_state["dataset_source"] = "upload"


with st.sidebar:

    st.markdown(
        "## 📊 StatGlimpse"
    )

    st.write(
        "Get a quick first look at your CSV datasets with "
        "automated data quality checks, statistics, "
        "visualizations, and insights."
    )

    uploaded_file = st.file_uploader(
        "Upload CSV file",
        type=["csv"],
        key="uploaded_csv",
        on_change=_select_uploaded_dataset
    )

    st.button(
        "Try a sample dataset",
        on_click=_select_sample_dataset,
        width="stretch"
    )

    if (
        st.session_state.get("dataset_source") == "sample"
        and uploaded_file is not None
    ):
        st.button(
            "Use uploaded CSV",
            on_click=_select_uploaded_dataset,
            width="stretch"
        )

dataset_source = st.session_state.get(
    "dataset_source",
    "upload"
)
using_sample_dataset = dataset_source == "sample"


# ---------------------------------------------------
# Home screen
# ---------------------------------------------------

if not using_sample_dataset and uploaded_file is None:

    st.title(
        "StatGlimpse"
    )

    st.caption(
        "Your first glimpse into any dataset."
    )

    st.write(
        """
        Upload a CSV dataset to quickly understand what's inside:

        - Data quality assessment
        - Statistical summaries
        - Automated visualizations
        - Key data insights
        - Business metrics
        - Exportable reports
        """
    )

    st.stop()


# ---------------------------------------------------
# Load dataset
# ---------------------------------------------------

if using_sample_dataset:

    dataset_name = "sample_community_program.csv"
    sample_path = (
        Path(__file__).resolve().parent.parent
        / "data"
        / dataset_name
    )

    df = pd.read_csv(
        sample_path,
        sep=None,
        engine="python",
        encoding="utf-8"
    )

else:

    dataset_name = uploaded_file.name

    try:

        df = pd.read_csv(
            uploaded_file,
            sep=None,
            engine="python",
            encoding="utf-8"
        )

    except UnicodeDecodeError:

        uploaded_file.seek(0)

        df = pd.read_csv(
            uploaded_file,
            sep=None,
            engine="python",
            encoding="latin-1"
        )


# ---------------------------------------------------
# Pipeline execution
# ---------------------------------------------------

cleaned_df = clean_data(
    df
)


# ---------------------------------------------------
# Semantic profiling
# ---------------------------------------------------

profile = profile_dataset(
    cleaned_df
)


# ---------------------------------------------------
# Statistical analysis
# ---------------------------------------------------

statistics = calculate_statistics(
    cleaned_df,
    profile
)


# ---------------------------------------------------
# Business metrics
# ---------------------------------------------------

business_metrics = compute_business_metrics(
    cleaned_df,
    profile
)


# ---------------------------------------------------
# Outcome detection
# ---------------------------------------------------

outcome_result = detect_outcome(
    cleaned_df,
    profile
)


# ---------------------------------------------------
# Relationship discovery
#
# This adds relationships that are not covered by the
# existing business-metrics engine, such as:
#
#     Age Group → Condition
#     Department → Status
#     Product → Customer Segment
#
# The relationship engine returns structured candidates.
# The Insights Engine decides which ones deserve space
# in the executive summary.
# ---------------------------------------------------

relationship_result = discover_relationships(
    cleaned_df,
    profile
)


# ---------------------------------------------------
# Insight generation
# ---------------------------------------------------

insights = generate_insights(
    business_metrics,
    outcome_result,
    relationship_result
)


# ---------------------------------------------------
# Outcome-specific analysis
# ---------------------------------------------------

outcome_insights = generate_outcome_insights(
    cleaned_df,
    outcome_result,
    profile
)


# ---------------------------------------------------
# Recommendations
# ---------------------------------------------------

recommendations = generate_recommendations(
    profile,
    business_metrics,
    insights,
    outcome_result
)


# ---------------------------------------------------
# Validation
# ---------------------------------------------------

validation_report = validate_data(
    cleaned_df
)


# ---------------------------------------------------
# Data quality
# ---------------------------------------------------

quality_report = assess_data_quality(
    validation_report
)


# ---------------------------------------------------
# Visualizations
# ---------------------------------------------------

charts = generate_charts(
    cleaned_df
)


# ---------------------------------------------------
# Prepare display objects
# ---------------------------------------------------

stats_df = statistics_to_dataframe(
    statistics
)


missing_values = sum(
    validation_report[
        "missing_values"
    ].values()
)


meaningful_statistics = (
    get_meaningful_statistics(
        statistics,
        profile
    )
)


# ---------------------------------------------------
# Header
# ---------------------------------------------------

st.markdown(
    f"""
    <header class="report-masthead">
        <div class="masthead-brand">
            <span class="masthead-index">SG / FIELD NOTES 01</span>
            <h1>StatGlimpse</h1>
            <p>DATA BRIEF</p>
        </div>
        <div class="masthead-dataset">
            <span class="masthead-label">ACTIVE DATASET</span>
            <strong>{html.escape(dataset_name)}</strong>
            <small>{cleaned_df.shape[0]:,} RECORDS <i>·</i> {cleaned_df.shape[1]:,} FIELDS</small>
        </div>
    </header>
    """,
    unsafe_allow_html=True
)


# ---------------------------------------------------
# KPI Cards
# ---------------------------------------------------

section_header(
    "Dataset Overview"
)


quality_column, metrics_column = st.columns(
    [1, 2.15],
    gap="medium"
)

with quality_column:

    has_quality_warnings = any(
        check["status"] != "Passed"
        for check in quality_report["checks"]
    )
    score_tone = "review" if has_quality_warnings else "excellent"
    score_label = (
        "Review recommended"
        if has_quality_warnings
        else quality_report["rating"]
    )

    st.markdown(
        f"""
        <div class="quality-feature {score_tone}">
            <div class="quality-feature-top">
                <span>QUALITY INDEX</span>
                <span class="quality-feature-mark">●</span>
            </div>
            <div class="quality-feature-score">
                <strong>{quality_report['quality_score']}</strong>
                <span>/ 100</span>
            </div>
            <div class="quality-feature-rating">
                {html.escape(score_label)}
            </div>
            <div class="quality-feature-rule"></div>
            <small>Overall result from detected checks</small>
        </div>
        """,
        unsafe_allow_html=True
    )

with metrics_column:

    kpi_row(
        [
            {
                "label": "Rows",
                "value": f"{cleaned_df.shape[0]:,}"
            },
            {
                "label": "Columns",
                "value": f"{cleaned_df.shape[1]:,}"
            }
        ]
    )

    kpi_row(
        [
            {
                "label": "Missing Values",
                "value": f"{missing_values:,}",
                "status":
                    "warning"
                    if missing_values > 0
                    else "normal"
            },
            {
                "label": "Duplicate Rows",
                "value": f"{validation_report['duplicate_rows']:,}",
                "status":
                    "warning"
                    if validation_report["duplicate_rows"] > 0
                    else "normal"
            }
        ]
    )


# ---------------------------------------------------
# Tabs
# ---------------------------------------------------

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    [
        "Executive Summary",
        "Data Quality",
        "Statistics",
        "Visualizations",
        "Export Report"
    ]
)


# ---------------------------------------------------
# Executive Summary
# ---------------------------------------------------

with tab1:

    section_header(
        "Executive Summary"
    )

    date_coverage = ""
    date_columns = [
        column.get("column")
        for column in profile.get("columns", [])
        if column.get("profile_type") == "Date"
        and column.get("column") in cleaned_df.columns
    ]

    for date_column in date_columns:
        date_values = pd.to_datetime(
            cleaned_df[date_column],
            errors="coerce"
        ).dropna()

        if date_values.empty:
            continue

        first_date = date_values.min()
        last_date = date_values.max()
        first_label = first_date.strftime("%b %d, %Y").replace(" 0", " ")
        last_label = last_date.strftime("%b %d, %Y").replace(" 0", " ")

        if first_date == last_date:
            date_coverage = f" {date_column} is dated {first_label}."
        else:
            date_coverage = (
                f" {date_column} spans {first_label} to {last_label}."
            )
        break

    if not date_coverage:
        period_columns = [
            column
            for column in cleaned_df.columns
            if any(
                token in str(column).casefold()
                for token in ("fiscal year", "calendar year", "year", "period")
            )
        ]

        for period_column in period_columns:
            period_values = cleaned_df[period_column].dropna().astype(str)
            extracted_periods = period_values.str.extract(
                r"(?i)^\s*(FY\s*)?(\d{2,4})\s*$"
            )
            valid_periods = extracted_periods.dropna(subset=[1])

            if valid_periods.empty:
                continue

            years = valid_periods[1].astype(int).where(
                valid_periods[1].astype(int) >= 100,
                valid_periods[1].astype(int) + 2000,
            )
            first_year = int(years.min())
            last_year = int(years.max())
            is_fiscal = (
                "fiscal" in str(period_column).casefold()
                or valid_periods[0].notna().any()
            )
            if is_fiscal:
                first_label = f"FY{first_year % 100:02d}"
                last_label = f"FY{last_year % 100:02d}"
                period_name = "Fiscal year"
            else:
                first_label = str(first_year)
                last_label = str(last_year)
                period_name = "Year"

            date_coverage = (
                f" {period_name} spans {first_label} to {last_label}."
            )
            break

    overview = (
        f"This file contains {cleaned_df.shape[0]:,} records and "
        f"{cleaned_df.shape[1]:,} columns."
    )
    if date_coverage:
        overview = overview[:-1] + ";" + date_coverage
    st.write(overview)

    findings = []

    missing_values_by_column = validation_report.get(
        "missing_values",
        {},
    )
    missing_columns = sorted(
        [
            (column, int(count))
            for column, count in missing_values_by_column.items()
            if count
        ],
        key=lambda item: item[1],
        reverse=True,
    )

    if missing_columns:
        total_rows = max(
            int(validation_report.get("total_rows", len(cleaned_df))),
            1,
        )
        missing_details = [
            f"{column} is missing in {count:,} records "
            f"({count / total_rows:.1%})"
            for column, count in missing_columns[:2]
        ]
        other_column_count = len(missing_columns) - len(missing_details)
        if other_column_count:
            missing_details.append(
                f"{other_column_count:,} other "
                f"{'column also has' if other_column_count == 1 else 'columns also have'} "
                "missing values"
            )
        findings.append(
            "Missing data: " + "; ".join(missing_details) + "."
        )
    elif validation_report.get("duplicate_rows", 0):
        findings.append(
            f"{validation_report['duplicate_rows']:,} duplicate records were detected."
        )
    else:
        findings.append(
            "No missing values or duplicate records were detected."
        )

    chart_findings = []
    for chart_title, figure in charts:
        if " by " not in chart_title or not figure.axes:
            continue

        axis = figure.axes[0]
        category_values = [
            (tick.get_text(), float(bar.get_height()))
            for tick, bar in zip(axis.get_xticklabels(), axis.patches)
            if tick.get_text().strip()
        ]
        category_values = sorted(
            category_values,
            key=lambda item: item[1],
            reverse=True,
        )

        if len(category_values) < 2:
            continue

        first_category, first_value = category_values[0]
        second_category, second_value = category_values[1]
        chart_metric = chart_title.split(" by ", 1)[0].strip()
        aggregation_label = axis.get_ylabel().strip().split(" ", 1)[0].lower()
        if aggregation_label not in {"average", "total"}:
            aggregation_label = "value for"

        def _format_chart_value(value):
            return (
                f"{value:,.1f}"
                if not value.is_integer()
                else f"{value:,.0f}"
            )

        chart_findings.append(
            f"{first_category} has the highest {aggregation_label} "
            f"{chart_metric} "
            f"({_format_chart_value(first_value)}), compared with "
            f"{second_category} ({_format_chart_value(second_value)})."
        )

    outcome_findings = []

    for item in outcome_insights:

        if not isinstance(item, dict):
            continue

        insight_text = item.get("insight", "")
        relationship, separator, details = insight_text.partition(
            " shows a strong relationship with "
        )

        if not separator:
            continue

        outcome_name, separator, details = details.partition(". ")

        if not separator:
            continue

        high_group, separator, details = details.partition(
            f" has the highest {outcome_name} rate ("
        )

        if not separator:
            continue

        high_rate, separator, details = details.partition("), while ")

        if not separator:
            continue

        low_group, separator, details = details.partition(
            " has the lowest ("
        )

        if not separator:
            continue

        low_rate, _, _ = details.partition(").")
        relationship_key = relationship.casefold().replace("_", "")

        relationship_name = relationship.replace("_", " ")
        outcome_findings.append(
            (
                f"{outcome_name} was highest for {high_group} "
                f"({high_rate}) and lowest for {low_group} "
                f"({low_rate}) across {relationship_name}.",
                relationship_key,
            ),
        )

    selected_outcome_relationships = set()
    for outcome_finding, relationship_key in outcome_findings:
        if len(findings) >= 3:
            break
        findings.append(outcome_finding)
        selected_outcome_relationships.add(relationship_key)

    for chart_finding in chart_findings:
        if len(findings) >= 3:
            break
        findings.append(chart_finding)

    generic_insight_prefixes = (
        "No meaningful statistical insights were identified",
        "Descriptive analysis and metric profiling were performed",
        "The dataset contains limited numeric or categorical patterns",
        "Outcome-focused analysis was performed using",
    )
    existing_findings = {
        finding.casefold()
        for finding in findings
    }
    concise_insights = [
        insight
        for insight in insights
        if not insight.startswith(generic_insight_prefixes)
        and not any(
            word in insight.casefold()
            for word in ("average", "range", "variability")
        )
        and insight.casefold() not in existing_findings
    ]
    for insight in concise_insights:
        if len(findings) >= 3:
            break
        findings.append(insight)

    findings = findings[:3]

    if findings:
        executive_summary(
            "Key Findings",
            findings[:3]
        )

    with st.expander(
        "Detailed Analysis",
        expanded=False
    ):

        key_statistics = [
            f"{column}: Average {values['mean']:,.2f}, "
            f"Range {values['minimum']:,.2f} - "
            f"{values['maximum']:,.2f}."
            for column, values in meaningful_statistics[:5]
        ]

        if key_statistics:
            executive_summary(
                "Key Statistics",
                key_statistics
            )

        generic_insight_prefixes = (
            "No meaningful statistical insights were identified",
            "Descriptive analysis and metric profiling were performed",
            "The dataset contains limited numeric or categorical patterns",
            "Outcome-focused analysis was performed using",
        )

        business_findings = [
            insight
            for insight in insights
            if not insight.startswith(generic_insight_prefixes)
            and insight not in findings
        ]

        if business_findings:
            executive_summary(
                "Business Insights",
                business_findings[:8]
            )

        outcome_findings_for_display = []

        if outcome_result.get("has_outcome"):
            for item in outcome_insights:

                if not isinstance(item, dict):
                    continue

                insight_text = item.get("insight", "")
                relationship, separator, _ = insight_text.partition(
                    " shows a strong relationship with "
                )

                if (
                    separator
                    and relationship.casefold().replace("_", "")
                    in selected_outcome_relationships
                ):
                    continue

                if insight_text:
                    outcome_findings_for_display.append(
                        insight_text
                    )

        if outcome_findings_for_display:
            executive_summary(
                "Outcome Analysis",
                outcome_findings_for_display
            )

        recommendation_text = [
            f"{recommendation['recommendation']} — "
            f"{recommendation['reason']}"
            for recommendation in recommendations
            if recommendation.get("recommendation")
            and recommendation.get("reason")
        ]

        recommendation_text = [
            text
            for text in recommendation_text
            if text not in findings
        ]

        if recommendation_text:
            executive_summary(
                "Recommended Actions",
                recommendation_text[:6]
            )


# ---------------------------------------------------
# Data Quality + Profiler Output
# ---------------------------------------------------

with tab2:

    section_header(
        "Data Quality Report"
    )

    col1, col2 = st.columns(2)

    with col1:

        st.metric(
            "Quality Score",
            f"{quality_report['quality_score']}/100"
        )

    with col2:

        st.metric(
            "Rating",
            quality_report["rating"]
        )


    # ---------------------------------------------------
    # Semantic Column Profile
    # ---------------------------------------------------

    st.subheader(
        "Semantic Column Profile"
    )

    profile_summary = profile[
        "summary"
    ]

    profile_summary_df = pd.DataFrame(
        {
            "Column Type": [
                "Identifiers",
                "Numeric Metrics",
                "Binary Flags",
                "Categories",
                "Date Columns",
                "Free Text"
            ],

            "Count": [
                profile_summary.get(
                    "identifiers",
                    0
                ),

                profile_summary.get(
                    "numeric_metrics",
                    0
                ),

                profile_summary.get(
                    "binary_flags",
                    0
                ),

                profile_summary.get(
                    "categories",
                    0
                ),

                profile_summary.get(
                    "dates",
                    0
                ),

                profile_summary.get(
                    "free_text",
                    0
                )
            ]
        }
    )

    st.dataframe(
        profile_summary_df,
        hide_index=True,
        use_container_width=True
    )


    # ---------------------------------------------------
    # Column Classification
    # ---------------------------------------------------

    st.subheader(
        "Column Classification"
    )

    profile_df = pd.DataFrame(
        profile["columns"]
    )

    profile_df["sample_values"] = (
        profile_df[
            "sample_values"
        ]
        .apply(
            lambda x:
            ", ".join(
                map(
                    str,
                    x
                )
            )
        )
    )

    st.dataframe(
        profile_df,
        use_container_width=True
    )


    # ---------------------------------------------------
    # Validation Checks
    # ---------------------------------------------------

    st.subheader(
        "Validation Checks"
    )

    for check in quality_report[
        "checks"
    ]:

        if check["status"] == "Passed":

            st.success(
                f"{check['name']}: "
                f"{check['details']}"
            )

        else:

            st.warning(
                f"{check['name']}: "
                f"{check['details']}"
            )


# ---------------------------------------------------
# Statistics
# ---------------------------------------------------

with tab3:

    section_header(
        "Statistical Analysis"
    )

    styled_stats_table(
        stats_df,
        caption=(
            "Descriptive statistics for numeric columns"
        )
    )


# ---------------------------------------------------
# Charts
# ---------------------------------------------------

with tab4:

    section_header(
        "Automatic Visualizations"
    )

    if charts:

        for title, fig in charts:

            with chart_container(
                title
            ):

                st.pyplot(
                    fig
                )

    else:

        st.info(
            "No charts could be generated for this dataset."
        )


# ---------------------------------------------------
# Export
# ---------------------------------------------------

with tab5:

    section_header(
        "Download Report"
    )

    html_report = build_html_report(

        dataset_name=dataset_name,

        kpis=[
            {
                "label": "Rows",
                "value":
                    f"{cleaned_df.shape[0]:,}"
            },

            {
                "label": "Columns",
                "value":
                    f"{cleaned_df.shape[1]:,}"
            },

            {
                "label": "Quality Score",
                "value":
                    f"{quality_report['quality_score']}/100"
            }
        ],

        summary_points=insights,

        stats_df=stats_df
    )

    st.download_button(

        label="Download HTML Report",

        data=html_report,

        file_name="StatGlimpse_report.html",

        mime="text/html"
    )
