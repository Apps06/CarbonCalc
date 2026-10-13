import json
from pathlib import Path
import joblib
import pandas as pd


def test_champion_model_exists_and_loads():
    model_path = Path("models/champion_model.joblib")
    assert model_path.exists(), "Champion model file does not exist."
    model = joblib.load(model_path)
    assert hasattr(model, "predict"), "Loaded model does not have a predict method."


def test_champion_model_prediction():
    model_path = Path("models/champion_model.joblib")
    model = joblib.load(model_path)

    # Sample input: lag_1=10.0, lag_7=11.0, rolling_mean_7=10.5, day_of_week=2, month=7
    sample_features = pd.DataFrame(
        [[10.0, 11.0, 10.5, 2, 7]],
        columns=["lag_1", "lag_7", "rolling_mean_7", "day_of_week", "month"],
    )
    prediction = model.predict(sample_features)

    assert len(prediction) == 1
    assert isinstance(float(prediction[0]), float)
    assert prediction[0] > 0, "Forecasted electricity consumption must be positive."


def test_model_metadata_structure():
    metadata_path = Path("models/model_metadata.json")
    assert metadata_path.exists(), "Model metadata JSON does not exist."
    with open(metadata_path, "r") as f:
        data = json.load(f)

    assert "champion_model" in data
    assert "metrics" in data
    assert "mae_kwh" in data["metrics"]
    assert "rmse_kwh" in data["metrics"]
    assert "r2_score" in data["metrics"]
    assert "feature_columns" in data
    assert len(data["feature_columns"]) == 5
