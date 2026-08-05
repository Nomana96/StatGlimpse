# FirstInsight – AI Business Intelligence Platform (Version 1)

**Automated business intelligence and first-pass analysis for structured CSV datasets.**

FirstInsight helps users understand a new dataset within minutes by automatically generating an initial business and statistical analysis.

It provides the **first layer of understanding** before deeper exploration, dashboard development, machine learning, or advanced analytics.

Simply upload a CSV file and FirstInsight automatically profiles the dataset, evaluates data quality, generates descriptive statistics, creates visualizations, discovers business insights, performs outcome analysis (when applicable), and exports a structured report.

> **Version 1 (MVP)** focuses on automated analytics using a modular, rule-based intelligence engine. AI-powered capabilities such as natural language interaction and AI-generated recommendations are planned for future releases.

---

# Overview

Understanding an unfamiliar dataset often requires significant manual effort before meaningful analysis can begin.

FirstInsight automates this initial exploration process by:

- Understanding dataset structure
- Detecting data quality issues
- Summarizing statistical properties
- Identifying business patterns
- Highlighting possible outcome relationships
- Suggesting recommended next analysis steps

The platform is built with a modular architecture where each analysis component can evolve independently as new capabilities are added.

---

# Why "FirstInsight"?

The purpose of FirstInsight is not to replace detailed data analysis.

Instead, it generates the **first insights** that help users quickly understand an unfamiliar dataset and identify where deeper investigation should begin.

---

# Features

## Automated Dataset Profiling

- Automatic dataset overview
- Row and column analysis
- Semantic column classification
- Numeric, categorical, binary, text, and date detection
- Dataset structure summary

---

## Data Quality Assessment

- Missing value analysis
- Duplicate detection
- Missingness severity detection
- Data quality scoring
- Validation checks
- Quality summary generation

---

## Statistical Analysis

- Descriptive statistics
- Numeric summaries
- Category summaries
- Distribution analysis
- Metric variability detection

---

## Business Intelligence Engine

- Automatic business metric generation
- Category comparisons
- Metric-by-category analysis
- Executive summary generation
- Business insight discovery

---

## Outcome Analysis

When a possible outcome variable (such as Churn, Attrition, Default, Survival, or Risk) is detected, FirstInsight analyzes:

- Outcome relationships
- Group-level differences
- Numeric metric differences
- Possible contributing factors

The system includes rule-based safeguards to reduce obvious target leakage during outcome analysis.

---

## Interactive Visualizations

Automatically generated visualizations include:

- Numeric distributions
- Category comparisons
- Correlation heatmaps
- Time-based analysis (when applicable)

---

## Report Export

Generated reports include:

- Dataset overview
- Data quality summary
- Statistical analysis
- Business insights
- Outcome analysis
- Recommendations

---

# Analysis Pipeline

```text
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
Business Metrics Engine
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
```

---

# Dataset Compatibility

FirstInsight is designed to provide useful first-pass insights for structured tabular datasets.

While it automatically adapts to many different CSV formats, insight quality naturally depends on:

- Dataset structure
- Data quality
- Column semantics
- Business context

The current version has been tested on datasets including:

- Customer churn datasets
- Retail/business transaction datasets
- Supply chain datasets

For example, testing with the **DataCo Supply Chain Dataset** (180,519 rows and 46 columns) helped validate:

- Large dataset processing
- Missing value detection
- Outcome analysis
- Visualization generation
- Recommendation generation

The dataset also helped identify areas for improvement, including:

- More robust missing value scoring
- Target leakage prevention
- More reliable automated interpretation

Expanding support across a wider variety of datasets and improving domain adaptability are ongoing areas of development.

---

# Technologies Used

- Python
- Pandas
- NumPy
- Matplotlib
- Streamlit

---

# Project Structure

```text
FirstInsight/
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
```

---

# Project Status

🚧 **Under Active Development**

**Current Version:** v1.0 (MVP)

## Implemented

- Automated dataset profiling
- Data quality assessment
- Statistical analysis engine
- Business metrics engine
- Automatic insight generation
- Outcome analysis
- Target leakage safeguards
- Interactive Streamlit dashboard
- Report export

## Planned Features

- AI-powered business recommendations
- Natural language chat with datasets
- LLM-generated executive summaries
- Interactive AI assistant
- Advanced visual analytics
- Industry-specific insight generation
- Predictive analytics modules
- Forecasting and anomaly detection
- PDF report generation
- Cloud deployment

---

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
git clone https://github.com/yourusername/FirstInsight.git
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