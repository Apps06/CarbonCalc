"""
CarbonCalc - Multi-Model Training, Benchmarking & Model Registry Pipeline
========================================================================
Dataset Source: CEEW Indian Smart-Meter Telemetry (Harvard Dataverse DOI: 10.7910/DVN/GOCHJH)
https://dataverse.harvard.edu/dataset.xhtml?persistentId=doi:10.7910/DVN/GOCHJH

Experiment Tracking & Registry: MLflow Model Registry
https://mlflow.org/docs/latest/model-registry.html
"""

import json
import os
import sys
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

import joblib
import mlflow
import mlflow.sklearn
import pandas as pd

from sklearn.dummy import DummyRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from src.db import (
    get_labeled_predictions,
    load_active_model_artifact,
    normalize_database_url,
    save_promoted_model_artifact,
)

DATA_FILE = BASE_DIR / "data" / "processed" / "br28_features.csv"
REPORT_DIR = BASE_DIR / "reports" / "models"
RESULTS_FILE = REPORT_DIR / "model_comparison.csv"
MODEL_DIR = BASE_DIR / "models"

FEATURE_COLUMNS = [
    "lag_1",
    "lag_7",
    "rolling_mean_7",
    "day_of_week",
    "month",
]
TARGET_COLUMN = "target_kwh"



def promote_candidate(champion_model, champion_path, champion_run_id, champion_name, quality_gate):
    """Promote a candidate only after every required quality check passes."""
    if quality_gate.get("status") != "PASSED" or not all(
        check.get("passed", False)
        for check in quality_gate.get("checks", {}).values()
    ):
        print(
            "\n[Promotion] Candidate rejected: quality gates failed. "
            "Existing Champion file and MLflow alias were left unchanged."
        )
        return None

    champion_path = Path(champion_path)
    staged_fd, staged_name = tempfile.mkstemp(
        prefix=f"{champion_path.stem}.",
        suffix=champion_path.suffix,
        dir=champion_path.parent,
    )
    os.close(staged_fd)
    staged_path = Path(staged_name)
    joblib.dump(champion_model, staged_path)
    registry_info = {
        "registered": False,
        "model_name": "CarbonCalc-Electricity-Forecast",
        "version": None,
        "alias": "champion",
    }

    try:
        from mlflow.tracking import MlflowClient
        client = MlflowClient()
        reg_model = mlflow.register_model(
            model_uri=f"runs:/{champion_run_id}/model",
            name=registry_info["model_name"],
        )
        version_num = str(reg_model.version)
        client.set_model_version_tag(registry_info["model_name"], version_num, "stage", "Champion")
        client.set_model_version_tag(registry_info["model_name"], version_num, "quality_gate", quality_gate["status"])
        client.set_model_version_tag(registry_info["model_name"], version_num, "champion_model", champion_name)
        client.set_registered_model_alias(registry_info["model_name"], "champion", version_num)
        registry_info["registered"] = True
        registry_info["version"] = version_num
        print(f"\n[Model Registry] Registered '{champion_name}' as version {version_num} (alias: @champion)")
    except Exception as reg_err:
        staged_path.unlink(missing_ok=True)
        print(f"\n[Model Registry Note] Model registration: {reg_err}")
        return registry_info

    os.replace(staged_path, champion_path)

    return registry_info

