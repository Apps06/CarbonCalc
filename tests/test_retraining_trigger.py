import json
from types import SimpleNamespace
from unittest.mock import patch

from src import trigger_retraining


def _report(window_metrics):
    return {
        "results": [
            {
                "experiment_scenario": "Clean Baseline (No Drift)",
                "quality_gate_passed": True,
                "mae_kwh": 0.7,
                "rmse_kwh": 1.2,
                "r2_score": 0.4,
            }
        ],
        "chronological_windows": window_metrics,
    }


def test_trigger_stays_idle_when_baseline_and_windows_pass(tmp_path, monkeypatch):
    report_path = tmp_path / "degradation.json"
    report_path.write_text(json.dumps(_report([
        {"window": "window_1", "mae_kwh": 0.7, "rmse_kwh": 1.2, "r2_score": 0.4},
        {"window": "window_2", "mae_kwh": 0.8, "rmse_kwh": 1.3, "r2_score": 0.3},
    ])))
    monkeypatch.setattr(trigger_retraining, "DEGRADATION_FILE", report_path)
    monkeypatch.setattr(trigger_retraining, "TRIGGER_LOG", tmp_path / "trigger.json")

    with patch.object(trigger_retraining.subprocess, "run") as run_training:
        result = trigger_retraining.evaluate_retraining_trigger()

    assert result["triggered"] is False
    assert result["action_taken"] == "IDLE"
    run_training.assert_not_called()


def test_trigger_runs_training_after_two_consecutive_degraded_windows(tmp_path, monkeypatch):
    report_path = tmp_path / "degradation.json"
    report_path.write_text(json.dumps(_report([
        {"window": "window_1", "mae_kwh": 0.7, "rmse_kwh": 1.2, "r2_score": 0.4},
        {"window": "window_2", "mae_kwh": 0.9, "rmse_kwh": 1.8, "r2_score": 0.1},
        {"window": "window_3", "mae_kwh": 1.2, "rmse_kwh": 1.7, "r2_score": 0.3},
    ])))
    monkeypatch.setattr(trigger_retraining, "DEGRADATION_FILE", report_path)
    monkeypatch.setattr(trigger_retraining, "TRIGGER_LOG", tmp_path / "trigger.json")

    with patch.object(
        trigger_retraining.subprocess,
        "run",
        return_value=SimpleNamespace(returncode=1, stderr="mock candidate rejected", stdout=""),
    ) as run_training:
        result = trigger_retraining.evaluate_retraining_trigger()

    assert result["triggered"] is True
    assert "two consecutive chronological windows" in result["trigger_reasons"][0]
    assert result["execution_status"] == "FAILED"
    assert result["action_taken"] == "RETRAINING_FAILED"
    assert result["error"] == "mock candidate rejected"
    run_training.assert_called_once()


def test_forced_retraining_uses_module_invocation_and_handles_script_imports(tmp_path, monkeypatch):
    import subprocess
    import sys

    test_db = f"sqlite:///{(tmp_path / 'retrain_mod.db').as_posix()}"
    monkeypatch.setattr(trigger_retraining, "TRIGGER_LOG", tmp_path / "trigger.json")

    with patch.object(
        trigger_retraining.subprocess,
        "run",
        return_value=SimpleNamespace(returncode=1, stderr="boom", stdout=""),
    ) as run_training:
        result = trigger_retraining.evaluate_retraining_trigger(
            force=True, source="live", database_url=test_db
        )

    cmd = run_training.call_args.args[0]
    assert cmd[:3] == [sys.executable, "-m", "src.train_models"]
    assert run_training.call_args.kwargs.get("cwd") == str(trigger_retraining.BASE_DIR)
    assert result["action_taken"] == "RETRAINING_FAILED"
    assert result["quality_gate"] == "FAILED"

    help_proc = subprocess.run(
        [sys.executable, str(trigger_retraining.BASE_DIR / "src" / "trigger_retraining.py"), "--help"],
        capture_output=True,
        text=True,
    )
    assert help_proc.returncode == 0, help_proc.stderr


def test_drift_experiment_mlflow_failure_does_not_abort_summary(tmp_path, monkeypatch):
    from src import drift_experiment

    report_dir = tmp_path / "drift"
    report_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("MLFLOW_TRACKING_URI", f"sqlite:///{(tmp_path / 'mlflow.db').as_posix()}")
    monkeypatch.setattr(drift_experiment, "REPORT_DIR", report_dir)
    monkeypatch.setattr(drift_experiment, "REPORT_CSV", report_dir / "degradation_benchmark.csv")
    monkeypatch.setattr(drift_experiment, "PERIOD_REPORT_CSV", report_dir / "chronological_window_benchmark.csv")
    monkeypatch.setattr(drift_experiment, "REPORT_JSON", report_dir / "degradation_experiment.json")

    def boom(*args, **kwargs):
        raise RuntimeError("mlflow unavailable")

    monkeypatch.setattr(drift_experiment.mlflow, "start_run", boom)

    summary = drift_experiment.run_degradation_experiment()
    assert summary["status"] == "COMPLETED"
    assert (report_dir / "degradation_experiment.json").exists()

