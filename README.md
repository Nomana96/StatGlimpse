# StatGlimpse

**Your first glimpse into any dataset.**

StatGlimpse is an automated data understanding and analytics platform designed to help users quickly understand an unfamiliar dataset.

Instead of starting with complex dashboards, manual exploratory analysis, or machine learning models, StatGlimpse provides the **first layer of understanding** through automated dataset profiling, data quality assessment, statistical analysis, business metrics, visualizations, insights, outcome analysis, and recommendations.

Simply upload a CSV file and StatGlimpse automatically analyzes the dataset and presents the most relevant findings in an interactive Streamlit dashboard.

> **Upload your data → Get a clear first look → Understand what matters.**

StatGlimpse currently uses a **modular, rule-based analysis architecture**. Future versions will introduce natural-language interaction and AI-assisted analysis.

---

# 📸 Screenshots
![alt text](Screenshot_10-8-2026_145713_localhost.jpeg)

## Executive Summary

![alt text](Screenshot_10-8-2026_145524_localhost.jpeg)

![alt text](Screenshot_10-8-2026_145538_localhost.jpeg)

## Data Quality Assessment

![alt text](Screenshot_10-8-2026_145554_localhost.jpeg)

## Statistical Analysis

![alt text](Screenshot_10-8-2026_14565_localhost.jpeg)

## Automated Visualizations

![alt text](Screenshot_10-8-2026_145617_localhost.jpeg)
![alt text](Screenshot_10-8-2026_15026_localhost.jpeg)
![alt text](Screenshot_10-8-2026_15058_localhost.jpeg)

## Exportable Reports

![alt text](Screenshot_10-8-2026_145651_localhost.jpeg)

---

# Overview

Understanding an unfamiliar dataset often requires significant manual effort before meaningful analysis can begin.

StatGlimpse automates this initial data understanding process by:

* Understanding dataset structure
* Classifying columns based on their characteristics
* Detecting data quality issues
* Summarizing statistical properties
* Generating relevant visualizations
* Identifying business patterns
* Highlighting possible outcome relationships
* Generating recommendations for further analysis
* Exporting structured analysis results

The platform uses a modular architecture where individual analysis components can evolve independently as new capabilities are added.

---

# 🎯 Why StatGlimpse?

The purpose of StatGlimpse is **not to replace detailed data analysis or enterprise BI platforms**.

Instead, it focuses on the step that comes before deeper analysis:

> **What is this dataset, is it reliable, and what should I look at first?**

When working with an unfamiliar dataset, users often need to answer questions such as:

* What does this dataset contain?
* What types of variables are available?
* Is the data clean?
* Are there missing values or duplicates?
* What do the basic statistics show?
* What patterns are immediately visible?
* Is there a meaningful outcome variable?
* What areas deserve deeper investigation?

StatGlimpse is designed to answer these questions automatically and provide a starting point for deeper analysis.

---

# 🚀 Features

## Automated Dataset Profiling

StatGlimpse automatically analyzes the structure and characteristics of uploaded datasets.

Features include:

* Dataset overview
* Row and column analysis
* Semantic column classification
* Numeric metric detection
* Categorical variable detection
* Binary field detection
* Text detection
* Date detection
* Identifier-like column detection
* Dataset structure summary

---

## Data Quality Assessment

StatGlimpse evaluates the quality of the uploaded dataset through automated validation and quality checks.

Features include:

* Missing value analysis
* Missingness severity detection
* Duplicate detection
* Outlier detection
* Validation checks
* Data quality scoring
* Quality summary generation

---

## Statistical Analysis

StatGlimpse generates descriptive statistics for applicable numeric metrics.

Features include:

* Count
* Mean
* Median
* Minimum
* Maximum
* Standard deviation
* Numeric summaries
* Category summaries
* Distribution analysis
* Metric variability detection

The statistical engine uses the dataset profile to help prevent IDs, binary flags, and other numeric-looking fields from being incorrectly treated as continuous metrics.

