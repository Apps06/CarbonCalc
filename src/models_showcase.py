"""
CarbonCalc - Standalone Python Model Training & Evaluation Showcase
-------------------------------------------------------------------
This script demonstrates the training, evaluation, and comparison of all four
forecasting models in clean, pure Python using scikit-learn and pandas.

Dataset: CEEW Indian Smart-Meter Telemetry (Household BR28, Bareilly, UP)
Split: Chronological 80% Train (620 days) / 20% Held-Out Test (156 days)

Usage:
    python3 src/models_showcase.py
"""

from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import joblib

DATA_PATH = Path("data/processed/br28_features.csv")
MODELS_DIR = Path("models")

# 1. Feature Definition
FEATURES = ["lag_1", "lag_7", "rolling_mean_7", "day_of_week", "month"]
TARGET = "target_kwh"

def load_and_split_data():
    """Load time-series dataset and perform chronological 80/20 train/test split."""
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Feature dataset not found at {DATA_PATH}")

    df = pd.read_csv(DATA_PATH, parse_dates=["date"])
    df = df.sort_values("date").reset_index(drop=True)

    X = df[FEATURES]
    y = df[TARGET]

    # Chronological split to prevent temporal data leakage
    split_idx = int(len(df) * 0.8)
    X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

    print("=" * 65)
    print("  CarbonCalc: Smart-Meter Electricity Forecasting Models")
    print("=" * 65)
    print(f"Total Observations : {len(df)} days (CEEW Meter BR28, Bareilly)")
    print(f"Training Set       : {len(X_train)} days ({df['date'].iloc[0].date()} to {df['date'].iloc[split_idx-1].date()})")
    print(f"Testing Set        : {len(X_test)} days ({df['date'].iloc[split_idx].date()} to {df['date'].iloc[-1].date()})")
    print("-" * 65)

    return X_train, X_test, y_train, y_test


def evaluate_model(name: str, model, X_train, y_train, X_test, y_test):
    """Fit a model on training data and evaluate metrics on held-out test data."""
    # Train
    model.fit(X_train, y_train)

    # Predict
    preds = model.predict(X_test)

    # Metrics
    mae = mean_absolute_error(y_test, preds)
    rmse = np.sqrt(mean_squared_error(y_test, preds))
    r2 = r2_score(y_test, preds)

    return {
        "model_name": name,
        "model_object": model,
        "mae_kwh": mae,
        "rmse_kwh": rmse,
        "r2_score": r2,
        "predictions": preds,
    }


def main():
    X_train, X_test, y_train, y_test = load_and_split_data()

    # Define the 4 model architectures
    models_to_train = {
        # Model 1: Baseline Sanity Check
        "Mean Baseline": DummyRegressor(
            strategy="mean"
        ),

        # Model 2: Ridge Regression (L2 Regularized Linear Model) - Champion
        "Ridge Regression": Ridge(
            alpha=1.0,
            random_state=42
        ),

        # Model 3: Random Forest (Bagging Ensemble)
        "Random Forest": RandomForestRegressor(
            n_estimators=200,
            max_depth=8,
            min_samples_leaf=3,
            random_state=42,
            n_jobs=-1
        ),

        # Model 4: Gradient Boosting (Sequential Residual Learning)
        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=100,
            learning_rate=0.05,
            max_depth=2,
            random_state=42
        ),
    }

    results = []
    for name, model in models_to_train.items():
        res = evaluate_model(name, model, X_train, y_train, X_test, y_test)
        results.append(res)
        print(f"[{name}]")
        print(f"   MAE  : {res['mae_kwh']:.3f} kWh")
        print(f"   RMSE : {res['rmse_kwh']:.3f} kWh")
        print(f"   R²   : {res['r2_score']:.3f}")
        print()

    # Sort results by lowest MAE
    results.sort(key=lambda x: x["mae_kwh"])
    champion = results[0]

    print("=" * 65)
    print("  Model Comparison Benchmark Summary (Ranked by Test MAE)")
    print("=" * 65)
    print(f"{'Rank':<5} {'Model Name':<22} {'MAE (kWh)':<12} {'RMSE (kWh)':<12} {'R² Score':<10}")
    print("-" * 65)
    for rank, r in enumerate(results, start=1):
        champ_tag = " (Champion)" if rank == 1 else ""
        print(f"{rank:<5} {r['model_name'] + champ_tag:<22} {r['mae_kwh']:<12.3f} {r['rmse_kwh']:<12.3f} {r['r2_score']:<10.3f}")
    print("-" * 65)
    print(f"Champion Model Selected : {champion['model_name']}")
    print(f"Optimal Test Error      : MAE = {champion['mae_kwh']:.3f} kWh / day")
    print("=" * 65)

    # Save champion model to disk
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    champion_path = MODELS_DIR / "champion_model.joblib"
    joblib.dump(champion["model_object"], champion_path)
    print(f"Saved champion model to: {champion_path}")

    # Demo sample prediction
    sample_input = pd.DataFrame([{
        "lag_1": 1.64,
        "lag_7": 2.76,
        "rolling_mean_7": 2.30,
        "day_of_week": 2,  # Wednesday
        "month": 8,        # August (Monsoon)
    }])
    pred_kwh = float(champion["model_object"].predict(sample_input)[0])
    pred_co2 = pred_kwh * 0.716  # CEA grid emission factor
    pred_cost = pred_kwh * 6.50  # UPPCL top domestic slab

    print("\nLive Inference Demonstration with Champion Model:")
    print(f"Input Telemetry : lag_1=1.64 kWh, lag_7=2.76 kWh, 7d_mean=2.30 kWh, August Wednesday")
    print(f"Predicted Tomorrow Consumption : {pred_kwh:.2f} kWh")
    print(f"Estimated Carbon Emissions    : {pred_co2:.2f} kg CO2e (CEA Factor: 0.716 kg/kWh)")
    print(f"Estimated Daily Electricity Tariff: Rs {pred_cost:.2f}")


if __name__ == "__main__":
    main()
