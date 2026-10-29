# CarbonCalc

An MLOps project for forecasting daily electricity consumption of Indian households using real smart-meter data, and converting those forecasts into estimated carbon emissions.

Built as part of an academic MLOps course. The goal was to go end-to-end: data versioning, model experimentation tracking, a REST API, and a browser-based dashboard, all reproducible from a single clone.

## What It Does

Given a household's recent consumption history, CarbonCalc predicts tomorrow's electricity usage (in kWh) and shows the corresponding CO₂ footprint using India's Central Electricity Authority grid emission factor.

The pipeline covers:
- Raw smart-meter data to daily aggregates (DVC-versioned)
- Feature engineering for time-series forecasting
- Four models benchmarked under MLflow: a naive baseline, Ridge regression, Random Forest, and Gradient Boosting
- Best-performing model served through a FastAPI backend
- A single-page dashboard to run forecasts interactively

## Dataset

We use the CEEW (Council on Energy, Environment and Water) smart-meter dataset from Uttar Pradesh, India, hosted on Harvard Dataverse.
**DOI:** [10.7910/DVN/GOCHJH](https://dataverse.harvard.edu/dataset.xhtml?persistentId=doi:10.7910/DVN/GOCHJH)

The dataset covers 46 meters in Bareilly and 38 in Mathura, recording voltage, current, and active power at 3-minute intervals from 2019 to 2021.

**Why Meter BR28?**
After auditing all meters for coverage gaps and bad readings, BR28 had the highest completeness (827 out of 838 days, ~98.7%) and no false-zero days. We also cross-checked the published daily totals against a re-aggregation from raw 3-minute readings and got 0.0 kWh discrepancy. It was the cleanest meter in the dataset.

## Models

All models are trained on an 80/20 chronological split to avoid lookahead leakage, no random shuffling. The first 620 days are training, the last 156 days are held out as test.

| Model | MAE (kWh) | RMSE (kWh) | R² |
|---|---|---|---|
| Ridge Regression | 0.707 | 1.371 | 0.304 |
| Random Forest | 0.815 | 1.399 | 0.275 |
| Gradient Boosting | 0.820 | 1.417 | 0.256 |
| Mean Baseline | 3.153 | 3.415 | -3.323 |

Ridge won. On this particular meter, consumption is strongly driven by the 7-day rolling average and the previous day's reading, so regularised linear regression generalises better than the tree ensembles, which slightly overfit the training window.

Experiments are logged to MLflow (`sqlite:///mlflow.db`, experiment: `CarbonCalc-BR28-Forecasting`).

## Carbon Translation and Awareness

Predicted kWh is converted to kg CO₂e using the official Central Electricity Authority (CEA) grid emission factor: [**0.716 kg CO₂/kWh**](https://cea.nic.in/cdm-co2-baseline-database/?lang=en).

The platform also provides:
* Tree offset equivalents: ~21.77 kg CO₂/year or 0.0596 kg/day per tree ([US EPA Greenhouse Gas Equivalencies Reference](https://www.epa.gov/energy/greenhouse-gases-equivalencies-calculator-calculations-and-references))
* Estimated domestic electricity billing calculated via telescopic slab rates under [UPERC Rate Schedule LMV-1](https://www.uperc.org/) (average domestic baseline ₹6.50/kWh)
* Tailored government subsidy matchmaking for [PM Surya Ghar: Muft Bijli Yojana](https://pmsuryaghar.gov.in/) and [UJALA Scheme](http://ujala.gov.in/)
* Comprehensive academic citations, mathematical derivations, and software stack rationales are documented in [docs/FORMULAS_AND_REFERENCES.md](docs/FORMULAS_AND_REFERENCES.md).

## Project Layout

```
backend/
    main.py             # FastAPI app, forecast endpoint, static serving
data/
    raw/                # Source files (DVC-tracked)
    processed/          # Cleaned daily totals and feature matrix
docs/
    dataset_card.md             # Dataset notes and preprocessing decisions
    FORMULAS_AND_REFERENCES.md  # Academic citations, formulas, and software justifications
frontend/
    index.html
    styles.css
    app.js
models/
    champion_model.joblib
    model_metadata.json
reports/
    models/
        model_comparison.csv
src/
    audit_dataset.py
    check_meter_coverage.py
    eda.py
    models_showcase.py
    prepare_features.py
    preprocess.py
    train_models.py
    validate_aggregation.py
tests/
    test_api.py
    test_model.py
    test_model_risk_and_quality.py
Dockerfile
docker-compose.yml
run.py
requirements.txt
```

## Running It

### Local Environment
```bash
git clone https://github.com/aryawadhwa/MLops-tutorial.git
cd MLops-tutorial
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

Start the app:
```bash
python3 run.py
# or: make run
```
Opens at `http://localhost:8000`. If no trained model exists yet, it runs training first.

### Docker Containerization
```bash
# Build and run with Docker
make docker-build
make docker-run
# or with docker-compose (App + MLflow UI):
docker compose up -d
```

### Model Quality Gates & Testing
```bash
# Run all 28 unit, integration, and model-risk tests:
make test

# Verify Model Quality Gates:
make quality-check
```

### MLflow Model Registry & Tracking
```bash
mlflow ui --backend-store-uri sqlite:///mlflow.db
```
Then go to `http://localhost:5000` to inspect experiment runs, metrics, and registered models (`CarbonCalc-Electricity-Forecast` with alias `@champion`).

### Re-train from scratch:
```bash
make train
```

## License

MIT. Dataset distributed under Harvard Dataverse open-data terms (CEEW).