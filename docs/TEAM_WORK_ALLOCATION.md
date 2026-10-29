# CarbonCalc: Team 6 Work Allocation and Implementation Guide

> **Institution:** RV College of Engineering  
> **Course:** Machine Learning Operations (MLOps)  
> **Project Title:** CarbonCalc: End-to-End Smart-Meter Daily Electricity and Carbon Forecasting Platform  
> **Team 6 Members:**
> 1. **Arya Wadhwa (1RV24CI023)**: Lead and Core MLOps Infrastructure Architect
> 2. **Aprameya Muralidhara Yelanduru (1RV24CI021)**: Remote Cloud Storage and CI Automation Engineer
> 3. **Aryan Hegde (1RV24CI024)**: Model Governance, Candidate Tuning and Visual Monitoring Engineer
> 4. **Arnav (1RV24CI022)**: Documentation, Presentation and Quality Assurance Lead

---

## 1. Team Responsibility and Evaluation Matrix

To ensure maximum marks in the faculty evaluation, each teammate has a distinct, non-overlapping ownership domain matching the evaluation rubric:

| Teammate | Dedicated Domain | Core Tools and Technologies | Deliverables |
| :--- | :--- | :--- | :--- |
| **Arya Wadhwa** (Lead) | Core Architecture and Serving | FastAPI, Docker, MLflow, Scipy, Pytest | End-to-end pipeline, 29-test CI/CD suite, KS drift API, Docker container, presentation guide. |
| **Aprameya M. Y.** | Remote Cloud Storage and CI | DVC, DagsHub S3 Remote, CML | Cloud-hosted DVC remote storage, remote MLflow server sync, automated CML PR comment workflow. |
| **Aryan Hegde** | Governance, Tuning and Visual Drift | Google Model Card, Evidently AI, Optuna | Google Model Card standard, Risk Assessment Matrix, candidate tuning benchmark, Evidently AI dashboard. |
| **Arnav** | Documentation and Quality Assurance | PowerPoint, Markdown, Web UAT | Official presentation slide deck, viva coordination, citation audit, cross-browser user acceptance testing. |

---

