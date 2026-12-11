"""
data_quality.py
---------------
Data quality scoring and interpretation layer for StatGlimpse.

This module converts validation results into a concise, structured
data-quality assessment.

The quality layer evaluates:
- Missing values
- Severe column-level missingness
- Duplicate rows
- Constant / low-information columns when reported
- Potential data-quality warnings supplied by the validation layer

Important:
    This module does not assume that every unusual value is invalid.
    For example, negative financial values may represent refunds,
    credits, or adjustments and should be flagged for review rather
    than automatically treated as errors.

Main function:
    assess_data_quality(validation_report)
"""

from __future__ import annotations

from math import ceil
from typing import Any, Dict, List


# ============================================================
# Thresholds
# ============================================================

SEVERE_MISSING_THRESHOLD = 80.0
HIGH_MISSING_THRESHOLD = 30.0

EXCELLENT_SCORE = 95
GOOD_SCORE = 80
FAIR_SCORE = 60


# ============================================================
# Helpers
# ============================================================

def _safe_float(value: Any, default: float = 0.0) -> float:
    """
    Safely convert a value to float.
    """

    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _safe_int(value: Any, default: int = 0) -> int:
    """
    Safely convert a value to int.
    """

    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _get_total_rows(
    validation_report: Dict[str, Any],
) -> int:
    """
    Retrieve total row count when available.
    """

    return _safe_int(
        validation_report.get("total_rows", 0)
    )


