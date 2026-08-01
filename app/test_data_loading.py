from data_processing import load_data, clean_data
from data_validation import validate_data
from data_quality import assess_data_quality
from app.statistics_engine import calculate_metrics
from app.visualization_engine import sales_by_product_chart
from insights_engine import generate_insights


file_path = "data/sample_sales_data.csv"

df = load_data(file_path)

if df is not None:
    cleaned_df = clean_data(df)

    print("\nValidation Report:")
    report = validate_data(cleaned_df)

    for key, value in report.items():
        print(f"{key}: {value}")

    print("\nData Quality Report:")

    quality = assess_data_quality(report)

    print(f"Quality Score: {quality['quality_score']}/100")
    print(f"Rating: {quality['rating']}")

    print("\nChecks:")

    for check in quality["checks"]:
        print(f"- {check['name']}: {check['status']}")
        print(f"  {check['details']}")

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