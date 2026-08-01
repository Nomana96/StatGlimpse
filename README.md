# FirstInsight

**Automated data exploration and insight generation from CSV datasets.**

FirstInsight is a data exploration application that helps users quickly understand any CSV dataset without writing code. Upload a dataset and receive automated data quality reports, descriptive statistics, visualizations, business insights, outcome analysis (when applicable), and actionable recommendations within seconds.

---

## Overview

Understanding a new dataset can be time-consuming. FirstInsight automates the first stage of exploratory data analysis by providing a structured summary of the data, highlighting important patterns, identifying quality issues, and generating meaningful business insights.

The application is designed to work with **different types of CSV datasets** without requiring dataset-specific configuration.

---

## Features

### Data Profiling
- Automatic dataset overview
- Row and column counts
- Missing value analysis
- Duplicate detection
- Data quality scoring
- Automatic semantic column classification

### Executive Summary
- Dataset characteristics
- Business insights
- Outcome analysis (when an outcome variable is detected)
- Actionable recommendations

### Data Quality
- Missing values
- Duplicate rows
- Data quality metrics
- Overall quality score

### Statistical Analysis
- Descriptive statistics
- Distribution summaries
- Numeric variable analysis
- Category summaries

### Automatic Visualizations
- Numeric distributions
- Category comparisons
- Time trend analysis
- Correlation heatmaps

### Export
- Download analysis results
- Export generated reports

---

## Current Workflow

```text
Upload CSV
      │
      ▼
Load Dataset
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
Visualization Generation
      │
      ▼
Business Insights
      │
      ▼
Outcome Analysis
      │
      ▼
Recommendations
      │
      ▼
Export Results
```

---

## Technologies Used

- Python
- Pandas
- NumPy
- Matplotlib
- Streamlit

---

## Project Structure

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
│   ├── main.py
│   ├── outcome_detector.py
│   ├── outcome_insights.py
│   ├── recommendation_engine.py
│   ├── statistics_engine.py
│   ├── streamlit_app.py
│   ├── theme.py
│   ├── ui_components.py
│   ├── visualization_engine.py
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

## Screenshots

*(Screenshots of the Streamlit application will be added here.)*

---

## Project Status

This project is actively under development.

The current version supports:

- Generic CSV analysis
- Automated data profiling
- Data quality assessment
- Statistical summaries
- Automated visualizations
- Business insight generation
- Outcome analysis
- Recommendation generation
- Report export

---

## Planned Improvements

- AI-generated dataset summaries
- Natural language interaction with uploaded datasets
- Interactive dashboards
- PDF and HTML report generation
- Additional visualization options
- Predictive analytics and forecasting
- Cloud deployment

---

## Getting Started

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

## License

This project is intended for educational and portfolio purposes.