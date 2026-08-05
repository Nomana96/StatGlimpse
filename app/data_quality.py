def assess_data_quality(validation_report):
    """
    Assess overall data quality based on validation results.

    Considers:
    - Total missing values
    - Column-level severe missingness
    - Duplicate rows
    """

    missing_values = sum(
        validation_report["missing_values"].values()
    )

    duplicate_rows = validation_report["duplicate_rows"]

    total_rows = validation_report.get(
        "total_rows",
        None
    )

    score = 100
    checks = []


    # ---------------------------------------------------
    # Missing Values Check
    # ---------------------------------------------------

    missing_columns = validation_report["missing_values"]


    if missing_values == 0:

        checks.append({
            "name": "Missing Values",
            "status": "Passed",
            "details": "No missing values found."
        })


    else:

        # Base missing value penalty
        score -= 10


        severe_missing_columns = []


        if total_rows:

            for column, count in missing_columns.items():

                if count > 0:

                    missing_percent = (
                        count / total_rows
                    ) * 100


                    # Columns with extreme missingness
                    if missing_percent >= 80:

                        severe_missing_columns.append(
                            {
                                "column": column,
                                "percentage": round(
                                    missing_percent,
                                    2
                                )
                            }
                        )


                        # Additional penalty
                        score -= 10


        details = (
            f"{missing_values} missing values detected."
        )


        if severe_missing_columns:

            details += (
                " Severe missingness detected: "
                +
                ", ".join(
                    [
                        f"{item['column']} "
                        f"({item['percentage']}%)"
                        for item in severe_missing_columns
                    ]
                )
            )


        checks.append({
            "name": "Missing Values",
            "status": "Warning",
            "details": details
        })



    # ---------------------------------------------------
    # Duplicate Rows Check
    # ---------------------------------------------------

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



    # Prevent invalid scores

    score = max(score, 0)



    # ---------------------------------------------------
    # Overall Rating
    # ---------------------------------------------------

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