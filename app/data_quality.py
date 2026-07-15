def assess_data_quality(validation_report):
    """
    Assess overall data quality based on validation results.
    """

    missing_values = sum(validation_report["missing_values"].values())
    duplicate_rows = validation_report["duplicate_rows"]

    score = 100
    checks = []

    # Missing values check
    if missing_values == 0:
        checks.append({
            "name": "Missing Values",
            "status": "Passed",
            "details": "No missing values found."
        })
    else:
        score -= 10
        checks.append({
            "name": "Missing Values",
            "status": "Warning",
            "details": f"{missing_values} missing values detected."
        })

    # Duplicate rows check
    if duplicate_rows == 0:
        checks.append({
            "name": "Duplicate Rows",
            "status": "Passed",
            "details": "No duplicate rows found."
        })
    else:
        score -= 10
        checks.append({
            "name": "Duplicate Rows",
            "status": "Warning",
            "details": f"{duplicate_rows} duplicate rows detected."
        })

    # Overall rating
    if score >= 95:
        rating = "Excellent"
    elif score >= 80:
        rating = "Good"
    elif score >= 60:
        rating = "Fair"
    else:
        rating = "Poor"

    report = {
        "quality_score": score,
        "rating": rating,
        "checks": checks
    }

    return report