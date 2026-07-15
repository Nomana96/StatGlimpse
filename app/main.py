from data_processing import load_data, clean_data
from data_validation import validate_data
from data_quality import assess_data_quality
from business_metrics import calculate_metrics
from chart_engine import sales_by_product_chart
from insights_engine import generate_insights


def run_pipeline(file_path):
    """
    Run the complete AI Business Intelligence pipeline.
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

        print("\nBusiness Metrics:")
        metrics = calculate_metrics(cleaned_df)

        for key, value in metrics.items():
            print(f"{key}: {value}")

        print("\nBusiness Insights:")
        insights = generate_insights(metrics)

        for insight in insights:
            print(f"- {insight}")

        print("\nCreating chart...")
        chart = sales_by_product_chart(cleaned_df)
        chart.show()


if __name__ == "__main__":

    file_path = "data/sample_sales_data.csv"

    run_pipeline(file_path)