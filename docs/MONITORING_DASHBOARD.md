# Performance Dashboard & Governance Implementation

The Monitoring dialog in the CarbonCalc frontend contains the performance dashboard and model-card views. It reuses the existing platform styles and colour variables.

## Performance dashboard

- Champion model, registry version, MAE, RMSE, R², quality-gate status, inference request counts, latency percentiles and error rate.
- Recent prediction trend from `logs/prediction_audit.jsonl`.
- Historical API activity snapshots from `reports/monitoring/monitoring_history.jsonl`.
- Actual-versus-predicted series from the chronological held-out evaluation file `reports/evaluation/test_predictions.csv`. This is validation history, not live ground truth.
- KS input-drift statistics, degradation scenarios, retraining trigger history and champion/candidate model comparisons.
- Inference log filtering for all events, predictions and errors.

## Governance & model card

The in-platform model card presents the model identity and intended use, dataset source and split, five input-feature definitions, target variable, limitations and risks, safeguards, quality-gate evaluation and the documented v1–v4 promotion history. The fuller written model card remains at `docs/MODEL_CARD.md`; dataset provenance and feature engineering are also documented in `docs/dataset_card.md`.

## Data endpoints

- `GET /api/monitoring/stats`
- `GET /api/monitoring/history`
- `GET /api/monitoring/logs`
- `GET /api/model/drift`
- `GET /api/model/degradation-benchmark`
- `GET /api/model/comparison`
- `GET /api/model/metadata`
- `GET /api/monitoring/evaluation-trend` (new; reads saved held-out predictions)

The dashboard distinguishes live inference telemetry from the static held-out evaluation set. Metrics are not fabricated when data is absent; chart panels show an empty-data message instead.
