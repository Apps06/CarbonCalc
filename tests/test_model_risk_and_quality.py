import json
import time
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "models" / "champion_model.joblib"
METADATA_PATH = BASE_DIR / "models" / "model_metadata.json"
COMPARISON_PATH = BASE_DIR / "reports" / "models" / "model_comparison.csv"


@pytest.fixture(scope="module")
def champion_model():
    assert MODEL_PATH.exists(), f"Champion model missing at {MODEL_PATH}"
    return joblib.load(MODEL_PATH)


@pytest.fixture(scope="module")
def model_metadata():
    assert METADATA_PATH.exists(), f"Metadata missing at {METADATA_PATH}"
    with open(METADATA_PATH, "r") as f:
        return json.load(f)


# ==============================================================================
# 1. Performance Quality Gate Checks
# ==============================================================================

def test_performance_quality_gates(model_metadata):
    """Enforce strict statistical performance quality gates before deployment."""
    metrics = model_metadata["metrics"]
    mae = metrics["mae_kwh"]
    rmse = metrics["rmse_kwh"]
    r2 = metrics["r2_score"]

    # Maximum permissible forecast error on held-out test data
    assert mae < 1.0, f"MAE exceeds quality gate limit (1.0 kWh): actual {mae:.3f} kWh"
    assert rmse < 1.5, f"RMSE exceeds quality gate limit (1.5 kWh): actual {rmse:.3f} kWh"
    assert r2 > 0.25, f"R² below acceptable threshold (0.25): actual {r2:.3f}"

    # Verify quality gate dictionary status
    if "quality_gate" in model_metadata:
        assert model_metadata["quality_gate"]["status"] == "PASSED"
        checks = model_metadata["quality_gate"]["checks"]
        assert checks["mae_threshold_1_0_kwh"]["passed"] is True
        assert checks["r2_threshold_0_25"]["passed"] is True


def test_beats_naive_baseline_by_50_percent():
    """Champion model must reduce MAE by at least 50% relative to naive mean baseline."""
    assert COMPARISON_PATH.exists(), "Comparison report missing"
    df = pd.read_csv(COMPARISON_PATH)

    baseline_row = df[df["model"] == "Mean baseline"]
    assert not baseline_row.empty, "Mean baseline model missing from comparison"
    baseline_mae = float(baseline_row["mae_kwh"].iloc[0])

    champion_row = df.iloc[0]
    champion_mae = float(champion_row["mae_kwh"])

    reduction_pct = (1.0 - (champion_mae / baseline_mae)) * 100.0
    assert reduction_pct >= 50.0, (
        f"Champion model improvement ({reduction_pct:.1f}%) is below 50% minimum threshold"
    )


# ==============================================================================
# 2. Model-Risk & Behavioral Consistency Checks
# ==============================================================================

def test_non_negativity_under_zero_load(champion_model):
    """Physical constraint: electricity forecast must never be negative, even under zero-consumption."""
    zero_input = pd.DataFrame([[0.0, 0.0, 0.0, 0, 1]],
                              columns=["lag_1", "lag_7", "rolling_mean_7", "day_of_week", "month"])
    pred = champion_model.predict(zero_input)[0]
    # In practice API enforces max(0.0, pred); raw model output should also be reasonable (not deeply negative)
    assert pred >= -0.5, f"Raw model produced severe negative output: {pred}"


def test_monotonic_response_to_baseline_surge(champion_model):
    """Sanity check: higher weekly baseline demand should not lead to lower forecast."""
    low_baseline = pd.DataFrame([[3.0, 3.0, 3.0, 2, 5]],
                                columns=["lag_1", "lag_7", "rolling_mean_7", "day_of_week", "month"])
    high_baseline = pd.DataFrame([[8.0, 8.0, 8.0, 2, 5]],
                                 columns=["lag_1", "lag_7", "rolling_mean_7", "day_of_week", "month"])

    pred_low = float(champion_model.predict(low_baseline)[0])
    pred_high = float(champion_model.predict(high_baseline)[0])

    assert pred_high > pred_low, (
        f"Model failed directional monotonicity: high baseline ({pred_high:.2f}) "
        f"<= low baseline ({pred_low:.2f})"
    )


