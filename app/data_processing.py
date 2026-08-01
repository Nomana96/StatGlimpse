import pandas as pd


def load_data(file_path):
    """
    Load a CSV file into a pandas DataFrame.
    """

    try:
        df = pd.read_csv(file_path)
        print("Data loaded successfully!")
        return df

    except Exception as e:
        print(f"Error loading data: {e}")
        return None


def clean_data(df):
    """
    Clean and prepare a dataset for downstream analysis.

    Steps:
    1. Remove duplicate rows
    2. Remove completely empty rows
    3. Trim whitespace from text columns
    4. Convert numeric values stored as text
    5. Detect and convert date columns
    """

    print("Starting data cleaning...")

    # ---------------------------------------------------
    # Remove duplicate rows
    # ---------------------------------------------------

    df = df.drop_duplicates()

    # ---------------------------------------------------
    # Remove rows that are completely empty
    # ---------------------------------------------------

    df = df.dropna(how="all")

    # ---------------------------------------------------
    # Clean text columns
    # ---------------------------------------------------

    text_columns = df.select_dtypes(include="object").columns

    for column in text_columns:

        # Convert to string only where values exist
        df[column] = df[column].apply(
            lambda x: x.strip() if isinstance(x, str) else x
        )

    # ---------------------------------------------------
    # Convert numbers stored as text
    # Example:
    # "41,581.07" -> 41581.07
    # ---------------------------------------------------

    for column in text_columns:

        cleaned = (
            df[column]
            .astype(str)
            .str.replace(",", "", regex=False)
            .str.replace("$", "", regex=False)
            .str.strip()
        )

        converted = pd.to_numeric(
            cleaned,
            errors="coerce"
        )

        # Only convert if almost every non-missing value
        # successfully became numeric.
        original_non_null = df[column].notna().sum()
        converted_non_null = converted.notna().sum()

        if (
            original_non_null > 0
            and converted_non_null / original_non_null >= 0.90
        ):
            df[column] = converted

    # ---------------------------------------------------
    # Detect date columns
    # ---------------------------------------------------

    remaining_text = df.select_dtypes(include="object").columns

    for column in remaining_text:

        converted = pd.to_datetime(
            df[column],
            errors="coerce"
        )

        original_non_null = df[column].notna().sum()
        converted_non_null = converted.notna().sum()

        if (
            original_non_null > 0
            and converted_non_null / original_non_null >= 0.90
        ):
            df[column] = converted

    # ---------------------------------------------------
    # Cleaning summary
    # ---------------------------------------------------

    print("Cleaning completed.")
    print(f"Dataset shape: {df.shape}")

    print("\nDetected data types:")

    print(df.dtypes)

    return df