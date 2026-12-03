from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient
from sklearn.linear_model import Ridge

from backend.main import app, load_artifacts
from src import db, train_models, trigger_retraining


def test_prediction_and_actual_recording_flow(tmp_path, monkeypatch):
    test_db = f"sqlite:///{(tmp_path / 'flow.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", test_db)

    client = TestClient(app)
    forecast_res = client.post(
        "/api/forecast",
        json={
            "lag_1": 8.5,
            "lag_7": 9.0,
            "rolling_mean_7": 8.7,
            "day_of_week": 2,
            "month": 7,
        },
    )
    assert forecast_res.status_code == 200
    forecast_data = forecast_res.json()
    pred_id = forecast_data["prediction_id"]
    assert pred_id is not None

    pending_res = client.get("/api/predictions?only_pending=true")
    assert pending_res.status_code == 200
    assert any(row["prediction_id"] == pred_id for row in pending_res.json())

    actual_res = client.post(
        f"/api/predictions/{pred_id}/actual",
        json={"actual_kwh": 9.1, "source": "meter_feed"},
    )
    assert actual_res.status_code == 200
    actual_data = actual_res.json()
    assert actual_data["actual_kwh"] == 9.1
    assert actual_data["actual_source"] == "meter_feed"
    assert actual_data["abs_error_kwh"] is not None

    missing_res = client.post(
        "/api/predictions/nonexistent-id/actual",
        json={"actual_kwh": 5.0, "source": "ui"},
    )
    assert missing_res.status_code == 404


def test_live_retraining_safe_noop_and_dry_run(tmp_path, monkeypatch):
    test_db = f"sqlite:///{(tmp_path / 'retrain.db').as_posix()}"
    monkeypatch.setattr(trigger_retraining, "TRIGGER_LOG", tmp_path / "trigger.json")

    # 1. Insufficient samples -> safe no-op
    with patch.object(trigger_retraining.subprocess, "run") as run_training:
        res_empty = trigger_retraining.evaluate_retraining_trigger(
            source="live", min_samples=3, database_url=test_db
        )
    assert res_empty["triggered"] is False
    assert res_empty["action_taken"] == "NO_OP_INSUFFICIENT_DATA"
    run_training.assert_not_called()

    # 2. Stale labeled data -> safe no-op
    stale_time = datetime.now(timezone.utc) - timedelta(days=20)
    for i in range(4):
        pid = db.record_prediction(
            inputs={"lag_1": 5.0 + i, "lag_7": 5.0, "rolling_mean_7": 5.0, "day_of_week": 1, "month": 5},
            prediction_kwh=5.0 + i,
            created_at=stale_time,
            database_url=test_db,
        )
        db.record_actual_consumption(pid, actual_kwh=9.0 + i, database_url=test_db)

    with patch.object(trigger_retraining.subprocess, "run") as run_training:
        res_stale = trigger_retraining.evaluate_retraining_trigger(
            source="live", min_samples=3, freshness_days=14, database_url=test_db
        )
    assert res_stale["triggered"] is False
    assert res_stale["action_taken"] == "NO_OP_INSUFFICIENT_DATA"
    run_training.assert_not_called()

    # 3. Fresh degraded labeled data in dry-run mode -> DRY_RUN_WOULD_RETRAIN without subprocess
    fresh_time = datetime.now(timezone.utc) - timedelta(hours=2)
    for i in range(4):
        pid = db.record_prediction(
            inputs={"lag_1": 5.0 + i, "lag_7": 5.0, "rolling_mean_7": 5.0, "day_of_week": 1, "month": 5},
            prediction_kwh=4.0 + i,
            created_at=fresh_time,
            database_url=test_db,
        )
        db.record_actual_consumption(pid, actual_kwh=8.0 + i, database_url=test_db)

    with patch.object(trigger_retraining.subprocess, "run") as run_training:
        res_dry = trigger_retraining.evaluate_retraining_trigger(
            source="live", dry_run=True, min_samples=3, freshness_days=14, database_url=test_db
        )
    assert res_dry["triggered"] is True
    assert res_dry["dry_run"] is True
    assert res_dry["action_taken"] == "DRY_RUN_WOULD_RETRAIN"
    run_training.assert_not_called()


def test_model_artifact_db_promotion_and_reload(tmp_path, monkeypatch):
    test_db = f"sqlite:///{(tmp_path / 'models.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", test_db)

    dummy_model = Ridge(alpha=1.0).fit([[1, 1, 1, 1, 1], [2, 2, 2, 2, 2]], [2.0, 4.0])
    saved = db.save_promoted_model_artifact(
        champion_model_obj=dummy_model,
        champion_name="Ridge Regression",
        metadata={
            "champion_model": "Ridge Regression",
            "metrics": {"mae_kwh": 0.65, "rmse_kwh": 1.1, "r2_score": 0.55},
            "quality_gate": {"status": "PASSED"},
            "model_registry": {"registered": True, "alias": "champion"},
        },
        version="99",
        database_url=test_db,
    )
    assert saved["version"] == "99"

    client = TestClient(app)
    reload_res = client.post("/api/model/reload?version=99")
    assert reload_res.status_code == 200
    assert reload_res.json()["model_version"] == "99"
    assert reload_res.json()["model_source"] == "database"

    ready_res = client.get("/ready")
    assert ready_res.status_code == 200
    assert ready_res.json()["registry_version"] == "99"
    assert ready_res.json()["model_source"] == "database"

    # Restore default local artifacts for subsequent tests
    monkeypatch.delenv("DATABASE_URL", raising=False)
    load_artifacts()


