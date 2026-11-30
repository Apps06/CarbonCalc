# CarbonCalc Model Card — Domestic Electricity & Carbon Forecasting

## 1. Model Purpose & Intended Use
- **Task:** Next-day residential electricity consumption forecasting (`kWh/day`) with downstream carbon footprint (`kg CO₂e`, CEA baseline `0.716 kg/kWh`) and domestic tariff estimation (UPERC / BESCOM).
- **Primary Consumers:** CarbonCalc web dashboard (`POST /api/forecast`) and automated monitoring/retraining workflows.
- **Champion Architecture:** Regularized linear model (`Ridge Regression`, `alpha=1.0`) selected via automated multi-model benchmarking against `Mean baseline`, `Random Forest`, and `Gradient Boosting`.

## 2. Dataset & Features
- **Training Source:** CEEW Indian Smart-Meter Telemetry (Meter `BR28`, Bareilly, Uttar Pradesh; Harvard Dataverse DOI `10.7910/DVN/GOCHJH`), augmented with labeled live production readings from PostgreSQL (`prediction_events` where `actual_kwh IS NOT NULL`).
- **Input Features:**
  - `lag_1` (float): Previous day consumption (`kWh`)
  - `lag_7` (float): Same day previous week consumption (`kWh`)
  - `rolling_mean_7` (float): 7-day rolling mean consumption (`kWh`)
  - `day_of_week` (int `0–6`): Day of week
  - `month` (int `1–12`): Month of year
- **Target:** `target_kwh` (next-day consumption in `kWh`).

## 3. Evaluation Metrics & Quality-Gate Thresholds
Every candidate model is evaluated on a chronological holdout split (and live labeled predictions in production) before promotion:
- **Test MAE:** `< 1.0 kWh`
- **Test RMSE:** `< 1.5 kWh`
- **Test R²:** `> 0.25`
- **Baseline Improvement:** `>= 50%` MAE reduction compared to `Mean baseline`

A candidate is promoted to `@champion` (in MLflow Model Registry and PostgreSQL `model_artifacts`) **only** when all four checks pass.

## 4. Production Monitoring & Retraining Policy
- **Drift Detection:** Evidently (`DataDriftPreset`) compares live `prediction_events` against the training baseline and persists reports to PostgreSQL (`drift_reports`) via `GET /api/model/drift/live`.
- **Service Telemetry:** Low-cardinality OpenTelemetry metrics exposed at `GET /metrics` (Prometheus format) for Grafana (`monitoring/grafana/dashboards/carboncalc_dashboard.json`), alongside structured JSON request/inference logs.
- **Automated Retraining (`src/trigger_retraining.py`):**
  - Scheduled via GitHub Actions (`.github/workflows/scheduled_retrain.yml`, daily at `02:00 UTC`).
  - Requires at least `10` labeled predictions (`RETRAIN_MIN_SAMPLES`) with the newest reading within `14` days; insufficient or stale data results in a safe no-op (`NO_OP_INSUFFICIENT_DATA`).
  - Retraining triggers only if live `MAE >= 1.0`, `RMSE >= 1.5`, or `R² <= 0.25` (or `--force`).

## 5. Limitations & Out-of-Scope Uses
- Trained on single-meter domestic telemetry (`BR28`); not calibrated for industrial/commercial loads or net-metered solar generation without retraining.
- Live accuracy monitoring depends on ground-truth `actual_kwh` readings being submitted against `prediction_id` via the UI or `POST /api/predictions/{prediction_id}/actual`.

## 6. Automated Governance & Security Audits (`src/governance_audit.py`)
- **Feature & Split Contract (`Pandera`):** Validates non-null, non-negative bounds (`lag_1`, `lag_7`, `rolling_mean_7`, `target_kwh >= 0.0`), valid calendar indices (`day_of_week` in `[0, 6]`, `month` in `[1, 12]`), and leak-free chronological ordering (`max(train_date) < min(test_date)`).
- **Artifact Security & Machine-Verified Model Card (`Skops`):** Audits the champion model via `skops.io.get_untrusted_types` (must be empty), writes a pickle-free `.skops` artifact (`models/champion_model.skops`), and generates `reports/governance/skops_model_card.md` via `skops.card.Card` with hyperparameters, metrics, and permutation feature importance.
- **Regression & Slice Governance (`Evidently AI` + Slice Scanner):** Executes `Evidently RegressionPreset` (`MAE < 1.0`, `RMSE < 1.5`, `R² > 0.25`), operational slice performance checks (weekday/weekend, seasonal windows, low/moderate/high load terciles), and behavioral safety guardrails (non-negativity clamp, `+5%` lag perturbation stability, `50–100 kWh` surge stability, and `< 10 ms` single-row latency SLA).
- **Operational Access:** Triggered via `make governance` / DVC stage `governance_audit`, served via `GET/POST /api/governance/audit`, `GET /api/governance/model-card`, and `GET /api/governance/evidently-report`, and displayed in the Monitoring UI **Governance & Model Card** tab.
