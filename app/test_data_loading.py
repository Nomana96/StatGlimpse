from data_processing import load_data, clean_data


file_path = "data/sample_sales_data.csv"

df = load_data(file_path)

if df is not None:
    print("\nOriginal data:")
    print(df.head())

    cleaned_df = clean_data(df)

    print("\nCleaned data:")
    print(cleaned_df.head())