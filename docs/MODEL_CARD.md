# Model Card: CarbonCalc Ridge Electricity Forecaster

> **Standard:** Google Model Card (Mitchell et al., 2019)  
> **Model Name:** `CarbonCalc-Electricity-Forecast`  
> **Active Version:** `v3` (`@champion`)  
> **Authors:** Team 6 (Arya Wadhwa, Aprameya M. Yelanduru, Aryan Hegde, Arnav)  
> **Course:** Machine Learning Operations (MLOps) — RV College of Engineering

---

## 1. Model Details

* **Model Architecture:** Ridge Regularized Linear Regression ($L_2$ penalty, $\alpha = 1.0$).
* **Input Features ($5$ dimensions):**
  1. `lag_1`: Preceding day active consumption ($t - 1$, in $\text{kWh}$).
  2. `lag_7`: Same-weekday consumption from preceding week ($t - 7$, in $\text{kWh}$).
  3. `rolling_mean_7`: Trailing 7-day rolling arithmetic mean excluding day $t$.
  4. `day_of_week`: Day of week index ($0 = \text{Monday}, \, 6 = \text{Sunday}$).
  5. `month`: Calendar month index ($1 - 12$).
* **Target Output:** `target_kwh` — Total active electricity consumption on day $t$ (in $\text{kWh}$).
* **Serialization Format:** `joblib` binary (`models/champion_model.joblib`), total file size: **897 bytes**.
* **Framework:** `scikit-learn` (v1.9.1+), running natively on Python 3.12.

---

## 2. Intended Use

### 2.1 Primary Intended Uses
* Forecasting next-day residential electricity consumption for Indian households.
* Converting predicted consumption into official Central Electricity Authority (CEA) carbon emissions ($0.716\text{ kg CO}_2\text{e/kWh}$).
* Providing consumer tariff awareness and telescopic domestic bill estimates under UPPCL (Uttar Pradesh) and BESCOM (Karnataka) slab structures.
* Matchmaking domestic consumers with government solar rooftop subsidies (PM Surya Ghar: Muft Bijli Yojana).

### 2.2 Out-of-Scope & Prohibited Uses
* High-voltage commercial/industrial manufacturing plant load forecasting.
* Sub-hourly real-time grid frequency balancing or ancillary market trading.
* Legally binding utility billing dispute settlement without physical utility meter inspection.

---

## 3. Factors & Environmental Context

* **Geographic Specificity:** Built and evaluated on smart-meter telemetry from Bareilly, Uttar Pradesh, India.
* **Thermal & Behavioral Dynamics:** Indian domestic power profiles are strongly driven by non-centralized cooling (ceiling fans, evaporative desert coolers, and split AC units).
* **Grid Volatility:** Resilient to intermittent unscheduled power outages and seasonal monsoon humidity shifts.

---

## 4. Evaluation Metrics & Performance

Evaluated on an **80/20 chronological split** (May 2019 – May 2021 training; May 2021 – October 2021 held-out testing) with **zero lookahead temporal leakage**:

| Metric | Champion (Ridge Regression) | Random Forest | Gradient Boosting | Mean Baseline | Quality Gate Threshold |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **MAE (kWh)** | **0.707** | 0.815 | 0.820 | 3.153 | $< 1.00\text{ kWh}$ (Passed) |
| **RMSE (kWh)**| **1.371** | 1.399 | 1.417 | 3.415 | $< 1.50\text{ kWh}$ (Passed) |
| **R² Score**  | **0.304** | 0.275 | 0.256 | -3.323| $> 0.25$ (Passed) |
| **Latency**   | **1.97 ms** | 18.2 ms | 4.1 ms | 0.8 ms | $< 10\text{ ms}$ (Passed) |

### Algorithmic Generalization Analysis:
Household daily electricity consumption exhibits heavy autoregressive continuity (`lag_1` and `rolling_mean_7`). On a training sample of 620 days, non-linear tree ensembles slightly overfit sample noise. Ridge regression's smooth $L_2$ shrinkage handles feature collinearity optimally, achieving a **13.2% lower MAE** than Random Forest.

---

## 5. Ethical Considerations & Environmental Impact

* **Carbon Transparency:** The platform directly computes carbon footprints using the Central Electricity Authority (CEA) Combined Margin grid factor ($0.716\text{ kg CO}_2/\text{kWh}$), promoting energy conservation.
* **Economic Equity:** Incorporates statutory lifeline tariff schedules (e.g. Karnataka Gruha Jyothi zero-bill guarantee for $< 200\text{ units}$), preventing penalization of low-income domestic consumers.
* **Compute Sustainability:** The champion model trains in under **2.2 seconds** on a standard CPU and evaluates in **$< 2\text{ms}$**, minimizing training and serving carbon footprints compared to deep learning transformers.

---

## 6. Caveats & Recommendations

* **Distributed Solar Net-Metering:** If a household installs rooftop solar panels, net meter readings reflect net consumption rather than gross demand. The model should be retrained with gross generation channels if solar telemetry is introduced.
* **Continuous Monitoring:** Telemetry inputs should be monitored via the Kolmogorov-Smirnov drift endpoint (`GET /api/model/drift`). If significant covariate shift is detected ($p < 0.05$), scheduled retraining should be triggered.

