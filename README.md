StatGlimpse

Your first glimpse into any dataset.

StatGlimpse is an automated data understanding and first-pass analysis platform for structured CSV datasets.

It helps users understand a new dataset within minutes by automatically generating an initial view of its structure, data quality, statistics, visualizations, business metrics, and insights.

StatGlimpse provides the first layer of understanding before deeper exploration, dashboard development, machine learning, or advanced analytics.

Simply upload a CSV file and StatGlimpse automatically profiles the dataset, evaluates data quality, generates descriptive statistics, creates visualizations, discovers business insights, performs outcome analysis when applicable, and exports a structured report.

StatGlimpse uses a modular, rule-based analysis engine to automate the first stage of data understanding. Future enhancements will introduce natural language interaction and AI-assisted recommendations.

Overview

Understanding an unfamiliar dataset often requires significant manual effort before meaningful analysis can begin.

StatGlimpse automates this initial exploration process by:

Understanding dataset structure
Detecting data quality issues
Summarizing statistical properties
Identifying potentially meaningful business patterns
Highlighting possible outcome relationships
Generating initial recommendations for deeper analysis

The platform is built with a modular architecture where each analysis component can evolve independently as new capabilities are added.

Why StatGlimpse?

The purpose of StatGlimpse is not to replace detailed data analysis, business intelligence platforms, or specialized data science workflows.

Instead, it focuses on the first look at data.

When users receive an unfamiliar dataset, the first questions are often:

What is this dataset about?
What variables does it contain?
Is the data reliable?
What does the data generally look like?
Are there obvious patterns or relationships?
What should I investigate next?

StatGlimpse aims to answer these questions automatically and provide a clear starting point for deeper analysis.

From raw data to a first understanding — before the deeper analysis begins.

Features
Automated Dataset Profiling
Automatic dataset overview
Row and column analysis
Semantic column classification
Numeric, categorical, binary, text, and date detection
Dataset structure summary
Data Quality Assessment
Missing value analysis
Duplicate detection
Missingness severity detection
Data quality scoring
Validation checks
Quality summary generation
Statistical Analysis
Descriptive statistics
Numeric summaries
Category summaries
Distribution analysis
Metric variability detection
Business Metrics & Analysis

When relevant business fields are detected, StatGlimpse can generate:

Automatic business metrics
Category comparisons
Metric-by-category analysis
Business performance summaries
Business insight discovery

The analysis adapts to the available columns rather than relying on one fixed dataset schema.

Outcome Analysis

When a possible outcome variable such as Churn, Attrition, Default, Survival, or Risk is detected, StatGlimpse can analyze:

Outcome relationships
Group-level differences
Numeric metric differences
Possible contributing factors

The system includes rule-based safeguards designed to reduce obvious target leakage during outcome analysis.

Outcome analysis is intended as an initial exploratory analysis, not as proof of causation or a predictive model.

Interactive Visualizations

Automatically generated visualizations can include:

Numeric distributions
Category comparisons
Correlation heatmaps
Time-based analysis when applicable
Other dataset-dependent visualizations

The visualization engine selects charts based on the structure and characteristics of the uploaded data.

Report Export

Generated reports can include:

Dataset overview
Data quality summary
Statistical analysis
Business metrics
Business insights
Outcome analysis
Recommendations
Analysis Pipeline
Upload CSV
      │
      ▼
Load Dataset
      │
      ▼
Data Cleaning
      │
      ▼
Data Profiling
      │
      ▼
Data Quality Assessment
      │
      ▼
Statistical Analysis
      │
      ▼
Business Metrics
      │
      ▼
Insight Generation
      │
      ▼
Outcome Analysis
      │
      ▼
Recommendations
      │
      ▼
Report Export
Dataset Compatibility

StatGlimpse is designed to provide useful first-pass insights for structured tabular datasets.

The platform automatically adapts to many different CSV structures. However, the quality and relevance of automated insights naturally depend on:

Dataset structure
Data quality
Column semantics
Business context
Available information

The current version has been tested on datasets including:

Customer churn datasets
Retail and business transaction datasets
Supply chain datasets

For example, testing with the DataCo Supply Chain Dataset (180,519 rows and 46 columns) helped validate:

Large dataset processing
Missing value detection
Outcome analysis
Visualization generation
Recommendation generation

Testing also helped identify areas requiring further improvement, including:

More robust missing-value scoring
Stronger target-leakage prevention
More reliable automated interpretation
Improved adaptability across different business domains

Expanding support across a wider variety of datasets and improving domain adaptability are ongoing areas of development.

Technologies Used
Python
Pandas
NumPy
Matplotlib
Streamlit
Project Structure
StatGlimpse/
│
├── app/
│   ├── business_metrics.py
│   ├── data_processing.py
│   ├── data_profiler.py
│   ├── data_quality.py
│   ├── data_validation.py
│   ├── export_utils.py
│   ├── insights_engine.py
│   ├── outcome_detector.py
│   ├── outcome_insights.py
│   ├── recommendation_engine.py
│   ├── statistics_engine.py
│   ├── visualization_engine.py
│   ├── streamlit_app.py
│   ├── ui_components.py
│   ├── theme.py
│   ├── main.py
│   └── test_data_loading.py
│
├── data/
├── models/
├── reports/
├── requirements.txt
├── README.md
└── .gitignore
Project Status

🚧 Under Active Development

Current Version: v1.0 (MVP)

Implemented
Automated dataset profiling
Data quality assessment
Statistical analysis engine
Business metrics engine
Automatic insight generation
Outcome analysis
Target leakage safeguards
Interactive Streamlit dashboard
Report export
Planned Features
AI-powered business recommendations
Natural language chat with datasets
LLM-generated executive summaries
Interactive AI assistant
Advanced visual analytics
Industry-specific insight generation
Predictive analytics modules
Forecasting and anomaly detection
PDF report generation
Cloud deployment
Privacy-focused/local data processing options


# Screenshots
![alt text](Screenshot_5-8-2026_145556_localhost.jpeg)
### Executive Summary
![alt text](Screenshot_5-8-2026_144052_localhost.jpeg)

![alt text](Screenshot_5-8-2026_145631_localhost.jpeg)
![alt text](Screenshot_5-8-2026_145649_localhost.jpeg)
![alt text](Screenshot_5-8-2026_14571_localhost.jpeg)

### Data Quality Assessment
![alt text](Screenshot_5-8-2026_123358_localhost.jpeg)

### Statistical Analysis
![alt text](Screenshot_5-8-2026_123425_localhost.jpeg)

### Automated Visualizations
![alt text](Screenshot_5-8-2026_1512_localhost.jpeg)
![alt text](Screenshot_5-8-2026_145230_localhost.jpeg)

### Exportable Reports
![alt text](Screenshot_5-8-2026_152929_.jpeg)


---

# Getting Started

Clone the repository:

```bash
git clone https://github.com/Nomana96/StatGlimpse.git
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the application:

```bash
streamlit run app/streamlit_app.py
```

---

# License

This project is intended for educational, research, and portfolio purposes.
