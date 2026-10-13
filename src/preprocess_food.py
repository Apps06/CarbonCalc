
from pathlib import Path

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent

RAW_PATH = ROOT_DIR / "data" / "raw" / "india_food_emissions.csv"
OUTPUT_DIR = ROOT_DIR / "data" / "processed"
OUTPUT_PATH = OUTPUT_DIR / "india_food_emissions_cleaned.csv"


def preprocess_food_data():
    df = pd.read_csv(RAW_PATH)

    # Keep records for India
    df = df[df["Area"] == "India"].copy()

    # Keep only the two required elements
    required_elements = [
        "Emissions intensity",
        "Production",
    ]
    df = df[df["Element"].isin(required_elements)].copy()

    # Keep the columns needed for modelling
    df = df[
        ["Area", "Item", "Year", "Element", "Unit", "Value", "Flag"]
    ]

    # Convert numeric columns
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    df["Value"] = pd.to_numeric(df["Value"], errors="coerce")

    # Remove invalid records
    df = df.dropna(subset=["Item", "Year", "Element", "Value"])
    df = df.drop_duplicates(
        subset=["Area", "Item", "Year", "Element"]
    )

    # Separate emissions and production records
    emissions = df[df["Element"] == "Emissions intensity"].copy()
    production = df[df["Element"] == "Production"].copy()

    # Match production to emissions by food item and year
    production = production[["Item", "Year", "Value"]].rename(
        columns={"Value": "production_quantity"}
    )

    cleaned = emissions.rename(
        columns={"Value": "emissions_intensity", "Unit": "emissions_unit"}
    )

    cleaned = cleaned.merge(
        production,
        on=["Item", "Year"],
        how="left",
        validate="one_to_one",
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(OUTPUT_PATH, index=False)

    print(f"Original rows: {len(pd.read_csv(RAW_PATH))}")
    print(f"Emissions records: {len(emissions)}")
    print(f"Production records: {len(production)}")
    print(f"Cleaned rows: {len(cleaned)}")
    print(f"Missing production values: {cleaned['production_quantity'].isna().sum()}")
    print(f"Saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    preprocess_food_data()
