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
    Perform basic data validation and cleaning.
    """

    print("Starting data cleaning...")

    # Check missing values
    print("\nMissing values before cleaning:")
    print(df.isnull().sum())

    # Remove duplicate rows
    df = df.drop_duplicates()

    # Remove rows where all values are missing
    df = df.dropna(how="all")

    print("\nCleaning completed!")
    print(f"Dataset shape after cleaning: {df.shape}")

    return df