# CarbonCalc: Mathematical Formulas, Domain References & Software Stack Rationale

This document provides academic, regulatory, and engineering justifications along with **direct source links** for every mathematical formula, conversion factor, domain heuristic, dataset, and software framework utilized in **CarbonCalc**.

---

## 1. Domain & Mathematical Formulas (with Source Citations & Links)

### 1.1 CEA Grid Emission Factor: 0.716 kg CO₂e / kWh
* **Official Regulatory Body:** [Central Electricity Authority (CEA)](https://cea.nic.in/), Ministry of Power, Government of India.
* **Document Reference:** [CO₂ Baseline Database for the Indian Power Sector, User Guide (Version 19 / 2023–2024)](https://cea.nic.in/cdm-co2-baseline-database/?lang=en)
* **Scope:** Combined Margin ($\text{CM}$) grid emission factor for the integrated Indian National Grid (NEWNE + Southern Grid).
* **Mathematical Formula:**
  $$\text{Grid Factor (CM)} = w_{\text{OM}} \cdot \text{EF}_{\text{OM}} + w_{\text{BM}} \cdot \text{EF}_{\text{BM}}$$
  where:
  - $\text{EF}_{\text{OM}} = 0.792\text{ kg CO}_2/\text{kWh}$: Operating Margin (generation-weighted average of operating power plants).
  - $\text{EF}_{\text{BM}} = 0.640\text{ kg CO}_2/\text{kWh}$: Build Margin (reflecting modern capacity additions).
  - Weights: $w_{\text{OM}} = 0.5$ and $w_{\text{BM}} = 0.5$ per UNFCCC Clean Development Mechanism (CDM) methodology ACM0002.
  - Result: $0.5 \times 0.792 + 0.5 \times 0.640 = 0.716\text{ kg CO}_2\text{e/kWh}$.
* **Why Used:** India's national electricity grid has a high carbon intensity due to heavy reliance on coal-fired thermal generation. Applying international figures (e.g., [US EPA eGRID](https://www.epa.gov/egrid) $\approx 0.38\text{ kg/kWh}$ or [UK DEFRA](https://www.gov.uk/government/collections/government-conversion-factors-for-company-reporting) $\approx 0.21\text{ kg/kWh}$) would underestimate Indian household carbon emissions by 40% to 70%.

---

### 1.2 Daily Tree Carbon Sequestration: 0.0596 kg CO₂ / day
* **Official Source:** [United States Environmental Protection Agency (US EPA) Greenhouse Gases Equivalencies Calculator](https://www.epa.gov/energy/greenhouse-gases-equivalencies-calculator-calculations-and-references) and [IPCC Guidelines for National Greenhouse Gas Inventories (LULUCF)](https://www.ipcc-nggip.iges.or.jp/public/gpglulucf/gpglulucf.html).
* **Calculation:**
  $$\text{Annual Carbon Sequestered per Urban Tree} \approx 48 \text{ lbs} \approx 21.77 \text{ kg CO}_2\text{/year}$$
  $$\text{Daily Absorption Rate} = \frac{21.77 \text{ kg CO}_2\text{/year}}{365.25 \text{ days}} \approx 0.0596 \text{ kg CO}_2\text{/day}$$
* **Why Used:** Weight figures (such as $4.5\text{ kg CO}_2$) are often abstract to consumers. Translating daily household footprints into "number of trees required for daily absorption" provides an intuitive behavioral nudge for energy conservation.

---

### 1.3 Domestic Electricity Tariff & Telescopic Slabs (UPPCL)
* **Regulatory Authority:** [Uttar Pradesh Electricity Regulatory Commission (UPERC)](https://www.uperc.org/) and [Uttar Pradesh Power Corporation Limited (UPPCL)](https://www.upenergy.in/).
* **Tariff Schedule Reference:** Rate Schedule LMV-1 (Domestic Light, Fan and Power, Urban Consumers).
* **Billing Formulation:** Progressive telescopic slab pricing:
  $$\text{Energy Charges (INR)} = \sum_{k=1}^m \Delta U_k \times R_k$$
  $$\text{Fixed Charges (INR)} = 110.00 \times \max(1.0, \text{Sanctioned Load in kW})$$
  $$\text{Electricity Duty (INR)} = 0.05 \times \text{Energy Charges}$$
  $$\text{Total Monthly Bill} = \text{Energy Charges} + \text{Fixed Charges} + \text{Electricity Duty}$$

  | Consumption Tier | Slab Interval ($\Delta U_k$) | Marginal Rate ($R_k$) | Official Schedule |
  | :--- | :---: | :---: | :--- |
  | Tier 1 | First 100 kWh ($0 - 100$) | ₹3.35 / unit | [UPERC Tariff Order LMV-1](https://www.uperc.org/) |
  | Tier 2 | Next 50 kWh ($101 - 150$) | ₹3.85 / unit | [UPERC Tariff Order LMV-1](https://www.uperc.org/) |
  | Tier 3 | Next 150 kWh ($151 - 300$) | ₹5.00 / unit | [UPERC Tariff Order LMV-1](https://www.uperc.org/) |
  | Tier 4 | Above 300 kWh ($> 300$) | ₹6.50 / unit | [UPERC Tariff Order LMV-1](https://www.uperc.org/) |

* **Why Used:** Domestic tariffs in India are strictly progressive. Calculating utility costs using a flat-rate approximation causes pricing errors exceeding 35% for normal households consuming between 150 and 300 units/month.

---

### 1.4 Time-Series Lag & Moving Window Features
* **Academic Reference:** Hyndman, R.J., & Athanasopoulos, G. (2021). [*Forecasting: Principles and Practice* (3rd ed.)](https://otexts.com/fpp3/), OTexts: Melbourne, Australia.
* **Feature Definitions & Rationale:**
  1. **`lag_1` ($y_{t-1}$):** First-order autoregressive term $\text{AR}(1)$, capturing day-to-day behavioral persistence and residual home temperature.
  2. **`lag_7` ($y_{t-7}$):** Weekly seasonal autoregressive term ($S = 7$), capturing human weekend vs. weekday habit cycles.
  3. **`rolling_mean_7` ($\frac{1}{7} \sum_{i=1}^7 y_{t-i}$):** Moving average filter capturing household baseline demand.
     - *Leakage Prevention:* Computed as `daily.shift(1).rolling(7).mean()`. The prediction date $t$ is strictly excluded from feature computation.
  4. **`day_of_week` ($0 = \text{Monday}, 6 = \text{Sunday}$) & `month` ($1 - 12$):** Exogenous calendar drivers capturing seasonal cooling surges (May–July) and winter heating loads (December–January).

---

### 1.5 95% Confidence Interval & Uncertainty Formulation
* **Statistical Reference:** Chatfield, C. (2000). [*Time-Series Forecasting*](https://www.routledge.com/Time-Series-Forecasting/Chatfield/p/book/9781584880639), CRC Press.
* **Formula:**
  $$\hat{y}_t \pm 1.96 \times \text{MAE}_{\text{test}}$$
  $$\text{Lower Bound} = \max\left(0.0, \, \hat{y}_t - 1.96 \cdot \text{MAE}\right)$$
  $$\text{Upper Bound} = \hat{y}_t + 1.96 \cdot \text{MAE}$$
* **Rationale:** Under asymptotic residual normality, $1.96$ standard errors cover the 95% confidence interval. The lower bound is bounded at $0.0\text{ kWh}$ to respect the physical boundary that household electrical consumption is non-negative.

---

### 1.6 Evaluation Metrics
* **Mean Absolute Error (MAE):** $\text{MAE} = \frac{1}{n} \sum_{i=1}^n \left| y_i - \hat{y}_i \right|$
  - *Reference:* [scikit-learn `mean_absolute_error`](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.mean_absolute_error.html). Expressed in natural physical units (kWh); robust to transient outlier spikes.
* **Root Mean Squared Error (RMSE):** $\text{RMSE} = \sqrt{\frac{1}{n} \sum_{i=1}^n \left( y_i - \hat{y}_i \right)^2}$
  - *Reference:* [scikit-learn `mean_squared_error`](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.mean_squared_error.html). Penalizes large forecast misses that cause electrical grid capacity shortages.
* **Coefficient of Determination ($R^2$):** $R^2 = 1 - \frac{\sum (y_i - \hat{y}_i)^2}{\sum (y_i - \bar{y})^2}$
  - *Reference:* [scikit-learn `r2_score`](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.r2_score.html). Quantifies variance explained relative to a horizontal persistence mean.

---

## 2. Software Stack Justification & Official Documentation

| Tool / Technology | Version | Architectural Role | Official Documentation & References | Why Selected Over Alternatives |
| :--- | :---: | :--- | :--- | :--- |
| **Python** | `3.12` | Core Runtime | [python.org Docs](https://docs.python.org/3.12/) | Modern typing syntax, optimized interpreter, long-term support. |
| **Scikit-Learn** | `1.9.1` | Modeling Engine | [scikit-learn.org](https://scikit-learn.org/stable/) | Deterministic, transparent algorithms ([Ridge](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html), [RandomForest](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html), [GradientBoosting](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.GradientBoostingRegressor.html)). Deep neural networks (LSTM/Transformers) require $10^4+$ records and heavily overfit 620 daily data points. |
| **MLflow** | `3.17.0` | Tracking & Registry | [MLflow Documentation](https://mlflow.org/docs/latest/index.html) | Local SQLite tracking, zero-dependency artifact logging, and formal [Model Registry](https://mlflow.org/docs/latest/model-registry.html) with alias tagging (`@champion`). Avoids paid vendor lock-in. |
| **DVC** | `3.67.1` | Data Versioning | [dvc.org Documentation](https://dvc.org/doc) | Git-native data tracking with content-addressable md5 hashes. Decouples 1 GB+ raw datasets from Git history while guaranteeing pipeline reproducibility. |
| **FastAPI** | `0.143.0` | High-Performance Serving | [FastAPI Documentation](https://fastapi.tiangolo.com/) | Async ASGI architecture with sub-millisecond overhead, automatic OpenAPI 3.0 / Swagger documentation, and native dependency injection. Selected over Flask (synchronous) and Django (unnecessary ORM). |
| **Uvicorn** | `0.54.0` | ASGI Production Server | [uvicorn.org](https://www.uvicorn.org/) | Production-ready lightning-fast ASGI worker implementation based on `uvloop` and `httptools`. |
| **Pydantic** | `2.14.0` | Schema & Constraint Validation | [docs.pydantic.dev](https://docs.pydantic.dev/latest/) | Fast C-core data validation. Enforces boundary conditions (`ge=0.0`, `0 <= day <= 6`, `1 <= month <= 12`) preventing malformed inputs from reaching the model. |
| **Pytest & HTTPX** | `8.x` / `0.26+` | Testing Suite | [docs.pytest.org](https://docs.pytest.org/) & [python-httpx.org](https://www.python-httpx.org/) | Fast test execution with `TestClient` allowing full API and model quality gate testing without binding external network sockets. |
| **Docker** | `26.x+` | Containerization | [docs.docker.com](https://docs.docker.com/) | Multi-stage, non-root `python:3.12-slim` image ensuring identical dependencies and zero environment drift across macOS, Linux, and Cloud instances. |
| **GitHub Actions** | `v4/v5` | CI/CD Automation | [GitHub Actions Documentation](https://docs.github.com/en/actions) | Cloud-native CI pipeline executing tests, quality gates, and container builds on every push/PR without separate server maintenance. |

---

## 3. Comprehensive References & External Links Directory

### Dataset & Academic Sources
* **CEEW Smart-Meter Telemetry Dataset:** Harvard Dataverse, DOI: [10.7910/DVN/GOCHJH](https://dataverse.harvard.edu/dataset.xhtml?persistentId=doi:10.7910/DVN/GOCHJH)
* **Council on Energy, Environment and Water (CEEW):** Official Organization Portal: [https://www.ceew.in/](https://www.ceew.in/)
* **Hyndman & Athanasopoulos:** *Forecasting: Principles and Practice* (3rd ed.): [https://otexts.com/fpp3/](https://otexts.com/fpp3/)

### Climate, Energy & Carbon Emission Standards
* **Central Electricity Authority (CEA), India:** [https://cea.nic.in/](https://cea.nic.in/)
* **CEA CO₂ Baseline Database for the Indian Power Sector:** [https://cea.nic.in/cdm-co2-baseline-database/?lang=en](https://cea.nic.in/cdm-co2-baseline-database/?lang=en)
* **Ministry of Power, Government of India:** [https://powermin.gov.in/](https://powermin.gov.in/)
* **US EPA Greenhouse Gas Equivalencies Calculator:** [https://www.epa.gov/energy/greenhouse-gases-equivalencies-calculator-calculations-and-references](https://www.epa.gov/energy/greenhouse-gases-equivalencies-calculator-calculations-and-references)
* **IPCC Good Practice Guidance for LULUCF:** [https://www.ipcc-nggip.iges.or.jp/public/gpglulucf/gpglulucf.html](https://www.ipcc-nggip.iges.or.jp/public/gpglulucf/gpglulucf.html)

### Indian Electricity Tariffs & Government Energy Schemes
* **Uttar Pradesh Electricity Regulatory Commission (UPERC):** [https://www.uperc.org/](https://www.uperc.org/)
* **Uttar Pradesh Power Corporation Limited (UPPCL):** [https://www.upenergy.in/](https://www.upenergy.in/)
* **PM Surya Ghar: Muft Bijli Yojana (Rooftop Solar National Portal):** [https://pmsuryaghar.gov.in/](https://pmsuryaghar.gov.in/)
* **Ministry of New and Renewable Energy (MNRE):** [https://mnre.gov.in/](https://mnre.gov.in/)
* **UJALA Scheme (Unnat Jyoti by Affordable LEDs for All - EESL):** [http://ujala.gov.in/](http://ujala.gov.in/)
* **Energy Efficiency Services Limited (EESL):** [https://eeslindia.org/](https://eeslindia.org/)
* **PM-KUSUM Scheme (Solar Agriculture Feeder Solarization):** [https://pmkusum.mnre.gov.in/](https://pmkusum.mnre.gov.in/)
* **Bureau of Energy Efficiency (BEE) Star-Labeling:** [https://beeindia.gov.in/](https://beeindia.gov.in/)

### Machine Learning & Engineering Frameworks
* **Scikit-Learn Linear Models (Ridge):** [https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html)
* **Scikit-Learn Ensemble Methods (Random Forest):** [https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html)
* **Scikit-Learn Gradient Boosting:** [https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.GradientBoostingRegressor.html](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.GradientBoostingRegressor.html)
* **MLflow Model Registry Guide:** [https://mlflow.org/docs/latest/model-registry.html](https://mlflow.org/docs/latest/model-registry.html)
* **MLflow Tracking System:** [https://mlflow.org/docs/latest/tracking.html](https://mlflow.org/docs/latest/tracking.html)
* **DVC (Data Version Control) Documentation:** [https://dvc.org/doc](https://dvc.org/doc)
* **FastAPI Web Framework:** [https://fastapi.tiangolo.com/](https://fastapi.tiangolo.com/)
* **Pydantic v2 Documentation:** [https://docs.pydantic.dev/latest/](https://docs.pydantic.dev/latest/)
* **Pytest Testing Framework:** [https://docs.pytest.org/](https://docs.pytest.org/)
* **Docker Containerization Guide:** [https://docs.docker.com/](https://docs.docker.com/)
* **Docker Compose Specification:** [https://docs.docker.com/compose/](https://docs.docker.com/compose/)
* **GitHub Actions Workflows:** [https://docs.github.com/en/actions](https://docs.github.com/en/actions)

---

## 4. End-to-End MLOps Pipeline Flowchart

```mermaid
flowchart TD
    subgraph Data_Layer ["1. Data Ingestion & Auditing"]
        A["CEEW Indian Smart-Meter Telemetry<br/>(Harvard Dataverse DOI: 10.7910/DVN/GOCHJH)"]
        B["Data Audit & Selection<br/>src/audit_dataset.py & validate_aggregation.py"]
        A --> B
        B -->|BR28 Selected: 98.7% Complete, 0 Discrepancy| C["Raw Data Cache<br/>data/raw/ (DVC Tracked)"]
    end

    subgraph Pipeline_Layer ["2. Reproducible DVC Pipeline"]
        C --> D["DVC Stage: preprocess<br/>src/preprocess.py"]
        D --> E["bareilly_br28_daily.csv<br/>data/processed/"]
        E --> F["DVC Stage: prepare_features<br/>src/prepare_features.py"]
        F --> G["br28_features.csv<br/>(lag_1, lag_7, rolling_mean_7, day, month)"]
    end

    subgraph Experimentation_Layer ["3. Model Tournament & Experiment Tracking"]
        G --> H["Chronological Split<br/>Train: 620 days (80%) | Test: 156 days (20%)"]
        H --> I["MLflow Experiment Tracking<br/>sqlite:///mlflow.db"]
        I --> J["Model Benchmark Tournament<br/>1. Ridge Regression (Champion)<br/>2. Random Forest<br/>3. Gradient Boosting<br/>4. Mean Baseline"]
    end

    subgraph Quality_Registry_Layer ["4. Model-Risk Quality Gates & MLflow Registry"]
        J --> K{"Automated Quality Gate Checks<br/>- MAE < 1.0 kWh (0.707)<br/>- RMSE < 1.5 kWh (1.371)<br/>- R² > 0.25 (0.304)<br/>- >50% improvement over Baseline (77.6%)"}
        K -->|Passed| L["MLflow Model Registry<br/>'CarbonCalc-Electricity-Forecast'<br/>Stage: Champion | Alias: @champion"]
        K -->|Failed| M["Halt Pipeline / Reject Deployment"]
        L --> N["models/champion_model.joblib<br/>models/model_metadata.json"]
    end

    subgraph CI_CD_Packaging_Layer ["5. CI/CD & Containerization"]
        N --> O["GitHub Actions CI Pipeline<br/>- Code Quality & Syntax<br/>- 28 Automated Pytest Suites<br/>- Quality Gate Compliance Check<br/>- Docker Container Build Verification"]
        O --> P["Production Docker Container<br/>python:3.12-slim | Non-root appuser | Healthcheck"]
    end

    subgraph Serving_Layer ["6. Production Serving & User Interfaces"]
        P --> Q["FastAPI Inference Service<br/>- /api/forecast (Predictions & 95% CI)<br/>- /ready & /health (Liveness Probes)<br/>- /api/billing/calculate-units (Slab Billing)<br/>- /api/model/quality-gates (Compliance)"]
        Q --> R["Interactive Web Dashboard<br/>frontend/ (index.html, styles.css, app.js)"]
        Q --> S["Terminal Telemetry Arena<br/>demo.py (ANSI Live Benchmark)"]
    end
```

---

## 5. Model Risk & Quality Gate Framework

Every candidate model is subjected to the following automated quality checks implemented in `tests/test_model_risk_and_quality.py`:

1. **Statistical Performance Quality Gate:**
   - $\text{MAE} < 1.0\text{ kWh}$ on held-out test data.
   - $\text{RMSE} < 1.5\text{ kWh}$ on held-out test data.
   - $R^2 > 0.25$ on held-out test data.
   - Beats naive persistence baseline by at least $50\%$ error reduction (actual: $77.6\%$).
2. **Physical Boundary Sanity:**
   - Prediction must remain non-negative ($\ge 0.0\text{ kWh}$) under zero historical usage (vacation / vacant premises).
3. **Monotonicity & Trend Sanity:**
   - Increasing the 7-day rolling mean holding all other features constant must monotonically increase forecasted demand.
4. **Stress & Outlier Resilience:**
   - Extreme load inputs ($50\text{ kWh}$, $100\text{ kWh}$) must not produce `NaN`, `Inf`, or unhandled memory exceptions.
5. **Production Latency SLA:**
   - Single prediction CPU latency median $< 10\text{ms}$, 95th percentile $< 20\text{ms}$.
   - Batch 100 predictions latency $< 50\text{ms}$.
6. **Determinism:**
   - Identical feature matrices must produce bitwise identical predictions.
7. **Governance & Registry Verification:**
   - The registered model must hold an active `@champion` alias and explicit schema metadata.

---

## 6. Deployment Options

### Option A: Local Python Service
```bash
python3 run.py
# Serves application at http://localhost:8000
```

### Option B: Docker Container
```bash
docker build -t carboncalc:latest .
docker run -d -p 8000:8000 --name carboncalc-service carboncalc:latest
# Verify: curl http://localhost:8000/ready
```

### Option C: Docker Compose (App + MLflow UI)
```bash
docker compose up -d
# App: http://localhost:8000
# MLflow UI: http://localhost:5000
```
