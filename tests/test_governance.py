import pandas as pd
from fastapi.testclient import TestClient

from backend.main import app
from src.governance_audit import run_governance_audit, validate_data_contract

client = TestClient(app)


def test_pandera_contract_catches_invalid_telemetry():
    bad_df = pd.DataFrame({
        "date": pd.to_datetime(["2021-01-01", "2021-01-02", "2021-01-03", "2021-01-04", "2021-01-05"]),
        "lag_1": [-2.5, 1.0, 2.0, 3.0, 4.0],
        "lag_7": [1.0, 1.2, 1.5, 2.0, 2.1],
        "rolling_mean_7": [1.0, 1.1, 1.4, 1.8, 2.0],
        "day_of_week": [0, 1, 2, 3, 4],
        "month": [1, 13, 1, 1, 1],
        "target_kwh": [1.5, 1.6, 1.7, 1.8, 1.9],
    })
    result = validate_data_contract(bad_df)
    assert result["passed"] is False
    assert len(result["failure_cases"]) >= 2


def test_governance_audit_pipeline_generates_compliant_artifacts():
    report = run_governance_audit()
    assert report["status"] == "COMPLIANT"
    assert report["data_contract"]["passed"] is True
    assert report["data_contract"]["chronological_split_verified"] is True
    assert report["artifact_security"]["safe_serialization"] is True
    assert report["artifact_security"]["untrusted_types"] == []
    assert report["evidently_regression"]["all_passed"] is True
    assert len(report["slice_performance"]) >= 5
    assert all(c["status"] == "PASSED" for c in report["behavioral_checks"])


def test_governance_api_and_frontend_bindings():
    res = client.get("/api/governance/audit")
    assert res.status_code == 200
    payload = res.json()
    assert payload["status"] == "COMPLIANT"
    assert [t["name"] for t in payload["tools"]] == ["Pandera", "Skops", "Evidently AI"]

    card_res = client.get("/api/governance/model-card")
    assert card_res.status_code == 200
    assert "CarbonCalc" in card_res.text

    ev_res = client.get("/api/governance/evidently-report")
    assert ev_res.status_code == 200
    assert "<html" in ev_res.text.lower()

    html_res = client.get("/")
    assert html_res.status_code == 200
    for elem_id in ("runGovAuditBtn", "govStatusBadge", "monGovChecksBody", "monGovSlicesBody"):
        assert elem_id in html_res.text
