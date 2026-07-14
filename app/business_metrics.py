def calculate_metrics(df):
    """
    Calculate key business metrics from sales data.
    """

    metrics = {
        "total_sales": df["Sales"].sum(),
        "average_sale": df["Sales"].mean(),
        "total_transactions": len(df),
        "top_product": df.groupby("Product")["Sales"].sum().idxmax(),
        "top_region": df.groupby("Region")["Sales"].sum().idxmax()
    }

    return metrics