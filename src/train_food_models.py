
from pathlib import Path

import pandas as pd
import mlflow
import mlflow.sklearn

from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer


ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT_DIR / "data" / "processed" / "india_food_emissions_cleaned.csv"
REPORT_DIR = ROOT_DIR / "reports" / "food"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(DATA_PATH).sort_values("Year")

# Use time-ordered testing: last 20% of years for evaluation.
cutoff_year = sorted(df["Year"].unique())[int(len(df["Year"].unique()) * 0.8)]

train = df[df["Year"] < cutoff_year].copy()
test = df[df["Year"] >= cutoff_year].copy()

features = ["Item", "Year", "production_quantity"]
target = "emissions_intensity"

X_train, y_train = train[features], train[target]
X_test, y_test = test[features], test[target]

preprocessor = ColumnTransformer(
    transformers=[
        ("food", OneHotEncoder(handle_unknown="ignore"), ["Item"]),
        ("numeric", "passthrough", ["Year", "production_quantity"]),
    ]
)

models = {
    "DummyBaseline": DummyRegressor(strategy="mean"),
    "RandomForest": make_pipeline(
        preprocessor,
        RandomForestRegressor(n_estimators=200, random_state=42),
    ),
    "GradientBoosting": make_pipeline(
        preprocessor,
        GradientBoostingRegressor(random_state=42),
    ),
}

mlflow.set_tracking_uri("sqlite:///mlflow.db")
mlflow.set_experiment("CarbonCalc-Food-Emissions")

results = []

for name, model in models.items():
    with mlflow.start_run(run_name=name):
        model.fit(X_train, y_train)
        predictions = model.predict(X_test)

        mae = mean_absolute_error(y_test, predictions)
        rmse = mean_squared_error(y_test, predictions) ** 0.5

        mlflow.log_param("model", name)
        mlflow.log_param("cutoff_year", cutoff_year)
        mlflow.log_param("features", ", ".join(features))
        mlflow.log_metric("MAE", mae)
        mlflow.log_metric("RMSE", rmse)

        if name != "DummyBaseline":
            mlflow.sklearn.log_model(
                model,
                name="model",
                skops_trusted_types=[
                    "sklearn.compose._column_transformer._RemainderColsList",
                    "sklearn.tree._tree.Tree",
                ],
            )

        results.append({
            "model": name,
            "cutoff_year": cutoff_year,
            "train_rows": len(train),
            "test_rows": len(test),
            "MAE": mae,
            "RMSE": rmse,
        })

results_df = pd.DataFrame(results).sort_values("MAE")
results_df.to_csv(REPORT_DIR / "model_comparison.csv", index=False)

print(f"Training rows: {len(train)}")
print(f"Testing rows: {len(test)}")
print(f"Test starts in year: {cutoff_year}")
print("\nModel comparison:")
print(results_df.to_string(index=False))
print(f"\nResults saved to: {REPORT_DIR / 'model_comparison.csv'}")
