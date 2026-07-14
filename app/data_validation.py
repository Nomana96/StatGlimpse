import pandas as pd


def validate_data(df):
    """
    Validate dataset quality and return a summary report.
    """

    validation_report = {
        "rows": len(df),
        "columns": len(df.columns),
        "missing_values": df.isnull().sum().to_dict(),
        "duplicate_rows": int(df.duplicated().sum())
    }

    return validation_report