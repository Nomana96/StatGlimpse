import pandas as pd


def calculate_statistics(df):
    """
    Generate statistical summary for all numeric columns.
    Works with any CSV dataset.
    """

    statistics = {}

    numeric_columns = df.select_dtypes(include="number").columns

    for column in numeric_columns:
        statistics[column] = {
            "count": int(df[column].count()),
            "mean": float(df[column].mean()),
            "median": float(df[column].median()),
            "minimum": float(df[column].min()),
            "maximum": float(df[column].max()),
            "standard_deviation": float(df[column].std())
        }

    return statistics