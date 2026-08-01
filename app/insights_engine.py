import pandas as pd



def safe_format_number(value):
    """
    Safely format numeric values for insights.
    Handles None and NaN values.
    """

    if value is None:
        return "N/A"

    if pd.isna(value):
        return "N/A"

    return f"{value:,.2f}"



def generate_insights(
    business_metrics,
    outcome_result=None
):
    """
    Generate dataset-independent automatic insights.

    Designed to work across different datasets including:
    healthcare, retail, finance, HR, telecom, and operational data.
    """

    if not business_metrics:
        return [
            "No meaningful statistical insights were identified for this dataset."
        ]


    insights = []



    # ---------------------------------------------------
    # Analysis Context
    # ---------------------------------------------------

    if (
        outcome_result
        and outcome_result.get("outcome_column")
    ):

        insights.append(
            "Descriptive analysis and metric profiling were performed "
            "along with outcome-focused analysis."
        )

    else:

        insights.append(
            "Descriptive analysis and metric profiling were performed "
            "on the dataset."
        )



    # ---------------------------------------------------
    # Numeric Metric Insights
    # ---------------------------------------------------

    numeric_metrics = business_metrics.get(
        "numeric_metrics",
        {}
    )


    highest_variation = None
    highest_std = 0



    for column, values in numeric_metrics.items():

        average = values.get("average")
        minimum = values.get("minimum")
        maximum = values.get("maximum")
        std = values.get("std_dev")


        if (
            average is None
            or minimum is None
            or maximum is None
            or pd.isna(average)
            or pd.isna(minimum)
            or pd.isna(maximum)
        ):
            continue



        readable_column = (
            column
            .replace("_", " ")
            .title()
        )



        insights.append(
            f"{readable_column} has an average value of "
            f"{safe_format_number(average)} and ranges from "
            f"{safe_format_number(minimum)} to "
            f"{safe_format_number(maximum)}."
        )



        if (
            std is not None
            and not pd.isna(std)
            and std > highest_std
        ):

            highest_std = std
            highest_variation = readable_column



    if highest_variation:

        insights.append(
            f"{highest_variation} shows the highest variability "
            "among analyzed metrics and may require further investigation."
        )



    # ---------------------------------------------------
    # Category Comparison Insights
    # ---------------------------------------------------

    breakdown = business_metrics.get(
        "category_metric_breakdown",
        {}
    )


    ignored_values = {
        "",
        "-",
        "unknown",
        "n/a",
        "none",
        "nan"
    }



    category_insights = []



    for category, metrics in breakdown.items():

        for metric, results in metrics.items():


            highest = results.get(
                "highest_category"
            )


            average_values = results.get(
                "average_by_category",
                []
            )



            if (
                not highest
                or len(average_values) <= 1
            ):
                continue



            category_value = str(
                highest.get("category")
            ).strip()



            highest_average = highest.get(
                "average"
            )



            if (
                category_value.lower()
                not in ignored_values
                and highest_average is not None
            ):


                category_insights.append(

                    f"{category_value} has the highest average "
                    f"{metric.replace('_',' ')} among "
                    f"{category.replace('_',' ')} groups "
                    f"({safe_format_number(highest_average)})."

                )



    # Add only strongest category findings

    used_categories = set()


    for insight in category_insights:

        category_name = insight.split(
            " has "
        )[0]


        if category_name in used_categories:
            continue



        insights.append(
            insight
        )


        used_categories.add(
            category_name
        )


        if len(insights) >= 8:
            break



    return insights[:8]