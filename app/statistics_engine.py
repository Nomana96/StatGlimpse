import pandas as pd


def calculate_statistics(df, profile):
    """
    Generate statistical summary only for columns
    classified as Numeric Metric by the data profiler.

    The profiler decides column meaning.
    This prevents IDs, binary flags, and other numeric-looking
    columns from being treated as metrics.
    """

    statistics = {}

    # Get columns that profiler identified as true metrics
    numeric_metric_columns = [
        column["column"]
        for column in profile["columns"]
        if column["profile_type"] == "Numeric Metric"
    ]


    for column in numeric_metric_columns:

        statistics[column] = {
            "count": int(df[column].count()),

            "mean": round(
                float(df[column].mean()),
                2
            ),

            "median": round(
                float(df[column].median()),
                2
            ),

            "minimum": round(
                float(df[column].min()),
                2
            ),

            "maximum": round(
                float(df[column].max()),
                2
            ),

            "standard_deviation": round(
                float(df[column].std()),
                2
            )
        }


    return statistics