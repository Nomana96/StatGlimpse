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

    missing_mask = df.isnull()
    missing_by_row = missing_mask.sum(axis=1)

    validation_report = {

        "rows": len(df),

        "columns": len(df.columns),

        "missing_values": (
            missing_mask
            .sum()
            .to_dict()
        ),

        "rows_with_missing_values": int(
            missing_by_row.gt(0).sum()
        ),

        "max_missing_per_row": int(
            missing_by_row.max()
        ) if not missing_by_row.empty else 0,

        "duplicate_rows": (
            int(df.duplicated().sum())
        ),

        # Used by data quality assessment
        # to calculate column-level missing percentages
        "total_rows": len(df)

    }


    return validation_report