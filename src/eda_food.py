
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # Save plots without opening GUI windows

import matplotlib.pyplot as plt
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT_DIR / "data" / "processed" / "india_food_emissions_cleaned.csv"
OUTPUT_DIR = ROOT_DIR / "reports" / "food" / "eda"


def main():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_FILE}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(DATA_FILE)

    required_columns = [
        "Item",
        "Year",
        "emissions_intensity",
        "production_quantity",
    ]

    missing_columns = set(required_columns) - set(df.columns)
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    df["Year"] = pd.to_numeric(df["Year"], errors="raise")
    df["emissions_intensity"] = pd.to_numeric(
        df["emissions_intensity"], errors="raise"
    )
    df["production_quantity"] = pd.to_numeric(
        df["production_quantity"], errors="raise"
    )

    if df[required_columns].isna().any().any():
        raise ValueError("Missing values found in required columns.")

    if (df["emissions_intensity"] < 0).any():
        raise ValueError("Negative emissions intensity values found.")

    if (df["production_quantity"] < 0).any():
        raise ValueError("Negative production quantities found.")

    if df.duplicated(subset=["Item", "Year"]).any():
        raise ValueError("Duplicate food product and year records found.")

    df = df.sort_values(["Item", "Year"])

    # Dataset overview
    items = sorted(df["Item"].unique())
    years = sorted(df["Year"].unique())

    print("\n=== Dataset overview ===")
    print(f"Food products: {df['Item'].nunique()}")
    print(f"First year: {int(min(years))}")
    print(f"Last year: {int(max(years))}")
    print(f"Total records: {len(df)}")
    print(f"Missing values: {df[required_columns].isna().sum().sum()}")

    # Descriptive statistics
    summary = df.groupby("Item")["emissions_intensity"].describe()
    summary["observed_years"] = df.groupby("Item")["Year"].count()
    summary.to_csv(OUTPUT_DIR / "summary_statistics.csv")

    print("\n=== Emissions intensity by food product ===")
    print(summary.round(3).to_string())

    # 1. Emissions intensity over time for each food product.
    fig, ax = plt.subplots(figsize=(13, 6))

    for item, group in df.groupby("Item"):
        ax.plot(
            group["Year"],
            group["emissions_intensity"],
            linewidth=1.5,
            label=item,
        )

    ax.set(
        title="India Food Emissions Intensity Over Time",
        xlabel="Year",
        ylabel="Emissions intensity (kg CO2eq/kg)",
    )
    ax.legend(fontsize=8, bbox_to_anchor=(1.02, 1), loc="upper left")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "emissions_over_time.png", dpi=150,
                bbox_inches="tight")
    plt.close(fig)

    # 2. Distribution of emissions intensity by food product.
    boxplot_data = [
        group["emissions_intensity"].values
        for _, group in df.groupby("Item")
    ]
    labels = [
        item for item, _ in df.groupby("Item")
    ]

    fig, ax = plt.subplots(figsize=(13, 6))
    ax.boxplot(boxplot_data, tick_labels=labels, showfliers=True)
    ax.set(
        title="Emissions Intensity Distribution by Food Product",
        xlabel="Food product",
        ylabel="Emissions intensity (kg CO2eq/kg)",
    )
    ax.tick_params(axis="x", rotation=70)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "emissions_distribution.png", dpi=150)
    plt.close(fig)

    # 3. Production quantity over time.
    fig, ax = plt.subplots(figsize=(13, 6))

    for item, group in df.groupby("Item"):
        ax.plot(
            group["Year"],
            group["production_quantity"],
            linewidth=1.5,
            label=item,
        )

    ax.set(
        title="India Food Production Over Time",
        xlabel="Year",
        ylabel="Production quantity (dataset units)",
    )
    ax.legend(fontsize=8, bbox_to_anchor=(1.02, 1), loc="upper left")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "production_over_time.png", dpi=150,
                bbox_inches="tight")
    plt.close(fig)

    # 4. Average emissions intensity by food product.
    average_emissions = (
        df.groupby("Item")["emissions_intensity"]
        .mean()
        .sort_values()
    )

    fig, ax = plt.subplots(figsize=(11, 6))
    average_emissions.plot(kind="barh", ax=ax)
    ax.set(
        title="Average Emissions Intensity by Food Product",
        xlabel="Emissions intensity (kg CO2eq/kg)",
        ylabel="Food product",
    )
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "average_emissions_by_food.png", dpi=150)
    plt.close(fig)

    print(f"\nEDA outputs saved to: {OUTPUT_DIR}")
    print("Review the charts before selecting model features.")


if __name__ == "__main__":
    main()
