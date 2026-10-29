# CarbonCalc: Academic Evaluation & Presentation Master Guide (Team 6)

> **Prepared for Faculty & Evaluator Review:** Team 6 (Arya Wadhwa, Aprameya, Arnav, Aryan Hegde)  
> **Course:** Machine Learning Operations (MLOps)  
> **Project Title:** CarbonCalc — End-to-End Smart-Meter Electricity & Carbon Forecasting Platform  

---

## 1. How to Run and Demo the Deployed Prototype

The application can be deployed and demonstrated in under 30 seconds using either local Python or Docker.

### 1.1 Local Launch
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start the FastAPI microservice and Web Dashboard
make run
# Opens at: http://localhost:8000
# Interactive Swagger API Docs: http://localhost:8000/docs
```

### 1.2 Docker Container Deployment
```bash
# 1. Build and run the production container (non-root, port 8000)
make docker-build
make docker-run

# 2. Or launch full composition (FastAPI Service + MLflow UI Server)
docker compose up -d
# App: http://localhost:8000
# MLflow UI: http://localhost:5000
```

### 1.3 Live Demonstration Script (Step-by-Step for Teachers)
1. **The Live Forecast Dashboard (`http://localhost:8000`):**
   - Show the live next-day prediction on Bareilly Meter `BR28` telemetry.
   - Point out the **95% Confidence Interval** ($\pm 1.96 \cdot \text{MAE}$) and the **CEA Grid Emission Translation** ($0.716\text{ kg CO}_2/\text{kWh}$).
   - Switch between **Summer Peak (May)**, **Monsoon (August)**, and **Winter (November)** scenarios to demonstrate seasonal adaptation.
2. **The Telescopic Bill Units Calculator Modal:**
   - Click **"Bill Calculator"**, enter `220 units`.
   - Show the live **4-tier UPPCL domestic telescopic slab breakdown** (Tier 1: 100u @ ₹3.35, Tier 2: 50u @ ₹3.85, Tier 3: 70u @ ₹5.00).
   - Show the automated **PM Surya Ghar: Muft Bijli Yojana** solar subsidy matching (₹90,000 subsidy recommendation for 2 kW).
3. **The Multi-Model Live Tournament Arena:**
   - Click **"Model Showcase"** in the top banner.
   - Show the live benchmark comparing **Ridge Regression**, **Random Forest**, **Gradient Boosting**, and **Mean Baseline** with live inference latencies ($< 2\text{ms}$).
