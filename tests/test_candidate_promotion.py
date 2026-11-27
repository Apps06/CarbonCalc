from unittest.mock import patch

from src import train_models


def test_failed_candidate_leaves_champion_artifacts_and_alias_unchanged(tmp_path):
    champion_path = tmp_path / "champion_model.joblib"
    metadata_path = tmp_path / "model_metadata.json"
    champion_path.write_bytes(b"existing champion model")
    metadata_path.write_bytes(b'{"champion_model": "existing"}')
    original_model = champion_path.read_bytes()
    original_metadata = metadata_path.read_bytes()

    failed_quality_gate = {
        "status": "FAILED",
        "checks": {
            "mae_threshold_1_0_kwh": {"passed": False},
            "rmse_threshold_1_5_kwh": {"passed": True},
        },
    }

    with (
        patch.object(train_models.joblib, "dump") as dump_model,
        patch.object(train_models.mlflow, "register_model") as register_model,
        patch("mlflow.tracking.MlflowClient") as mlflow_client,
    ):
        result = train_models.promote_candidate(
            champion_model=object(),
            champion_path=champion_path,
            champion_run_id="candidate-run",
            champion_name="Candidate",
            quality_gate=failed_quality_gate,
        )

    assert result is None
    assert champion_path.read_bytes() == original_model
    assert metadata_path.read_bytes() == original_metadata
    dump_model.assert_not_called()
    register_model.assert_not_called()
    mlflow_client.return_value.set_registered_model_alias.assert_not_called()


def test_passing_candidate_is_registered_and_assigned_champion_alias(tmp_path):
    champion_path = tmp_path / "champion_model.joblib"
    passed_quality_gate = {
        "status": "PASSED",
        "checks": {
            "mae_threshold_1_0_kwh": {"passed": True},
            "rmse_threshold_1_5_kwh": {"passed": True},
            "r2_threshold_0_25": {"passed": True},
            "beats_baseline_50pct": {"passed": True},
        },
    }

    with (
        patch.object(train_models.joblib, "dump") as dump_model,
        patch.object(train_models.mlflow, "register_model") as register_model,
        patch.object(train_models.os, "replace") as replace_model,
        patch("mlflow.tracking.MlflowClient") as mlflow_client,
    ):
        register_model.return_value.version = "12"
        result = train_models.promote_candidate(
            champion_model="candidate-model",
            champion_path=champion_path,
            champion_run_id="candidate-run",
            champion_name="Candidate",
            quality_gate=passed_quality_gate,
        )

    dump_model.assert_called_once()
    assert dump_model.call_args.args[0] == "candidate-model"
    staged_path = dump_model.call_args.args[1]
    assert staged_path != champion_path
    register_model.assert_called_once_with(
        model_uri="runs:/candidate-run/model",
        name="CarbonCalc-Electricity-Forecast",
    )
    mlflow_client.return_value.set_registered_model_alias.assert_called_once_with(
        "CarbonCalc-Electricity-Forecast", "champion", "12"
    )
    replace_model.assert_called_once_with(staged_path, champion_path)
    assert result["registered"] is True
    assert result["version"] == "12"
