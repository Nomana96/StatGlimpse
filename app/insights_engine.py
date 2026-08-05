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
     # Prioritize business-important metrics
    metric_priority = {
        "totalcharges": 1,
        "monthlycharges": 1,
        "revenue": 1,
        "sales": 1,
        "profit": 1,
        "amount": 1,
        "tenure": 2,
        "quantity": 2
    }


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



            # ---------------------------------------------------
            # Ignore weak comparisons
            # ---------------------------------------------------

            valid_groups = [
                item
                for item in average_values
                if item.get("average") is not None
            ]


            if len(valid_groups) > 1:


                group_sizes = [
                    item.get("count")
                    for item in valid_groups
                    if item.get("count") is not None
                ]


                if (
                    group_sizes
                    and min(group_sizes) < 50
                ):
                    continue



                max_average = max(
                    item.get("average")
                    for item in valid_groups
                )


                min_average = min(
                    item.get("average")
                    for item in valid_groups
                )


                if max_average != 0:

                    difference_percent = (
                        (max_average - min_average)
                        / abs(max_average)
                    ) * 100



                    # Ignore tiny differences

                    if difference_percent < 5:
                        continue



            if (
                category_value.lower()
                not in ignored_values
                and highest_average is not None
            ):

               category_insights.append(
    {
        "text": (
            f"{category_value} has the highest average "
            f"{metric.replace('_',' ')} among "
            f"{category.replace('_',' ')} groups "
            f"({safe_format_number(highest_average)})."
        ),
        "priority": metric_priority.get(
            metric.lower(),
            3
        )
    }
)



    # ---------------------------------------------------
# Add only strongest category findings
# Prioritize business-important metrics
# Avoid repeating same dimension
# ---------------------------------------------------

    category_insights = sorted(
        category_insights,
        key=lambda x: x["priority"]
)


    used_dimensions = set()
    used_metrics = set()


    for item in category_insights:

      insight = item["text"]


      if " among " in insight and " groups" in insight:

        dimension_name = (
            insight.split(" among ")[1]
            .split(" groups")[0]
            .strip()
        )

      else:

        dimension_name = insight



      metric_name = (
       insight.split(" average ")[1]
        .split(" among")[0]
        .strip()
      )


      if (
    dimension_name in used_dimensions
    or metric_name in used_metrics
):
       continue



      insights.append(
        insight
    )


      used_dimensions.add(
        dimension_name
    )
      
      used_metrics.add(
          metric_name
    )


      if len(insights) >= 8:
        break


    return insights[:8]