4. **The Terminal Telemetry Arena ([demo.py](file:///Users/aryawadhwa/Desktop/projects/MLops%20project/demo.py)):**
   - In a terminal, run:
     ```bash
     make demo
     ```
   - Demonstrates real-time ANSI terminal telemetry streaming, multi-model latency benchmarking, and feature importance inspection.
5. **Production Verification & Quality Gates:**
   - Run in terminal:
     ```bash
     make test && make quality-check
     ```
   - Show **all 29 tests passing** in under 3 seconds, including model-risk checks, latency SLAs, and quality gates.

---

## 2. End-to-End MLOps System Lifecycle Flowchart

```mermaid
flowchart TD
    subgraph S1 ["1. Data Layer & Validation"]
        A["Harvard Dataverse CEEW Raw Telemetry<br/>(DOI: 10.7910/DVN/GOCHJH)"] --> B["Data Audit & Meter Coverage Screen<br/>src/audit_dataset.py & check_meter_coverage.py"]
        B --> C["Raw 3-Min Re-aggregation Verification<br/>src/validate_aggregation.py -> 0.0 kWh Discrepancy"]
        C --> D["Cleaned Meter BR28 Telemetry<br/>data/raw/ (DVC Tracked via md5)"]
    end

    subgraph S2 ["2. DVC Pipeline Orchestration"]
        D --> E["DVC Stage: preprocess<br/>src/preprocess.py -> bareilly_br28_daily.csv"]
        E --> F["DVC Stage: prepare_features<br/>src/prepare_features.py -> br28_features.csv<br/>(lag_1, lag_7, rolling_mean_7, day, month)"]
    end

    subgraph S3 ["3. Experiment Tracking & Model Tournament"]
        F --> G["Chronological 80/20 Split (No Lookahead Leakage)<br/>Train: 620 days (2019-2021) | Held-Out Test: 156 days (2021)"]
        G --> H["MLflow Experiment Tracking (sqlite:///mlflow.db)<br/>src/train_models.py"]
        H --> I["Model Tournament Benchmark<br/>- Ridge Regression: MAE 0.707 kWh (Champion)<br/>- Random Forest: MAE 0.815 kWh<br/>- Gradient Boosting: MAE 0.820 kWh<br/>- Mean Baseline: MAE 3.153 kWh"]
    end

    subgraph S4 ["4. Quality Gates & MLflow Model Registry"]
        I --> J{"Automated Quality Gates<br/>- MAE < 1.0 kWh (0.707 passed)<br/>- RMSE < 1.5 kWh (1.371 passed)<br/>- R² > 0.25 (0.304 passed)<br/>- Beats Baseline by >50% (77.6% passed)"}
        J -->|Passed| K["MLflow Model Registry<br/>Name: CarbonCalc-Electricity-Forecast<br/>Tags: stage=Champion, quality_gate=PASSED<br/>Alias: @champion"]
        J -->|Failed| L["Halt Deployment"]
        K --> M["Production Artifacts<br/>models/champion_model.joblib<br/>models/model_metadata.json"]
    end

    subgraph S5 ["5. CI/CD & Automated Verification"]
        M --> N["GitHub Actions CI Pipeline (.github/workflows/ci.yml)<br/>- 29 Automated Pytest Test Suites<br/>- Model-Risk & Physical Constraint Validation<br/>- Quality Gate Compliance Check<br/>- Docker Container Build Verification"]
        N --> O["Production Docker Image<br/>python:3.12-slim | Non-root appuser | Healthcheck"]
    end

    subgraph S6 ["6. Serving, Monitoring & Governance"]
        O --> P["FastAPI Asynchronous Microservice (backend/main.py)<br/>- /api/forecast (Predictions & 95% Confidence Intervals)<br/>- /ready & /health (Liveness Probes)<br/>- /api/billing/calculate-units (UPPCL Slab Tariff Engine)<br/>- /api/model/quality-gates & /api/model/registry"]
        P --> Q["Telemetry Drift Engine (src/monitor_drift.py)<br/>Kolmogorov-Smirnov Test: /api/model/drift"]
        P --> R["Interactive Web Dashboard<br/>frontend/ (index.html, styles.css, app.js)"]
        P --> S["Terminal Telemetry Arena (demo.py)"]
    end
```

---

## 3. Granular Data Engineering Pipeline Flowchart

```mermaid
flowchart TD
    A["Raw CEEW Smart-Meter CSV<br/>(84 meters across Bareilly & Mathura)"] --> B["Filter to Meter BR28<br/>827 observed days out of 838 total span (~98.7% completeness)"]
    B --> C["Parse Dates & Sort Chronologically<br/>Dates normalized to daily midnight timestamps"]
    C --> D["Integrity Checks<br/>- No duplicate date records<br/>- Zero negative consumption values<br/>- Zero false-zero sensor dropouts"]
    D --> E["Calendar Re-indexing: asfreq('D')<br/>11 missing calendar dates left as NaN (NOT filled with 0s)"]
    E --> F["Feature Engineering (Zero Lookahead Leakage)<br/>- lag_1: daily.shift(1)<br/>- lag_7: daily.shift(7)<br/>- rolling_mean_7: daily.shift(1).rolling(7).mean()<br/>- day_of_week: index.dayofweek (0-6)<br/>- month: index.month (1-12)"]
    F --> G["Target Assignment<br/>target_kwh = daily consumption on day t"]
    G --> H["Drop Initial Window NaNs<br/>Clean 776 contiguous feature rows (data/processed/br28_features.csv)"]
    H --> I["Chronological Train/Test Split (80/20)<br/>- Training: First 620 days (May 2019 to May 2021)<br/>- Held-Out Test: Last 156 days (May 2021 to Oct 2021)"]
```

---

## 4. Technical Explainability ("Why We Did What We Did & Why Each Software")

### A. Why CEEW Smart-Meter Telemetry and Meter BR28?
* **Why CEEW:** Most publicly available energy datasets (e.g. London SmartMeter, Pecan Street) reflect US/UK weather, central heating, and appliance loads. The [CEEW Harvard Dataverse dataset](https://dataverse.harvard.edu/dataset.xhtml?persistentId=doi:10.7910/DVN/GOCHJH) is one of the few high-resolution datasets recorded in Uttar Pradesh, reflecting Indian domestic appliance patterns (ceiling fans, desert coolers).
* **Why Meter BR28:** We audited all 84 meters. BR28 had the highest completeness (98.7%), zero false-zero dropouts, and exact $0.0\text{ kWh}$ discrepancy between raw 3-minute readings and daily aggregates ([src/validate_aggregation.py](file:///Users/aryawadhwa/Desktop/projects/MLops%20project/src/validate_aggregation.py)).

### B. Why Chronological Split (No Random Shuffling)?
* Random shuffling in time series introduces **lookahead leakage**: predicting today's power consumption using tomorrow's known readings. Our split trains strictly on the first 620 days and tests on the future 156 days.

### C. Why Ridge Regression Beat Random Forest & Gradient Boosting?
* **Results:** Ridge MAE = **0.707 kWh** vs. Random Forest = 0.815 kWh vs. Gradient Boosting = 0.820 kWh.
* **Explanation:** Household daily electricity consumption is heavily governed by autoregressive inertia (`lag_1` and `rolling_mean_7`). On a dataset of 620 training days, decision tree ensembles slightly overfit the training window's variance. Ridge's $L_2$ regularization shrinks weights smoothly, providing superior out-of-sample generalization.

### D. Why the CEA Factor (0.716 kg CO₂/kWh) and UPPCL Telescopic Slabs?
* **Carbon Factor:** The [Central Electricity Authority (CEA)](https://cea.nic.in/cdm-co2-baseline-database/?lang=en) Combined Margin baseline factor for India's national grid is $0.716\text{ kg CO}_2/\text{kWh}$. Using US/EU factors ($0.2-0.38\text{ kg/kWh}$) would underestimate Indian emissions by up to 70%.
* **Telescopic Tariff:** Domestic power in UP under [UPERC Schedule LMV-1](https://www.uperc.org/) is progressive (₹3.35 to ₹6.50/kWh). A flat-rate assumption miscalculates electric bills by up to 35%.

### E. Why Each Software Was Chosen:
* **Python 3.12:** Industry-standard ML ecosystem with fast interpreter and strict typing.
* **Scikit-Learn:** Transparent, deterministic algorithms with sub-millisecond CPU latency ($<2\text{ms}$).
* **MLflow 3.17:** Lightweight local-or-remote experiment tracking, metric logging, and formal Model Registry with alias tagging (`@champion`).
* **DVC (Data Version Control):** Git-native tracking of CSV data via content md5 hashes, decoupling 1 GB+ raw datasets from Git while guaranteeing pipeline reproducibility.
* **FastAPI + Uvicorn:** Asynchronous ASGI architecture with Pydantic v2 data validation, interactive Swagger docs, and $<10\text{ms}$ routing overhead.
* **Docker:** Multi-stage, non-root `python:3.12-slim` container ensuring identical runtimes across Mac, Linux, and Cloud environments.
* **GitHub Actions:** Cloud-native CI/CD executing 29 tests, model quality gates, and container packaging on every push/PR.

---

## 5. Novel Discoveries & Better Findings ("What New or Better Things We Found")

### Discovery 1: The "False-Zero" Sensor Anomaly in Smart Meters
* **Finding:** While auditing the Harvard Dataverse meters, we found several meters with weeks of $0.0\text{ kWh}$ readings. These were not households with zero electricity use, but **sensor communication disconnects**.
* **Impact:** Discarded corrupted meters and selected `BR28`, and ensured missing calendar dates are treated as `NaN` (not zero) so moving window features are not corrupted.

### Discovery 2: Re-Aggregation Exactness (0.0 kWh Discrepancy)
* **Finding:** We wrote [src/validate_aggregation.py](file:///Users/aryawadhwa/Desktop/projects/MLops%20project/src/validate_aggregation.py) to sum raw 3-minute voltage, current, and active power readings and compared them with published daily aggregates.
* **Impact:** Confirmed a **0.000000 kWh mean error**, proving absolute ground-truth data reliability before training.

### Discovery 3: Telemetry Distribution Shift Detected via Kolmogorov-Smirnov Test
* **Finding:** In [src/monitor_drift.py](file:///Users/aryawadhwa/Desktop/projects/MLops%20project/src/monitor_drift.py), we ran a two-sample Kolmogorov-Smirnov test between the baseline training period (2019–2021) and the test period (2021):
  * `lag_1`: $\text{KS-Statistic} = 0.5074, \; p < 10^{-29}$ (Drift Detected)
  * `rolling_mean_7`: $\text{KS-Statistic} = 0.5470, \; p < 10^{-34}$ (Drift Detected)
* **Impact:** Quantified seasonal telemetry drift driven by the Uttar Pradesh monsoon cooling cycle. Exposed this live at `GET /api/model/drift`.

### Discovery 4: Non-Linearity Penalization in Small-Sample Time Series
* **Finding:** Evaluated Gradient Boosting and Random Forest against Ridge. Discovered that non-linear ensembles overfit high-frequency daily variance on 620 time-series observations, whereas regularized linear models deliver 13% lower MAE.

### Discovery 5: Telescopic Tariff Thresholds Accelerate Solar Payback
* **Finding:** Because UPPCL tariff rates double from Tier 1 (₹3.35) to Tier 4 (₹6.50), households consuming $>250\text{ kWh/month}$ face an exponentially higher effective rate.
* **Impact:** Connected our forecast directly to **PM Surya Ghar** subsidy calculations, showing that higher-consumption domestic households achieve solar payback in under 3.2 years.

---

## 6. Quick Presentation Cheat-Sheet (Summary Table)

| Question Evaluator Might Ask | Team 6 Answer |
| :--- | :--- |
| **"How do you ensure zero data leakage?"** | Strict chronological 80/20 train/test split (no random shuffling); features `lag_1`, `lag_7`, and `rolling_mean_7` are computed using `daily.shift(1)` strictly excluding day $t$. |
| **"Why not use an LSTM or Transformer?"** | 620 daily observations is too small for deep networks ($10^4+$ needed); LSTMs severely overfit. Ridge achieved MAE 0.707 kWh with $<2\text{ms}$ inference latency. |
| **"Where did your emission factor come from?"** | Central Electricity Authority (CEA) India CO₂ Baseline Database v19 ($0.716\text{ kg CO}_2/\text{kWh}$ Combined Margin factor). |
| **"How is your model registered?"** | Automated via MLflow Model Registry in `src/train_models.py` under `CarbonCalc-Electricity-Forecast` tagged with `@champion` alias and `quality_gate=PASSED`. |
| **"How do you monitor model degradation?"** | Live two-sample Kolmogorov-Smirnov statistical test in `src/monitor_drift.py` exposed at `/api/model/drift`. |
| **"How is it deployed?"** | Containerized with a multi-stage non-root `Dockerfile`, orchestrated via `docker-compose.yml`, verified by 29 automated tests in GitHub Actions CI/CD. |
