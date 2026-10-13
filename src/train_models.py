import json
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

DATA_FILE = Path("data/processed/br28_features.csv")
REPORT_DIR = Path("reports/models")
RESULTS_FILE = REPORT_DIR / "model_comparison.csv"
MODEL_DIR = Path("models")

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
        "Ridge Regression": (
            Ridge(alpha=1.0, random_state=42),
            {"alpha": 1.0, "random_state": 42},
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
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    mlflow.set_tracking_uri("sqlite:///mlflow.db")
    mlflow.set_experiment("CarbonCalc-BR28-Forecasting")

    results = []
    trained_models = {}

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
            r2 = r2_score(y_test, predictions)

            mlflow.log_metric("mae_kwh", mae)
            mlflow.log_metric("rmse_kwh", rmse)
            mlflow.log_metric("r2_score", r2)

            # Log model artifact to MLflow
            try:
                mlflow.sklearn.log_model(
                    sk_model=model,
                    artifact_path="model",
                    input_example=X_train.head(3),
                )
            except Exception as e:
                print(f"  Note: MLflow model logging warning: {e}")

            results.append({
                "model": name,
                "mae_kwh": mae,
                "rmse_kwh": rmse,
                "r2_score": r2,
            })
            trained_models[name] = model

            print(f"\n{name}")
            print(f"  MAE:  {mae:.3f} kWh")
            print(f"  RMSE: {rmse:.3f} kWh")
            print(f"  R²:   {r2:.3f}")
            print(f"  MLflow run ID: {mlflow.active_run().info.run_id}")

    results_df = pd.DataFrame(results).sort_values("mae_kwh")
    results_df.to_csv(RESULTS_FILE, index=False)

    champion_name = results_df.iloc[0]["model"]
    champion_model = trained_models[champion_name]
    champion_path = MODEL_DIR / "champion_model.joblib"
    joblib.dump(champion_model, champion_path)

    # Save all candidate models for live multi-model demo showcase
    for m_name, m_obj in trained_models.items():
        clean_file_name = m_name.lower().replace(" ", "_") + ".joblib"
        joblib.dump(m_obj, MODEL_DIR / clean_file_name)

    metadata = {
        "champion_model": champion_name,
        "metrics": {
            "mae_kwh": float(results_df.iloc[0]["mae_kwh"]),
            "rmse_kwh": float(results_df.iloc[0]["rmse_kwh"]),
            "r2_score": float(results_df.iloc[0]["r2_score"]),
        },
        "feature_columns": FEATURE_COLUMNS,
        "target_column": TARGET_COLUMN,
        "train_rows": len(X_train),
        "test_rows": len(X_test),
        "test_start": str(df["date"].iloc[split_index].date()),
        "test_end": str(df["date"].iloc[-1].date()),
        "champion_file": str(champion_path.name),
    }

    metadata_path = MODEL_DIR / "model_metadata.json"
    with open(metadata_path, "w") as f:
        json.dump(metadata, f, indent=2)

    print("\n=== Model comparison ===")
    print(results_df.to_string(index=False))
    print(f"\nResults saved to: {RESULTS_FILE}")
    print(f"Champion model saved to: {champion_path}")
    print(f"Model metadata saved to: {metadata_path}")
    print("MLflow experiment: CarbonCalc-BR28-Forecasting")


if __name__ == "__main__":
    main()
