# CarbonCalc: Smart-Meter Energy & Carbon MLOps Platform

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-1.0%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![MLflow](https://img.shields.io/badge/MLflow-Tracking-0194E2.svg)](https://mlflow.org/)
[![DVC](https://img.shields.io/badge/DVC-Data_Versioning-945DD6.svg)](https://dvc.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

An end-to-end, reproducible MLOps platform for household electricity consumption and carbon footprint forecasting based on longitudinal Indian smart-meter time-series data.

---

## 1. Executive Summary & Problem Statement

Residential electricity consumption is responsible for a significant share of carbon emissions in emerging economies. In India, where thermal power generation accounts for the bulk of base-load electricity, understanding and predicting household power demands is a prerequisite for demand-side energy conservation and decarbonization.

**The Challenge:**
1. Traditional energy tracking relies on monthly retrospective billing, which prevents households from taking timely, proactive energy conservation actions.
2. Most published academic benchmarks rely on synthetic data or Western datasets (e.g., UK/US households) whose consumption habits, climate profiles, and appliance penetration drastically diverge from Indian domestic realities.
3. Machine learning solutions frequently lack reproducible engineering pipelines, version-controlled datasets, and interactive deployment interfaces.

**The CarbonCalc Solution:**
CarbonCalc bridges this gap by operationalizing the **Council on Energy, Environment and Water (CEEW)** smart-meter dataset from Uttar Pradesh, India. We deliver:
- A version-controlled data pipeline tracking raw 3-minute interval meter telemetry and daily aggregated profiles.
- Chronologically partitioned time-series forecasting benchmarks evaluated across four distinct model tiers.
- Central Electricity Authority (CEA) grid emission factor translation, converting predicted kilowatt-hours directly into daily kilograms of $\text{CO}_2\text{e}$ and equivalent tree offset requirements.
- A live FastAPI inference service and an interactive, glassmorphic single-page dashboard.

---

## 2. System Architecture

```mermaid
graph TD
    subgraph Data Layer
        A[CEEW Raw 3-min Telemetry] -->|DVC Tracking| B[Daily Aggregated Dataset]
        B -->|Validation 0.0 kWh Diff| C[bareilly_br28_daily.csv]
        C -->|Feature Engineering| D[br28_features.csv]
    end

    subgraph MLOps & Experimentation Layer
        D -->|Chronological Split 80/20| E[Train Set 620d / Test Set 156d]
        E --> F[Mean Baseline]
        E --> G[Ridge Regression]
        E --> H[Random Forest]
        E --> I[Gradient Boosting]
        F & G & H & I -->|Track Metrics & Models| J[(MLflow Tracking Registry)]
        J -->|Automated Selection| K[champion_model.joblib]
    end

    subgraph Application & Presentation Layer
        K --> L[FastAPI Backend /api/forecast]
        L --> M[CEA Carbon Conversion Engine]
        L --> N[Single-Page Glassmorphic UI]
        M --> N
    end
```

---

## 3. Dataset Provenance & Selection Rationale

We utilize the *What Smart Meters Can Tell Us: Insights on Electricity Supply and Use in Mathura and Bareilly Households* dataset published by the Council on Energy, Environment and Water (CEEW).

- **Data Source:** [Harvard Dataverse (doi:10.7910/DVN/GOCHJH)](https://dataverse.harvard.edu/dataset.xhtml?persistentId=doi:10.7910/DVN/GOCHJH)
- **Geographic Scope:** Bareilly and Mathura, Uttar Pradesh, India.
- **Raw Frequency:** 3-minute intervals (instantaneous voltage, current, active power).
- **Temporal Span:** July 17, 2019 to October 31, 2021 (838 calendar days).

### Why Bareilly Meter BR28?
Across the 46 monitored meters in Bareilly and 38 in Mathura, Meter **BR28** was selected after an exhaustive data audit:
1. **Highest Continuous Coverage:** 827 observed days out of 838 expected calendar days (**98.69% completeness**).
2. **Zero False-Zero Days:** Zero recorded false-zero readings during its active tenure, ensuring genuine household activity.
3. **Verified Mathematical Aggregation:** In `src/validate_aggregation.py`, independent summation of raw 3-minute readings against published daily aggregates yielded **0.0 kWh mean and maximum discrepancy**.

---

## 4. Feature Engineering & Modeling

To forecast consumption on date $t$ without future data leakage, all features are constructed strictly using observations prior to $t$:

| Feature | Type | Definition & Justification |
| :--- | :--- | :--- |
| `lag_1` | Autoregressive | Consumption on previous day ($t-1$). Captures immediate autoregressive momentum. |
| `lag_7` | Seasonal Lag | Consumption on the same day in the previous week ($t-7$). Captures weekly recurring patterns. |
| `rolling_mean_7` | Moving Average | 7-day trailing average ending on $t-1$. Dampens single-day volatility. |
| `day_of_week` | Calendar | Integer (0=Monday to 6=Sunday). Accounts for weekend vs. weekday energy routines. |
| `month` | Seasonal | Integer (1–12). Captures seasonal shifts (e.g., summer cooling vs. winter baselines). |

### Chronological Train / Test Split
Random train/test splits cause severe lookahead leakage in time-series data. We enforce a strict **80/20 chronological partition**:
- **Training Period:** July 24, 2019 to May 28, 2021 (620 days)
- **Testing Period:** May 29, 2021 to October 31, 2021 (156 unseen days)

---

## 5. Model Benchmark & Experimental Results

Experiments are tracked under MLflow experiment `CarbonCalc-BR28-Forecasting`. Evaluated across four distinct academic tiers:

| Model | MAE (kWh) | RMSE (kWh) | $R^2$ Score | Role / Purpose | Status |
| :--- | :---: | :---: | :---: | :--- | :---: |
| **Ridge Regression** | **0.707** | **1.371** | **0.304** | Parametric Linear Benchmark | **Champion Model** |
| **Random Forest** | 0.815 | 1.399 | 0.275 | Non-linear Bagging Ensemble | Logged |
| **Gradient Boosting** | 0.820 | 1.417 | 0.256 | Sequential Boosting Ensemble | Logged |
| **Mean Baseline** | 3.153 | 3.415 | -3.323 | Heuristic Naive Baseline | Reference |

### Academic Findings
- **Ridge Regression** achieves the best generalization on this dataset, outperforming the Mean Baseline by **77.6% (reducing MAE from 3.153 kWh to 0.707 kWh)**.
- While tree ensembles (Random Forest & Gradient Boosting) model non-linear boundaries well, the domestic load profile on Meter BR28 exhibits strong linear dependence on recent rolling trends (`rolling_mean_7` and `lag_1`), where Ridge with L2 regularization avoids tree overfitting.

---

## 6. Environmental Translation Methodology

Electricity consumption is converted into carbon and economic metrics using validated standards:

$$\text{Carbon Emissions } (\text{kg CO}_2\text{e}) = \text{Electricity } (\text{kWh}) \times 0.716$$

- **Grid Emission Factor:** $0.716\text{ kg CO}_2/\text{kWh}$, based on the **Central Electricity Authority (CEA) of India Baseline Carbon Dioxide Emission Database**.
- **Tree Offset Equivalent:** A mature tree absorbs approximately $21.77\text{ kg CO}_2/\text{year} \approx 0.0596\text{ kg CO}_2/\text{day}$.
$$\text{Tree-Days Required} = \frac{\text{Carbon Emissions } (\text{kg CO}_2\text{e})}{0.0596}$$
- **Domestic Tariff:** Estimated at ₹6.50 / kWh based on prevailing domestic slab rates in Uttar Pradesh.

---

## 7. Quickstart & Installation

### Prerequisites
- Python 3.10+
- `pip` package manager

### 1. Clone & Set Up Environment
```bash
git clone https://github.com/aryawadhwa/MLops-tutorial.git
cd MLops-tutorial
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Launch the Application (One Command)
```bash
python3 run.py
```
- **Web Dashboard:** [http://localhost:8000](http://localhost:8000)
- **Interactive Swagger API Docs:** [http://localhost:8000/docs](http://localhost:8000/docs)

### 3. Run Automated Tests
```bash
python3 -m pytest tests/ -v
```

### 4. Inspect MLflow Experiment Tracking
```bash
mlflow ui --backend-store-uri sqlite:///mlflow.db
```
Navigate to [http://localhost:5000](http://localhost:5000) to inspect all hyperparameter logs, metric runs, and model artifacts.

---

## 8. Repository Layout

```text
MLops-tutorial/
├── backend/
│   └── main.py                     # FastAPI REST API & model serving engine
├── data/
│   ├── raw/                        # Source datasets (DVC-tracked)
│   └── processed/                  # Cleaned daily totals & engineered features
├── docs/
│   ├── dataset_card.md             # In-depth dataset documentation
│   └── presentation_guide.md       # 5-minute walkthrough & faculty Q&A cheat sheet
├── frontend/
│   ├── index.html                  # Single-page glassmorphic UI
│   ├── styles.css                  # Custom responsive CSS design system
│   └── app.js                      # Chart.js visualization & API client
├── models/
│   ├── champion_model.joblib       # Serialized production model
│   └── model_metadata.json         # Model telemetry and feature schema
├── reports/
│   ├── eda/                        # Visualizations from exploratory data analysis
│   └── models/
│       └── model_comparison.csv    # Evaluated model benchmark results
├── src/
│   ├── audit_dataset.py            # Initial dataset scanning
│   ├── check_meter_coverage.py     # Completeness audit across meters
│   ├── eda.py                      # Exploratory data analysis script
│   ├── inspect_data.py             # File inspection utility
│   ├── prepare_features.py         # Time-series feature engineering pipeline
│   ├── preprocess.py               # Raw telemetry cleaning & daily aggregation
│   ├── train_models.py             # MLflow training & champion export
│   └── validate_aggregation.py     # 3-minute vs daily sum validation
├── tests/
│   ├── test_api.py                 # FastAPI route & schema unit tests
│   └── test_model.py               # Champion model prediction & loading tests
├── run.py                          # 1-command application launcher
├── requirements.txt                # Production Python dependencies
└── README.md                       # Canonical documentation
```

---

## 9. Academic License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details. Dataset is distributed under the terms of the Harvard Dataverse CEEW repository.