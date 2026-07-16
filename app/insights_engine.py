def generate_insights(statistics):
    """
    Generate general insights from statistical analysis.
    Works with any dataset.
    """

    insights = []

    # Number of analyzed columns
    insights.append(
        f"The dataset contains {len(statistics)} numeric columns analyzed."
    )

    for column, values in statistics.items():

        mean = values["mean"]
        minimum = values["minimum"]
        maximum = values["maximum"]
        std = values["standard_deviation"]

        # Range observation
        insights.append(
            f"{column} ranges from {minimum:.2f} to {maximum:.2f} "
            f"with an average of {mean:.2f}."
        )

        # Variability observation
        if std > mean:
            insights.append(
                f"{column} shows high variation compared to its average."
            )

    return insights