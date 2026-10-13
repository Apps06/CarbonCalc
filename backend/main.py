import json
from pathlib import Path
from typing import Dict, List, Optional

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# Constants for Carbon & Energy conversions (India CEA grid baseline)
CEA_GRID_EMISSION_FACTOR = 0.716  # kg CO2e per kWh
TREE_DAILY_ABSORPTION_KG = 0.0596  # kg CO2 absorbed per mature tree per day
AVERAGE_DOMESTIC_TARIFF_INR = 6.50  # Average domestic power tariff in UP (INR/kWh)

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "models" / "champion_model.joblib"
METADATA_PATH = BASE_DIR / "models" / "model_metadata.json"
COMPARISON_PATH = BASE_DIR / "reports" / "models" / "model_comparison.csv"
DATA_PATH = BASE_DIR / "data" / "processed" / "br28_features.csv"
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(
    title="CarbonCalc API",
    description="Machine Learning Smart-Meter Electricity & Carbon Footprint Forecasting API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global model cache
champion_model = None
model_metadata: Dict = {}


def load_artifacts():
    global champion_model, model_metadata
    if MODEL_PATH.exists():
        champion_model = joblib.load(MODEL_PATH)
    if METADATA_PATH.exists():
        with open(METADATA_PATH, "r") as f:
            model_metadata = json.load(f)


load_artifacts()


class ForecastRequest(BaseModel):
    lag_1: float = Field(..., ge=0.0, description="Yesterday's electricity consumption (kWh)")
    lag_7: float = Field(..., ge=0.0, description="Same day last week consumption (kWh)")
    rolling_mean_7: float = Field(..., ge=0.0, description="7-day rolling mean consumption (kWh)")
    day_of_week: int = Field(..., ge=0, le=6, description="Day of week (0=Monday, 6=Sunday)")
    month: int = Field(..., ge=1, le=12, description="Month of year (1-12)")


class ForecastResponse(BaseModel):
    forecast_kwh: float
    carbon_emissions_kg: float
    trees_offset_daily: float
    estimated_cost_inr: float
    model_name: str
    confidence_interval: Dict[str, float]


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "CarbonCalc Forecasting API",
        "model_loaded": champion_model is not None,
        "champion_model": model_metadata.get("champion_model", "Unknown"),
    }


@app.get("/api/model/metadata")
def get_model_metadata():
    if not model_metadata:
        load_artifacts()
    if not model_metadata:
        raise HTTPException(status_code=404, detail="Model metadata not found. Run training script first.")
    return model_metadata


@app.get("/api/model/comparison")
def get_model_comparison():
    if not COMPARISON_PATH.exists():
        raise HTTPException(status_code=404, detail="Model comparison report not found.")
    df = pd.read_csv(COMPARISON_PATH)
    return df.to_dict(orient="records")


@app.get("/api/data/samples")
def get_historical_samples(limit: int = 30):
    if not DATA_PATH.exists():
        raise HTTPException(status_code=404, detail="Processed features dataset not found.")
    df = pd.read_csv(DATA_PATH)
    df_tail = df.tail(limit)
    return df_tail.to_dict(orient="records")


@app.post("/api/forecast", response_model=ForecastResponse)
def generate_forecast(req: ForecastRequest):
    global champion_model
    if champion_model is None:
        load_artifacts()
    if champion_model is None:
        raise HTTPException(status_code=500, detail="Champion model is not loaded.")

    features = pd.DataFrame([[
        req.lag_1,
        req.lag_7,
        req.rolling_mean_7,
        req.day_of_week,
        req.month,
    ]], columns=["lag_1", "lag_7", "rolling_mean_7", "day_of_week", "month"])

    prediction = float(champion_model.predict(features)[0])
    prediction = max(0.0, prediction)  # Electricity consumption cannot be negative

    mae = model_metadata.get("metrics", {}).get("mae_kwh", 0.707)
    lower_bound = max(0.0, round(prediction - (1.96 * mae), 3))
    upper_bound = round(prediction + (1.96 * mae), 3)

    carbon_kg = round(prediction * CEA_GRID_EMISSION_FACTOR, 3)
    trees_offset = round(carbon_kg / TREE_DAILY_ABSORPTION_KG, 2)
    cost_inr = round(prediction * AVERAGE_DOMESTIC_TARIFF_INR, 2)

    return ForecastResponse(
        forecast_kwh=round(prediction, 3),
        carbon_emissions_kg=carbon_kg,
        trees_offset_daily=trees_offset,
        estimated_cost_inr=cost_inr,
        model_name=model_metadata.get("champion_model", "Champion Model"),
        confidence_interval={
            "lower_kwh": lower_bound,
            "upper_kwh": upper_bound,
        },
    )


# Mount frontend assets if directory exists
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
