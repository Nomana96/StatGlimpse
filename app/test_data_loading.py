from data_processing import load_data, clean_data
from data_validation import validate_data
from business_metrics import calculate_metrics
from chart_engine import sales_by_product_chart


file_path = "data/sample_sales_data.csv"

df = load_data(file_path)

if df is not None:
    cleaned_df = clean_data(df)

    print("\nValidation Report:")
    report = validate_data(cleaned_df)

    for key, value in report.items():
        print(f"{key}: {value}")

    print("\nBusiness Metrics:")
    metrics = calculate_metrics(cleaned_df)

    for key, value in metrics.items():
        print(f"{key}: {value}")

    print("\nCreating chart...")
    chart = sales_by_product_chart(cleaned_df)

    chart.show()