---

## 💼 Business Intelligence Engine

When applicable business fields are identified, StatGlimpse can generate business-oriented metrics and insights.

Features include:

* Automatic business metric generation
* Category comparisons
* Metric-by-category analysis
* Business summaries
* Business insight discovery
* Executive-level findings

Examples include:

* Total sales/revenue
* Average transaction value
* Transaction counts
* Top-performing products
* Top-performing regions

---

## 🎯 Outcome Analysis

When a possible outcome variable is detected, such as:

* Churn
* Attrition
* Default
* Survival
* Risk

StatGlimpse can perform additional outcome-oriented analysis.

This may include:

* Outcome relationships
* Group-level differences
* Numeric metric comparisons
* Category-level outcome differences
* Potential contributing factors

The system also includes rule-based safeguards designed to reduce obvious target leakage during outcome analysis.

---

## 📈 Interactive Visualizations

StatGlimpse automatically generates visualizations based on the available data.

Examples include:

* Numeric distributions
* Category comparisons
* Correlation heatmaps
* Time-based analysis when applicable
* Metric comparisons
* Business performance visualizations

---

## 💡 Automated Insights

StatGlimpse converts analytical results into readable observations that help users quickly understand what the data may be showing.

Insights can incorporate:

* Data quality findings
* Statistical patterns
* Business metrics
* Category differences
* Outcome relationships
* Notable dataset characteristics

The goal is to make the results easier to interpret rather than simply presenting raw statistics and charts.

---

## 📄 Report & Export

StatGlimpse includes export utilities for organizing analysis results into structured outputs.

Generated analysis can include:

* Dataset overview
* Data quality summary
* Statistical analysis
* Business metrics
* Business insights
* Outcome analysis
* Recommendations

---