def main():
    df = pd.read_csv(DATA_FILE, parse_dates=["date"])

    # Incorporate recent labeled live predictions from the shared database if available
    try:
        labeled_live = get_labeled_predictions(max_age_days=365, min_age_hours=0.0, limit=5000)
    except Exception as db_err:
        print(f"[Training] Note: skipping live DB rows ({db_err})")
        labeled_live = []

    if labeled_live:
        live_rows = []
        for rec in labeled_live:
            inp = rec.get("inputs") or {}
            if rec.get("actual_kwh") is None:
                continue
            live_rows.append({
                "date": pd.to_datetime(rec["created_at"]).tz_localize(None)
                if pd.to_datetime(rec["created_at"]).tzinfo is not None
                else pd.to_datetime(rec["created_at"]),
                "lag_1": float(inp.get("lag_1", 0.0)),
                "lag_7": float(inp.get("lag_7", 0.0)),
                "rolling_mean_7": float(inp.get("rolling_mean_7", 0.0)),
                "day_of_week": int(inp.get("day_of_week", 0)),
                "month": int(inp.get("month", 1)),
                TARGET_COLUMN: float(rec["actual_kwh"]),
            })
        if live_rows:
            live_df = pd.DataFrame(live_rows)
            df = pd.concat([df, live_df], ignore_index=True)
            print(f"[Training] Appended {len(live_df)} labeled live predictions from database.")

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

    tracking_uri = os.getenv("MLFLOW_TRACKING_URI") or (
        normalize_database_url()
        if os.getenv("DATABASE_URL")
        else f"sqlite:///{(BASE_DIR / 'mlflow.db').as_posix()}"
    )
    experiment_name = os.getenv("MLFLOW_EXPERIMENT_NAME", "CarbonCalc-BR28-Forecasting")

    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(experiment_name)

    results = []
    trained_models = {}
    model_run_ids = {}

    print(f"Training rows: {len(X_train)}")
    print(f"Testing rows:  {len(X_test)}")
    print(
        f"Test period: {df['date'].iloc[split_index].date()} "
        f"to {df['date'].iloc[-1].date()}"
    )

    for name, (model, params) in models.items():
        with mlflow.start_run(run_name=name) as active_run:
            run_id = active_run.info.run_id
            model_run_ids[name] = run_id

            mlflow.log_params(params)
            mlflow.log_param("feature_columns", ",".join(FEATURE_COLUMNS))
            mlflow.log_param("target", TARGET_COLUMN)
            mlflow.log_param("train_rows", len(X_train))
            mlflow.log_param("test_rows", len(X_test))
            mlflow.log_param("test_start", str(df["date"].iloc[split_index].date()))
            mlflow.log_param("test_end", str(df["date"].iloc[-1].date()))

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
                "run_id": run_id,
            })
            trained_models[name] = model

            print(f"\n{name}")
            print(f"  MAE:  {mae:.3f} kWh")
            print(f"  RMSE: {rmse:.3f} kWh")
            print(f"  R²:   {r2:.3f}")
            print(f"  MLflow run ID: {run_id}")

    results_df = pd.DataFrame(results).sort_values("mae_kwh")
    results_df.to_csv(RESULTS_FILE, index=False)

    champion_name = results_df.iloc[0]["model"]
    champion_model = trained_models[champion_name]
    champion_run_id = model_run_ids[champion_name]
    champion_path = MODEL_DIR / "champion_model.joblib"

    # Save all candidate models for live multi-model evaluation and comparison
    for m_name, m_obj in trained_models.items():
        clean_file_name = m_name.lower().replace(" ", "_") + ".joblib"
        joblib.dump(m_obj, MODEL_DIR / clean_file_name)

    # Automated Model-Risk & Quality Gate Evaluation before Champion promotion.
    # Why: Prevents a drifted or degraded retrained model from overwriting production serving.
    baseline_row = results_df[results_df["model"] == "Mean baseline"]
    baseline_mae = float(baseline_row["mae_kwh"].iloc[0]) if not baseline_row.empty else 3.153
    champ_mae = float(results_df.iloc[0]["mae_kwh"])
    champ_rmse = float(results_df.iloc[0]["rmse_kwh"])
    champ_r2 = float(results_df.iloc[0]["r2_score"])

    beats_baseline = bool(champ_mae < (baseline_mae * 0.5))
    gates_passed = bool(champ_mae < 1.0 and champ_r2 > 0.25 and champ_rmse < 1.5 and beats_baseline)

    quality_gate = {
        "status": "PASSED" if gates_passed else "FAILED",
        "evaluated_at": pd.Timestamp.now().isoformat(),
        "checks": {
            "mae_threshold_1_0_kwh": {
                "threshold": 1.0,
                "actual": champ_mae,
                "passed": bool(champ_mae < 1.0),
            },
            "rmse_threshold_1_5_kwh": {
                "threshold": 1.5,
                "actual": champ_rmse,
                "passed": bool(champ_rmse < 1.5),
            },
            "r2_threshold_0_25": {
                "threshold": 0.25,
                "actual": champ_r2,
                "passed": bool(champ_r2 > 0.25),
            },
            "beats_baseline_50pct": {
                "baseline_mae": baseline_mae,
                "actual_mae": champ_mae,
                "reduction_pct": round((1 - (champ_mae / baseline_mae)) * 100, 2),
                "passed": beats_baseline,
            },
        },
    }

    quality_gate["status"] = (
        "PASSED"
        if all(check["passed"] for check in quality_gate["checks"].values())
        else "FAILED"
    )

    registry_info = promote_candidate(
        champion_model,
        champion_path,
        champion_run_id,
        champion_name,
        quality_gate,
    )

    if registry_info is None:
        for check_name, check in quality_gate["checks"].items():
            if not check["passed"]:
                print(f"  - {check_name}: {check}")
        raise SystemExit(2)

    if not registry_info["registered"]:
        print("[Promotion] MLflow registration or alias update failed; Champion metadata was not changed.")
        raise SystemExit(1)
    metadata = {
        "champion_model": champion_name,
        "metrics": {
            "mae_kwh": champ_mae,
            "rmse_kwh": champ_rmse,
            "r2_score": champ_r2,
        },
        "quality_gate": quality_gate,
        "model_registry": registry_info,
        "feature_columns": FEATURE_COLUMNS,
        "target_column": TARGET_COLUMN,
        "train_rows": len(X_train),
        "test_rows": len(X_test),
        "test_start": str(df["date"].iloc[split_index].date()),
        "test_end": str(df["date"].iloc[-1].date()),
        "champion_file": str(champion_path.name),
        "champion_run_id": champion_run_id,
    }

    try:
        db_artifact = save_promoted_model_artifact(
            champion_model_obj=champion_model,
            champion_name=champion_name,
            metadata=metadata,
            version=registry_info.get("version"),
            mlflow_run_id=champion_run_id,
            activate=(load_active_model_artifact() is None),
        )
        metadata["model_registry"]["version"] = db_artifact["version"]
        metadata["model_registry"]["storage"] = "database"
        print(f"[Database Registry] Saved promoted '{champion_name}' as version {db_artifact['version']}")
    except Exception as db_err:
        print(f"[Database Registry Warning] Could not save artifact to DB: {db_err}")

    metadata_path = MODEL_DIR / "model_metadata.json"
    with open(metadata_path, "w") as f:
        json.dump(metadata, f, indent=2)

    print("\n=== Model comparison ===")
    print(results_df.to_string(index=False))
    print(f"\nResults saved to: {RESULTS_FILE}")
    print(f"Champion model saved to: {champion_path}")
    print(f"Model metadata saved to: {metadata_path}")
    print(f"Quality gate status: {quality_gate['status']}")
    print("MLflow experiment: CarbonCalc-BR28-Forecasting")


if __name__ == "__main__":
    main()
