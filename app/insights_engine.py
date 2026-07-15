def generate_insights(metrics):
    """
    Generate simple business insights from calculated metrics.
    """

    insights = []

    insights.append(
        f"Total revenue is ${metrics['total_sales']:.2f}."
    )

    insights.append(
        f"The average transaction value is ${metrics['average_sale']:.2f}."
    )

    insights.append(
        f"The best-performing product is {metrics['top_product']}."
    )

    insights.append(
        f"The strongest sales region is {metrics['top_region']}."
    )

    return insights