# 🔄 Analysis Pipeline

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
Report / Export
```

---

# 🧪 Dataset Compatibility

StatGlimpse is designed to provide useful first-pass analysis for **structured tabular datasets**, particularly CSV files.

The platform is designed to adapt to different dataset structures rather than being tied to a single dataset.

However, insight quality naturally depends on:

* Dataset structure
* Data quality
* Column semantics
* Available business context
* Meaningful relationships within the data

The current version has been tested with datasets including:

* Customer churn datasets
* Retail and business transaction datasets
* Supply chain datasets

### Example: DataCo Supply Chain Dataset

Testing with the **DataCo Supply Chain Dataset** containing approximately **180,519 rows and 46 columns** helped evaluate:

* Large dataset processing
* Data profiling
* Missing value detection
* Outcome analysis
* Visualization generation
* Recommendation generation

Testing also helped identify areas for improvement, including:

* More robust missing-value scoring
* Stronger target leakage prevention
* More reliable automated interpretation
* Improved domain adaptability

These areas continue to guide development.

---

# 🏗️ Project Architecture

StatGlimpse uses a modular Python architecture in which individual analysis engines perform specific tasks.

```text
StatGlimpse/
│
├── app/
│   ├── streamlit_app.py
│   ├── main.py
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
│   ├── ui_components.py
│   ├── theme.py
│   └── test_data_loading.py
│
├── data/
├── models/
├── reports/
├── screenshots/
├── requirements.txt
├── README.md
└── .gitignore
```

## Core Components

| Component                  | Purpose                                     |
| -------------------------- | ------------------------------------------- |
| `streamlit_app.py`         | Streamlit interface and application flow    |
| `main.py`                  | Original backend pipeline                   |
| `data_processing.py`       | Data loading and cleaning                   |
| `data_profiler.py`         | Dataset profiling and column classification |
| `data_validation.py`       | Dataset validation                          |
| `data_quality.py`          | Data quality assessment                     |
| `statistics_engine.py`     | Statistical summary generation              |
| `business_metrics.py`      | Business metric calculation                 |
| `visualization_engine.py`  | Automated visualization generation          |
| `insights_engine.py`       | Automated insight generation                |
| `outcome_detector.py`      | Detection of possible outcome variables     |
| `outcome_insights.py`      | Outcome-related insight generation          |
| `recommendation_engine.py` | Recommendation generation                   |
| `export_utils.py`          | Export and reporting utilities              |
| `ui_components.py`         | Reusable Streamlit interface components     |
| `theme.py`                 | Application styling and theme configuration |

---

# 🛠️ Technologies Used

* **Python**
* **Pandas**
* **NumPy**
* **Matplotlib**
* **Streamlit**

The application follows a modular Python architecture designed to make individual analysis components easier to extend and improve.

---

# 📌 Project Status

🚧 **Under Active Development**

**Current Version:** v1.0 (MVP)

## Implemented

* [x] Automated dataset profiling
* [x] Semantic column classification
* [x] Data quality assessment
* [x] Missing value detection
* [x] Duplicate detection
* [x] Outlier detection
* [x] Statistical analysis engine
* [x] Business metrics engine
* [x] Automated insight generation
* [x] Outcome analysis
* [x] Target leakage safeguards
* [x] Interactive Streamlit dashboard
* [x] Automated visualizations
* [x] Recommendation engine
* [x] Report/export utilities
* [x] Dataset-independent workflow

## Planned Features

* [ ] AI-assisted business recommendations
* [ ] Natural-language interaction with datasets
* [ ] LLM-generated executive summaries
* [ ] Interactive AI data assistant
* [ ] Advanced visual analytics
* [ ] Industry-specific insight generation
* [ ] Predictive analytics modules
* [ ] Forecasting
* [ ] Anomaly detection
* [ ] PDF report generation
* [ ] Cloud deployment
* [ ] Privacy-focused/local data processing
* [ ] Enterprise/self-hosted deployment

---

# 🔮 Long-Term Vision

StatGlimpse is being developed toward an **AI-powered data understanding assistant**.

The long-term vision is to allow users to provide a dataset and receive an intelligent first layer of analysis automatically, including:

* Dataset profiling
* Data quality assessment
* Statistical summaries
* Visualizations
* Business metrics
* Automated insights
* AI-generated explanations
* Natural-language interaction
* Recommendations for deeper analysis

The broader goal is to make the initial data discovery process faster and easier before users move into deeper analytics, machine learning, or decision-making.

> **From raw data to understanding — before the deeper analysis begins.**

---

# 🔐 Future Privacy Direction

Many organizations work with sensitive or proprietary datasets and may not be comfortable uploading their data to an external service.

A future direction for StatGlimpse is to support privacy-focused analysis where data can be processed locally or within an organization's own environment.

Potential future deployment models include:

* Local processing
* Private/self-hosted deployment
* Enterprise environments
* Optional cloud-based analysis

Privacy and responsible data handling will be considered as the platform evolves.

---

# 💡 Project Motivation

StatGlimpse was created around a simple idea:

> **Understanding data should come before analyzing it.**

When someone receives an unfamiliar dataset, the first step should not necessarily be building a machine learning model or creating a complex dashboard.

It should be understanding:

* What the dataset contains
* Whether the data is reliable
* What variables are available
* What the basic statistics show
* What patterns are immediately visible
* What potential problems exist
* Which areas may deserve deeper investigation

StatGlimpse aims to automate this initial discovery process and provide users with a clear starting point for deeper analysis.

---

# 🚀 Getting Started

## Clone the Repository

```bash
git clone https://github.com/Nomana96/StatGlimpse.git
cd StatGlimpse
```

## Install Dependencies

```bash
pip install -r requirements.txt
```

## Run the Application

```bash
streamlit run app/streamlit_app.py
```

The application will open in your browser at the local Streamlit address.

---

# 👩‍💻 Author

**Nomana Amjad**

Master of Science in Data Science
University of Pittsburgh

---

# 📄 License

This project is currently intended for educational, research, and portfolio purposes.
