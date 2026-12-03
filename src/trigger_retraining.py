#!/usr/bin/env python3
"""
CarbonCalc - Automated Retraining Trigger Engine (Phase 3 Requirement 5)
========================================================================
Evaluates recent labeled live predictions from the shared database (with minimum
sample and freshness checks). Missing or insufficient data causes a safe no-op.
When live accuracy degrades past quality-gate thresholds, it executes the
retraining pipeline, validates quality gates, and promotes the updated @champion
model into the shared database.
"""

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from src.db import get_labeled_predictions, record_retraining_run

METADATA_FILE = BASE_DIR / "models" / "model_metadata.json"
TRIGGER_LOG = BASE_DIR / "reports" / "drift" / "retraining_trigger_log.json"
DEFAULT_DEGRADATION_FILE = BASE_DIR / "reports" / "drift" / "degradation_experiment.json"
DEGRADATION_FILE = DEFAULT_DEGRADATION_FILE


def _evaluate_degradation_report(report_file: Path) -> List[str]:
    """Legacy offline evaluation against the static degradation benchmark report."""
    reasons: List[str] = []
    if not report_file.exists():
        reasons.append("No degradation experiment report found.")
        return reasons

    with open(report_file, "r") as f:
        report = json.load(f)

    baseline = next(
        (
            scenario
            for scenario in report.get("results", [])
            if scenario.get("experiment_scenario") == "Clean Baseline (No Drift)"
        ),
        None,
    )

    if baseline is None:
        reasons.append("Clean Baseline result missing from degradation report.")
    elif not baseline.get("quality_gate_passed", False):
        reasons.append(
            "Clean Baseline performance failed quality gates: "
            f"MAE={baseline.get('mae_kwh')}, "
            f"RMSE={baseline.get('rmse_kwh')}, "
            f"R2={baseline.get('r2_score')}."
        )

    windows = report.get("chronological_windows", [])
    if not windows:
        reasons.append("No chronological evaluation windows found in degradation report.")
    else:
        consecutive_failures = 0
        for window in windows:
            passed = (
                window.get("mae_kwh", float("inf")) < 1.0
                and window.get("rmse_kwh", float("inf")) < 1.5
                and window.get("r2_score", float("-inf")) > 0.25
            )
            consecutive_failures = 0 if passed else consecutive_failures + 1
            if consecutive_failures >= 2:
                reasons.append(
                    "Model quality gates failed in at least two consecutive "
                    f"chronological windows (latest: {window.get('window')})."
                )
                break
    return reasons


