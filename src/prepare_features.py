from pathlib import Path

import pandas as pd

INPUT_FILE = Path("data/processed/bareilly_br28_daily.csv")
OUTPUT_FILE = Path("data/processed/br28_features.csv")


def main():
    df = pd.read_csv(INPUT_FILE, parse_dates=["date"])
    df["daily_kwh"] = pd.to_numeric(df["daily_kwh"], errors="raise")
    df = df.sort_values("date")

    if df["date"].duplicated().any():
        raise ValueError("Duplicate dates found.")
    if df["daily_kwh"].isna().any():
        raise ValueError("Missing consumption values found.")
    if (df["daily_kwh"] < 0).any():
        raise ValueError("Negative consumption values found.")

    # Restore missing calendar dates as NaN, not zero.
    daily = df.set_index("date")["daily_kwh"].asfreq("D").rename("daily_kwh")

    features = pd.DataFrame(index=daily.index)

    # Predict consumption on date t using only earlier observations.
    features["lag_1"] = daily.shift(1)
    features["lag_7"] = daily.shift(7)
    features["rolling_mean_7"] = daily.shift(1).rolling(7).mean()

    # Calendar features are known in advance.
    features["day_of_week"] = features.index.dayofweek
    features["month"] = features.index.month

    # Target is actual consumption on the date being predicted.
    features["target_kwh"] = daily

    # Missing target dates and unavailable historical features are excluded.
    model_data = features.dropna().copy()
    model_data.index.name = "date"

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    model_data.to_csv(OUTPUT_FILE)

    print("Feature preparation complete.")
    print(f"Output: {OUTPUT_FILE}")
    print(f"Rows available for modelling: {len(model_data)}")
    print(
        f"Date range: {model_data.index.min().date()} "
        f"to {model_data.index.max().date()}"
    )
    print("\nFeature columns:")
    print(model_data.columns.tolist())
    print("\nPreview:")
    print(model_data.head().round(3).to_string())
    print("\nMissing values:")
    print(model_data.isna().sum().to_string())


if __name__ == "__main__":
    main()
