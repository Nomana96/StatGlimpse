import streamlit as st
import pandas as pd

from data_processing import clean_data
from data_validation import validate_data
from data_quality import assess_data_quality
from statistics_engine import calculate_statistics
from visualization_engine import generate_charts
from insights_engine import generate_insights
from data_profiler import profile_dataset
from business_metrics import compute_business_metrics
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
# Sidebar
# ---------------------------------------------------

with st.sidebar:

    st.markdown("## 📊 StatGlimpse")

    st.write(
        "Get a quick first look at your CSV datasets with "
        "automated data quality checks, statistics, "
        "visualizations, and insights."
)

    uploaded_file = st.file_uploader(
        "Upload CSV file",
        type=["csv"]
    )



# ---------------------------------------------------
# Home screen
# ---------------------------------------------------

if uploaded_file is None:

    st.title("StatGlimpse")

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

import csv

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

cleaned_df = clean_data(df)


# NEW: Semantic column profiling
profile = profile_dataset(cleaned_df)

statistics = calculate_statistics(
    cleaned_df,
    profile
)

business_metrics = compute_business_metrics(
    cleaned_df,
    profile
)

outcome_result = detect_outcome(
    cleaned_df,
    profile
)

insights = generate_insights(
    business_metrics,
    outcome_result
)


outcome_insights = generate_outcome_insights(
    cleaned_df,
    outcome_result,
    profile
)

recommendations = generate_recommendations(
    profile,
    business_metrics,
    insights,
    outcome_result
)

validation_report = validate_data(cleaned_df)


quality_report = assess_data_quality(
    validation_report
)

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
    validation_report["missing_values"].values()
)



# ---------------------------------------------------
# Header
# ---------------------------------------------------

st.title(
    "StatGlimpse"
)


st.caption(
    f"{uploaded_file.name} | "
    f"{cleaned_df.shape[0]:,} rows | "
    f"{cleaned_df.shape[1]:,} columns"
)



# ---------------------------------------------------
# KPI Cards
# ---------------------------------------------------

section_header(
    "Dataset Overview"
)


kpi_row(
    [
        {
            "label": "Rows",
            "value": f"{cleaned_df.shape[0]:,}"
        },

        {
            "label": "Columns",
            "value": f"{cleaned_df.shape[1]:,}"
        },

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
            "value":
                f"{validation_report['duplicate_rows']:,}",
            "status":
                "warning"
                if validation_report["duplicate_rows"] > 0
                else "normal"
        },

        {
            "label": "Quality Score",
            "value":
                f"{quality_report['quality_score']}/100"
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


    numeric_count = profile["summary"].get(
        "numeric_metrics",
        0
    )


    categorical_count = profile["summary"].get(
        "categories",
        0
    )


    # ---------------------------------------------------
    # Dataset Overview
    # ---------------------------------------------------

    dataset_overview = []


    dataset_overview.append(
        f"The dataset contains "
        f"{cleaned_df.shape[0]:,} records and "
        f"{cleaned_df.shape[1]:,} attributes."
    )


    if numeric_count:

        dataset_overview.append(
            f"{numeric_count} numeric variables were analyzed "
            "for statistical and business patterns."
        )


    if categorical_count:

        dataset_overview.append(
            f"{categorical_count} categorical variables were reviewed "
            "for group-level comparisons."
        )


    executive_summary(
        "Dataset Overview",
        dataset_overview
    )



    # ---------------------------------------------------
    # Data Quality Overview
    # ---------------------------------------------------

    quality_overview = []


    quality_overview.append(
        f"Missing values detected: {missing_values:,}."
    )


    quality_overview.append(
        f"Duplicate rows found: "
        f"{validation_report['duplicate_rows']:,}."
    )


    quality_overview.append(
        f"Data quality score: "
        f"{quality_report['quality_score']}/100."
    )


    executive_summary(
        "Data Quality Overview",
        quality_overview
    )



    # ---------------------------------------------------
    # Key Statistics
    # ---------------------------------------------------

    key_statistics = []


    for column, values in list(statistics.items())[:5]:

        key_statistics.append(
            f"{column}: "
            f"Average {values['mean']:,.2f}, "
            f"Range {values['minimum']:,.2f} - "
            f"{values['maximum']:,.2f}."
        )


    executive_summary(
        "Key Statistics",
        key_statistics
    )



    # ---------------------------------------------------
    # Business Insights
    # ---------------------------------------------------

    business_findings = []


    business_findings.extend(
        insights
    )


    category_findings = []


    for category, metrics in business_metrics.get(
        "category_metric_breakdown",
        {}
    ).items():


        for metric, results in metrics.items():


            highest = results.get(
                "highest_category"
            )


            if highest:


                category_value = highest.get(
                    "category"
                )


                average = highest.get(
                    "average"
                )


                if (
                    category_value is not None
                    and average is not None
                ):

                    category_findings.append(

                        f"{category_value} has the highest average "
                        f"{metric.replace('_',' ')} among "
                        f"{category.replace('_',' ')} groups "
                        f"({average:,.2f})."

                    )


    business_findings.extend(
        category_findings[:3]
    )


    executive_summary(
        "Business Insights",
        business_findings[:8]
    )



    # ---------------------------------------------------
    # Outcome Analysis
    # ---------------------------------------------------

    if outcome_insights:


        outcome_findings = []


        for item in outcome_insights:


            if isinstance(item, dict):

                outcome_findings.append(
                    item.get("insight")
                )


        if outcome_findings:


            executive_summary(
                "Outcome Analysis",
                outcome_findings[:5]
            )



    # ---------------------------------------------------
    # Recommended Actions
    # ---------------------------------------------------

    recommendation_text = []


    if recommendations:


        for rec in recommendations:


            recommendation_text.append(

                f"{rec['recommendation']} — "
                f"{rec['reason']}"

            )


    else:


        recommendation_text.append(
            "No additional analysis recommendations were identified."
        )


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


    profile_summary = profile["summary"]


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
                profile_summary.get("identifiers", 0),
                profile_summary.get("numeric_metrics", 0),
                profile_summary.get("binary_flags", 0),
                profile_summary.get("categories", 0),
                profile_summary.get("dates", 0),
                profile_summary.get("free_text", 0)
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
        profile_df["sample_values"]
        .apply(
            lambda x: ", ".join(map(str, x))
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


    for check in quality_report["checks"]:

        if check["status"] == "Passed":

            st.success(
                f"{check['name']}: {check['details']}"
            )

        else:

            st.warning(
                f"{check['name']}: {check['details']}"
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
        caption="Descriptive statistics for numeric columns"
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

            with chart_container(title):

                st.pyplot(fig)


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

        dataset_name=uploaded_file.name,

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