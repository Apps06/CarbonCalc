from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health_check_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["model_loaded"] is True
    assert data["champion_model"] == "Ridge Regression"


def test_metadata_endpoint():
    response = client.get("/api/model/metadata")
    assert response.status_code == 200
    data = response.json()
    assert "champion_model" in data
    assert "metrics" in data
    assert "mae_kwh" in data["metrics"]


def test_comparison_endpoint():
    response = client.get("/api/model/comparison")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 4
    models = [row["model"] for row in data]
    assert "Ridge Regression" in models
    assert "Random Forest" in models
    assert "Gradient Boosting" in models
    assert "Mean baseline" in models


def test_forecast_endpoint_valid():
    payload = {
        "lag_1": 8.5,
        "lag_7": 9.2,
        "rolling_mean_7": 8.9,
        "day_of_week": 3,
        "month": 8,
    }
    response = client.post("/api/forecast", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "forecast_kwh" in data
    assert data["forecast_kwh"] > 0
    assert "carbon_emissions_kg" in data
    assert data["carbon_emissions_kg"] > 0
    assert "trees_offset_daily" in data
    assert "confidence_interval" in data
    assert data["confidence_interval"]["lower_kwh"] <= data["forecast_kwh"] <= data["confidence_interval"]["upper_kwh"]
    assert "recommendations" in data
    assert isinstance(data["recommendations"], list)
    assert len(data["recommendations"]) > 0
    rec = data["recommendations"][0]
    assert "title" in rec
    assert "potential_saving_kwh" in rec
    assert rec["potential_saving_kwh"] > 0
    assert rec["potential_saving_inr"] > 0
    assert rec["co2_reduction_kg"] > 0


def test_recommendations_seasonal_adaptation():
    # Test summer peak recommendation
    summer_payload = {
        "lag_1": 10.5,
        "lag_7": 10.2,
        "rolling_mean_7": 10.0,
        "day_of_week": 2,
        "month": 6,
    }
    res_summer = client.post("/api/forecast", json=summer_payload)
    data_summer = res_summer.json()
    categories = [r["category"] for r in data_summer["recommendations"]]
    assert "Cooling" in categories

    # Test winter recommendation
    winter_payload = {
        "lag_1": 4.5,
        "lag_7": 4.2,
        "rolling_mean_7": 4.0,
        "day_of_week": 2,
        "month": 12,
    }
    res_winter = client.post("/api/forecast", json=winter_payload)
    data_winter = res_winter.json()
    winter_categories = [r["category"] for r in data_winter["recommendations"]]
    assert "Heating" in winter_categories


def test_forecast_endpoint_invalid_values():
    # Negative lag_1 should fail validation
    payload = {
        "lag_1": -5.0,
        "lag_7": 9.2,
        "rolling_mean_7": 8.9,
        "day_of_week": 3,
        "month": 8,
    }
    response = client.post("/api/forecast", json=payload)
    assert response.status_code == 422


def test_historical_samples_endpoint():
    response = client.get("/api/data/samples?limit=10")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 10
    assert "target_kwh" in data[0]


def test_root_serves_frontend():
    response = client.get("/")
    assert response.status_code == 200
    assert "CarbonCalc" in response.text


def test_dashboard_summary_endpoint():
    response = client.get("/api/dashboard/summary?scenario=summer")
    assert response.status_code == 200
    data = response.json()
    assert "forecast_kwh" in data
    assert "carbon_emissions_kg" in data
    assert "estimated_cost_inr" in data
    assert "observation" in data
    assert "efficiency" in data
    assert "primary_recommendation" in data
    assert "history_7d" in data


def test_predict_all_models_endpoint():
    payload = {
        "lag_1": 7.42,
        "lag_7": 8.15,
        "rolling_mean_7": 7.85,
        "day_of_week": 3,
        "month": 8,
    }
    response = client.post("/api/models/predict-all", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "models" in data
    assert len(data["models"]) >= 1
    champion_models = [m for m in data["models"] if m["is_champion"]]
    assert len(champion_models) == 1
    assert "feature_importances" in data
    assert len(data["feature_importances"]) > 0


def test_dataset_summary_endpoint():
    response = client.get("/api/data/dataset-summary")
    assert response.status_code == 200
    data = response.json()
    assert data["meter_id"] == "BR28"
    assert data["total_days"] == 776
    assert "stats" in data
    assert data["stats"]["mean_kwh"] > 0


def test_get_government_schemes_endpoint():
    response = client.get("/api/schemes")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 3
    ids = [s["id"] for s in data]
    assert "pm-surya-ghar" in ids
    assert "ujala-scheme" in ids
    pm_scheme = next(s for s in data if s["id"] == "pm-surya-ghar")
    assert pm_scheme["max_subsidy_inr"] == 78000.0
    assert "pmsuryaghar.gov.in" in pm_scheme["apply_url"]


def test_calculate_bill_from_units_endpoint():
    # Test for 220 units (typical Indian domestic household)
    payload = {
        "monthly_units": 220.0,
        "sanctioned_load_kw": 1.0,
        "state": "UP",
    }
    response = client.post("/api/billing/calculate-units", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["monthly_units"] == 220.0
    assert data["daily_units"] == round(220.0 / 30.0, 2)
    assert data["total_bill_inr"] > 0
    assert len(data["slab_breakdown"]) >= 3
    assert data["monthly_carbon_kg"] > 0
    assert "efficiency_grade" in data
    assert "matched_scheme" in data
    assert "PM Surya Ghar" in data["matched_scheme"]["name"]


def test_calculate_bill_karnataka_gruha_jyothi():
    # Test 150 units in Karnataka (eligible for 100% free Gruha Jyothi lifeline)
    payload = {
        "monthly_units": 150.0,
        "sanctioned_load_kw": 1.0,
        "state": "KA",
    }
    response = client.post("/api/billing/calculate-units", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["monthly_units"] == 150.0
    assert data["total_bill_inr"] == 0.0  # 100% subsidized under Gruha Jyothi
    assert "Gruha Jyothi" in data["subsidy_note"]
    assert data["grid_emission_factor"] == 0.620  # Southern Regional clean energy factor
    assert "matched_scheme" in data
    assert "Gruha Jyothi" in data["matched_scheme"]["name"]

    # Test 250 units in Karnataka (exceeds 200 units threshold -> billed under standard BESCOM LT-2)
    payload_over = {
        "monthly_units": 250.0,
        "sanctioned_load_kw": 1.0,
        "state": "KA",
    }
    response_over = client.post("/api/billing/calculate-units", json=payload_over)
    assert response_over.status_code == 200
    data_over = response_over.json()
    assert data_over["total_bill_inr"] > 0.0
    assert "BESCOM" in data_over["discom_name"]


def test_readiness_probe_endpoint():
    response = client.get("/ready")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert data["champion_model"] == "Ridge Regression"
    assert data["quality_gate"] == "PASSED"


def test_quality_gates_endpoint():
    response = client.get("/api/model/quality-gates")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "PASSED"
    assert "checks" in data
    assert "mae_threshold_1_0_kwh" in data["checks"]
    assert data["checks"]["mae_threshold_1_0_kwh"]["passed"] is True


def test_model_registry_endpoint():
    response = client.get("/api/model/registry")
    assert response.status_code == 200
    data = response.json()
    assert data["registered"] is True
    assert data["model_name"] == "CarbonCalc-Electricity-Forecast"
    assert data["alias"] == "champion"


def test_model_drift_endpoint():
    response = client.get("/api/model/drift")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "COMPLETED"
    assert "features" in data
    assert "rolling_mean_7" in data["features"]
    assert "ks_statistic" in data["features"]["rolling_mean_7"]
    assert "p_value" in data["features"]["rolling_mean_7"]


def test_citations_endpoint():
    response = client.get("/api/citations")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 6
    ids = [c["id"] for c in data]
    assert "cea-carbon-factor" in ids
    assert "ridge-regularization" in ids
    assert "uperc-domestic-tariff" in ids
    for item in data:
        assert "_2^2" not in item["formula"]
        assert "w_hat" not in item["formula"]
        assert "X^T" not in item["formula"]
        assert isinstance(item.get("formula_lines"), list) and len(item["formula_lines"]) >= 1
        assert isinstance(item.get("formula_note"), str) and len(item["formula_note"]) > 10


def test_network_info_endpoint():
    response = client.get("/api/network-info")
    assert response.status_code == 200
    data = response.json()
    assert "local_ip" in data
    assert "local_url" in data
    assert "active_device_url" in data


def test_monitoring_stats_endpoint():
    response = client.get("/api/monitoring/stats")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "HEALTHY"
    assert "champion_model" in data
    assert "drift_status" in data
    assert "monitoring_features" in data
    assert "lag_1" in data["monitoring_features"]


def test_degradation_benchmark_endpoint():
    response = client.get("/api/model/degradation-benchmark")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "COMPLETED"
    assert "results" in data
    assert len(data["results"]) >= 4
    first_res = data["results"][0]
    assert "mae_kwh" in first_res
    assert "ks_statistic_d" in first_res


def test_monitoring_logs_and_prediction_audit():
    # Trigger a forecast
    payload = {
        "lag_1": 4.5,
        "lag_7": 4.2,
        "rolling_mean_7": 4.3,
        "day_of_week": 2,
        "month": 6,
    }
    f_res = client.post("/api/forecast", json=payload)
    assert f_res.status_code == 200

    # Verify log endpoint
    log_res = client.get("/api/monitoring/logs?limit=5")
    assert log_res.status_code == 200
    logs = log_res.json()
    assert isinstance(logs, list)
    assert len(logs) >= 1
    recent = logs[0]
    assert "timestamp" in recent
    assert "prediction_kwh" in recent
    assert "latency_ms" in recent
    assert recent["champion_model"] == "Ridge Regression"


def test_live_monitoring_stats_and_history():
    stats_res = client.get("/api/monitoring/stats")
    assert stats_res.status_code == 200
    stats = stats_res.json()
    for key in (
        "total_requests",
        "successful_inferences",
        "failed_inferences",
        "error_rate_pct",
        "latency_percentiles",
        "requests_by_model_version",
        "live_feature_drift",
        "prediction_distribution",
    ):
        assert key in stats
    assert set(stats["latency_percentiles"].keys()) == {"mean", "p50", "p95", "p99"}
    for feat in ("lag_1", "lag_7", "rolling_mean_7"):
        assert feat in stats["live_feature_drift"]

    history_res = client.get("/api/monitoring/history?limit=10")
    assert history_res.status_code == 200
    history = history_res.json()
    assert isinstance(history, list)
    assert len(history) >= 1
    assert "timestamp" in history[0]
    assert "live_feature_drift" in history[0]
    assert "prediction_distribution" in history[0]


def test_error_logging_and_log_filtering():
    bad_payload = {
        "lag_1": -10.0,
        "lag_7": 4.2,
        "rolling_mean_7": 4.3,
        "day_of_week": 2,
        "month": 6,
    }
    err_res = client.post("/api/forecast", json=bad_payload)
    assert err_res.status_code == 422

    err_logs = client.get("/api/monitoring/logs?event_type=error&limit=5").json()
    assert len(err_logs) >= 1
    assert err_logs[0].get("status") == "ERROR" or err_logs[0].get("event_type") == "error"
    assert err_logs[0]["status_code"] == 422

    stats = client.get("/api/monitoring/stats").json()
    assert stats["failed_inferences"] >= 1
    assert "retraining_history" in stats
    assert "champion_metrics" in stats


def test_monitoring_dialog_served_in_frontend():
    res = client.get("/")
    assert res.status_code == 200
    assert 'id="openMonitoringBtn"' in res.text
    assert 'id="monitoringDialog"' in res.text


def test_monitoring_and_governance_endpoints_and_ui_resilience(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'api_mon.db').as_posix()}")

    stats_res = client.get("/api/monitoring/stats")
    assert stats_res.status_code == 200
    stats = stats_res.json()
    assert "champion_model" in stats
    assert "quality_gate_details" in stats

    drift_res = client.get("/api/model/drift")
    assert drift_res.status_code == 200
    drift = drift_res.json()
    assert "features" in drift and len(drift["features"]) >= 3

    gov_res = client.get("/api/governance/audit")
    assert gov_res.status_code == 200
    gov = gov_res.json()
    assert "status" in gov
    assert "behavioral_checks" in gov

    deg_res = client.get("/api/model/degradation-benchmark")
    assert deg_res.status_code == 200
    deg = deg_res.json()
    assert "results" in deg or "chronological_windows" in deg

    retrain_check_res = client.post("/api/model/retrain?force=false")
    assert retrain_check_res.status_code == 200
    retrain_payload = retrain_check_res.json()
    assert "action_taken" in retrain_payload
    assert "execution_status" in retrain_payload

    app_js_text = Path("frontend/app.js").read_text()
    assert 'quality_gate || "PASSED"' not in app_js_text
    assert 'new_champion || "Ridge"' not in app_js_text
    assert "fetchJsonSafe(" in app_js_text
    assert "formatMathExpr(" in app_js_text
    assert "RETRAINING_FAILED" in app_js_text
    assert 'Promise.all([\n        fetch("/api/monitoring/stats")' not in app_js_text

    css_text = Path("frontend/styles.css").read_text()
    assert ".citation-formula-row" in css_text

    index_html_text = Path("frontend/index.html").read_text()
    assert "app.js?v=19" in index_html_text
    assert "styles.css?v=16" in index_html_text






