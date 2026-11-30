#!/usr/bin/env python3
"""
CarbonCalc - Automated Model Governance & Compliance Engine
===========================================================
Unifies open-source MLOps governance tooling compatible with Python 3.10-3.12:
  1. Pandera: Schema & data-contract validation on features and chronological splits.
  2. Skops (skops.io + skops.card): Pickle-free safe serialization audit and automated Model Card.
  3. Evidently AI (RegressionPreset): Automated regression quality tests & interactive HTML report.
  4. Slice & Perturbation Scanner: Operational slice accuracy and behavioral vulnerability checks.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
import time
from typing import Any

import joblib
import numpy as np
import pandas as pd
import pandera
import pandera.pandas as pa
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import skops
import skops.card as skops_card
import skops.io as skops_io

import evidently
from evidently import DataDefinition, Dataset, Regression, Report
from evidently.presets import RegressionPreset
from evidently.tests import gt, lt

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "processed" / "br28_features.csv"
MODEL_PATH = BASE_DIR / "models" / "champion_model.joblib"
SKOPS_MODEL_PATH = BASE_DIR / "models" / "champion_model.skops"
METADATA_PATH = BASE_DIR / "models" / "model_metadata.json"
GOV_DIR = BASE_DIR / "reports" / "governance"
AUDIT_JSON_PATH = GOV_DIR / "governance_audit.json"
SKOPS_CARD_PATH = GOV_DIR / "skops_model_card.md"
EVIDENTLY_HTML_PATH = GOV_DIR / "evidently_regression_report.html"
EVIDENTLY_JSON_PATH = GOV_DIR / "evidently_regression_report.json"

FEATURE_COLUMNS = ["lag_1", "lag_7", "rolling_mean_7", "day_of_week", "month"]
MAE_THRESHOLD = 1.0
RMSE_THRESHOLD = 1.5
R2_THRESHOLD = 0.25

FEATURE_CONTRACT = pa.DataFrameSchema(
    columns={
        "date": pa.Column("datetime64[ns]", nullable=False),
        "lag_1": pa.Column(float, checks=pa.Check.ge(0.0), nullable=False),
        "lag_7": pa.Column(float, checks=pa.Check.ge(0.0), nullable=False),
        "rolling_mean_7": pa.Column(float, checks=pa.Check.ge(0.0), nullable=False),
        "day_of_week": pa.Column(int, checks=pa.Check.in_range(0, 6), nullable=False),
        "month": pa.Column(int, checks=pa.Check.in_range(1, 12), nullable=False),
        "target_kwh": pa.Column(float, checks=pa.Check.ge(0.0), nullable=False),
    },
    strict=False,
    coerce=True,
)


def _atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f"{path.stem}_", suffix=path.suffix, dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.chmod(tmp_name, 0o644)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)
        raise


def _atomic_write_bytes(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f"{path.stem}_", suffix=path.suffix, dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
        os.chmod(tmp_name, 0o644)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)
        raise


def validate_data_contract(df: pd.DataFrame) -> dict[str, Any]:
    """Validate dataset invariants with Pandera and confirm strict chronological split."""
    errors: list[str] = []
    validated_df = df.copy()
    try:
        validated_df = FEATURE_CONTRACT.validate(validated_df, lazy=True)
        contract_passed = True
    except pa.errors.SchemaErrors as exc:
        contract_passed = False
        errors = [
            f"{row.get('column')}: {row.get('check')}"
            for row in exc.failure_cases.to_dict(orient="records")[:10]
        ]

    split_idx = int(len(validated_df) * 0.8)
    train_df = validated_df.iloc[:split_idx]
    test_df = validated_df.iloc[split_idx:]
    chrono_ok = bool(train_df["date"].max() < test_df["date"].min())

    return {
        "tool": "Pandera",
        "passed": bool(contract_passed and chrono_ok),
        "rows_validated": int(len(validated_df)),
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "chronological_split_verified": chrono_ok,
        "train_date_range": f"{train_df['date'].min().date()} to {train_df['date'].max().date()}",
        "test_date_range": f"{test_df['date'].min().date()} to {test_df['date'].max().date()}",
        "contract_rules": [
            "lag_1 >= 0.0 (non-null float)",
            "lag_7 >= 0.0 (non-null float)",
            "rolling_mean_7 >= 0.0 (non-null float)",
            "target_kwh >= 0.0 (non-null float)",
            "day_of_week in [0, 6]",
            "month in [1, 12]",
            "Chronological 80/20 split (max(train_date) < min(test_date))",
        ],
        "failure_cases": errors,
    }


def verify_and_serialize_skops(model: Any, skops_path: Path = SKOPS_MODEL_PATH) -> dict[str, Any]:
    """Serialize champion model to pickle-free .skops format and inspect untrusted types."""
    payload = skops_io.dumps(model)
    untrusted = list(skops_io.get_untrusted_types(data=payload))
    _atomic_write_bytes(skops_path, payload)
    loaded_untrusted = list(skops_io.get_untrusted_types(file=str(skops_path)))

    return {
        "tool": "Skops (skops.io)",
        "skops_artifact": str(skops_path.relative_to(BASE_DIR)),
        "skops_size_bytes": int(skops_path.stat().st_size),
        "untrusted_types": loaded_untrusted or untrusted,
        "safe_serialization": len(loaded_untrusted) == 0 and len(untrusted) == 0,
    }


def generate_skops_model_card(
    model: Any,
    test_df: pd.DataFrame,
    metrics_summary: dict[str, float],
    metadata: dict[str, Any],
    card_path: Path = SKOPS_CARD_PATH,
) -> dict[str, Any]:
    """Generate a machine-verified Skops Model Card with metrics and permutation importance."""
    X_test = test_df[FEATURE_COLUMNS]
    y_test = test_df["target_kwh"].to_numpy()

    card = skops_card.Card(model)
    card.add_hyperparams()
    card.add_metrics(**{
        "Test MAE (kWh)": round(metrics_summary["mae_kwh"], 4),
        "Test RMSE (kWh)": round(metrics_summary["rmse_kwh"], 4),
        "Test R2 Score": round(metrics_summary["r2_score"], 4),
    })

    perm = permutation_importance(model, X_test, y_test, n_repeats=10, random_state=42)
    importances_df = pd.DataFrame({
        "Feature": FEATURE_COLUMNS,
        "Importance Mean": np.round(perm.importances_mean, 4),
        "Importance Std": np.round(perm.importances_std, 4),
    }).sort_values("Importance Mean", ascending=False)

    card.add_table(**{"Permutation Feature Importance (Held-Out Split)": importances_df})
    card.add(**{
        "Model description": (
            f"CarbonCalc Champion ({metadata.get('champion_model', 'Ridge Regression')}, "
            f"Registry v{metadata.get('model_registry', {}).get('version', '1')}) for next-day "
            "Indian domestic electricity forecasting (Meter BR28, Bareilly, UP)."
        ),
        "Intended uses & users": (
            "Household electricity consumption forecasting, CEA grid emissions accounting "
            "(0.716 kg CO2e/kWh), and UPERC/KERC slab billing estimates."
        ),
        "Limitations": (
            "Calibrated on Meter BR28 single-household telemetry; out-of-scope for industrial "
            "grid balancing or net-metered solar households without retraining."
        ),
    })

    rendered = card.render()
    _atomic_write_text(card_path, rendered)

    return {
        "tool": "Skops (skops.card)",
        "card_path": str(card_path.relative_to(BASE_DIR)),
        "size_bytes": len(rendered.encode("utf-8")),
        "top_feature": str(importances_df.iloc[0]["Feature"]),
        "feature_importances": importances_df.to_dict(orient="records"),
    }


def run_evidently_regression_audit(
    test_df: pd.DataFrame,
    predictions: np.ndarray,
) -> dict[str, Any]:
    """Run Evidently RegressionPreset test suite and save interactive HTML/JSON audit."""
    eval_df = test_df[["target_kwh"]].copy()
    eval_df["prediction"] = predictions

    dataset = Dataset.from_pandas(
        eval_df,
        data_definition=DataDefinition(
            regression=[Regression(target="target_kwh", prediction="prediction")]
        ),
    )
    report = Report(
        metrics=[
            RegressionPreset(
                mae_tests=[lt(MAE_THRESHOLD)],
                rmse_tests=[lt(RMSE_THRESHOLD)],
                r2score_tests=[gt(R2_THRESHOLD)],
            )
        ]
    )
    result = report.run(dataset)
    GOV_DIR.mkdir(parents=True, exist_ok=True)
    result.save_html(str(EVIDENTLY_HTML_PATH))
    result.save_json(str(EVIDENTLY_JSON_PATH))

    result_dict = result.dict()
    tests = [
        {
            "name": t.get("name"),
            "description": t.get("description"),
            "status": t.get("status"),
        }
        for t in result_dict.get("tests", [])
    ]
    passed_tests = sum(1 for t in tests if t.get("status") == "SUCCESS")

    return {
        "tool": "Evidently AI (RegressionPreset)",
        "passed_tests": passed_tests,
        "total_tests": len(tests),
        "all_passed": len(tests) > 0 and passed_tests == len(tests),
        "tests": tests,
        "report_html": str(EVIDENTLY_HTML_PATH.relative_to(BASE_DIR)),
        "report_json": str(EVIDENTLY_JSON_PATH.relative_to(BASE_DIR)),
    }


def evaluate_slice_performance(test_df: pd.DataFrame, predictions: np.ndarray) -> list[dict[str, Any]]:
    """Audit MAE, RMSE, and R2 across day-type, seasonal, and load-intensity operational slices."""
    eval_df = test_df.copy()
    eval_df["prediction"] = predictions
    q33, q66 = eval_df["target_kwh"].quantile([0.33, 0.66]).tolist()

    slices: list[tuple[str, pd.Series]] = [
        ("Weekday (Mon-Fri)", eval_df["day_of_week"] < 5),
        ("Weekend (Sat-Sun)", eval_df["day_of_week"] >= 5),
        ("Peak Summer / Monsoon (May-Aug)", eval_df["month"].isin([5, 6, 7, 8])),
        ("Post-Monsoon (Sep-Oct)", eval_df["month"].isin([9, 10])),
        ("Low Load Regime (<=33rd pct)", eval_df["target_kwh"] <= q33),
        ("Moderate Load Regime (33-66th pct)", (eval_df["target_kwh"] > q33) & (eval_df["target_kwh"] <= q66)),
        ("High Load Regime (>66th pct)", eval_df["target_kwh"] > q66),
    ]

    results = []
    for name, mask in slices:
        sub = eval_df.loc[mask]
        if len(sub) < 3:
            continue
        y_true = sub["target_kwh"].to_numpy()
        y_pred = sub["prediction"].to_numpy()
        mae = float(mean_absolute_error(y_true, y_pred))
        rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
        r2 = float(r2_score(y_true, y_pred))
        results.append({
            "slice_name": name,
            "rows": int(len(sub)),
            "mae_kwh": round(mae, 4),
            "rmse_kwh": round(rmse, 4),
            "r2_score": round(r2, 4),
            "status": "PASSED" if mae < 1.5 else "WARNING",
        })
    return results


def evaluate_behavioral_guardrails(model: Any, test_df: pd.DataFrame) -> list[dict[str, Any]]:
    """Run Giskard-style behavioral robustness, invariance, non-negativity, and SLA checks."""
    X_test = test_df[FEATURE_COLUMNS].copy()
    base_preds = np.maximum(0.0, model.predict(X_test))

    # 1. Zero-load / physical non-negativity clamping check
    zero_df = pd.DataFrame(
        [[0.0, 0.0, 0.0, 0, 1], [0.05, 0.0, 0.02, 6, 12]],
        columns=FEATURE_COLUMNS,
    )
    clamped_zero = np.maximum(0.0, model.predict(zero_df))
    non_neg_ok = bool(np.all(clamped_zero >= 0.0) and np.all(np.isfinite(clamped_zero)))

    # 2. +/-5% input perturbation sensitivity check (lag features)
    perturbed_up = X_test.copy()
    perturbed_up[["lag_1", "lag_7", "rolling_mean_7"]] *= 1.05
    up_preds = np.maximum(0.0, model.predict(perturbed_up))
    denom = np.maximum(base_preds, 0.5)
    max_rel_shift_pct = float(np.max(np.abs(up_preds - base_preds) / denom) * 100.0)
    mean_rel_shift_pct = float(np.mean(np.abs(up_preds - base_preds) / denom) * 100.0)
    perturbation_ok = max_rel_shift_pct <= 15.0

    # 3. Extreme load surge stability (50-100 kWh stress inputs)
    surge_df = pd.DataFrame(
        [[50.0, 45.0, 48.0, 2, 6], [100.0, 95.0, 98.0, 5, 7]],
        columns=FEATURE_COLUMNS,
    )
    surge_preds = np.maximum(0.0, model.predict(surge_df))
    surge_ok = bool(np.all(np.isfinite(surge_preds)) and np.all(surge_preds <= 200.0))

    # 4. Single-row inference latency SLA (< 10 ms mean)
    sample_row = X_test.iloc[[0]]
    latencies_ms = []
    for _ in range(50):
        t0 = time.perf_counter()
        _ = float(max(0.0, model.predict(sample_row)[0]))
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
    mean_lat = float(np.mean(latencies_ms))
    p95_lat = float(np.percentile(latencies_ms, 95))
    latency_ok = p95_lat < 10.0

    return [
        {
            "name": "Physical Non-Negativity Clamp",
            "status": "PASSED" if non_neg_ok else "FAILED",
            "detail": f"Zero-load predictions safely bounded (>= 0.0 kWh; min={float(np.min(clamped_zero)):.3f})",
        },
        {
            "name": "Perturbation Stability (+5% Lag Shift)",
            "status": "PASSED" if perturbation_ok else "FAILED",
            "detail": f"Mean delta {mean_rel_shift_pct:.2f}%, max delta {max_rel_shift_pct:.2f}% (budget <= 15.0%)",
        },
        {
            "name": "Extreme Surge Stress Stability (50-100 kWh)",
            "status": "PASSED" if surge_ok else "FAILED",
            "detail": f"Finite bounded outputs: {[round(float(v), 2) for v in surge_preds]} kWh",
        },
        {
            "name": "Inference Latency SLA (50 single-row runs)",
            "status": "PASSED" if latency_ok else "FAILED",
            "detail": f"Mean {mean_lat:.3f} ms, p95 {p95_lat:.3f} ms (budget < 10.0 ms)",
        },
    ]


def run_governance_audit() -> dict[str, Any]:
    """Execute full governance suite and persist governance_audit.json + Skops card + Evidently HTML."""
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Feature dataset not found: {DATA_PATH}")
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Champion model not found: {MODEL_PATH}")

    df = (
        pd.read_csv(DATA_PATH, parse_dates=["date"])
        .sort_values("date")
        .reset_index(drop=True)
    )
    metadata: dict[str, Any] = {}
    if METADATA_PATH.exists():
        with open(METADATA_PATH, "r", encoding="utf-8") as f:
            metadata = json.load(f)

    model = joblib.load(MODEL_PATH)
    data_contract = validate_data_contract(df)

    split_idx = int(len(df) * 0.8)
    test_df = df.iloc[split_idx:].copy()
    X_test = test_df[FEATURE_COLUMNS]
    y_test = test_df["target_kwh"].to_numpy()
    preds = np.maximum(0.0, model.predict(X_test))

    metrics_summary = {
        "mae_kwh": float(mean_absolute_error(y_test, preds)),
        "rmse_kwh": float(np.sqrt(mean_squared_error(y_test, preds))),
        "r2_score": float(r2_score(y_test, preds)),
    }

    artifact_security = verify_and_serialize_skops(model)
    skops_card_info = generate_skops_model_card(model, test_df, metrics_summary, metadata)
    evidently_reg = run_evidently_regression_audit(test_df, preds)
    slice_performance = evaluate_slice_performance(test_df, preds)
    behavioral_checks = evaluate_behavioral_guardrails(model, test_df)

    overall_ok = (
        data_contract["passed"]
        and artifact_security["safe_serialization"]
        and evidently_reg["all_passed"]
        and all(c["status"] == "PASSED" for c in behavioral_checks)
    )

    audit_report = {
        "status": "COMPLIANT" if overall_ok else "ATTENTION_REQUIRED",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "champion_model": metadata.get("champion_model", "Ridge Regression"),
        "model_version": str(metadata.get("model_registry", {}).get("version", "1")),
        "tools": [
            {"name": "Pandera", "role": "Data & Feature Schema Contracts", "version": getattr(pandera, "__version__", "0.36.0")},
            {"name": "Skops", "role": "Safe Serialization & Automated Model Card", "version": getattr(skops, "__version__", "0.16.0")},
            {"name": "Evidently AI", "role": "Regression Quality Test Suite & Report", "version": getattr(evidently, "__version__", "0.7.23")},
        ],
        "held_out_metrics": {k: round(v, 4) for k, v in metrics_summary.items()},
        "data_contract": data_contract,
        "artifact_security": artifact_security,
        "skops_model_card": skops_card_info,
        "evidently_regression": evidently_reg,
        "slice_performance": slice_performance,
        "behavioral_checks": behavioral_checks,
    }

    _atomic_write_text(AUDIT_JSON_PATH, json.dumps(audit_report, indent=2))
    return audit_report


if __name__ == "__main__":
    report = run_governance_audit()
    print(f"Governance Audit Status: {report['status']}")
    print(f"  Data Contract (Pandera): {'PASSED' if report['data_contract']['passed'] else 'FAILED'} ({report['data_contract']['rows_validated']} rows)")
    print(f"  Artifact Security (Skops): safe={report['artifact_security']['safe_serialization']} ({report['artifact_security']['skops_size_bytes']} bytes)")
    print(f"  Regression Suite (Evidently): {report['evidently_regression']['passed_tests']}/{report['evidently_regression']['total_tests']} tests passed")
    print(f"  Behavioral Guardrails: {sum(1 for c in report['behavioral_checks'] if c['status'] == 'PASSED')}/{len(report['behavioral_checks'])} passed")
    print(f"  Saved audit JSON: {AUDIT_JSON_PATH}")
    print(f"  Saved Skops card: {SKOPS_CARD_PATH}")
