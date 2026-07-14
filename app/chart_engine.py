import matplotlib.pyplot as plt


def sales_by_product_chart(df):
    """
    Create a bar chart showing sales by product.
    """

    sales_data = df.groupby("Product")["Sales"].sum()

    plt.figure(figsize=(8, 5))
    sales_data.plot(kind="bar")

    plt.title("Sales by Product")
    plt.xlabel("Product")
    plt.ylabel("Total Sales")

    plt.tight_layout()

    return plt