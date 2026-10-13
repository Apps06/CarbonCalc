
from pathlib import Path

import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT_DIR / "data" / "processed" / "india_food_emissions_cleaned.csv"
OUTPUT_DIR = ROOT_DIR / "reports" / "food"
OUTPUT_PATH = OUTPUT_DIR / "evaluation_by_food.csv"


def calculate_metrics(actual, predictions):
    mae = mean_absolute_error(actual, predictions)
    rmse = mean_squared_error(actual, predictions) ** 0.5
    return mae, rmse


def evaluate_food_models():
    df = pd.read_csv(DATA_PATH)
    results = []

    for item, group in df.groupby("Item"):
        group = group.sort_values("Year").copy()

        if len(group) < 10:
            continue

        split_index = int(len(group) * 0.8)
        train = group.iloc[:split_index]
        test = group.iloc[split_index:]

        features = ["Year", "production_quantity"]
        target = "emissions_intensity"
        actual = test[target]

        # Baseline 1: training-set mean
        mean_predictions = [train[target].mean()] * len(test)

        # Baseline 2: last observed training value
        last_value = train[target].iloc[-1]
        persistence_predictions = [last_value] * len(test)

        # Model: Random Forest
        model = RandomForestRegressor(
            n_estimators=200,
            random_state=42
        )
        model.fit(train[features], train[target])
        rf_predictions = model.predict(test[features])

        mean_mae, mean_rmse = calculate_metrics(
            actual, mean_predictions
        )
        persistence_mae, persistence_rmse = calculate_metrics(
            actual, persistence_predictions
        )
        rf_mae, rf_rmse = calculate_metrics(
            actual, rf_predictions
        )

        best_baseline_mae = min(mean_mae, persistence_mae)

        improvement = (
            (best_baseline_mae - rf_mae) / best_baseline_mae * 100
            if best_baseline_mae != 0 else 0
        )

        results.append({
            "Item": item,
            "Train_rows": len(train),
            "Test_rows": len(test),
            "Train_until_year": int(train["Year"].max()),
            "Test_from_year": int(test["Year"].min()),
            "Test_to_year": int(test["Year"].max()),
            "Mean_Baseline_MAE": mean_mae,
            "Persistence_MAE": persistence_mae,
            "RandomForest_MAE": rf_mae,
            "Mean_Baseline_RMSE": mean_rmse,
            "Persistence_RMSE": persistence_rmse,
            "RandomForest_RMSE": rf_rmse,
            "RF_MAE_improvement_vs_best_baseline_percent": improvement,
        })

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    results_df = pd.DataFrame(results)
    results_df.to_csv(OUTPUT_PATH, index=False)

    print("Food Emissions: Three-Model Evaluation")
    print(results_df.round(4).to_string(index=False))

    if not results_df.empty:
        wins = (
            results_df["RandomForest_MAE"]
            < results_df[["Mean_Baseline_MAE", "Persistence_MAE"]].min(axis=1)
        ).sum()

        print(
            f"\nRandom Forest beats both baselines on "
            f"{wins}/{len(results_df)} food products."
        )

    print(f"Saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    evaluate_food_models()
