# CarbonCalc: Team 6 Work Allocation & Implementation Guide

> **Institution:** RV College of Engineering  
> **Course:** Machine Learning Operations (MLOps)  
> **Project Title:** CarbonCalc — End-to-End Smart-Meter Daily Electricity & Carbon Forecasting Platform  
> **Team 6 Members:**
> 1. **Arya Wadhwa (1RV24CI023)** — Lead & Core MLOps Infrastructure Architect
> 2. **Aprameya Muralidhara Yelanduru (1RV24CI021)** — Remote Data & Cloud Registry Engineer
> 3. **Arnav (1RV24CI022)** — Model Telemetry, Observability & Visual Drift Engineer
> 4. **Aryan Hegde (1RV24CI024)** — Model Governance, AI Risk & Candidate Optimization Engineer

---

## 1. Team Responsibility & Evaluation Matrix

To ensure maximum marks in the faculty evaluation, each teammate has a distinct, non-overlapping ownership domain matching the evaluation rubric:

| Teammate | Dedicated Domain | Core Tools & Technologies | Deliverables |
| :--- | :--- | :--- | :--- |
| **Arya Wadhwa** *(Lead)* | Core Architecture & Serving | FastAPI, Docker, MLflow, Scipy, Pytest | End-to-end pipeline, 29-test CI/CD suite, KS drift API, Docker container, presentation guide. |
| **Aprameya M. Y.** | Remote Cloud Storage & CI | DVC, DagsHub S3 Remote, CML | Cloud-hosted DVC remote storage, remote MLflow server sync, automated CML PR comment workflow. |
| **Arnav** | Observability & Telemetry | Evidently AI, Prometheus | Visual HTML drift dashboard (`drift_dashboard.html`), FastAPI `/metrics` instrumentator. |
| **Aryan Hegde** | Governance & Model Tuning | Google Model Card, Optuna/GridSearch | Google-standard `MODEL_CARD.md`, `RISK_ASSESSMENT_MATRIX.md`, candidate model tuning benchmark script. |

---

## 2. Teammate 1: Aprameya Muralidhara Yelanduru
### **Role:** Remote Data Management & Cloud Registry Engineer

### Branch Setup:
```bash
git checkout main
git pull origin main
git checkout -b feature/dagshub-remote-sync
```