## 2. Teammate 1: Aprameya Muralidhara Yelanduru
### Role: Remote Cloud Storage and CI Automation Engineer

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
           - name: Install dependencies and run test
             run: |
               pip install -r requirements.txt
               python src/train_models.py
           - name: Publish CML Report to PR
             env:
               REPO_TOKEN: ${{ secrets.GITHUB_TOKEN }}
             run: |
               echo "### Model Quality and Validation Report" > report.md
               cat reports/models/model_comparison.csv >> report.md
               cml comment create report.md
     ```

### Verification Command:
```bash
dvc status -r origin
pytest tests/ -v
```

### Viva Defense Script:
> "I owned remote artifact management and CI/CD reporting. To ensure our project is completely reproducible across multiple machines without committing multi-megabyte CSV files into Git, I configured DVC with DagsHub's free S3-compatible remote storage. I also routed MLflow experiment logs to a cloud tracking server and implemented a CML workflow that automatically computes and comments model performance metrics on pull requests."

---

## 3. Teammate 2: Aryan Hegde
### Role: Model Governance, Candidate Tuning and Visual Monitoring Engineer

### Branch Setup:
```bash
git checkout main
git pull origin main
git checkout -b feature/governance-tuning-drift
```

### Action Items:
1. **Google-Standard Model Card (`docs/MODEL_CARD.md`):**
   - Create a formal Model Card covering:
     - Model Details: Ridge Regularized Linear Regression (alpha = 1.0).
     - Intended Use: Daily household energy forecasting and carbon emission calculation.
     - Out of Scope: High-frequency grid load balancing; billing dispute arbitration.
     - Demographics and Data: UP CEEW Smart-Meter dataset (Bareilly Meter BR28, 827 days).
     - Metrics: MAE (0.707 kWh), RMSE (1.371 kWh), R² (0.304).
     - Environmental Impact: Model training compute < 0.1 kWh, carbon footprint < 0.05 g CO2e.
2. **Failure Mode Risk Matrix (`docs/RISK_ASSESSMENT_MATRIX.md`):**
   - Document operational failure modes:
     - Missing sensor readings: Automated imputation via previous 7-day rolling mean.
     - Negative predictions: Enforced hard lower clamp at 0.0 kWh.
     - Seasonal distribution shift: Kolmogorov-Smirnov drift alert trigger (alpha = 0.05).
     - Latency spike: Guaranteed < 10ms SLA via pre-warmed singleton model in RAM.
3. **Candidate Model Tuning and Parsimony Script (`src/tune_candidates.py`):**
   - Write a grid search benchmark comparing Ridge, Random Forest, and Gradient Boosting.
   - Outputs a summary table proving Occam's Razor: why the simpler linear Ridge model outperforms tree ensembles on small temporal samples.
4. **Interactive Visual Data Drift Dashboard (`src/generate_evidently_report.py`):**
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

### Verification Command:
```bash
python3 src/tune_candidates.py
python3 src/generate_evidently_report.py
open reports/drift_dashboard.html
pytest tests/ -v
```

### Viva Defense Script:
> "My focus was Model Governance, AI Safety, and Visual Monitoring. I authored our Google-standard Model Card and Risk Assessment Matrix, defining explicit intended uses, physical bounds enforcement, and operational mitigations. I developed our candidate tuning benchmark demonstrating that Ridge Regression achieved superior test generalization with zero lookahead overfitting, and implemented an interactive Evidently AI dashboard for visual data drift auditing."

---

## 4. Teammate 3: Arnav
### Role: Documentation, Presentation and Quality Assurance Lead

### Branch Setup:
```bash
git checkout main
git pull origin main
git checkout -b docs/presentation-and-qa
```

### Action Items:
1. **Academic Presentation Slide Deck (PowerPoint / PDF):**
   - Convert the master script in `docs/EVALUATION_PRESENTATION_GUIDE.md` and `docs/FORMULAS_AND_REFERENCES.md` into a formal 10-slide evaluation presentation deck:
     - Slide 1: Title, Team 6 Members, and Project Scope (CarbonCalc).
     - Slide 2: Problem Statement (Smart-meter telemetry in Uttar Pradesh and Carbon Estimation).
     - Slide 3: Harvard Dataverse Dataset & Meter BR28 Selection Audit (98.7% completeness).
     - Slide 4: Feature Engineering (No lookahead leakage, 7-day rolling mean, lag features).
     - Slide 5: Model Tournament & Why Ridge Won (MAE 0.707, RMSE 1.371, sub-millisecond inference).
     - Slide 6: Automated Quality Gates & 29-Test Pytest Suite.
     - Slide 7: MLflow Model Registry (@champion alias) and DVC Data Versioning.
     - Slide 8: FastAPI Serving Engine and Docker Containerization.
     - Slide 9: Statistical Data Drift Monitoring (Kolmogorov-Smirnov test).
     - Slide 10: Conclusion, Telescopic Tariff Calculation and Government Solar Subsidy Matchmaking.
   - Save the presentation file to `docs/CarbonCalc_Presentation_Team6.pptx` (or PDF).
2. **Academic Citations and Dataset Card Cross-Check:**
   - Audit `docs/dataset_card.md` and `docs/FORMULAS_AND_REFERENCES.md` against official sources:
     - Central Electricity Authority (CEA) India CO2 Baseline Database v19 (0.716 kg CO2/kWh).
     - US EPA Greenhouse Gas Equivalencies (0.0596 kg CO2/day per tree).
     - UPERC Tariff Order LMV-1 domestic telescopic rate schedule.
   - Ensure all DOI links and citations are properly attributed and formatted in IEEE/APA style.
3. **Cross-Platform User Acceptance Testing (UAT):**
   - Execute the web application across different browsers (Chrome, Edge, Safari, Firefox) on both desktop and mobile resolutions.
   - Test every UI interaction:
     - Scenario selection (Summer Peak, Monsoon, Winter).
     - Bill Units Calculator modal (test 50 units, 150 units, 300 units).
     - Solar subsidy matching recommendations.
     - Model tournament arena modal.
   - Compile a short UAT test report verifying zero visual glitches and zero broken links.

### Verification Command:
```bash
# Verify all academic links and documentation files load cleanly:
ls -la docs/
make test
```

### Viva Defense Script:
> "I was responsible for technical documentation, academic rigor, and quality assurance. I prepared our formal evaluation slide deck based on our architectural guides, validated that all mathematical conversions (CEA carbon grid factor, UPERC telescopic tariff slabs, and EPA tree sequestration rates) are strictly aligned with government regulatory orders, and conducted cross-browser user acceptance testing to guarantee that our deployed prototype provides a seamless, bug-free evaluation experience."

---

## 5. Teammate 4: Arya Wadhwa (Lead)
### Role: Lead Architect, Core Pipeline and Serving Engineer

### Core Responsibilities:
- Data auditing, validation, and zero-lookahead feature engineering (`src/preprocess.py`, `src/prepare_features.py`).
- Model training pipeline with automated Quality Gates and MLflow Model Registry (`src/train_models.py`).
- 29-test comprehensive test suite covering API routes, physical bounds, latency SLAs, and stress tests (`tests/`).
- High-performance FastAPI serving engine with health, readiness, and drift endpoints (`backend/main.py`).
- Docker containerization (`Dockerfile`, `docker-compose.yml`) and Makefile orchestration.
- Architectural flowcharts, mathematical derivations, and evaluation guides.