def test_live_evidently_drift_and_persistence(tmp_path, monkeypatch):
    from src.monitor_drift import compute_live_evidently_drift

    test_db = f"sqlite:///{(tmp_path / 'drift.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", test_db)

    # Insufficient data returns safe INSUFFICIENT_DATA
    res_empty = compute_live_evidently_drift(min_samples=5, database_url=test_db, persist=True)
    assert res_empty["status"] == "INSUFFICIENT_DATA"

    # Insert 6 predictions (with 3 labeled)
    for i in range(6):
        pid = db.record_prediction(
            inputs={"lag_1": 8.0 + i, "lag_7": 8.2 + i, "rolling_mean_7": 8.1 + i, "day_of_week": i % 7, "month": 8},
            prediction_kwh=8.0 + i,
            database_url=test_db,
        )
        if i < 3:
            db.record_actual_consumption(pid, actual_kwh=8.4 + i, database_url=test_db)

    res = compute_live_evidently_drift(min_samples=5, database_url=test_db, persist=True)
    assert res["status"] == "COMPLETED"
    assert res["sample_count"] == 6
    assert res["labeled_count"] == 3
    assert "mae_kwh" in res["performance_metrics"]
    assert res["report_id"] >= 1

    latest = db.get_latest_drift_report(database_url=test_db)
    assert latest is not None
    assert latest["sample_count"] == 6

    client = TestClient(app)
    api_res = client.get("/api/model/drift/live")
    assert api_res.status_code == 200
    assert api_res.json()["sample_count"] == 6


def test_opentelemetry_prometheus_metrics_endpoint():
    client = TestClient(app)
    client.get("/health")
    client.post(
        "/api/forecast",
        json={"lag_1": 8.0, "lag_7": 8.5, "rolling_mean_7": 8.2, "day_of_week": 2, "month": 7},
    )
    metrics_res = client.get("/metrics")
    assert metrics_res.status_code == 200
    body = metrics_res.text
    assert "carboncalc_http_requests_total" in body
    assert "carboncalc_http_request_duration_ms" in body
    assert "carboncalc_predictions_total" in body
    assert "lag_1" not in body


def test_staged_model_artifact_respects_activate_flag(tmp_path):
    test_db = f"sqlite:///{(tmp_path / 'staged.db').as_posix()}"
    m1 = Ridge(alpha=1.0).fit([[1, 1, 1, 1, 1], [2, 2, 2, 2, 2]], [2.0, 4.0])
    m2 = Ridge(alpha=1.0).fit([[1, 1, 1, 1, 1], [2, 2, 2, 2, 2]], [3.0, 6.0])

    db.save_promoted_model_artifact(
        champion_model_obj=m1,
        champion_name="Ridge Regression",
        metadata={"champion_model": "Ridge Regression", "model_registry": {"version": "1"}},
        version="1",
        activate=True,
        database_url=test_db,
    )
    db.save_promoted_model_artifact(
        champion_model_obj=m2,
        champion_name="Ridge Regression",
        metadata={"champion_model": "Ridge Regression", "model_registry": {"version": "2"}},
        version="2",
        activate=False,
        database_url=test_db,
    )

    active = db.load_active_model_artifact(database_url=test_db)
    assert active is not None
    assert active[1]["model_registry"]["version"] == "1"

    db.activate_model_version("2", database_url=test_db)
    active_after = db.load_active_model_artifact(database_url=test_db)
    assert active_after is not None
    assert active_after[1]["model_registry"]["version"] == "2"


def test_train_models_paths_anchored_and_initial_artifact_activated(tmp_path, monkeypatch):
    assert train_models.DATA_FILE.is_absolute()
    assert train_models.REPORT_DIR.is_absolute()
    assert train_models.MODEL_DIR.is_absolute()

    test_db = f"sqlite:///{(tmp_path / 'train.db').as_posix()}"
    mlflow_db = f"sqlite:///{(tmp_path / 'mlflow.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", test_db)
    monkeypatch.setenv("MLFLOW_TRACKING_URI", mlflow_db)
    monkeypatch.chdir(tmp_path)

    monkeypatch.setattr(train_models, "REPORT_DIR", tmp_path / "reports")
    monkeypatch.setattr(train_models, "RESULTS_FILE", tmp_path / "reports" / "model_comparison.csv")
    monkeypatch.setattr(train_models, "MODEL_DIR", tmp_path / "models")

    # First training run with empty DB should activate the initial champion artifact
    train_models.main()
    active_v1 = db.load_active_model_artifact(database_url=test_db)
    assert active_v1 is not None
    assert active_v1[1]["model_registry"]["version"] == "1"

    # Second training run should stage v2 without replacing active v1 until reload smoke-test activates it
    train_models.main()
    with db.get_session(database_url=test_db) as session:
        artifacts = session.query(db.ModelArtifact).all()
    assert len(artifacts) == 2
    active_still = db.load_active_model_artifact(database_url=test_db)
    assert active_still is not None
    assert active_still[1]["model_registry"]["version"] == "1"

