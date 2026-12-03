from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # Save plots without opening GUI windows

import matplotlib.pyplot as plt
import pandas as pd

DATA_FILE = Path("data/processed/bareilly_br28_daily.csv")
OUTPUT_DIR = Path("reports/eda")


def main():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_FILE}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(DATA_FILE, parse_dates=["date"])
    df["daily_kwh"] = pd.to_numeric(df["daily_kwh"], errors="raise")
    df = df.sort_values("date").set_index("date")

    if df.index.has_duplicates:
        raise ValueError("Duplicate dates found.")
    if df["daily_kwh"].isna().any():
        raise ValueError("Missing consumption values found.")
    if (df["daily_kwh"] < 0).any():
        raise ValueError("Negative consumption values found.")

    # Restore the calendar so absent dates remain visible as gaps.
    daily = df.asfreq("D")
    observed = daily["daily_kwh"].dropna()

    missing_dates = daily.index[daily["daily_kwh"].isna()]
    missing_dates = pd.DataFrame({"missing_date": missing_dates})
    missing_dates.to_csv(OUTPUT_DIR / "missing_dates.csv", index=False)

    # Descriptive statistics
    summary = observed.describe().to_frame(name="daily_kwh")
    summary.loc["observed_days"] = observed.count()
    summary.loc["missing_calendar_days"] = len(missing_dates)
    summary.loc["zero_consumption_days"] = (observed == 0).sum()
    summary.to_csv(OUTPUT_DIR / "summary_statistics.csv")

    print("\n=== Dataset overview ===")
    print(f"First date: {daily.index.min().date()}")
    print(f"Last date:  {daily.index.max().date()}")
    print(f"Observed days: {observed.count()}")
    print(f"Missing calendar days: {len(missing_dates)}")
    print(f"Zero-consumption days: {(observed == 0).sum()}")
    print("\n=== Descriptive statistics (kWh/day) ===")
    print(observed.describe().round(3).to_string())

    # 1. Daily consumption over time, with a 7-day rolling mean.
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(
        daily.index,
        daily["daily_kwh"],
        linewidth=0.8,
        label="Observed daily consumption",
    )
    ax.plot(
        daily.index,
        daily["daily_kwh"].rolling(7, min_periods=5).mean(),
        linewidth=2,
        label="7-day rolling mean",
    )
    ax.set(
        title="BR28 Daily Electricity Consumption",
        xlabel="Date",
        ylabel="Electricity (kWh/day)",
    )
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "daily_consumption.png", dpi=150)
    plt.close(fig)

    # 2. Distribution of observed daily consumption.
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(observed, bins=30, edgecolor="black")
    ax.set(
        title="Distribution of Daily Electricity Consumption",
        xlabel="Electricity (kWh/day)",
        ylabel="Number of days",
    )
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "consumption_distribution.png", dpi=150)
    plt.close(fig)

    # 3. Compare observed consumption by day of week.
    weekday_names = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ]
    weekday_data = [
        observed[observed.index.dayofweek == day].values for day in range(7)
    ]

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.boxplot(weekday_data, tick_labels=weekday_names, showfliers=True)
    ax.set(
        title="Daily Consumption by Day of Week",
        xlabel="Day of week",
        ylabel="Electricity (kWh/day)",
    )
    ax.tick_params(axis="x", rotation=25)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "weekday_consumption.png", dpi=150)
    plt.close(fig)

    print(f"\nEDA outputs saved to: {OUTPUT_DIR}")
    print("Review the charts before deciding which features to use.")


if __name__ == "__main__":
    main()
