from data_processing import load_data, clean_data
from data_validation import validate_data


file_path = "data/sample_sales_data.csv"

df = load_data(file_path)

if df is not None:
    print("\nOriginal data:")
    print(df.head())

    cleaned_df = clean_data(df)

    print("\nValidation Report:")
    report = validate_data(cleaned_df)

    for key, value in report.items():
        print(f"{key}: {value}")