### Action Items:
1. **DagsHub Cloud Storage Configuration:**
   - Create a free account at [DagsHub](https://dagshub.com/) and create a repo called `CarbonCalc-MLOps`.
   - Configure DVC to push raw sensor datasets to DagsHub S3 remote:
     ```bash
     dvc remote add origin https://dagshub.com/<username>/CarbonCalc-MLOps.dvc
     dvc remote modify origin --local auth basic
     dvc remote modify origin --local user <dagshub-username>
     dvc remote modify origin --local password <dagshub-token>
     dvc push
     ```
2. **Cloud MLflow Server Integration:**
   - Update `.env.example` with DagsHub MLflow tracking environment variables:
     ```bash
     MLFLOW_TRACKING_URI=https://dagshub.com/<username>/CarbonCalc-MLOps.mlflow
     MLFLOW_TRACKING_USERNAME=<dagshub-username>
     MLFLOW_TRACKING_PASSWORD=<dagshub-token>
     ```
3. **CML (Continuous Machine Learning) Pull Request Automation:**
   - Create `.github/workflows/cml_pr_report.yml` using Iterative.ai CML:
     ```yaml
     name: CML Model Metrics PR Report
     on: [pull_request]
     jobs:
       cml-report:
         runs-on: ubuntu-latest
         steps:
           - uses: actions/checkout@v4
           - uses: actions/setup-python@v5
             with:
               python-version: '3.12'
           - uses: iterative/setup-cml@v2
           - name: Install dependencies & run test
             run: |
               pip install -r requirements.txt
               python src/train_models.py
           - name: Publish CML Report to PR
             env:
               REPO_TOKEN: ${{ secrets.GITHUB_TOKEN }}
             run: |
               echo "### 📊 Model Quality & Validation Report" > report.md
               cat reports/models/model_comparison.csv >> report.md
               cml comment create report.md
     ```

### Verification Command:
```bash
dvc status -r origin
pytest tests/ -v
```

### Viva / Presentation Script:
> *"I owned remote artifact management and CI/CD reporting. To ensure our project is completely reproducible across multiple machines without committing multi-megabyte CSV files into Git, I configured DVC with DagsHub's free S3-compatible remote storage. I also routed MLflow experiment logs to a cloud tracking server and implemented a CML workflow that automatically computes and comments model performance metrics on pull requests."*

---

## 3. Teammate 2: Arnav
### **Role:** Model Telemetry, Observability & Visual Drift Engineer

### Branch Setup:
```bash
git checkout main
git pull origin main
git checkout -b feature/evidently-prometheus-monitoring
```

### Action Items:
1. **Interactive Visual Data Drift Dashboard (`src/generate_evidently_report.py`):**
   - Implement an interactive Evidently AI dashboard comparing baseline features to incoming batches:
     ```python
     # src/generate_evidently_report.py
     import pandas as pd
     from pathlib import Path
     from evidently.report import Report
     from evidently.metric_preset import DataDriftPreset

     def generate_visual_drift_dashboard():
         df = pd.read_csv("data/processed/features_daily.csv")
         split_idx = int(len(df) * 0.8)
         reference_data = df.iloc[:split_idx]
         current_data = df.iloc[split_idx:]
         
         report = Report(metrics=[DataDriftPreset()])
         report.run(reference_data=reference_data, current_data=current_data)
         
         out_path = Path("reports/drift_dashboard.html")
         out_path.parent.mkdir(parents=True, exist_ok=True)
         report.save_html(str(out_path))
         print(f"Visual drift dashboard generated at: {out_path}")

     if __name__ == "__main__":
         generate_visual_drift_dashboard()
     ```
2. **Prometheus Telemetry Endpoint in `backend/main.py`:**
   - Install `prometheus-fastapi-instrumentator`:
     ```bash
     pip install prometheus-fastapi-instrumentator
     ```
   - In `backend/main.py`, instrument the app:
     ```python
     from prometheus_fastapi_instrumentator import Instrumentator
     Instrumentator().instrument(app).expose(app, endpoint="/metrics")
     ```
   - Enables `/metrics` to expose real-time p50, p95, p99 latencies and HTTP throughput.
3. **Makefile Integration:**
   - Add target `make visual-drift` in `Makefile` to trigger report generation.

### Verification Command:
```bash
python3 src/generate_evidently_report.py
open reports/drift_dashboard.html
pytest tests/ -v
```

### Viva / Presentation Script:
> *"I was responsible for model monitoring, observability, and production telemetry. While our microservice runs an internal 2-millisecond Kolmogorov-Smirnov statistical test for real-time inference gating, I built an interactive visual drift dashboard using Evidently AI to allow data scientists to inspect feature distribution shifts visually. Additionally, I added Prometheus instrumentation to our FastAPI server, exposing standard `/metrics` for production SRE monitoring."*

---

## 4. Teammate 3: Aryan Hegde
### **Role:** Model Governance, AI Risk & Candidate Benchmarking Engineer

### Branch Setup:
```bash
git checkout main
git pull origin main
git checkout -b feature/governance-and-benchmarking
```

### Action Items:
1. **Google-Standard Model Card (`docs/MODEL_CARD.md`):**
   - Create a comprehensive Model Card covering:
     - **Model Details:** Ridge Regularized Linear Regression ($\alpha=1.0$).
     - **Intended Use:** Daily household energy forecasting and carbon emission calculation.
     - **Out of Scope:** High-frequency grid load balancing; billing dispute arbitration.
     - **Demographics & Data:** UP CEEW Smart-Meter dataset (Bareilly Meter BR28, 827 days).
     - **Metrics:** MAE ($0.707\text{ kWh}$), RMSE ($1.371\text{ kWh}$), $R^2$ ($0.304$).
     - **Environmental Impact:** Model training compute $< 0.1\text{ kWh}$, carbon footprint $< 0.05\text{ g CO}_2\text{e}$.
2. **Failure Mode Risk Matrix (`docs/RISK_ASSESSMENT_MATRIX.md`):**
   - Document operational failure modes:
     - Missing sensor readings $\to$ Automated imputation via previous 7-day rolling mean.
     - Negative predictions $\to$ Enforced hard lower clamp at $0.0\text{ kWh}$.
     - Seasonal distribution shift $\to$ Kolmogorov-Smirnov drift alert trigger ($\alpha=0.05$).
     - Latency spike $\to$ Guaranteed $<10\text{ms}$ SLA via pre-warmed singleton model in RAM.
3. **Candidate Model Tuning & Parsimony Script (`src/tune_candidates.py`):**
   - Write a script demonstrating grid search for Ridge, Random Forest, and Gradient Boosting.
   - Outputs a summary table proving Occam's Razor: why the simpler linear Ridge model outperforms tree ensembles on small temporal samples.

### Verification Command:
```bash
python3 src/tune_candidates.py
pytest tests/ -v
```

### Viva / Presentation Script:
> *"My focus was Model Governance, AI Safety, and Candidate Model Benchmarking. I authored our Google-standard Model Card and Risk Assessment Matrix, defining explicit intended uses, physical bounds enforcement, and operational mitigations. To defend our architectural choice, I developed our candidate tuning benchmark demonstrating that Ridge Regression achieved superior test generalization with zero lookahead overfitting, sub-millisecond inference, and 100% parameter interpretability."*

---

## 5. Teammate 4: Arya Wadhwa (Lead)
### **Role:** Lead Architect, Core Pipeline & Serving Engineer

### Core Responsibilities:
- Data auditing, validation, and zero-lookahead feature engineering (`preprocess.py`, `prepare_features.py`).
- Model training pipeline with automated Quality Gates and MLflow Model Registry (`train_models.py`).
- 29-test comprehensive test suite covering API routes, physical bounds, latency SLAs, and stress tests.
- High-performance FastAPI serving engine with health, readiness, and drift endpoints (`backend/main.py`).
- Docker containerization (`Dockerfile`, `docker-compose.yml`) and Makefile orchestration.
- Architectural flowcharts, academic citations, and presentation master guide.
