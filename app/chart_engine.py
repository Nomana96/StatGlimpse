import matplotlib.pyplot as plt


def generate_charts(df):
    """
    Automatically generate charts based on dataset structure.
    """

    charts_created = []

    numeric_columns = df.select_dtypes(include="number").columns
    categorical_columns = df.select_dtypes(
        include=["object", "category", "bool"]
    ).columns

    # 1. Histograms for numeric columns
    for column in numeric_columns[:3]:
        plt.figure(figsize=(8, 5))

        df[column].hist()

        plt.title(f"Distribution of {column}")
        plt.xlabel(column)
        plt.ylabel("Frequency")

        plt.tight_layout()
        plt.show()

        charts_created.append(
            f"Histogram created for {column}"
        )

    # 2. Bar chart for categorical + numeric
    if len(categorical_columns) > 0 and len(numeric_columns) > 0:

        category = categorical_columns[0]
        value = numeric_columns[0]

        grouped_data = (
            df.groupby(category)[value]
            .sum()
            .sort_values(ascending=False)
            .head(10)
        )

        plt.figure(figsize=(8, 5))

        grouped_data.plot(kind="bar")

        plt.title(f"{value} by {category}")
        plt.xlabel(category)
        plt.ylabel(value)

        plt.tight_layout()
        plt.show()

        charts_created.append(
            f"Bar chart created: {value} by {category}"
        )

    # 3. Correlation heatmap for multiple numeric columns
    if len(numeric_columns) > 1:

        plt.figure(figsize=(8, 6))

        correlation = df[numeric_columns].corr()

        plt.imshow(correlation)

        plt.colorbar()

        plt.xticks(
            range(len(numeric_columns)),
            numeric_columns,
            rotation=90
        )

        plt.yticks(
            range(len(numeric_columns)),
            numeric_columns
        )

        plt.title("Correlation Heatmap")

        plt.tight_layout()
        plt.show()

        charts_created.append(
            "Correlation heatmap created"
        )

    return charts_created