def _get_missing_values(
    validation_report: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Retrieve the column-level missing-value dictionary.
    """

    missing_values = validation_report.get(
        "missing_values",
        {},
    )

    if not isinstance(missing_values, dict):
        return {}

    return missing_values


def _calculate_missing_percentage(
    count: Any,
    total_rows: int,
) -> float:
    """
    Calculate missing percentage safely.
    """

    if total_rows <= 0:
        return 0.0

    return (
        _safe_float(count)
        / total_rows
    ) * 100


def _quality_rating(score: int) -> str:
    """
    Convert a numeric quality score into a readable rating.
    """

    if score >= EXCELLENT_SCORE:
        return "Excellent"

    if score >= GOOD_SCORE:
        return "Good"

    if score >= FAIR_SCORE:
        return "Fair"

    return "Poor"


# ============================================================
# Missing Value Assessment
# ============================================================

def _assess_missing_values(
    validation_report: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Assess missing-value quality signals.

    Missingness is evaluated at both:
    - dataset level
    - column level

    A small amount of missingness is treated differently from
    a column where most observations are missing.
    """

    missing_values = _get_missing_values(
        validation_report
    )

    total_rows = _get_total_rows(
        validation_report
    )

    total_missing = sum(
        _safe_int(count)
        for count in missing_values.values()
    )

    if total_missing == 0:

        return {
            "score_penalty": 0,
            "check": {
                "name": "Missing Values",
                "status": "Passed",
                "details": "No missing values found.",
            },
            "severe_columns": [],
            "high_missing_columns": [],
        }

    severe_columns = []
    high_missing_columns = []
    column_missingness = []

    for column, count in missing_values.items():

        count = _safe_int(count)

        if count <= 0:
            continue

        percentage = _calculate_missing_percentage(
            count,
            total_rows,
        )

        column_missingness.append(
            {
                "column": column,
                "count": count,
                "percentage": percentage,
            }
        )

        if percentage >= SEVERE_MISSING_THRESHOLD:

            severe_columns.append(
                {
                    "column": column,
                    "count": count,
                    "percentage": round(
                        percentage,
                        2,
                    ),
                }
            )

        elif percentage >= HIGH_MISSING_THRESHOLD:

            high_missing_columns.append(
                {
                    "column": column,
                    "count": count,
                    "percentage": round(
                        percentage,
                        2,
                    ),
                }
            )

    total_columns = _safe_int(
        validation_report.get(
            "columns",
            len(missing_values),
        ),
        len(missing_values),
    )
    total_cells = total_rows * total_columns
    overall_missing_percentage = (
        total_missing / total_cells * 100
        if total_cells > 0
        else 0.0
    )
    worst_column_percentage = max(
        (
            item["percentage"]
            for item in column_missingness
        ),
        default=0.0,
    )
    rows_with_missing_values = _safe_int(
        validation_report.get(
            "rows_with_missing_values",
            max(
                (
                    _safe_int(count)
                    for count in missing_values.values()
                ),
                default=0,
            ),
        )
    )
    max_missing_per_row = _safe_int(
        validation_report.get(
            "max_missing_per_row",
            1,
        )
    )
    affected_rows_percentage = _calculate_missing_percentage(
        rows_with_missing_values,
        total_rows,
    )
    worst_row_percentage = _calculate_missing_percentage(
        max_missing_per_row,
        total_columns,
    )

    penalty = max(
        1,
        ceil(
            sum(
                [
                    overall_missing_percentage,
                    worst_column_percentage,
                    affected_rows_percentage,
                    worst_row_percentage,
                ]
            ) / 4
        ),
    )

    column_details = ", ".join(
        [
            f"{item['column']} ({item['percentage']:.2f}%, "
            f"{item['count']:,} records)"
            for item in column_missingness
        ]
    )

    details = (
        f"{total_missing:,} missing values detected "
        f"({overall_missing_percentage:.2f}% of all cells). "
        f"{rows_with_missing_values:,} records affected; "
        f"the most incomplete record has {max_missing_per_row:,} of "
        f"{total_columns:,} fields missing "
        f"({worst_row_percentage:.2f}%). "
        f"Column missingness: {column_details}."
    )

    return {
        "score_penalty": penalty,
        "check": {
            "name": "Missing Values",
            "status": "Warning",
            "details": details,
        },
        "severe_columns": severe_columns,
        "high_missing_columns": high_missing_columns,
    }


# ============================================================
# Duplicate Assessment
# ============================================================

def _assess_duplicates(
    validation_report: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Assess duplicate-row quality.
    """

    duplicate_rows = _safe_int(
        validation_report.get(
            "duplicate_rows",
            0,
        )
    )

    if duplicate_rows == 0:

        return {
            "score_penalty": 0,
            "check": {
                "name": "Duplicate Rows",
                "status": "Passed",
                "details": "No duplicate rows found.",
            },
        }

    return {
        "score_penalty": 10,
        "check": {
            "name": "Duplicate Rows",
            "status": "Warning",
            "details": (
                f"{duplicate_rows} duplicate rows detected."
            ),
        },
    }


# ============================================================
# Optional Validation Signals
# ============================================================

def _assess_additional_signals(
    validation_report: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Interpret optional quality signals supplied by the validation
    layer.

    These fields are optional so this function remains compatible
    with the existing validation report.

    Supported signals include:

        low_variation_columns
        potential_anomalies
        anomaly_signals
        invalid_values

    The function does not require any of them to exist.
    """

    checks: List[Dict[str, Any]] = []
    penalty = 0

    # --------------------------------------------------------
    # Low-variation columns
    # --------------------------------------------------------

    low_variation = validation_report.get(
        "low_variation_columns",
        [],
    )

    if isinstance(low_variation, list) and low_variation:

        checks.append(
            {
                "name": "Low-Variation Columns",
                "status": "Review",
                "details": (
                    "Low-variation columns detected: "
                    +
                    ", ".join(
                        str(column)
                        for column in low_variation
                    )
                    + ". These columns may provide limited "
                      "analytical value."
                ),
            }
        )

        # Low variation is informational rather than a major
        # data-quality failure.
        penalty += min(
            3,
            len(low_variation),
        )

    # --------------------------------------------------------
    # Potential anomalies
    # --------------------------------------------------------

    anomaly_signals = validation_report.get(
        "potential_anomalies",
        validation_report.get(
            "anomaly_signals",
            [],
        ),
    )

    if isinstance(anomaly_signals, list) and anomaly_signals:

        checks.append(
            {
                "name": "Potential Anomalies",
                "status": "Review",
                "details": (
                    f"{len(anomaly_signals)} potential "
                    "data-quality signal(s) detected. "
                    "Review these values before drawing "
                    "business conclusions."
                ),
            }
        )

        # Anomalies are review signals, not automatic errors.
        penalty += min(
            5,
            len(anomaly_signals),
        )

    # --------------------------------------------------------
    # Invalid values
    # --------------------------------------------------------

    invalid_values = validation_report.get(
        "invalid_values",
        [],
    )

    if isinstance(invalid_values, list) and invalid_values:

        checks.append(
            {
                "name": "Invalid Values",
                "status": "Warning",
                "details": (
                    f"{len(invalid_values)} invalid-value "
                    "signal(s) detected."
                ),
            }
        )

        penalty += min(
            10,
            len(invalid_values) * 2,
        )

    return {
        "score_penalty": penalty,
        "checks": checks,
    }


# ============================================================
# Main Public API
# ============================================================

def assess_data_quality(
    validation_report: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Assess overall data quality based on validation results.

    Considers:
    - Total missing values
    - Column-level missingness
    - Duplicate rows
    - Optional low-variation signals
    - Optional anomaly signals
    - Optional invalid-value signals

    The function preserves the existing public API:

        assess_data_quality(validation_report)

    Returns:

        {
            "quality_score": int,
            "rating": str,
            "checks": list
        }

    Important:
        A quality score reflects data readiness, not whether the
        dataset is inherently useful or valid for every analysis.
    """

    if not isinstance(validation_report, dict):

        return {
            "quality_score": 0,
            "rating": "Poor",
            "checks": [
                {
                    "name": "Validation Report",
                    "status": "Warning",
                    "details": (
                        "A valid validation report was not provided."
                    ),
                }
            ],
        }

    score = 100
    checks: List[Dict[str, Any]] = []

    # --------------------------------------------------------
    # Missing values
    # --------------------------------------------------------

    missing_result = _assess_missing_values(
        validation_report
    )

    score -= missing_result["score_penalty"]

    checks.append(
        missing_result["check"]
    )

    # --------------------------------------------------------
    # Duplicate rows
    # --------------------------------------------------------

    duplicate_result = _assess_duplicates(
        validation_report
    )

    score -= duplicate_result["score_penalty"]

    checks.append(
        duplicate_result["check"]
    )

    # --------------------------------------------------------
    # Additional validation signals
    # --------------------------------------------------------

    additional_result = _assess_additional_signals(
        validation_report
    )

    score -= additional_result["score_penalty"]

    checks.extend(
        additional_result["checks"]
    )

    # --------------------------------------------------------
    # Prevent invalid score
    # --------------------------------------------------------

    score = max(
        0,
        min(
            100,
            int(score),
        ),
    )

    # --------------------------------------------------------
    # Overall rating
    # --------------------------------------------------------

    rating = _quality_rating(
        score
    )

    # --------------------------------------------------------
    # Overall status
    # --------------------------------------------------------

    overall_status = (
        "Passed"
        if all(
            check["status"] == "Passed"
            for check in checks
        )
        else "Warning"
    )

    checks.insert(
        0,
        {
            "name": "Overall Data Quality",
            "status": overall_status,
            "details": (
                f"Data quality score: {score}/100 "
                f"({rating})."
            ),
        },
    )

    return {
        "quality_score": score,
        "rating": rating,
        "checks": checks,
    }