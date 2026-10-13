from pathlib import Path

import mlflow
import mlflow.sklearn
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error

DATA_FILE = Path("data/processed/br28_features.csv")
REPORT_DIR = Path("reports/models")
RESULTS_FILE = REPORT_DIR / "model_comparison.csv"

FEATURE_COLUMNS = [
    "lag_1",
    "lag_7",
    "rolling_mean_7",
    "day_of_week",
    "month",
]
TARGET_COLUMN = "target_kwh"


def main():
    df = pd.read_csv(DATA_FILE, parse_dates=["date"])
    df = df.sort_values("date").reset_index(drop=True)

    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]

    # Keep time order: train on earlier dates, test on later dates.
    split_index = int(len(df) * 0.8)
    X_train, X_test = X.iloc[:split_index], X.iloc[split_index:]
    y_train, y_test = y.iloc[:split_index], y.iloc[split_index:]

    models = {
        "Mean baseline": (
            DummyRegressor(strategy="mean"),
            {"strategy": "mean"},
        ),
        "Random Forest": (
            RandomForestRegressor(
                n_estimators=200,
                max_depth=8,
                min_samples_leaf=3,
                random_state=42,
                n_jobs=-1,
            ),
            {
                "n_estimators": 200,
                "max_depth": 8,
                "min_samples_leaf": 3,
                "random_state": 42,
            },
        ),
        "Gradient Boosting": (
            GradientBoostingRegressor(
                n_estimators=100,
                learning_rate=0.05,
                max_depth=2,
                random_state=42,
            ),
            {
                "n_estimators": 100,
                "learning_rate": 0.05,
                "max_depth": 2,
                "random_state": 42,
            },
        ),
    }

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    mlflow.set_tracking_uri("sqlite:///mlflow.db")
    
    mlflow.set_experiment("CarbonCalc-BR28-Forecasting")

    results = []

    print(f"Training rows: {len(X_train)}")
    print(f"Testing rows:  {len(X_test)}")
    print(
        f"Test period: {df['date'].iloc[split_index].date()} "
        f"to {df['date'].iloc[-1].date()}"
    )

    for name, (model, params) in models.items():
        with mlflow.start_run(run_name=name):
            mlflow.log_params(params)
            mlflow.log_param("feature_columns", ",".join(FEATURE_COLUMNS))
            mlflow.log_param("target", TARGET_COLUMN)
            mlflow.log_param("train_rows", len(X_train))
            mlflow.log_param("test_rows", len(X_test))
            mlflow.log_param(
                "test_start", str(df["date"].iloc[split_index].date())
            )
            mlflow.log_param(
                "test_end", str(df["date"].iloc[-1].date())
            )

            model.fit(X_train, y_train)
            predictions = model.predict(X_test)

            mae = mean_absolute_error(y_test, predictions)
            rmse = mean_squared_error(y_test, predictions) ** 0.5

            mlflow.log_metric("mae_kwh", mae)
            mlflow.log_metric("rmse_kwh", rmse)

            # Save model artefacts so a run can be inspected later.
            # mlflow.sklearn.log_model(
            #     model,
            #     name="model",
            #     input_example=X_train.head(3),
            # )

            results.append({
                "model": name,
                "mae_kwh": mae,
                "rmse_kwh": rmse,
            })

            print(f"\n{name}")
            print(f"  MAE:  {mae:.3f} kWh")
            print(f"  RMSE: {rmse:.3f} kWh")
            print(f"  MLflow run ID: {mlflow.active_run().info.run_id}")

    results_df = pd.DataFrame(results).sort_values("mae_kwh")
    results_df.to_csv(RESULTS_FILE, index=False)

    print("\n=== Model comparison ===")
    print(results_df.to_string(index=False))
    print(f"\nResults saved to: {RESULTS_FILE}")
    print("MLflow experiment: CarbonCalc-BR28-Forecasting")


if __name__ == "__main__":
    main()
