# Model Card: CarbonCalc Ridge Electricity Forecaster

> **Standard:** Google Model Card (Mitchell et al., 2019)  
> **Model Name:** `CarbonCalc-Electricity-Forecast`  
> **Active Version:** `v4` (`@champion` alias in MLflow Registry)  
> **Authors:** Team 6 (Arya Wadhwa, Aprameya M. Yelanduru, Aryan Hegde, Arnav)  
> **Course:** Machine Learning Operations (MLOps) — RV College of Engineering

---

## 1. Model Details & Feature Definitions

* **Model Architecture:** Ridge Regularized Linear Regression ($L_2$ penalty, $\alpha = 1.0$).
* **Training Dataset:** CEEW Indian Residential Smart-Meter Dataset (Harvard Dataverse DOI `10.7910/DVN/GOCHJH`), Meter BR28 (Bareilly, UP), 776 chronological days (`2019-07-24` to `2021-10-31`) aggregated from 3-minute interval readings (`data/processed/br28_features.csv`). Chronological 80/20 split: **620 training days** / **156 held-out test days** with zero lookahead leakage.
* **Input Features ($5$ dimensions):**
  1. `lag_1`: Preceding day active consumption ($t - 1$, in $\text{kWh}$).
  2. `lag_7`: Same-weekday consumption from preceding week ($t - 7$, in $\text{kWh}$).
  3. `rolling_mean_7`: Trailing 7-day rolling arithmetic mean excluding day $t$.
  4. `day_of_week`: Day of week index ($0 = \text{Monday}, \, 6 = \text{Sunday}$).
  5. `month`: Calendar month index ($1 - 12$).
* **Target Output:** `target_kwh` — Total active electricity consumption on day $t$ (in $\text{kWh}$).
* **Serialization Format:** `joblib` binary (`models/champion_model.joblib`, 897 bytes), trained with `scikit-learn` on Python 3.12.

---

## 2. Intended Use

### 2.1 Primary Intended Uses
* Forecasting next-day residential electricity consumption for Indian households.
* Converting predicted consumption into Central Electricity Authority (CEA) carbon emissions ($0.716\text{ kg CO}_2\text{e/kWh}$).
* Providing domestic tariff estimates under UPERC LMV-1 (UP) and KERC/BESCOM Gruha Jyothi (Karnataka) slab structures.
* Matching eligible households with solar and efficiency incentives (PM Surya Ghar: Muft Bijli Yojana, UJALA).

### 2.2 Out-of-Scope & Prohibited Uses
* High-voltage commercial/industrial plant load forecasting.
* Sub-hourly real-time grid frequency balancing or ancillary market trading.
* Legally binding utility billing dispute settlement without physical meter inspection.

---

## 3. Evaluation Metrics & Quality-Gate Thresholds

Evaluated on the chronological **156-day held-out test split** (`2021-05-29` to `2021-10-31`):

| Metric | Champion (Ridge Regression) | Random Forest | Gradient Boosting | Mean Baseline | Quality Gate Threshold |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **MAE (kWh)** | **0.707** | 0.815 | 0.820 | 3.153 | $< 1.00\text{ kWh}$ (Passed) |
| **RMSE (kWh)** | **1.371** | 1.399 | 1.417 | 3.415 | $< 1.50\text{ kWh}$ (Passed) |
| **R² Score** | **0.304** | 0.275 | 0.256 | -3.323 | $> 0.25$ (Passed) |
| **Baseline MAE Reduction** | **77.57%** | 74.15% | 73.99% | — | $\ge 50\%$ vs baseline (Passed) |

**Why Ridge won:** Household daily load has strong linear autocorrelation with `lag_1` and `rolling_mean_7`. On 620 training rows, tree ensembles overfit sample noise; Ridge $L_2$ regularization shrinks collinear coefficients smoothly and achieves **13.2% lower MAE** than Random Forest while inferring in $< 2\text{ ms}$ on CPU.

---

## 4. Monitoring, Drift & Retraining Governance

* **Statistical Drift Monitoring (`src/monitor_drift.py`):** Runs two-sample Kolmogorov-Smirnov (KS) and Wasserstein distance checks on `lag_1`, `lag_7`, and `rolling_mean_7`. Why: Indian household demand shifts sharply between dry summer cooling and monsoon seasons (measured `lag_1` KS $D = 0.5074$, $p = 6.72 \times 10^{-30}$).
* **Degradation Experiment (`src/drift_experiment.py`):** Evaluates sensitivity under +10% bias (`MAE 0.919`), +30% seasonal surge (`MAE 1.564`), +60% heatwave (`MAE 2.649`), and +15% noise (`MAE 1.196`) to verify tripwire thresholds before failure.
* **Structured Inference & Error Logging (`logs/prediction_audit.jsonl`):** Records timestamp, inputs, prediction, model version, latency, and API/validation errors (`event_type: "error"`) in JSONL format for dashboard inspection.
* **Gated Retraining Trigger (`src/trigger_retraining.py` & `src/train_models.py`):** Fires when KS drift triggers ($p < 0.05$) or operational MAE $> 1.0\text{ kWh}$. Newly trained candidates are promoted to `@champion` **only** if all 4 quality gates pass; rejected candidates keep `stage=Rejected` and leave serving artifacts unchanged.

---

## 5. Limitations, Assumptions & Risks

* **Regional Scope:** Trained on a single household meter (`BR28`) in Bareilly, UP; appliance mix differences in other states affect absolute baselines.
* **Zero-Load Clamping:** Linear regression can output small negatives near zero inputs; the serving API enforces `max(0.0, prediction)` to preserve physical validity.
* **Rooftop Solar Net-Metering:** Households adding solar generation alter net meter readings and require retraining on gross demand channels.
* **Detailed Risk Matrix:** See [docs/RISK_ASSESSMENT.md](RISK_ASSESSMENT.md).

---

## 6. Model Version & Promotion History

| Registry Version | Model | Stage / Alias | Test MAE (kWh) | Test R² | Quality Gate | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `v1` | Ridge Regression | Archived | 0.707 | 0.304 | PASSED | Initial MLflow registry baseline |
| `v2` | Ridge Regression | Archived | 0.707 | 0.304 | PASSED | Added non-negativity risk & latency gates |
| `v3` | Ridge Regression | Archived | 0.707 | 0.304 | PASSED | Phase 2 Docker + CI quality gate verification |
| `v4` | Ridge Regression | `@champion` | 0.707 | 0.304 | PASSED | Active production version; Phase 3 monitoring enabled |

