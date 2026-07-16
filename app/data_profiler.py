import pandas as pd


def profile_data(df):
    """
    Generate a general profile for any dataset.
    """

    profile = {}

    # Basic information
    profile["rows"] = len(df)
    profile["columns"] = len(df.columns)
    profile["column_names"] = list(df.columns)

    # Data types
    profile["column_types"] = {
        column: str(dtype)
        for column, dtype in df.dtypes.items()
    }

    # Numeric columns
    profile["numeric_columns"] = list(
        df.select_dtypes(include="number").columns
    )

    # Categorical columns
    profile["categorical_columns"] = list(
        df.select_dtypes(include=["object", "category", "bool"]).columns
    )

    # Datetime columns
    profile["datetime_columns"] = list(
        df.select_dtypes(include=["datetime"]).columns
    )

    # Missing values
    profile["missing_values"] = (
        df.isnull().sum().to_dict()
    )

    # Unique values
    profile["unique_values"] = {
        column: df[column].nunique()
        for column in df.columns
    }

    return profile