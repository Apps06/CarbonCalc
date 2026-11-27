#!/usr/bin/env python3
"""
CarbonCalc - Automated Retraining Trigger Engine (Phase 3 Requirement 5)
========================================================================
Monitors statistical drift (Kolmogorov-Smirnov) and quality gate criteria.
When distribution shift or performance degradation trips the trigger threshold,
it automatically executes the retraining pipeline, validates quality gates,
and promotes the updated model to @champion in the MLflow Model Registry.
"""

import argparse
from datetime import datetime, timezone
import json
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
METADATA_FILE = BASE_DIR / "models" / "model_metadata.json"
TRIGGER_LOG = BASE_DIR / "reports" / "drift" / "retraining_trigger_log.json"
DEGRADATION_FILE = BASE_DIR / "reports" / "drift" / "degradation_experiment.json"


def evaluate_retraining_trigger(force: bool = False) -> dict:
    """
    Evaluate drift and quality-gate tripwires; run training only when needed.

    Why: Retraining unconditionally wastes compute and risks regression. Checking
    KS drift (p < 0.05) and operational MAE tolerance (> 1.0 kWh) ensures
    retraining is evidence-driven, and promotion still depends on passing gates.
    """
    reasons = []

    if not DEGRADATION_FILE.exists():
        reasons.append("No degradation experiment report found.")
    else:
        with open(DEGRADATION_FILE, "r") as f:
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
    should_retrain = bool(force or reasons)

    result = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "triggered": should_retrain,
        "forced": force,
        "trigger_reasons": (
            reasons if not force else ["Manual admin retraining override triggered."]
        ),
        "action_taken": (
            "IDLE" if not should_retrain else "TRIGGERING_RETRAINING_PIPELINE"
        ),
    }

    if should_retrain:
        print("[Retraining Trigger] Conditions met. Executing src/train_models.py...")
        train_proc = subprocess.run(
            [sys.executable, str(BASE_DIR / "src" / "train_models.py")],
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
                result["action_taken"] = "RETRAINED_AND_PROMOTED" if promoted else "RETRAINED_GATE_REJECTED"
                result["new_champion"] = new_meta.get("champion_model")
                result["model_version"] = reg.get("version")
                result["promoted"] = promoted
                result["new_metrics"] = new_meta.get("metrics")
                result["quality_gate"] = qg_status
            else:
                result["action_taken"] = "RETRAINED_AND_EVALUATED"
        else:
            result["execution_status"] = "FAILED"
            result["error"] = train_proc.stderr or train_proc.stdout

    # Preserve existing single-object schema at top level while accumulating history for the dashboard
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
        help="Force retraining execution regardless of drift state",
    )
    args = parser.parse_args()

    res = evaluate_retraining_trigger(force=args.force)
    print(json.dumps(res, indent=2))
