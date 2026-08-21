"""
statistics_engine.py
--------------------
Statistical analysis layer for FirstInsight.

The data profiler determines the semantic role of each column.
This module calculates statistics only for columns that are
appropriate numeric metrics.

The module is intentionally defensive so that unusual CSV
datasets do not cause the application to crash.
"""

from __future__ import annotations

from typing import Any, Dict

import pandas as pd


def _convert_to_numeric(series: pd.Series) -> pd.Series:
    """
    Safely convert a Series to numeric values.

    Handles common numeric-like formats such as:

        1200
        "1200"
        "$1,200"
        "1,200"
        "384.50"

    Invalid values are converted to NaN.
    """

    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(
            series,
            errors="coerce",
        )

    cleaned = (
        series
        .astype(str)
        .str.strip()
        .str.replace(",", "", regex=False)
        .str.replace("$", "", regex=False)
    )

    # Treat common placeholder values as missing.
    cleaned = cleaned.replace(
        {
            "": None,
            "-": None,
            "n/a": None,
            "na": None,
            "null": None,
            "none": None,
        }
    )

    return pd.to_numeric(
        cleaned,
        errors="coerce",
    )


def _safe_round(value: Any, decimals: int = 2):
    """
    Safely round a numeric value.

    Returns None when a statistic cannot be calculated.
    """

    if pd.isna(value):
        return None

    return round(
        float(value),
        decimals,
    )


def calculate_statistics(
    df: pd.DataFrame,
    profile: Dict[str, Any],
) -> Dict[str, Dict[str, Any]]:
    """
    Generate statistical summaries for columns classified
    as Numeric Metric by the data profiler.

    The profiler decides column meaning.

    This module then safely converts those columns to numeric
    values before calculating statistics.

    This prevents errors when a CSV contains numeric-looking
    values stored as strings.

    Returns:

        {
            "column_name": {
                "count": ...,
                "mean": ...,
                "median": ...,
                "minimum": ...,
                "maximum": ...,
                "standard_deviation": ...
            }
        }
    """

    statistics: Dict[str, Dict[str, Any]] = {}

    # --------------------------------------------------------
    # Get columns identified by the semantic profiler
    # --------------------------------------------------------

    numeric_metric_columns = [
        column["column"]
        for column in profile.get("columns", [])
        if column.get("profile_type") == "Numeric Metric"
    ]

    # --------------------------------------------------------
    # Calculate statistics safely
    # --------------------------------------------------------

    for column in numeric_metric_columns:

        # Defensive check:
        # A profile should normally reference an existing column,
        # but never allow one bad profile entry to crash the app.
        if column not in df.columns:
            continue

        numeric_series = _convert_to_numeric(
            df[column]
        )

        # Remove values that could not be converted.
        valid_values = numeric_series.dropna()

        # If nothing numeric remains, skip the column rather
        # than crashing the application.
        if valid_values.empty:
            continue

        statistics[column] = {

            "count": int(
                valid_values.count()
            ),

            "mean": _safe_round(
                valid_values.mean()
            ),

            "median": _safe_round(
                valid_values.median()
            ),

            "minimum": _safe_round(
                valid_values.min()
            ),

            "maximum": _safe_round(
                valid_values.max()
            ),

            "standard_deviation": _safe_round(
                valid_values.std()
            ),

        }

    return statistics