import pandas as pd


def validate_data(df):
    """
    Validate dataset quality and return a summary report.

    Provides:
    - Dataset dimensions
    - Missing value counts by column
    - Duplicate row count
    - Total rows for missingness percentage calculations
    """

    validation_report = {

        "rows": len(df),

        "columns": len(df.columns),

        "missing_values": (
            df.isnull()
            .sum()
            .to_dict()
        ),

        "duplicate_rows": (
            int(df.duplicated().sum())
        ),

        # Used by data quality assessment
        # to calculate column-level missing percentages
        "total_rows": len(df)

    }


    return validation_report