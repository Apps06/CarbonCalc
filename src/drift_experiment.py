#!/usr/bin/env python3
"""
CarbonCalc - Model Drift & Degradation Experiment Engine (Phase 3 Requirement 4)
================================================================================
Systematically simulates sensor calibration drift, seasonal load surges, and noise
to measure model performance degradation (MAE, RMSE, R²) and verify the Kolmogorov-Smirnov
drift detection tripwire and automated retraining trigger thresholds.
"""

import json
import os
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp, wasserstein_distance
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import joblib
import mlflow

from evidently import Report
from evidently.presets import DataDriftPreset

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "processed" / "br28_features.csv"
MODEL_PATH = BASE_DIR / "models" / "champion_model.joblib"
REPORT_DIR = BASE_DIR / "reports" / "drift"
REPORT_CSV = REPORT_DIR / "degradation_benchmark.csv"
PERIOD_REPORT_CSV = REPORT_DIR / "chronological_window_benchmark.csv"
REPORT_JSON = REPORT_DIR / "degradation_experiment.json"
MLFLOW_EXPERIMENT_NAME = os.getenv("MLFLOW_EXPERIMENT_NAME", "CarbonCalc-BR28-Forecasting")

FEATURE_COLUMNS = ["lag_1", "lag_7", "rolling_mean_7", "day_of_week", "month"]


