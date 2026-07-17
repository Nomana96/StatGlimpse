from data_processing import load_data, clean_data
from data_validation import validate_data
from data_quality import assess_data_quality
from statistics_engine import calculate_statistics
from visualization_engine import generate_charts
from insights_engine import generate_insights


def run_pipeline(file_path):
    """
    Run the complete AI Data Analysis pipeline.
    """

    df = load_data(file_path)

    if df is not None:

        cleaned_df = clean_data(df)

        print("\nValidation Report:")
        validation_report = validate_data(cleaned_df)

        for key, value in validation_report.items():
            print(f"{key}: {value}")

        print("\nData Quality Report:")
        quality_report = assess_data_quality(validation_report)

        print(f"Quality Score: {quality_report['quality_score']}/100")
        print(f"Rating: {quality_report['rating']}")

        print("\nStatistical Analysis:")

        statistics = calculate_statistics(cleaned_df)

        for column, values in statistics.items():
            print(f"\n{column}:")

            for metric, value in values.items():
                print(f"{metric}: {value}")

        print("\nInsights:")

        insights = generate_insights(statistics)

        for insight in insights:
            print(f"- {insight}")

        print("\nCreating Charts...")

        charts = generate_charts(cleaned_df)

        for chart in charts:
            print(chart)


if __name__ == "__main__":

    file_path = "data/admissions.csv"

    run_pipeline(file_path)