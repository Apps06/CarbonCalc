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


class RecommendationItem(BaseModel):
    category: str
    title: str
    description: str
    potential_saving_kwh: float
    potential_saving_inr: float
    co2_reduction_kg: float
    impact_level: str


def generate_recommendations(
    forecast_kwh: float,
    lag_1: float,
    rolling_mean_7: float,
    month: int,
    day_of_week: int,
) -> List[RecommendationItem]:
    recs: List[RecommendationItem] = []

    # Season specific: Summer and Monsoon cooling (April to September)
    if month in [4, 5, 6, 7, 8, 9]:
        if forecast_kwh >= 5.5:
            save_kwh = round(min(2.2, forecast_kwh * 0.22), 2)
            recs.append(RecommendationItem(
                category="Cooling",
                title="Optimize AC Thermostat to 24°C",
                description="Raising air conditioner setpoint from 18°C to 24°C cuts compressor run duration by about 6% per degree, saving substantial power without sacrificing comfort.",
                potential_saving_kwh=save_kwh,
                potential_saving_inr=round(save_kwh * AVERAGE_DOMESTIC_TARIFF_INR, 2),
                co2_reduction_kg=round(save_kwh * CEA_GRID_EMISSION_FACTOR, 2),
                impact_level="High Impact",
            ))
        else:
            save_kwh = round(min(1.0, forecast_kwh * 0.18), 2)
            recs.append(RecommendationItem(
                category="Cooling",
                title="Natural Cross Ventilation and Fans",
                description="Keep evaporative cooler pads clean and utilize high efficiency ceiling fans during evening hours to minimize heavy appliance draw.",
                potential_saving_kwh=save_kwh,
                potential_saving_inr=round(save_kwh * AVERAGE_DOMESTIC_TARIFF_INR, 2),
                co2_reduction_kg=round(save_kwh * CEA_GRID_EMISSION_FACTOR, 2),
                impact_level="Medium",
            ))

    # Season specific: Winter water heating (November to February)
    elif month in [11, 12, 1, 2]:
        if forecast_kwh >= 4.0:
            save_kwh = round(min(1.8, forecast_kwh * 0.25), 2)
            recs.append(RecommendationItem(
                category="Heating",
                title="Limit Water Geyser to 15 Minute Cycles",
                description="Water geysers consume 2000W continuously when left on standby. Turning off power after 15 to 20 minutes prevents wasteful repetitive heating.",
                potential_saving_kwh=save_kwh,
                potential_saving_inr=round(save_kwh * AVERAGE_DOMESTIC_TARIFF_INR, 2),
                co2_reduction_kg=round(save_kwh * CEA_GRID_EMISSION_FACTOR, 2),
                impact_level="High Impact",
            ))
        else:
            save_kwh = 0.6
            recs.append(RecommendationItem(
                category="Heating",
                title="Passive Solar Room Warming",
                description="Keep south facing windows unshaded during afternoon hours to naturally warm living areas and reduce evening space heater requirements.",
                potential_saving_kwh=save_kwh,
                potential_saving_inr=round(save_kwh * AVERAGE_DOMESTIC_TARIFF_INR, 2),
                co2_reduction_kg=round(save_kwh * CEA_GRID_EMISSION_FACTOR, 2),
                impact_level="Quick Win",
            ))

    # Spike alert if projected higher than weekly baseline
    if rolling_mean_7 > 0 and forecast_kwh > (rolling_mean_7 * 1.15):
        save_kwh = round((forecast_kwh - rolling_mean_7) * 0.6, 2)
        pct_diff = round(((forecast_kwh / rolling_mean_7) - 1) * 100)
        recs.append(RecommendationItem(
            category="Surge Alert",
            title="Surge Mitigation and Appliance Check",
            description=f"Projected consumption is {pct_diff}% above your 7 day average. Check for unattended appliances, refrigerator door seals, or pump overruns.",
            potential_saving_kwh=save_kwh,
            potential_saving_inr=round(save_kwh * AVERAGE_DOMESTIC_TARIFF_INR, 2),
            co2_reduction_kg=round(save_kwh * CEA_GRID_EMISSION_FACTOR, 2),
            impact_level="High Impact",
        ))

    # Standby phantom power reduction
    save_standby = 0.45
    recs.append(RecommendationItem(
        category="Standby",
        title="Eliminate Idle Standby Power",
        description="Switch off entertainment units, setup boxes, and microwave displays at socket level overnight to eliminate constant 15W to 30W idle drain.",
        potential_saving_kwh=save_standby,
        potential_saving_inr=round(save_standby * AVERAGE_DOMESTIC_TARIFF_INR, 2),
        co2_reduction_kg=round(save_standby * CEA_GRID_EMISSION_FACTOR, 2),
        impact_level="Quick Win",
    ))

    # Weekend load shifting
    if day_of_week in [5, 6] and len(recs) < 3:
        save_kwh = 0.75
        recs.append(RecommendationItem(
            category="Load Shifting",
            title="Stagger Weekend Laundry and Pumping",
            description="Shift heavy motorized tasks like laundry washing and overhead water pumping to midday hours to balance household circuits.",
            potential_saving_kwh=save_kwh,
            potential_saving_inr=round(save_kwh * AVERAGE_DOMESTIC_TARIFF_INR, 2),
            co2_reduction_kg=round(save_kwh * CEA_GRID_EMISSION_FACTOR, 2),
            impact_level="Medium",
        ))

    return recs[:3]


class ForecastResponse(BaseModel):
    forecast_kwh: float
    carbon_emissions_kg: float
    trees_offset_daily: float
    estimated_cost_inr: float
    model_name: str
    confidence_interval: Dict[str, float]
    recommendations: List[RecommendationItem] = []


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

    recommendations = generate_recommendations(
        forecast_kwh=prediction,
        lag_1=req.lag_1,
        rolling_mean_7=req.rolling_mean_7,
        month=req.month,
        day_of_week=req.day_of_week,
    )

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
        recommendations=recommendations,
    )


# Mount frontend assets if directory exists
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