def run_degradation_experiment():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Feature dataset not found: {DATA_PATH}")
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Champion model not found: {MODEL_PATH}")

    df = (
        pd.read_csv(DATA_PATH, parse_dates=["date"])
        .sort_values("date")
        .reset_index(drop=True)
    )
    split_idx = int(len(df) * 0.8)
    train_df = df.iloc[:split_idx]
    test_df = df.iloc[split_idx:].copy()

    # evidently expects reference and current data to have matching feature columns
    reference_data = train_df[FEATURE_COLUMNS].copy()
    current_data = test_df[FEATURE_COLUMNS].copy()

    drift_report = Report(metrics=[DataDriftPreset()])
    drift_result = drift_report.run(
        reference_data=reference_data,
        current_data=current_data,
    )

    evidently_json = REPORT_DIR / "evidently_drift_report.json"
    evidently_html = REPORT_DIR / "evidently_drift_report.html"

    drift_result.save_json(str(evidently_json))
    drift_result.save_html(str(evidently_html))

    model = joblib.load(MODEL_PATH)
    y_test = test_df["target_kwh"].values
    baseline_lag1 = train_df["lag_1"].values

    # Compare the fixed Champion across consecutive windows in the held-out period.
    period_results = []
    window_indices = np.array_split(np.arange(len(test_df)), 4)
    for window_number, indices in enumerate(window_indices, start=1):
        if len(indices) == 0:
            continue
        window_df = test_df.iloc[indices]
        X_window = window_df[FEATURE_COLUMNS]
        y_window = window_df["target_kwh"].values
        window_predictions = np.maximum(0.0, model.predict(X_window))
        window_ks, window_p = ks_2samp(baseline_lag1, X_window["lag_1"].values)

        window_report = Report(metrics=[DataDriftPreset()]).run(
            reference_data=train_df[FEATURE_COLUMNS].copy(),
            current_data=X_window.copy(),
        )
        window_metrics = window_report.dict().get("metrics", [])
        window_drifted_features = []
        for metric in window_metrics:
            metric_name = metric.get("metric_name", "")
            if metric_name.startswith("ValueDrift(column=") and float(metric["value"]) < 0.05:
                window_drifted_features.append(
                    metric_name.split("column=", 1)[1].split(",", 1)[0]
                )

        period_results.append({
            "window": f"window_{window_number}",
            "start_date": str(window_df["date"].min().date()),
            "end_date": str(window_df["date"].max().date()),
            "rows": len(window_df),
            "mae_kwh": float(mean_absolute_error(y_window, window_predictions)),
            "rmse_kwh": float(np.sqrt(mean_squared_error(y_window, window_predictions))),
            "r2_score": float(r2_score(y_window, window_predictions)),
            "ks_statistic_d": float(window_ks),
            "ks_p_value": float(window_p),
            "evidently_drifted_features": window_drifted_features,
        })

    pd.DataFrame(period_results).to_csv(PERIOD_REPORT_CSV, index=False)

    experiments = [
        (
            "Clean Baseline (No Drift)",
            0.0,
            0.0,
            "Normal operating conditions (May-Oct 2021)",
        ),
        (
            "Mild Sensor Bias (+10% drift)",
            0.10,
            0.0,
            "Progressive smart-meter calibration error",
        ),
        (
            "Moderate Seasonal Surge (+30% drift)",
            0.30,
            0.0,
            "Monsoon humidity & elevated ceiling fan load",
        ),
        (
            "Severe Heatwave Anomaly (+60% drift)",
            0.60,
            0.0,
            "Peak summer cooling crisis",
        ),
        (
            "High Noise Telemetry (+15% noise sigma)",
            0.0,
            1.5,
            "Cellular packet transmission distortion",
        ),
    ]

    results = []
    rng = np.random.default_rng(42)

    for name, shift_pct, noise_scale, description in experiments:
        X_eval = test_df[FEATURE_COLUMNS].copy()

        # Apply systematic drift/noise to continuous load features
        for col in ["lag_1", "lag_7", "rolling_mean_7"]:
            if shift_pct > 0.0:
                X_eval[col] = X_eval[col] * (1.0 + shift_pct)
            if noise_scale > 0.0:
                X_eval[col] = np.maximum(
                    0.0,
                    X_eval[col] + rng.normal(0, noise_scale, size=len(X_eval)),
                )

        scenario_report = Report(metrics=[DataDriftPreset()])
        scenario_result = scenario_report.run(
            reference_data=train_df[FEATURE_COLUMNS].copy(),
            current_data=X_eval[FEATURE_COLUMNS].copy(),
        )

        scenario_metrics = scenario_result.dict().get("metrics", [])

        drifted_features = []
        feature_p_values = {}

        for metric in scenario_metrics:
            metric_name = metric.get("metric_name", "")
            if not metric_name.startswith("ValueDrift(column="):
                continue

            feature = metric_name.split("column=", 1)[1].split(",", 1)[0]
            p_value = float(metric["value"])
            feature_p_values[feature] = p_value

            if p_value < 0.05:
                drifted_features.append(feature)

        evidently_scenario = {
            "drifted_columns": len(drifted_features),
            "drift_share": len(drifted_features) / len(FEATURE_COLUMNS),
            "drifted_features": drifted_features,
            "p_values": feature_p_values,
        }

        preds = model.predict(X_eval)
        preds = np.maximum(0.0, preds)

        mae = float(mean_absolute_error(y_test, preds))
        rmse = float(np.sqrt(mean_squared_error(y_test, preds)))
        r2 = float(r2_score(y_test, preds))

        # Two-sample Kolmogorov-Smirnov test on primary feature lag_1 against training baseline
        ks_stat, p_val = ks_2samp(baseline_lag1, X_eval["lag_1"].values)
        w_dist = float(wasserstein_distance(baseline_lag1, X_eval["lag_1"].values))

        drift_flag = bool(p_val < 0.05 and ks_stat > 0.25)
        quality_gate_passed = bool(mae <= 1.0 and rmse <= 1.5 and r2 >= 0.25)
        # Drift is reported separately; performance failure triggers retraining.
        retraining_recommended = not quality_gate_passed

        results.append(
            {
                "experiment_scenario": name,
                "description": description,
                "mae_kwh": round(mae, 3),
                "rmse_kwh": round(rmse, 3),
                "r2_score": round(r2, 3),
                "ks_statistic_d": round(float(ks_stat), 4),
                "ks_p_value": float(f"{p_val:.2e}"),
                "wasserstein_distance": round(w_dist, 3),
                "drift_detected": drift_flag,
                "quality_gate_passed": quality_gate_passed,
                "retraining_trigger": retraining_recommended,
                "evidently_drifted_columns": evidently_scenario["drifted_columns"],
                "evidently_drift_share": evidently_scenario["drift_share"],
            }
        )

    benchmark_df = pd.DataFrame(results)
    benchmark_df.to_csv(REPORT_CSV, index=False)

    summary = {
        "status": "COMPLETED",
        "total_scenarios_evaluated": len(results),
        "champion_model": "Ridge Regression (alpha=1.0)",
        "baseline_training_days": len(train_df),
        "evaluation_days": len(test_df),
        "chronological_windows": period_results,
        "results": results,
        "interpretation": (
            "Drift and prediction quality are reported separately. Use chronological-window metrics "
            "to assess association; synthetic scenarios are stress tests, not evidence of production behavior."
        ),
    }

    with open(REPORT_JSON, "w") as f:
        json.dump(summary, f, indent=2)

    tracking_uri = os.getenv(
        "MLFLOW_TRACKING_URI",
        f"sqlite:///{(BASE_DIR / 'mlflow.db').as_posix()}",
    )
    try:
        mlflow.set_tracking_uri(tracking_uri)
        mlflow.set_experiment(MLFLOW_EXPERIMENT_NAME)
        with mlflow.start_run(run_name="drift-degradation-experiment"):
            mlflow.log_params({
                "random_seed": 42,
                "chronological_windows": len(period_results),
                "synthetic_scenarios": len(results),
                "reference_rows": len(train_df),
                "evaluation_rows": len(test_df),
            })
            for period in period_results:
                for metric in ("mae_kwh", "rmse_kwh", "r2_score", "ks_statistic_d", "ks_p_value"):
                    mlflow.log_metric(f"{period['window']}_{metric}", period[metric])
            mlflow.log_artifact(str(REPORT_JSON), artifact_path="drift")
            mlflow.log_artifact(str(REPORT_CSV), artifact_path="drift")
            mlflow.log_artifact(str(PERIOD_REPORT_CSV), artifact_path="drift")
            mlflow.log_artifact(str(evidently_json), artifact_path="drift")
            mlflow.log_artifact(str(evidently_html), artifact_path="drift")
    except Exception as mlflow_err:
        print(f"[Drift Experiment Note] Skipping MLflow logging: {mlflow_err}")

    print(f"Degradation experiment benchmark saved to {REPORT_CSV}")
    print(f"Detailed JSON summary saved to {REPORT_JSON}")
    print(f"Chronological window benchmark saved to {PERIOD_REPORT_CSV}")
    return summary


if __name__ == "__main__":
    run_degradation_experiment()
