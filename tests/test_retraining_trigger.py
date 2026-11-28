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
    assert result["error"] == "mock candidate rejected"
    run_training.assert_called_once()
