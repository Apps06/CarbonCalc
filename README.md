# CarbonCalc: End-to-End MLOps Platform

[![CI Pipeline](https://github.com/aryawadhwa/MLops-tutorial/actions/workflows/ci.yml/badge.svg)](https://github.com/aryawadhwa/MLops-tutorial/actions/workflows/ci.yml)
[![Python 3.10 | 3.11 | 3.12](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-blue?logo=python)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Docker Containerized](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![MLflow Model Registry](https://img.shields.io/badge/MLflow-Model%20Registry-0194E2?logo=mlflow&logoColor=white)](https://mlflow.org/)
[![DVC Versioning](https://img.shields.io/badge/DVC-Data%20Versioning-945DD6?logo=data-version-control&logoColor=white)](https://dvc.org/)
[![Tests Passed](https://img.shields.io/badge/Tests-50%20Passed-brightgreen)](tests/)
[![License MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

An enterprise-grade, end-to-end MLOps platform for forecasting daily electricity consumption of Indian households using real smart-meter telemetry, and converting predictions into official Central Electricity Authority (CEA) carbon emissions (kg CO2e), telescopic domestic billing tiers, and solar subsidy matchmaking.

---

## Team 6 (RV College of Engineering)

| USN | Member Name | Dedicated Track & Responsibilities |
| :--- | :--- | :--- |
| **1RV24CI023** | **Arya Wadhwa** | **Core Architecture & Serving:** End-to-end pipeline, FastAPI microservice, Docker, 29-test CI/CD suite, KS drift engine. |
| **1RV24CI021** | **Aprameya Muralidhara Yelanduru** | **Remote Cloud Storage & CI:** DagsHub S3 remote storage integration, cloud MLflow tracking sync, CML PR reporting. |
| **1RV24CI024** | **Aryan Hegde** | **Governance, Tuning & Visual Drift:** Google Model Card, Risk Assessment Matrix, candidate model tuning benchmark, Evidently AI dashboard. |
| **1RV24CI022** | **Arnav** | **Documentation & Quality Assurance:** Technical presentation slide deck, viva coordination, citation audit, browser user acceptance testing. |
---

## End-to-End MLOps System Architecture

```mermaid
flowchart TD
    subgraph DataOps["1. Data Ingestion & Versioning"]
        A["Harvard Dataverse CEEW Dataset<br/>(84 Smart Meters, 3-min intervals)"] --> B["Data Auditing & Validation<br/>(Meter BR28 selected: 98.7% completeness)"]
        B --> C["DVC Pipeline & Remote Tracking<br/>(Raw data versioned outside Git)"]
        C --> D["Zero-Lookahead Feature Engineering<br/>(Lag-1, Lag-7, 7d Rolling Mean, Day of Week)"]
    end

    subgraph ModelOps["2. Model Training & Governance"]
        D --> E["Model Training & Cross-Comparison<br/>(Ridge, Random Forest, GBDT, Baseline)"]
        E --> F["MLflow Experiment Tracking<br/>(Parameters, metrics & artifacts logged)"]
        F --> G{"Automated Quality Gates<br/>- Test R² ≥ 0.25<br/>- Test RMSE ≤ 1.50 kWh<br/>- Non-negativity under 0 load<br/>- Latency budget < 10ms"}
        G -- "PASS" --> H["MLflow Model Registry<br/>(Tag: @champion, Versioned Artifacts)"]
        G -- "FAIL" --> H_FAIL["Block Promotion & Alert Pipeline"]
    end

    subgraph ServingOps["3. Serving & Telemetry Monitoring"]
        H --> I["FastAPI High-Performance Microservice<br/>(Sub-10ms Inference, Health & Ready Probes)"]
        I --> J["Docker Containerization<br/>(Non-root user, Multi-stage, docker-compose)"]
        J --> K["Web Dashboard & Telemetry UI<br/>(Interactive forecast & subsidy matchmaking)"]
        I --> L["Kolmogorov-Smirnov Statistical Drift Engine<br/>(Two-sample KS test on incoming telemetry)"]
        I --> M["Evidently AI & Prometheus Telemetry<br/>(Visual drift distribution & latency histograms)"]
    end
```

---

## Curated Open-Source MLOps Technology Stack

We deliberately selected 100% free, production-tested, lightweight open-source tools rather than heavy, costly proprietary platforms:

| MLOps Lifecycle Phase | Selected Tool | Why It Was Chosen Over Alternatives |
| :--- | :--- | :--- |
| **Data Versioning** | **DVC + DagsHub** | Free 10GB S3-compatible remote storage; tracks data stages (dvc.yaml) without paying AWS S3 egress or Git LFS bandwidth charges. |
| **Experiment Tracking** | **MLflow** | 100% open-source Linux Foundation standard. Native Model Registry with versioning and @champion aliases without proprietary vendor lock-in. |
| **Serving & API** | **FastAPI + Uvicorn** | Sub-millisecond response latency, automatic interactive OpenAPI (/docs), and asynchronous throughput outperforming legacy Flask/Django. |
| **Containerization** | **Docker + Compose** | Multi-stage, non-root isolated containerization ensuring 100% identical execution across MacOS (ARM64) and Linux/Windows (x86_64). |
| **Statistical Drift** | **SciPy (KS-Test)** | Sub-2ms execution time per request directly inside the API gateway for real-time drift rejection. |
| **Visual Monitoring** | **Evidently AI** | Rich, interactive HTML dashboard generation for stakeholder audits, regression tests, and distribution shift visualization. |
| **Model Governance** | **Skops + Pandera** | Pickle-free `.skops` safe serialization audit, machine-generated Model Cards (`skops.card`), and strict feature schema contracts (`pandera`). |
| **Production Telemetry**| **OpenTelemetry + Prometheus + Grafana** | Low-cardinality `/metrics` scraping, HTTP throughput, latency histograms, and live Grafana monitoring dashboards. |
| **Database & Rollout** | **PostgreSQL + Blue-Green Verification** | Durable prediction/actuals logging, Postgres-backed MLflow tracking, and smoke-verified candidate activation. |
| **Automation & CI/CD** | **GitHub Actions + CML**| Free cloud runners with automated test execution on every push, plus automated markdown metrics posted to PR comments. |

---

## Dataset and Model Benchmarking

We utilize the CEEW (Council on Energy, Environment and Water) smart-meter dataset from Uttar Pradesh, India, hosted on Harvard Dataverse:  
**DOI:** [10.7910/DVN/GOCHJH](https://dataverse.harvard.edu/dataset.xhtml?persistentId=doi:10.7910/DVN/GOCHJH)

### Why Meter BR28?
After auditing all 84 meters for missing timestamps and corrupted readings, **BR28** showed **98.7% completeness** (827 out of 838 days) with **0.0 kWh re-aggregation discrepancy** between raw 3-minute readings and daily totals.

### Chronological Model Tournament (80/20 No-Lookahead Split):

| Model | Test MAE (kWh) | Test RMSE (kWh) | Test R² | Inference Latency | Decision |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Ridge Regression (Champion)** | **0.707** | **1.371** | **0.304** | **< 1 ms** | **Promoted to @champion** |
| Random Forest Regressor | 0.815 | 1.399 | 0.275 | 18 ms | Overfits training window |
| Gradient Boosting Regressor | 0.820 | 1.417 | 0.256 | 4 ms | Sub-optimal generalization |
| Mean Baseline | 3.153 | 3.415 | -3.323 | < 1 ms | Fails quality gate |

*Ridge won because consumption exhibits strong linear autocorrelation with the 7-day rolling baseline and 1-day lag. Under small-sample constraints, regularized linear regression avoids tree-ensemble variance.*

---

## Quickstart for Evaluators

### 1. Run the Full Application (Local)
```bash
# Clone and enter repo
git clone https://github.com/aryawadhwa/MLops-tutorial.git
cd MLops-tutorial

# Setup environment & install dependencies
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# Launch FastAPI backend & Web Dashboard
make run
# Dashboard: http://localhost:8000
# OpenAPI Docs: http://localhost:8000/docs
```

### 2. Run with Docker Container
```bash
# Build and start containerized microservice
make docker-build
make docker-run
# or launch App + MLflow UI together:
docker compose up -d
```

### 3. Run Verification, Drift & Phase 3 Governance
```bash
# Execute all 50 unit, integration, model-risk, governance, and telemetry tests:
make test

# Verify automated model quality gates:
make quality-check

# Run Pandera, Skops & Evidently governance audit:
make governance

# Run Kolmogorov-Smirnov statistical data drift check:
make drift-check

# Run Phase 3 Drift & Degradation experiment benchmark:
make drift-experiment

# Execute Phase 3 automated retraining trigger:
make retrain

# Launch terminal model tournament showcase:
make demo
```

---

## Technical Documentation Index

- [**docs/PHASE_2_PRODUCTIONIZATION_AND_DEPLOYMENT.md**](docs/PHASE_2_PRODUCTIONIZATION_AND_DEPLOYMENT.md): Master Phase 2 technical defense report, architecture decisions, discoveries, and deliverables.
- [**docs/MODEL_CARD.md**](docs/MODEL_CARD.md): Model Card for Ridge Champion model, inputs, monitoring/retraining policy, and governance controls.
- [**reports/governance/skops_model_card.md**](reports/governance/skops_model_card.md): Machine-verified Model Card auto-generated by `skops.card` (`src/governance_audit.py`).
- [**docs/RISK_ASSESSMENT.md**](docs/RISK_ASSESSMENT.md): Operational Model-Risk & AI Safety Matrix (6 failure modes, clamp safeguards, drift triggers).
- [**docs/DEPLOYMENT_GUIDE.md**](docs/DEPLOYMENT_GUIDE.md): Complete cloud deployment guide (Render, Hugging Face, ngrok, and local Wi-Fi).
- [**docs/FORMULAS_AND_REFERENCES.md**](docs/FORMULAS_AND_REFERENCES.md): Mathematical derivations (Ridge L2 shrinkage, KS test, CEA grid factors, FSI tree offset, UPERC and KERC statutory tariffs).
- [**docs/dataset_card.md**](docs/dataset_card.md): Comprehensive dataset card, sensor sampling methodology, and license terms.

---

## License

MIT License. Dataset distributed under Harvard Dataverse open-data terms (CEEW).