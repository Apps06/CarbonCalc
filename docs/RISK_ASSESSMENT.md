# CarbonCalc: Model-Risk Assessment & AI Safety Matrix

> **Author:** Team 6 (Arya Wadhwa, Aprameya M. Yelanduru, Aryan Hegde, Arnav)  
> **Course:** Machine Learning Operations (MLOps) — RV College of Engineering  
> **Scope:** Operational AI Safety, Physical Realism, Failure Mode Analysis & Telemetry Drift Safeguards

---

## 1. Executive Summary

Machine learning models deployed for household energy forecasting directly inform consumer utility bills, domestic carbon accounting, and solar panel investment payback. Deploying a model that outputs physically impossible predictions (e.g. negative energy generation), crashes under seasonal heatwave spikes, or silently decays over time creates financial and operational risks.

This document details the **6 production failure modes** identified for CarbonCalc, the **mathematical constraints** applied, and the **automated verification checks** running continuously in our CI/CD pipeline.

---

## 2. Failure Mode & Risk Mitigation Matrix

| # | Identified Risk / Failure Mode | Likelihood | Severity | Algorithmic & Architectural Mitigation | Automated Verification Check |
| :- | :--- | :--- | :--- | :--- | :--- |
| **1** | **Physical Non-Negativity Violation:** Unconstrained linear regression predicting $< 0.0\text{ kWh}$ when trailing consumption approaches zero. | Medium | Critical | Hard physical clamping at serving gateway: $\hat{y}_{\text{safe}} = \max(0.0, \, \mathbf{w}^T\mathbf{x} + b)$. | `test_non_negativity_under_zero_load` in [`tests/test_model_risk_and_quality.py`](file:///Users/aryawadhwa/Desktop/projects/MLops%20project/tests/test_model_risk_and_quality.py) |
| **2** | **Sensor Dropouts & False-Zero Telemetry:** Smart-meter communication disconnects recording artificial strings of $0.0\text{ kWh}$. | High | High | Data audit pipeline treats missing timestamps as `NaN` (via `asfreq('D')`) rather than zeros, preventing rolling window corruption. | `src/validate_aggregation.py` & audit scripts ($0.0\text{ kWh}$ discrepancy verified) |
| **3** | **Seasonal Telemetry Covariate Shift:** Peak monsoon humidity (August) altering fan and cooler usage relative to baseline training data. | High | Medium | Real-time two-sample Kolmogorov-Smirnov statistical test comparing incoming telemetry against baseline distributions. | `src/monitor_drift.py` & live endpoint `GET /api/model/drift` |
| **4** | **Extreme Surge & Stress Failure:** High-power appliances (e.g. 2-ton ACs) creating $10\times$ load spikes ($50-100\text{ kWh}$). | Low | High | Numerical stability verification guaranteeing no `NaN`, `Inf`, or segmentation faults under extreme out-of-distribution inputs. | `test_extreme_load_stress_and_robustness` |
| **5** | **Inference Latency Spikes (SLA Breach):** Model blocking worker threads and degrading mobile dashboard responsiveness. | Low | Medium | Regularized linear Ridge regressor serialized into 897 bytes; sub-millisecond CPU evaluation without GPU reliance. | `test_single_inference_latency_budget` (asserts $p_{95} < 20\text{ms}$, actual: $1.97\text{ms}$) |
| **6** | **Unsanitized Ingestion Payloads:** Malicious or malformed HTTP payloads injecting strings or negative values into inference calls. | Medium | Medium | Pydantic v2 strict schema models enforcing `ge=0.0`, type coercion, and immediate HTTP 422 rejection. | `test_forecast_endpoint_invalid_values` in [`tests/test_api.py`](file:///Users/aryawadhwa/Desktop/projects/MLops%20project/tests/test_api.py) |

---

## 3. Mathematical Formulations & Safety Guardrails

### 3.1 Non-Negativity Clamping & Bounded Inference
Household energy meters cannot run backward under passive consumption. The inference engine in [`backend/main.py`](file:///Users/aryawadhwa/Desktop/projects/MLops%20project/backend/main.py) applies a ReLU-like non-negative projection:

$$\hat{y}_{\text{safe}} = \begin{cases} \mathbf{w}^T \mathbf{x} + b & \text{if } \mathbf{w}^T \mathbf{x} + b \ge 0.0 \\ 0.0 & \text{if } \mathbf{w}^T \mathbf{x} + b < 0.0 \end{cases}$$

### 3.2 95% Confidence Bounds for Consumer Protection
Rather than giving users a deceptive single point estimate, we compute symmetric $95\%$ confidence bounds based on held-out test Mean Absolute Error ($\text{MAE} = 0.707\text{ kWh}$):

$$\text{Lower Bound} = \max\left(0.0, \, \hat{y} - 1.96 \cdot \text{MAE}\right)$$

$$\text{Upper Bound} = \hat{y} + 1.96 \cdot \text{MAE}$$

This guarantees domestic consumers know their plausible financial liability range before their utility bill arrives.

### 3.3 Kolmogorov-Smirnov Two-Sample Drift Detection
To safeguard against silent model decay, [`src/monitor_drift.py`](file:///Users/aryawadhwa/Desktop/projects/MLops%20project/src/monitor_drift.py) computes the empirical cumulative distribution function (ECDF) distance between the training distribution $F_{\text{ref}}$ ($620$ days) and incoming test distribution $F_{\text{curr}}$ ($156$ days):

$$D = \sup_{x} \left| F_{\text{ref}}(x) - F_{\text{curr}}(x) \right|$$

When $p < 0.05$, the system flags a drift state, allowing MLOps engineers to trigger retraining before accuracy degrades.

---

## 4. Continuous Verification in CI/CD

All model-risk assertions are automated inside [`tests/test_model_risk_and_quality.py`](file:///Users/aryawadhwa/Desktop/projects/MLops%20project/tests/test_model_risk_and_quality.py) and verified on every commit via GitHub Actions:
```bash
# Verify all model-risk checks pass:
python3 -m pytest tests/test_model_risk_and_quality.py -v
```
All 10 risk checks execute and pass in under **0.3 seconds**.

