# India Food Emissions Pipeline

## Objective
Analyze and predict historical food-product emissions intensity in India using FAOSTAT data.

## Dataset
- Source: FAOSTAT Emissions Intensities dataset.
- Geography: India.
- Period: 1961–2023, depending on the food product.
- Products: 13 food products.
- Target: Emissions intensity (`kg CO2eq/kg`).
- Additional feature: Production quantity.

The dataset contains estimated historical values, not necessarily direct measurements.

## Pipeline
1. `src/preprocess_food.py` — filters Indian records, cleans the data, and combines emissions intensity with production quantity by food product and year.
2. `src/train_food_models.py` — trains and compares a mean baseline, Random Forest, and Gradient Boosting model; logs experiments using MLflow.
3. `src/evaluate_food_model.py` — evaluates Random Forest against mean and persistence baselines separately for each food product.

## Evaluation
The initial evaluation found that Random Forest outperformed both baselines on 3 of 13 food products.

The persistence baseline predicts the last observed training value. It performed better than Random Forest on most products.

## Limitations
- FAOSTAT values are estimates.
- Test periods and sample sizes vary across food products.
- Some products have limited historical records.
- Production quantity must be available or separately forecast for future predictions.
- Results are preliminary and do not establish production-ready forecasting accuracy.

## Outputs
- `data/processed/india_food_emissions_cleaned.csv`
- `reports/food/model_comparison.csv`
- `reports/food/evaluation_by_food.csv`

## Reproducibility
Run these commands from the repository root:

```bash
python src/preprocess_food.py
python src/train_food_models.py
python src/evaluate_food_model.py
```

The raw FAOSTAT CSV is stored locally in `data/raw/` and is excluded by the repository's existing Git ignore rule. Obtain the same source dataset to reproduce the pipeline.