def evaluate_live_labeled_predictions(
    min_samples: int = 10,
    max_age_days: int = 30,
    freshness_days: int = 14,
    min_wait_hours: float = 0.0,
    database_url: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Evaluate recent labeled predictions from the shared database.
    Returns a summary dict with `sufficient_data`, `degraded`, `reasons`, and metrics.
    """
    rows = get_labeled_predictions(
        max_age_days=max_age_days,
        min_age_hours=min_wait_hours,
        limit=1000,
        database_url=database_url,
    )
    sample_count = len(rows)
    if sample_count == 0:
        return {
            "sufficient_data": False,
            "degraded": False,
            "sample_count": 0,
            "min_samples": min_samples,
            "reasons": [
                f"No labeled predictions found in the last {max_age_days} days; safe no-op."
            ],
        }

    if sample_count < min_samples:
        return {
            "sufficient_data": False,
            "degraded": False,
            "sample_count": sample_count,
            "min_samples": min_samples,
            "reasons": [
                f"Only {sample_count} labeled predictions available (minimum {min_samples} required); safe no-op."
            ],
        }

    newest_ts = datetime.fromisoformat(rows[0]["created_at"])
    if newest_ts.tzinfo is None:
        newest_ts = newest_ts.replace(tzinfo=timezone.utc)
    freshness_cutoff = datetime.now(timezone.utc) - timedelta(days=freshness_days)
    if newest_ts < freshness_cutoff:
        return {
            "sufficient_data": False,
            "degraded": False,
            "sample_count": sample_count,
            "min_samples": min_samples,
            "newest_prediction_at": newest_ts.isoformat(),
            "reasons": [
                f"Latest labeled prediction ({newest_ts.date()}) is older than {freshness_days} days; safe no-op."
            ],
        }

    y_true = [float(r["actual_kwh"]) for r in rows]
    y_pred = [float(r["prediction_kwh"]) for r in rows]

    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(mean_squared_error(y_true, y_pred) ** 0.5)
    r2 = float(r2_score(y_true, y_pred)) if len(set(y_true)) > 1 else 0.0

    reasons: List[str] = []
    if mae >= 1.0:
        reasons.append(f"Live MAE degraded to {mae:.3f} kWh (threshold < 1.000 kWh).")
    if rmse >= 1.5:
        reasons.append(f"Live RMSE degraded to {rmse:.3f} kWh (threshold < 1.500 kWh).")
    if r2 <= 0.25:
        reasons.append(f"Live R2 dropped to {r2:.3f} (threshold > 0.250).")

    return {
        "sufficient_data": True,
        "degraded": bool(reasons),
        "sample_count": sample_count,
        "min_samples": min_samples,
        "newest_prediction_at": newest_ts.isoformat(),
        "mae_kwh": round(mae, 4),
        "rmse_kwh": round(rmse, 4),
        "r2_score": round(r2, 4),
        "reasons": reasons,
    }


def evaluate_retraining_trigger(
    force: bool = False,
    dry_run: bool = False,
    min_samples: Optional[int] = None,
    max_age_days: int = 30,
    freshness_days: int = 14,
    min_wait_hours: float = 0.0,
    source: str = "auto",
    database_url: Optional[str] = None,
) -> dict:
    """
    Evaluate whether retraining is needed and optionally run training + promotion.

    - Missing or insufficient labeled data causes a safe no-op (unless `force=True`).
    - `dry_run=True` evaluates and logs the decision without running training.
    """
    resolved_min_samples = (
        min_samples
        if min_samples is not None
        else int(os.getenv("RETRAIN_MIN_SAMPLES", "10"))
    )

    use_legacy_report = (
        source == "degradation_report"
        or (source == "auto" and DEGRADATION_FILE != DEFAULT_DEGRADATION_FILE)
    )

    eval_summary: Dict[str, Any] = {}
    if use_legacy_report:
        reasons = _evaluate_degradation_report(DEGRADATION_FILE)
        sufficient_data = True
    else:
        eval_summary = evaluate_live_labeled_predictions(
            min_samples=resolved_min_samples,
            max_age_days=max_age_days,
            freshness_days=freshness_days,
            min_wait_hours=min_wait_hours,
            database_url=database_url,
        )
        sufficient_data = bool(eval_summary.get("sufficient_data", False))
        reasons = list(eval_summary.get("reasons", []))

    should_retrain = bool(force or (sufficient_data and reasons))

    if force:
        trigger_reasons = ["Manual admin retraining override triggered."]
        action_taken = "DRY_RUN_WOULD_RETRAIN" if dry_run else "TRIGGERING_RETRAINING_PIPELINE"
    elif not sufficient_data:
        trigger_reasons = reasons
        action_taken = "DRY_RUN_NO_OP" if dry_run else "NO_OP_INSUFFICIENT_DATA"
    elif should_retrain:
        trigger_reasons = reasons
        action_taken = "DRY_RUN_WOULD_RETRAIN" if dry_run else "TRIGGERING_RETRAINING_PIPELINE"
    else:
        trigger_reasons = []
        action_taken = "DRY_RUN_IDLE" if dry_run else "IDLE"

    result: Dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dry_run": dry_run,
        "triggered": should_retrain,
        "forced": force,
        "trigger_reasons": trigger_reasons,
        "evaluation_summary": eval_summary,
        "action_taken": action_taken,
        "execution_status": "SKIPPED",
    }

    if should_retrain and not dry_run:
        print("[Retraining Trigger] Conditions met. Executing src.train_models...")
        sub_env = os.environ.copy()
        if database_url:
            sub_env["DATABASE_URL"] = database_url
        train_proc = subprocess.run(
            [sys.executable, "-m", "src.train_models"],
            cwd=str(BASE_DIR),
            env=sub_env,
            capture_output=True,
            text=True,
        )
        if train_proc.returncode == 0:
            result["execution_status"] = "SUCCESS"
            if METADATA_FILE.exists():
                with open(METADATA_FILE, "r") as f:
                    new_meta = json.load(f)
                qg_status = new_meta.get("quality_gate", {}).get("status", "UNKNOWN")
                reg = new_meta.get("model_registry", {})
                promoted = qg_status == "PASSED" and reg.get("promoted", qg_status == "PASSED")
                result["action_taken"] = (
                    "RETRAINED_AND_PROMOTED" if promoted else "RETRAINED_GATE_REJECTED"
                )
                result["new_champion"] = new_meta.get("champion_model")
                result["model_version"] = reg.get("version")
                result["promoted"] = promoted
                result["new_metrics"] = new_meta.get("metrics")
                result["quality_gate"] = qg_status
            else:
                result["action_taken"] = "RETRAINED_AND_EVALUATED"
        else:
            result["execution_status"] = "FAILED"
            result["action_taken"] = "RETRAINING_FAILED"
            result["quality_gate"] = "FAILED"
            result["error"] = train_proc.stderr or train_proc.stdout

    # Persist to shared DB (skipped only when legacy test monkeypatches DEGRADATION_FILE)
    if not use_legacy_report:
        try:
            record_retraining_run(result, database_url=database_url)
        except Exception as db_err:
            print(f"[Retraining Trigger Note] Could not persist run to DB: {db_err}")

    # Preserve local JSON log schema for offline/local dashboard compatibility
    history = []
    if TRIGGER_LOG.exists():
        try:
            with open(TRIGGER_LOG, "r") as f:
                existing = json.load(f)
            if isinstance(existing, dict):
                if isinstance(existing.get("history"), list):
                    history = existing["history"]
                elif "timestamp" in existing:
                    history = [{k: v for k, v in existing.items() if k != "history"}]
        except Exception:
            history = []

    history.insert(0, dict(result))
    persisted = dict(result)
    persisted["history"] = history[:20]

    TRIGGER_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(TRIGGER_LOG, "w") as f:
        json.dump(persisted, f, indent=2)

    return persisted


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="CarbonCalc Automated Retraining Trigger"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force retraining execution regardless of live metrics",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Evaluate live labeled predictions and log decision without running training",
    )
    parser.add_argument(
        "--min-samples",
        type=int,
        default=None,
        help="Minimum labeled predictions required before scoring (default: RETRAIN_MIN_SAMPLES or 10)",
    )
    parser.add_argument(
        "--max-age-days",
        type=int,
        default=30,
        help="Lookback window in days for labeled predictions (default: 30)",
    )
    parser.add_argument(
        "--freshness-days",
        type=int,
        default=14,
        help="Maximum age in days of the newest labeled prediction (default: 14)",
    )
    parser.add_argument(
        "--min-wait-hours",
        type=float,
        default=0.0,
        help="Minimum hours since forecast creation before scoring (default: 0.0)",
    )
    parser.add_argument(
        "--source",
        choices=["auto", "live", "degradation_report"],
        default="live",
        help="Evaluation data source (default: live)",
    )
    args = parser.parse_args()

    res = evaluate_retraining_trigger(
        force=args.force,
        dry_run=args.dry_run,
        min_samples=args.min_samples,
        max_age_days=args.max_age_days,
        freshness_days=args.freshness_days,
        min_wait_hours=args.min_wait_hours,
        source=args.source,
    )
    print(json.dumps(res, indent=2))