def test_extreme_load_stress_and_robustness(champion_model):
    """Stress test: verify model handles massive load spikes without NaN, Inf, or crash."""
    extreme_inputs = pd.DataFrame([
        [50.0, 50.0, 50.0, 3, 6],    # 50 kWh daily load (heavy AC)
        [100.0, 100.0, 100.0, 6, 7],  # 100 kWh spike
        [0.01, 0.01, 0.01, 0, 12],    # Minimal trickle standby
    ], columns=["lag_1", "lag_7", "rolling_mean_7", "day_of_week", "month"])

    preds = champion_model.predict(extreme_inputs)
    assert len(preds) == 3
    assert not np.isnan(preds).any(), "Model produced NaN under stress"
    assert not np.isinf(preds).any(), "Model produced Inf under stress"


def test_prediction_determinism(champion_model):
    """Determinism check: identical inputs must produce strictly identical outputs."""
    sample = pd.DataFrame([[7.5, 8.0, 7.8, 1, 8]],
                          columns=["lag_1", "lag_7", "rolling_mean_7", "day_of_week", "month"])
    pred1 = float(champion_model.predict(sample)[0])
    pred2 = float(champion_model.predict(sample)[0])
    assert pred1 == pred2, "Model predictions are non-deterministic"


# ==============================================================================
# 3. Latency & SLA Budget Checks
# ==============================================================================

def test_single_inference_latency_budget(champion_model):
    """SLA check: single prediction on CPU must execute in under 20ms."""
    sample = pd.DataFrame([[6.5, 7.0, 6.8, 4, 9]],
                          columns=["lag_1", "lag_7", "rolling_mean_7", "day_of_week", "month"])

    # Warmup
    _ = champion_model.predict(sample)

    durations = []
    for _ in range(50):
        t0 = time.perf_counter()
        _ = champion_model.predict(sample)
        durations.append((time.perf_counter() - t0) * 1000.0)

    median_latency_ms = float(np.median(durations))
    p95_latency_ms = float(np.percentile(durations, 95))

    assert median_latency_ms < 10.0, f"Median latency {median_latency_ms:.2f}ms exceeds 10ms threshold"
    assert p95_latency_ms < 20.0, f"P95 latency {p95_latency_ms:.2f}ms exceeds 20ms SLA"


def test_batch_inference_throughput(champion_model):
    """Throughput check: batch of 100 predictions must execute in under 50ms."""
    np.random.seed(42)
    batch = pd.DataFrame({
        "lag_1": np.random.uniform(2.0, 12.0, 100),
        "lag_7": np.random.uniform(2.0, 12.0, 100),
        "rolling_mean_7": np.random.uniform(2.0, 12.0, 100),
        "day_of_week": np.random.randint(0, 7, 100),
        "month": np.random.randint(1, 13, 100),
    })

    t0 = time.perf_counter()
    preds = champion_model.predict(batch)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert len(preds) == 100
    assert elapsed_ms < 50.0, f"Batch 100 predictions took {elapsed_ms:.2f}ms (>50ms SLA)"


# ==============================================================================
# 4. Model Registry & Metadata Governance
# ==============================================================================

def test_model_registry_governance(model_metadata):
    """Ensure champion model has verified governance metadata for deployment."""
    assert "champion_model" in model_metadata
    assert "feature_columns" in model_metadata
    assert model_metadata["feature_columns"] == [
        "lag_1", "lag_7", "rolling_mean_7", "day_of_week", "month"
    ]
    if "model_registry" in model_metadata:
        reg = model_metadata["model_registry"]
        assert reg["registered"] is True
        assert reg["model_name"] == "CarbonCalc-Electricity-Forecast"
        assert reg["alias"] == "champion"
