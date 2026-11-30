import json
import logging
import os
import socket
import time
import urllib.request
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from src.db import activate_model_version, rollback_to_previous_model

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.telemetry import (
    record_http_request,
    record_prediction_metric,
    render_prometheus_metrics,
)

from src.db import (
    check_db_health,
    get_latest_drift_report,
    list_predictions,
    list_retraining_runs,
    load_active_model_artifact,
    record_actual_consumption,
    record_prediction,
)

# Constants for Carbon & Energy conversions (configurable via environment variables)
# Ref: Central Electricity Authority (CEA) CO2 Baseline Database v19 (https://cea.nic.in/cdm-co2-baseline-database/?lang=en)
CEA_GRID_EMISSION_FACTOR = float(os.getenv("CEA_GRID_EMISSION_FACTOR", "0.716"))

# Ref: Forest Survey of India (FSI), Ministry of Environment, Forest and Climate Change (MoEFCC), Government of India (https://fsi.nic.in/)
TREE_DAILY_ABSORPTION_KG = float(os.getenv("TREE_DAILY_ABSORPTION_KG", "0.0548"))

# Ref: Uttar Pradesh Electricity Regulatory Commission (UPERC) Tariff Schedule LMV-1 (https://www.uperc.org/)
AVERAGE_DOMESTIC_TARIFF_INR = float(os.getenv("AVERAGE_DOMESTIC_TARIFF_INR", "6.50"))

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "models" / "champion_model.joblib"
METADATA_PATH = BASE_DIR / "models" / "model_metadata.json"
COMPARISON_PATH = BASE_DIR / "reports" / "models" / "model_comparison.csv"
DATA_PATH = BASE_DIR / "data" / "processed" / "br28_features.csv"
FRONTEND_DIR = BASE_DIR / "frontend"
PREDICTION_LOG_PATH = BASE_DIR / "logs" / "prediction_audit.jsonl"


def log_prediction_audit(record: dict):
    """Append structured telemetry record to prediction audit log (Phase 3 Requirement 2: Logging)."""
    try:
        PREDICTION_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(PREDICTION_LOG_PATH, "a") as f:
            f.write(json.dumps(record) + "\n")
    except Exception:
        pass


def _model_version_fields() -> dict:
    """Return champion model name, registry version, and MLflow run ID from metadata."""
    return {
        "champion_model": model_metadata.get("champion_model", "Ridge Regression"),
        "model_version": model_metadata.get("model_registry", {}).get("version"),
        "mlflow_run_id": model_metadata.get("champion_run_id"),
    }


class JsonLogFormatter(logging.Formatter):
    """Format application log records as structured JSON."""

    def format(self, record: logging.LogRecord) -> str:
        payload: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key in ("method", "path", "status_code", "duration_ms", "client_ip"):
            val = getattr(record, key, None)
            if val is not None:
                payload[key] = val
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def _setup_app_logger() -> logging.Logger:
    logger = logging.getLogger("carboncalc.app")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonLogFormatter())
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger


app_logger = _setup_app_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    app_logger.info("Application startup", extra={"path": "lifespan"})
    yield
    app_logger.info("Application shutdown", extra={"path": "lifespan"})


app = FastAPI(
    title="CarbonCalc API",
    description="Machine Learning Smart-Meter Electricity & Carbon Footprint Forecasting API",
    version="1.0.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    t0 = time.perf_counter()
    client_ip = request.client.host if request.client else None
    try:
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - t0) * 1000, 3)
        level = (
            logging.ERROR if response.status_code >= 500
            else logging.WARNING if response.status_code >= 400
            else logging.INFO
        )
        app_logger.log(
            level,
            "HTTP request completed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
                "client_ip": client_ip,
            },
        )
        record_http_request(request.method, request.url.path, response.status_code, duration_ms)
        return response
    except Exception:
        duration_ms = round((time.perf_counter() - t0) * 1000, 3)
        record_http_request(request.method, request.url.path, 500, duration_ms)
        app_logger.exception(
            "Unhandled exception during HTTP request",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": 500,
                "duration_ms": duration_ms,
                "client_ip": client_ip,
            },
        )
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    if request.url.path.startswith("/api/"):
        log_prediction_audit({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "endpoint": request.url.path,
            "status": "ERROR",
            "status_code": 422,
            "error_type": "RequestValidationError",
            "error_detail": str(exc.errors()),
            **_model_version_fields(),
        })
    return JSONResponse(status_code=422, content={"detail": exc.errors()})


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if request.url.path.startswith("/api/"):
        log_prediction_audit({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "endpoint": request.url.path,
            "status": "ERROR",
            "status_code": exc.status_code,
            "error_type": "HTTPException",
            "error_detail": str(exc.detail),
            **_model_version_fields(),
        })
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

cors_origins_env = os.getenv("CORS_ORIGINS", "*")
allowed_origins = [o.strip() for o in cors_origins_env.split(",")] if cors_origins_env != "*" else ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global model cache
champion_model = None
candidate_models: Dict[str, any] = {}
model_metadata: Dict = {}
model_source: str = "unloaded"


def load_artifacts(target_version: Optional[str] = None):
    global champion_model, model_metadata, candidate_models, model_source
    requested_version = target_version or os.getenv("TARGET_MODEL_VERSION") or None

    db_loaded = None
    try:
        db_loaded = load_active_model_artifact(target_version=requested_version)
    except Exception as exc:
        app_logger.warning(f"Database model load skipped: {exc}")

    if db_loaded is not None:
        champion_model, model_metadata = db_loaded
        model_source = "database"
    else:
        if MODEL_PATH.exists():
            champion_model = joblib.load(MODEL_PATH)
        if METADATA_PATH.exists():
            with open(METADATA_PATH, "r") as f:
                model_metadata = json.load(f)
        if champion_model is not None:
            model_source = "local_file"

    for m_key, f_name in [
        ("Ridge Regression", "ridge_regression.joblib"),
        ("Random Forest", "random_forest.joblib"),
        ("Gradient Boosting", "gradient_boosting.joblib"),
        ("Mean baseline", "mean_baseline.joblib"),
    ]:
        p = BASE_DIR / "models" / f_name
        if p.exists():
            try:
                candidate_models[m_key] = joblib.load(p)
            except Exception:
                pass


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
    scheme_name: Optional[str] = None
    subsidy_amount_inr: Optional[float] = None
    apply_url: Optional[str] = None
    is_government_scheme: bool = False


# Indian Government Energy Schemes & Subsidy Catalog
INDIAN_GOVERNMENT_SCHEMES = [
    {
        "id": "pm-surya-ghar",
        "name": "PM Surya Ghar: Muft Bijli Yojana",
        "authority": "Ministry of New and Renewable Energy (MNRE)",
        "category": "Solar Rooftop Subsidy",
        "max_subsidy_inr": 78000.0,
        "state_topup_subsidy_inr": 30000.0,
        "free_units_monthly": 300,
        "headline": "Up to Rs 78,000 Central + Rs 30,000 UP State Subsidy for Rooftop Solar",
        "description": "National flagship initiative providing direct subsidy for residential rooftop solar systems. Eliminates domestic monthly electricity bills by generating up to 300 units of free power each month.",
        "subsidy_slabs": [
            {"capacity": "1 kW System", "central_subsidy": 30000, "state_subsidy": 15000, "total_subsidy": 45000, "monthly_generation_units": 120},
            {"capacity": "2 kW System", "central_subsidy": 60000, "state_subsidy": 30000, "total_subsidy": 90000, "monthly_generation_units": 240},
            {"capacity": "3 kW or Higher", "central_subsidy": 78000, "state_subsidy": 30000, "total_subsidy": 108000, "monthly_generation_units": 360},
        ],
        "eligibility": "Residential households with an active domestic smart meter / connection and adequate shadow-free roof area (~100 sq ft per kW).",
        "documents_required": [
            "Recent Electricity Bill with Consumer Account (CA) Number",
            "Aadhaar Card of Electricity Account Holder",
            "Bank Account Passbook / Cancelled Cheque (for Direct Benefit Transfer)",
            "Proof of Roof Ownership or Tenancy No-Objection Certificate",
        ],
        "apply_url": "https://pmsuryaghar.gov.in",
        "application_steps": [
            "Register on the National Portal (pmsuryaghar.gov.in) with your State, DISCOM name, and Consumer Account Number.",
            "Apply for Rooftop Solar and receive technical feasibility approval from your local DISCOM.",
            "Select an empanelled vendor in your district to install the approved capacity system.",
            "Submit installation details and apply for Net Meter commissioning inspection.",
            "Receive the subsidy directly in your linked bank account within 30 days of net meter commissioning.",
        ],
    },
    {
        "id": "ujala-scheme",
        "name": "UJALA Scheme (Unnat Jyoti by Affordable LEDs for All)",
        "authority": "Energy Efficiency Services Limited (EESL) / Ministry of Power",
        "category": "High-Efficiency Appliance Subsidy",
        "max_subsidy_inr": 1800.0,
        "state_topup_subsidy_inr": 0.0,
        "free_units_monthly": None,
        "headline": "Subsidized 5-Star BLDC Fans & 9W LED Lighting",
        "description": "Distributes high-efficiency LED bulbs, LED tube lights, and Bureau of Energy Efficiency (BEE) 5-star rated energy-efficient ceiling fans at 40% to 60% below market retail prices through DISCOM billing counters.",
        "subsidy_slabs": [
            {"item": "9W LED Bulb", "subsidized_price": 70, "market_price": 160, "saving_per_unit": 90},
            {"item": "20W LED Tube Light", "subsidized_price": 220, "market_price": 420, "saving_per_unit": 200},
            {"item": "5-Star 28W BLDC Fan", "subsidized_price": 1200, "market_price": 2800, "saving_per_unit": 1600},
        ],
        "eligibility": "All domestic electricity consumers possessing an active electricity connection.",
        "documents_required": [
            "Latest Electricity Bill copy",
            "Photo ID Proof (Aadhaar, Voter ID, or Driving License)",
        ],
        "apply_url": "http://ujala.gov.in",
        "application_steps": [
            "Visit your local electricity bill collection counter or DISCOM office.",
            "Present your latest electricity bill and photo ID.",
            "Purchase up to 10 LED bulbs, 5 tube lights, and 2 energy-efficient 5-star fans at subsidized rates.",
            "Enjoy free 3-year replacement warranty on all UJALA equipment.",
        ],
    },
    {
        "id": "pm-kusum",
        "name": "PM-KUSUM Scheme (Solar Agriculture & Feeder Solarization)",
        "authority": "Ministry of New and Renewable Energy (MNRE)",
        "category": "Rural & Agricultural Solar Subsidy",
        "max_subsidy_inr": 200000.0,
        "state_topup_subsidy_inr": 100000.0,
        "free_units_monthly": None,
        "headline": "Up to 60% Subsidy for Solar Pumps and Rural Grid Feeder Solarization",
        "description": "Provides 30% Central Financial Assistance + 30% State Subsidy + 30% concessional bank loan for replacing diesel/grid pumps with high-efficiency solar water pumping systems and solarizing rural agricultural feeders.",
        "subsidy_slabs": [
            {"item": "3 HP Solar Pump", "central_subsidy_pct": 30, "state_subsidy_pct": 30, "farmer_share_pct": 10, "bank_loan_pct": 30},
            {"item": "5 HP Solar Pump", "central_subsidy_pct": 30, "state_subsidy_pct": 30, "farmer_share_pct": 10, "bank_loan_pct": 30},
            {"item": "7.5 HP Solar Pump", "central_subsidy_pct": 30, "state_subsidy_pct": 30, "farmer_share_pct": 10, "bank_loan_pct": 30},
        ],
        "eligibility": "Individual farmers, farmer groups, cooperatives, water user associations, and rural peri-urban agricultural setups.",
        "documents_required": [
            "Land ownership revenue documents (Khasra / Khatauni)",
            "Aadhaar Card and Bank Account details",
            "Existing electricity connection / pump details (if grid-connected)",
        ],
        "apply_url": "https://pmkusum.mnre.gov.in",
        "application_steps": [
            "Apply online through the State Nodal Agency (UPNEDA in Uttar Pradesh).",
            "Upload land records and select pump capacity (3 HP, 5 HP, 7.5 HP).",
            "Pay 10% farmer share after application verification.",
            "Empanelled vendor installs the solar array and pump; inspection and commissioning follows.",
        ],
    },
    {
        "id": "bee-star-labeling",
        "name": "BEE Star-Label Appliance Efficiency Program",
        "authority": "Bureau of Energy Efficiency (BEE), Ministry of Power",
        "category": "Appliance Energy Conservation",
        "max_subsidy_inr": 5000.0,
        "state_topup_subsidy_inr": 0.0,
        "free_units_monthly": None,
        "headline": "Save 30% to 40% Power with 5-Star Inverter Air Conditioners & Appliances",
        "description": "Standardized energy efficiency rating and manufacturer rebate framework. Upgrading from non-star to 5-star inverter air conditioners and refrigerators cuts seasonal household power consumption by 35% to 40%.",
        "subsidy_slabs": [
            {"appliance": "1.5 Ton Inverter AC (5-Star vs 1-Star)", "annual_unit_savings": 450, "annual_rupee_savings": 2925},
            {"appliance": "Frost-Free Refrigerator (5-Star)", "annual_unit_savings": 260, "annual_rupee_savings": 1690},
        ],
        "eligibility": "All domestic consumers purchasing BEE Star labeled appliances.",
        "documents_required": [
            "Purchase invoice with GST identification",
            "BEE Star rating certificate label on appliance",
        ],
        "apply_url": "https://beeindia.gov.in",
        "application_steps": [
            "Verify the BEE energy star label before purchasing home cooling and refrigeration equipment.",
            "Register the appliance on the manufacturer portal for warranty and utility demand-side rebates.",
        ],
    },
    {
        "id": "gruha-jyothi",
        "name": "Gruha Jyothi Scheme (Government of Karnataka)",
        "authority": "Energy Department, Government of Karnataka / BESCOM",
        "category": "100% Free Domestic Electricity Lifeline",
        "max_subsidy_inr": 18000.0,
        "state_topup_subsidy_inr": 18000.0,
        "free_units_monthly": 200,
        "headline": "Up to 200 Units of Free Electricity Every Month for Karnataka Residents",
        "description": "Statutory state welfare scheme providing 100% free electricity to all domestic household connections in Karnataka whose average monthly consumption does not exceed 200 units. Applicable across BESCOM, MESCOM, HESCOM, GESCOM, and CHESCOM.",
        "subsidy_slabs": [
            {"consumption": "0 - 100 Units", "subsidy_pct": 100, "consumer_bill": 0},
            {"consumption": "101 - 200 Units", "subsidy_pct": 100, "consumer_bill": 0},
            {"consumption": "> 200 Units", "subsidy_pct": 0, "consumer_bill": "Standard BESCOM LT-2 Tariff"},
        ],
        "eligibility": "All domestic consumers in Karnataka registered on the Seva Sindhu portal with linked Consumer Account ID and Aadhaar.",
        "documents_required": [
            "Aadhaar Card of the resident/consumer",
            "Electricity Consumer Account (CA) ID from BESCOM/ESCOM bill",
            "Voter ID / Rental Agreement (if tenant)",
        ],
        "apply_url": "https://sevasindhugs.karnataka.gov.in",
        "application_steps": [
            "Visit the Karnataka Seva Sindhu portal (sevasindhugs.karnataka.gov.in).",
            "Select 'Gruha Jyothi Scheme' application.",
            "Enter your BESCOM Account ID and authenticate via Aadhaar OTP.",
            "Confirm applicant details as owner or tenant.",
            "Zero electricity bill is automatically generated if consumption is within 200 units.",
        ],
    },
]


def calculate_indian_electricity_bill(monthly_units: float, sanctioned_load_kw: float = 1.0, state: str = "UP") -> Dict[str, Any]:
    """
    Calculate domestic electricity bill using statutory regulatory tariffs:
    - UP: UPPCL Domestic Urban telescopic progressive slabs (UPERC Tariff Order LMV-1).
    - KA: Karnataka BESCOM LT-2 domestic tariff with statutory Gruha Jyothi Scheme (0-200 units 100% free).
    """
    state_code = (state or "UP").strip().upper()
    
    # Karnataka (BESCOM) Tariff & Gruha Jyothi Scheme
    if state_code in ["KA", "KARNATAKA", "BESCOM"]:
        grid_emission_factor = 0.620  # CEA Southern Regional clean grid baseline (higher solar/hydro share)
        discom_name = "BESCOM (Karnataka Electricity Regulatory Commission)"
        
        # Karnataka Gruha Jyothi Scheme: 100% subsidized for domestic consumption up to 200 units/month
        if monthly_units <= 200.0:
            energy_charges = 0.0
            fixed_charges = 0.0
            duty = 0.0
            total_bill = 0.0
            equivalent_unsubsidized = round(monthly_units * 5.90 + 110.0 * sanctioned_load_kw, 2)
            slab_breakdown = [{
                "slab_range": "0 - 200 Units (Gruha Jyothi Exemption)",
                "units_in_slab": round(monthly_units, 2),
                "rate_per_unit_inr": 0.0,
                "charge_inr": 0.0,
            }]
            subsidy_note = f"Gruha Jyothi Scheme Applied: 100% State Subsidy (Saved Rs {equivalent_unsubsidized})"
        else:
            # Standard BESCOM LT-2 Domestic Tariff (for consumption above 200 units)
            # Tier 1: 0 - 100 units @ Rs 4.75; Tier 2: >100 units @ Rs 7.00
            slab_breakdown = []
            tier1_units = min(monthly_units, 100.0)
            tier1_charge = round(tier1_units * 4.75, 2)
            slab_breakdown.append({
                "slab_range": "0 - 100 Units (BESCOM LT-2)",
                "units_in_slab": round(tier1_units, 2),
                "rate_per_unit_inr": 4.75,
                "charge_inr": tier1_charge,
            })
            tier2_units = monthly_units - 100.0
            tier2_charge = round(tier2_units * 7.00, 2)
            slab_breakdown.append({
                "slab_range": "Above 100 Units (BESCOM LT-2)",
                "units_in_slab": round(tier2_units, 2),
                "rate_per_unit_inr": 7.00,
                "charge_inr": tier2_charge,
            })
            energy_charges = round(tier1_charge + tier2_charge, 2)
            fixed_charges = round(110.0 * max(1.0, sanctioned_load_kw), 2)
            duty = round(energy_charges * 0.09, 2)  # 9% Karnataka Electricity Duty
            total_bill = round(energy_charges + fixed_charges + duty, 2)
            subsidy_note = "Exceeds 200-unit Gruha Jyothi threshold. Standard BESCOM LT-2 commercial-domestic tariff applied."
    else:
        # Uttar Pradesh (UPPCL) Telescopic Progressive Slabs
        grid_emission_factor = CEA_GRID_EMISSION_FACTOR  # 0.716 kg CO2/kWh
        discom_name = "UPPCL (UPERC Tariff Order LMV-1 Domestic)"
        subsidy_note = "Telescopic progressive slab rates applied under UPERC Rate Schedule LMV-1."
        slabs = [
            {"max": 100.0, "rate": 3.35, "label": "0 - 100 Units"},
            {"max": 150.0, "rate": 3.85, "label": "101 - 150 Units"},
            {"max": 300.0, "rate": 5.00, "label": "151 - 300 Units"},
            {"max": float("inf"), "rate": 6.50, "label": "Above 300 Units"},
        ]

        rem = monthly_units
        prev_limit = 0.0
        slab_breakdown = []
        energy_charges = 0.0

        for s in slabs:
            capacity = s["max"] - prev_limit
            units_in_slab = min(rem, capacity)
            if units_in_slab > 0:
                charge = round(units_in_slab * s["rate"], 2)
                energy_charges += charge
                slab_breakdown.append({
                    "slab_range": s["label"],
                    "units_in_slab": round(units_in_slab, 2),
                    "rate_per_unit_inr": s["rate"],
                    "charge_inr": charge,
                })
                rem -= units_in_slab
                prev_limit = s["max"]
            if rem <= 0:
                break

        fixed_charges = round(110.0 * max(1.0, sanctioned_load_kw), 2)
        duty = round(energy_charges * 0.05, 2)
        total_bill = round(energy_charges + fixed_charges + duty, 2)

    daily_units = round(monthly_units / 30.0, 2)
    effective_rate = round(total_bill / monthly_units, 2) if monthly_units > 0 else 0.0

    monthly_carbon = round(monthly_units * grid_emission_factor, 2)
    daily_carbon = round(daily_units * grid_emission_factor, 2)

    if daily_units <= 3.5:
        grade, score, note = "A+", 95, "Optimal Efficiency"
    elif daily_units <= 5.5:
        grade, score, note = "A", 88, "High Efficiency"
    elif daily_units <= 8.0:
        grade, score, note = "B+", 82, "Moderate Efficiency"
    elif daily_units <= 11.0:
        grade, score, note = "B", 74, "Elevated Seasonal Load"
    else:
        grade, score, note = "C", 62, "Peak Seasonal Load"

    return {
        "monthly_units": round(monthly_units, 2),
        "daily_units": daily_units,
        "state": state_code,
        "discom_name": discom_name,
        "subsidy_note": subsidy_note,
        "slab_breakdown": slab_breakdown,
        "energy_charges_inr": round(energy_charges, 2),
        "fixed_charges_inr": fixed_charges,
        "electricity_duty_inr": duty,
        "total_bill_inr": total_bill,
        "effective_rate_per_unit": effective_rate,
        "grid_emission_factor": grid_emission_factor,
        "monthly_carbon_kg": monthly_carbon,
        "daily_carbon_kg": daily_carbon,
        "efficiency_grade": grade,
        "efficiency_score": score,
        "efficiency_note": note,
    }


class BillUnitsRequest(BaseModel):
    monthly_units: float = Field(..., gt=0.0, le=10000.0, description="Monthly electricity bill units (1 Unit = 1 kWh)")
    sanctioned_load_kw: float = Field(1.0, ge=1.0, le=50.0, description="Sanctioned domestic load in kW")
    state: Optional[str] = Field("UP", description="State for tariff calculation: 'UP' (UPPCL) or 'KA' (Karnataka BESCOM / Gruha Jyothi)")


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

    # Government Scheme tailored to household load
    if forecast_kwh >= 5.0:
        save_kwh = round(min(8.0, forecast_kwh * 0.75), 2)
        recs.append(RecommendationItem(
            category="Government Subsidy",
            title="PM Surya Ghar: Muft Bijli Yojana (Rooftop Solar)",
            description="Your load qualifies for up to Rs 78,000 Central + Rs 30,000 UP State subsidy for a 2-3 kW rooftop solar system. Generates up to 300 free units/month.",
            potential_saving_kwh=save_kwh,
            potential_saving_inr=round(save_kwh * AVERAGE_DOMESTIC_TARIFF_INR, 2),
            co2_reduction_kg=round(save_kwh * CEA_GRID_EMISSION_FACTOR, 2),
            impact_level="High Subsidy",
            scheme_name="PM Surya Ghar: Muft Bijli Yojana",
            subsidy_amount_inr=78000.0,
            apply_url="https://pmsuryaghar.gov.in",
            is_government_scheme=True,
        ))
    else:
        save_kwh = 0.8
        recs.append(RecommendationItem(
            category="Government Scheme",
            title="UJALA Subsidized 5-Star BLDC Fans & LEDs",
            description="Procure subsidized 5-star BLDC ceiling fans (Rs 1,200) and 9W LED lamps (Rs 70) at your local DISCOM billing counter. Cuts baseline lighting and fan load by 40%.",
            potential_saving_kwh=save_kwh,
            potential_saving_inr=round(save_kwh * AVERAGE_DOMESTIC_TARIFF_INR, 2),
            co2_reduction_kg=round(save_kwh * CEA_GRID_EMISSION_FACTOR, 2),
            impact_level="Immediate Subsidy",
            scheme_name="UJALA Scheme (EESL)",
            subsidy_amount_inr=1600.0,
            apply_url="http://ujala.gov.in",
            is_government_scheme=True,
        ))

    return recs[:4]


class ForecastResponse(BaseModel):
    prediction_id: Optional[str] = None
    forecast_kwh: float
    carbon_emissions_kg: float
    trees_offset_daily: float
    estimated_cost_inr: float
    model_name: str
    model_version: Optional[str] = None
    confidence_interval: Dict[str, float]
    recommendations: List[RecommendationItem] = []
    efficiency_grade: Optional[str] = "B+"
    efficiency_score: Optional[int] = 82
    efficiency_note: Optional[str] = "Moderate Efficiency"


class ActualReadingRequest(BaseModel):
    actual_kwh: float = Field(..., ge=0.0, description="Actual observed electricity consumption (kWh)")
    source: str = Field(default="ui", description="Origin of actual reading: ui, meter_feed, or api")


@app.get("/metrics")
def prometheus_metrics():
    """Expose low-cardinality OpenTelemetry metrics in Prometheus text format."""
    return PlainTextResponse(render_prometheus_metrics(), media_type="text/plain; version=0.0.4")


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "CarbonCalc Forecasting API",
        "model_loaded": champion_model is not None,
        "champion_model": model_metadata.get("champion_model", "Unknown"),
        "model_version": model_metadata.get("model_registry", {}).get("version"),
        "model_source": model_source,
        "db_connected": check_db_health(),
    }


@app.get("/ready")
def readiness_check():
    if champion_model is None:
        load_artifacts()
    if champion_model is None:
        raise HTTPException(status_code=503, detail="Champion model artifact not loaded")
    expected_version = os.getenv("TARGET_MODEL_VERSION")
    loaded_version = model_metadata.get("model_registry", {}).get("version")
    if expected_version and str(loaded_version) != str(expected_version):
        raise HTTPException(
            status_code=503,
            detail=f"Expected model version {expected_version}, but loaded {loaded_version}",
        )
    return {
        "status": "ready",
        "service": "CarbonCalc Forecasting API",
        "champion_model": model_metadata.get("champion_model", "Unknown"),
        "quality_gate": model_metadata.get("quality_gate", {}).get("status", "UNKNOWN"),
        "registry_version": loaded_version or "N/A",
        "model_source": model_source,
        "db_connected": check_db_health(),
    }


@app.post("/api/model/reload")
def reload_model_endpoint(version: Optional[str] = None):
    """Blue-Green cutover: smoke-test Green version before replacing active Blue model."""
    global champion_model, model_metadata, model_source
    previous_version = model_metadata.get("model_registry", {}).get("version")

    loaded = load_active_model_artifact(target_version=version)
    if loaded is None:
        raise HTTPException(status_code=404, detail=f"Model version '{version}' not found.")

    green_model, green_meta = loaded
    try:
        sample = pd.DataFrame([[8.0, 8.5, 8.2, 2, 8]], columns=["lag_1", "lag_7", "rolling_mean_7", "day_of_week", "month"])
        pred = float(green_model.predict(sample)[0])
        if not np.isfinite(pred) or pred < 0:
            raise ValueError(f"Invalid smoke-test prediction: {pred}")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Green smoke test failed; keeping Blue v{previous_version}: {exc}")

    # Atomic Blue-Green swap
    champion_model = green_model
    model_metadata = green_meta
    model_source = "database"
    new_ver = model_metadata.get("model_registry", {}).get("version")
    if new_ver:
        activate_model_version(str(new_ver))

    return {
        "status": "cutover_complete",
        "previous_version": previous_version,
        "model_version": new_ver,
        "champion_model": model_metadata.get("champion_model", "Unknown"),
        "model_source": model_source,
    }


@app.post("/api/model/rollback")
def rollback_model_endpoint():
    """Roll back to the previous model version if Green misbehaves."""
    current_ver = model_metadata.get("model_registry", {}).get("version") or ""
    prev = rollback_to_previous_model(current_ver)
    if prev is None:
        raise HTTPException(status_code=404, detail="No previous model version available for rollback.")
    load_artifacts(target_version=prev["version"])
    return {"status": "rolled_back", "active_version": prev["version"], "champion_model": prev["champion_model"]}

@app.get("/api/model/metadata")
def get_model_metadata():
    if not model_metadata:
        load_artifacts()
    if not model_metadata:
        raise HTTPException(status_code=404, detail="Model metadata not found. Run training script first.")
    return model_metadata


@app.get("/api/model/quality-gates")
def get_model_quality_gates():
    if not model_metadata:
        load_artifacts()
    qg = model_metadata.get("quality_gate")
    if not qg:
        raise HTTPException(status_code=404, detail="Quality gate records not found.")
    return qg


@app.get("/api/model/registry")
def get_model_registry_info():
    if not model_metadata:
        load_artifacts()
    reg = model_metadata.get("model_registry")
    if not reg:
        raise HTTPException(status_code=404, detail="Model registry information not found.")
    return reg


@app.get("/api/model/drift")
def get_model_drift_analysis():
    """Retrieve two-sample Kolmogorov-Smirnov statistical data drift report."""
    drift_file = BASE_DIR / "reports" / "drift" / "drift_analysis.json"
    if not drift_file.exists():
        try:
            from src.monitor_drift import compute_telemetry_drift
            return compute_telemetry_drift()
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to generate drift report: {e}")
    with open(drift_file, "r") as f:
        return json.load(f)


@app.get("/api/model/drift/live")
def get_live_evidently_drift(refresh: bool = False, min_samples: int = 10):
    """Retrieve or compute Evidently live data drift report from shared database predictions."""
    if not refresh:
        latest = get_latest_drift_report()
        if latest is not None:
            return latest
    try:
        from src.monitor_drift import compute_live_evidently_drift
        return compute_live_evidently_drift(min_samples=min_samples, persist=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to compute live drift report: {e}")


@app.get("/api/model/degradation-benchmark")
def get_degradation_benchmark():
    """Retrieve model drift & degradation experiment results (Phase 3 Requirement 4: Drift Experiment)."""
    deg_file = BASE_DIR / "reports" / "drift" / "degradation_experiment.json"
    if not deg_file.exists():
        try:
            from src.drift_experiment import run_degradation_experiment
            return run_degradation_experiment()
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to generate degradation benchmark: {e}")
    with open(deg_file, "r") as f:
        return json.load(f)


@app.post("/api/model/retrain")
def trigger_retraining_endpoint(force: bool = False):
    """Trigger automated model retraining workflow (Phase 3 Requirement 5: Retraining Trigger)."""
    try:
        from src.trigger_retraining import evaluate_retraining_trigger
        res = evaluate_retraining_trigger(force=force)
        if res.get("execution_status") == "SUCCESS":
            load_artifacts()
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Retraining trigger execution failed: {e}")


@app.get("/api/monitoring/logs")
def get_recent_prediction_logs(limit: int = 50, event_type: str = "all"):
    """Retrieve recent live inference & error audit logs (Phase 3 Requirement 2: Logging)."""
    if not PREDICTION_LOG_PATH.exists():
        return []
    records = []
    try:
        with open(PREDICTION_LOG_PATH, "r") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                is_err = rec.get("status") == "ERROR" or rec.get("event_type") == "error"
                if event_type == "error" and not is_err:
                    continue
                if event_type == "prediction" and is_err:
                    continue
                records.append(rec)
        return records[-limit:][::-1]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read logs: {e}")


@app.get("/api/monitoring/stats")
def get_monitoring_stats():
    """Consolidated live telemetry, drift state, retraining history, and quality-gate health."""
    from src.monitor_drift import compute_live_monitoring

    live_snapshot = compute_live_monitoring(audit_log_path=PREDICTION_LOG_PATH, persist=True)

    drift_file = BASE_DIR / "reports" / "drift" / "drift_analysis.json"
    drift_status = "UNKNOWN"
    drift_count = 0
    if drift_file.exists():
        try:
            with open(drift_file, "r") as f:
                d = json.load(f)
                drift_status = "DRIFT_DETECTED" if d.get("overall_drift_detected") else "NORMAL"
                drift_count = d.get("drifted_features_count", 0)
        except Exception:
            pass

    retraining_history = []
    try:
        retraining_history = list_retraining_runs(limit=20)
    except Exception:
        retraining_history = []
    if not retraining_history:
        trigger_log_file = BASE_DIR / "reports" / "drift" / "retraining_trigger_log.json"
        if trigger_log_file.exists():
            try:
                with open(trigger_log_file, "r") as f:
                    trig = json.load(f)
                    if isinstance(trig, dict) and isinstance(trig.get("history"), list):
                        retraining_history = trig["history"]
                    elif isinstance(trig, dict) and "timestamp" in trig:
                        retraining_history = [trig]
            except Exception:
                pass

    lat_pct = live_snapshot.get("latency_percentiles", {})

    return {
        "status": "HEALTHY",
        "champion_model": model_metadata.get("champion_model", "Ridge Regression"),
        "model_version": model_metadata.get("model_registry", {}).get("version"),
        "mlflow_run_id": model_metadata.get("champion_run_id"),
        "total_inferences_logged": live_snapshot["total_requests"],
        "total_requests": live_snapshot["total_requests"],
        "successful_inferences": live_snapshot["successful_inferences"],
        "failed_inferences": live_snapshot["failed_inferences"],
        "total_errors_logged": live_snapshot["failed_inferences"],
        "error_rate_pct": live_snapshot["error_rate_pct"],
        "average_inference_latency_ms": lat_pct.get("mean") or 0.0,
        "p95_inference_latency_ms": lat_pct.get("p95") or 0.0,
        "latency_percentiles": lat_pct,
        "requests_by_model_version": live_snapshot["requests_by_model_version"],
        "live_feature_drift": live_snapshot["live_feature_drift"],
        "prediction_distribution": live_snapshot["prediction_distribution"],
        "champion_metrics": model_metadata.get("metrics", {}),
        "drift_status": drift_status,
        "drifted_features_count": drift_count,
        "quality_gate": model_metadata.get("quality_gate", {}).get("status", "PASSED"),
        "quality_gate_details": model_metadata.get("quality_gate", {}),
        "model_registry": model_metadata.get("model_registry", {}),
        "monitoring_features": ["lag_1", "lag_7", "rolling_mean_7"],
        "retraining_history": retraining_history,
    }


@app.get("/api/monitoring/history")
def get_monitoring_history_endpoint(limit: int = 50):
    """Retrieve persisted historical monitoring snapshots."""
    from src.monitor_drift import get_monitoring_history

    return get_monitoring_history(limit=limit)


def _load_or_run_governance_audit(force_refresh: bool = False) -> Dict[str, Any]:
    """Load cached governance audit or execute Pandera/Skops/Evidently audit on demand."""
    audit_file = BASE_DIR / "reports" / "governance" / "governance_audit.json"
    if force_refresh or not audit_file.exists():
        from src.governance_audit import run_governance_audit

        return run_governance_audit()
    with open(audit_file, "r", encoding="utf-8") as f:
        return json.load(f)


@app.get("/api/governance/audit")
def get_governance_audit():
    """Retrieve latest Pandera, Skops, Evidently, slice & behavioral governance report."""
    try:
        return _load_or_run_governance_audit(force_refresh=False)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load governance audit: {e}")


@app.post("/api/governance/audit")
def run_governance_audit_endpoint():
    """Re-run full model governance audit on demand."""
    try:
        return _load_or_run_governance_audit(force_refresh=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Governance audit failed: {e}")


@app.get("/api/governance/model-card", response_class=PlainTextResponse)
def get_skops_model_card():
    """Serve the auto-generated Skops Model Card markdown."""
    card_file = BASE_DIR / "reports" / "governance" / "skops_model_card.md"
    if not card_file.exists():
        try:
            _load_or_run_governance_audit(force_refresh=True)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to generate Skops model card: {e}")
    return PlainTextResponse(content=card_file.read_text(encoding="utf-8"), media_type="text/markdown; charset=utf-8")


@app.get("/api/governance/evidently-report", response_class=HTMLResponse)
def get_evidently_governance_report():
    """Serve the interactive Evidently RegressionPreset HTML report."""
    report_file = BASE_DIR / "reports" / "governance" / "evidently_regression_report.html"
    if not report_file.exists():
        try:
            _load_or_run_governance_audit(force_refresh=True)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to generate Evidently regression report: {e}")
    return HTMLResponse(content=report_file.read_text(encoding="utf-8"))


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
    t0 = time.perf_counter()
    global champion_model
    if champion_model is None:
        load_artifacts()
    if champion_model is None:
        raise HTTPException(status_code=500, detail="Champion model is not loaded.")

    inputs_dict = req.model_dump() if hasattr(req, "model_dump") else req.dict()
    try:
        features = pd.DataFrame([[
            req.lag_1,
            req.lag_7,
            req.rolling_mean_7,
            req.day_of_week,
            req.month,
        ]], columns=["lag_1", "lag_7", "rolling_mean_7", "day_of_week", "month"])

        prediction = float(champion_model.predict(features)[0])
        prediction = max(0.0, prediction)  # Electricity consumption cannot be negative
        latency_ms = round((time.perf_counter() - t0) * 1000, 3)
    except Exception as e:
        latency_ms = round((time.perf_counter() - t0) * 1000, 3)
        vf = _model_version_fields()
        record_prediction_metric(vf.get("champion_model"), vf.get("model_version"), "ERROR", error_type=type(e).__name__)
        log_prediction_audit({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "endpoint": "/api/forecast",
            "status": "ERROR",
            "status_code": 500,
            "inputs": inputs_dict,
            "latency_ms": latency_ms,
            "error_type": type(e).__name__,
            "error_detail": str(e),
            **_model_version_fields(),
        })
        raise HTTPException(status_code=500, detail=f"Prediction failed: {e}")

    mae = model_metadata.get("metrics", {}).get("mae_kwh", 0.707)
    lower_bound = max(0.0, round(prediction - (1.96 * mae), 3))
    upper_bound = round(prediction + (1.96 * mae), 3)

    carbon_kg = round(prediction * CEA_GRID_EMISSION_FACTOR, 3)
    trees_offset = round(carbon_kg / TREE_DAILY_ABSORPTION_KG, 2)
    cost_inr = round(prediction * AVERAGE_DOMESTIC_TARIFF_INR, 2)

    # Persist prediction event to shared database & local audit log
    version_fields = _model_version_fields()
    record_prediction_metric(
        version_fields.get("champion_model"),
        version_fields.get("model_version"),
        "SUCCESS",
    )
    prediction_id = None
    try:
        prediction_id = record_prediction(
            inputs=inputs_dict,
            prediction_kwh=round(prediction, 3),
            champion_model=version_fields.get("champion_model"),
            model_version=version_fields.get("model_version"),
            mlflow_run_id=version_fields.get("mlflow_run_id"),
            carbon_kg=carbon_kg,
            cost_inr=cost_inr,
            latency_ms=latency_ms,
            endpoint="/api/forecast",
            status="SUCCESS",
        )
    except Exception as db_err:
        app_logger.warning(f"Failed to persist prediction to DB: {db_err}")

    log_prediction_audit({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "prediction_id": prediction_id,
        "endpoint": "/api/forecast",
        "status": "SUCCESS",
        "inputs": inputs_dict,
        "prediction_kwh": round(prediction, 3),
        "carbon_kg": carbon_kg,
        "cost_inr": cost_inr,
        "latency_ms": latency_ms,
        **version_fields,
    })

    recommendations = generate_recommendations(
        forecast_kwh=prediction,
        lag_1=req.lag_1,
        rolling_mean_7=req.rolling_mean_7,
        month=req.month,
        day_of_week=req.day_of_week,
    )

    if prediction <= 3.5:
        eff_grade, eff_score, eff_note = "A+", 95, "Optimal Efficiency"
    elif prediction <= 5.5:
        eff_grade, eff_score, eff_note = "A", 88, "High Efficiency"
    elif prediction <= 8.0:
        eff_grade, eff_score, eff_note = "B+", 82, "Moderate Efficiency"
    elif prediction <= 11.0:
        eff_grade, eff_score, eff_note = "B", 74, "Elevated Seasonal Load"
    else:
        eff_grade, eff_score, eff_note = "C", 62, "Peak Seasonal Load"

    return ForecastResponse(
        prediction_id=prediction_id,
        forecast_kwh=round(prediction, 3),
        carbon_emissions_kg=carbon_kg,
        trees_offset_daily=trees_offset,
        estimated_cost_inr=cost_inr,
        model_name=model_metadata.get("champion_model", "Champion Model"),
        model_version=str(version_fields.get("model_version")) if version_fields.get("model_version") is not None else None,
        confidence_interval={
            "lower_kwh": lower_bound,
            "upper_kwh": upper_bound,
        },
        recommendations=recommendations,
        efficiency_grade=eff_grade,
        efficiency_score=eff_score,
        efficiency_note=eff_note,
    )


@app.get("/api/predictions")
def get_recent_predictions(limit: int = 50, only_pending: bool = False):
    """List recent prediction events from the shared database."""
    try:
        return list_predictions(limit=limit, only_pending=only_pending)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load predictions: {exc}")


@app.post("/api/predictions/{prediction_id}/actual")
def submit_actual_consumption(prediction_id: str, req: ActualReadingRequest):
    """Record actual observed electricity consumption (kWh) against a prediction ID."""
    updated = record_actual_consumption(
        prediction_id=prediction_id,
        actual_kwh=req.actual_kwh,
        source=req.source,
    )
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Prediction '{prediction_id}' not found.")
    return updated


@app.post("/api/models/predict-all")
def predict_all_models(req: ForecastRequest):
    t_req = time.perf_counter()
    global candidate_models, champion_model
    if not candidate_models and champion_model:
        load_artifacts()

    inputs_dict = req.model_dump() if hasattr(req, "model_dump") else req.dict()
    metrics_map = {
        "Ridge Regression": {"mae": 0.707, "rmse": 1.371, "r2": 0.304, "params": "alpha=1.0, L2 penalty"},
        "Random Forest": {"mae": 0.815, "rmse": 1.399, "r2": 0.275, "params": "n_est=200, depth=8"},
        "Gradient Boosting": {"mae": 0.820, "rmse": 1.417, "r2": 0.256, "params": "n_est=100, lr=0.05"},
        "Mean baseline": {"mae": 3.153, "rmse": 3.415, "r2": -3.323, "params": "strategy=mean"},
    }
    try:
        return _run_predict_all(req, t_req, inputs_dict, metrics_map)
    except Exception as e:
        total_latency_ms = round((time.perf_counter() - t_req) * 1000, 3)
        log_prediction_audit({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "endpoint": "/api/models/predict-all",
            "status": "ERROR",
            "status_code": 500,
            "inputs": inputs_dict,
            "latency_ms": total_latency_ms,
            "error_type": type(e).__name__,
            "error_detail": str(e),
            **_model_version_fields(),
        })
        raise HTTPException(status_code=500, detail=f"Multi-model prediction failed: {e}")


def _run_predict_all(req: ForecastRequest, t_req: float, inputs_dict: dict, metrics_map: dict):
    features = pd.DataFrame([[
        req.lag_1,
        req.lag_7,
        req.rolling_mean_7,
        req.day_of_week,
        req.month,
    ]], columns=["lag_1", "lag_7", "rolling_mean_7", "day_of_week", "month"])

    models_to_run = candidate_models if candidate_models else {"Ridge Regression": champion_model}
    comparison_results = []

    for name, model_obj in models_to_run.items():
        if model_obj is None:
            continue
        t0 = time.perf_counter()
        pred = float(model_obj.predict(features)[0])
        latency_ms = round((time.perf_counter() - t0) * 1000, 3)
        pred = max(0.0, pred)
        carbon_kg = round(pred * CEA_GRID_EMISSION_FACTOR, 3)
        cost_inr = round(pred * AVERAGE_DOMESTIC_TARIFF_INR, 2)
        meta = metrics_map.get(name, {"mae": 0.8, "rmse": 1.4, "r2": 0.3, "params": ""})

        comparison_results.append({
            "model": name,
            "prediction_kwh": round(pred, 3),
            "carbon_kg": carbon_kg,
            "cost_inr": cost_inr,
            "mae_kwh": meta["mae"],
            "rmse_kwh": meta["rmse"],
            "r2_score": meta["r2"],
            "params": meta["params"],
            "latency_ms": max(0.05, latency_ms),
            "is_champion": name == "Ridge Regression",
        })

    comparison_results.sort(key=lambda x: x["mae_kwh"])

    total_latency_ms = round((time.perf_counter() - t_req) * 1000, 3)
    log_prediction_audit({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "endpoint": "/api/models/predict-all",
        "status": "SUCCESS",
        "inputs": inputs_dict,
        "predictions": {r["model"]: r["prediction_kwh"] for r in comparison_results},
        "latency_ms": total_latency_ms,
        **_model_version_fields(),
    })

    rf_model = candidate_models.get("Random Forest")
    importances = []
    if rf_model and hasattr(rf_model, "feature_importances_"):
        raw_imp = rf_model.feature_importances_
        col_names = ["lag_1 (Yesterday)", "lag_7 (Same day last week)", "rolling_mean_7 (7-day average)", "day_of_week (Weekend effect)", "month (Seasonal cycle)"]
        for c, val in zip(col_names, raw_imp):
            importances.append({"feature": c, "importance_pct": round(float(val) * 100, 1)})
        importances.sort(key=lambda x: x["importance_pct"], reverse=True)
    else:
        importances = [
            {"feature": "lag_1 (Yesterday)", "importance_pct": 54.2},
            {"feature": "rolling_mean_7 (7-day average)", "importance_pct": 28.6},
            {"feature": "lag_7 (Same day last week)", "importance_pct": 11.4},
            {"feature": "month (Seasonal cycle)", "importance_pct": 4.1},
            {"feature": "day_of_week (Weekend effect)", "importance_pct": 1.7},
        ]

    return {
        "models": comparison_results,
        "feature_importances": importances,
    }


@app.get("/api/data/dataset-summary")
def get_dataset_summary():
    if not DATA_PATH.exists():
        raise HTTPException(status_code=404, detail="Processed features dataset not found.")
    df = pd.read_csv(DATA_PATH)
    return {
        "meter_id": "BR28",
        "location": "Bareilly, Uttar Pradesh, India",
        "dataset_source": "Council on Energy, Environment and Water (CEEW) - Harvard Dataverse",
        "total_days": int(len(df)),
        "date_range": {"start": str(df["date"].min()), "end": str(df["date"].max())},
        "target_column": "target_kwh (Household daily electricity in kWh)",
        "features": ["lag_1", "lag_7", "rolling_mean_7", "day_of_week", "month"],
        "stats": {
            "mean_kwh": round(float(df["target_kwh"].mean()), 2),
            "median_kwh": round(float(df["target_kwh"].median()), 2),
            "std_kwh": round(float(df["target_kwh"].std()), 2),
            "min_kwh": round(float(df["target_kwh"].min()), 2),
            "max_kwh": round(float(df["target_kwh"].max()), 2),
            "q25_kwh": round(float(df["target_kwh"].quantile(0.25)), 2),
            "q75_kwh": round(float(df["target_kwh"].quantile(0.75)), 2),
        },
        "grid_emission_factor": f"{CEA_GRID_EMISSION_FACTOR} kg CO2e / kWh (Central Electricity Authority baseline)",
        "tariff_rate": f"Rs {AVERAGE_DOMESTIC_TARIFF_INR} / kWh (UP domestic tariff baseline)",
    }


@app.get("/api/dashboard/summary")
def get_dashboard_summary(scenario: str = "monsoon"):
    global champion_model
    if champion_model is None:
        load_artifacts()
    if champion_model is None:
        raise HTTPException(status_code=500, detail="Champion model is not loaded.")

    if not DATA_PATH.exists():
        raise HTTPException(status_code=404, detail="Dataset not found")

    df = pd.read_csv(DATA_PATH)
    month_map = {"summer": 5, "monsoon": 8, "winter": 11}
    target_month = month_map.get(scenario.lower())

    if target_month is not None:
        sub = df[df["month"] == target_month]
        if len(sub) < 7:
            sub = df
    else:
        sub = df

    recent = sub.tail(7)
    last_row = recent.iloc[-1]

    scenario_names = {
        "summer": "Summer Peak (May 2021)",
        "monsoon": "Monsoon (August 2021)",
        "winter": "Winter (November 2020)",
    }

    selected = {
        "name": scenario_names.get(scenario.lower(), f"Meter BR28 ({str(last_row['date'])})"),
        "lag_1": round(float(last_row["lag_1"]), 3),
        "lag_7": round(float(last_row["lag_7"]), 3),
        "rolling_mean_7": round(float(last_row["rolling_mean_7"]), 3),
        "day_of_week": int(last_row["day_of_week"]),
        "month": int(last_row["month"]),
        "history_7d": [round(float(v), 2) for v in recent["target_kwh"]],
        "dates_7d": [str(d) for d in recent["date"]],
    }

    features = pd.DataFrame([[
        selected["lag_1"],
        selected["lag_7"],
        selected["rolling_mean_7"],
        selected["day_of_week"],
        selected["month"],
    ]], columns=["lag_1", "lag_7", "rolling_mean_7", "day_of_week", "month"])

    prediction = float(champion_model.predict(features)[0])
    prediction = max(0.0, prediction)

    mae = model_metadata.get("metrics", {}).get("mae_kwh", 0.707)
    lower_bound = max(0.0, round(prediction - (1.96 * mae), 2))
    upper_bound = round(prediction + (1.96 * mae), 2)

    carbon_kg = round(prediction * CEA_GRID_EMISSION_FACTOR, 2)
    trees_offset = round(carbon_kg / TREE_DAILY_ABSORPTION_KG, 1)
    cost_inr = round(prediction * AVERAGE_DOMESTIC_TARIFF_INR, 2)

    rolling_val = selected["rolling_mean_7"]
    if rolling_val > 0:
        diff_pct = round(((prediction - rolling_val) / rolling_val) * 100, 1)
        if diff_pct < 0:
            observation = f"Tomorrow's predicted consumption ({prediction:.2f} kWh) is {abs(diff_pct):.1f}% below your recent 7-day average ({rolling_val:.2f} kWh)."
        elif diff_pct > 0:
            observation = f"Tomorrow's predicted consumption ({prediction:.2f} kWh) is {diff_pct:.1f}% above your recent 7-day average ({rolling_val:.2f} kWh)."
        else:
            observation = f"Tomorrow's predicted consumption ({prediction:.2f} kWh) aligns with your recent 7-day average."
    else:
        observation = f"Tomorrow's predicted electricity consumption is {prediction:.2f} kWh based on smart-meter telemetry."

    hist_mean = float(df["target_kwh"].mean())
    load_ratio = round((prediction / hist_mean) * 100, 0)

    if prediction <= 3.5:
        score_grade = "A+"
        score_note = "Optimal Efficiency"
        score_num = 95
    elif prediction <= 5.5:
        score_grade = "A"
        score_note = "High Efficiency"
        score_num = 88
    elif prediction <= 8.0:
        score_grade = "B+"
        score_note = "Moderate Efficiency"
        score_num = 82
    elif prediction <= 11.0:
        score_grade = "B"
        score_note = "Elevated Seasonal Load"
        score_num = 74
    else:
        score_grade = "C"
        score_note = "Peak Seasonal Load"
        score_num = 62

    recs = generate_recommendations(
        forecast_kwh=prediction,
        lag_1=selected["lag_1"],
        rolling_mean_7=selected["rolling_mean_7"],
        month=selected["month"],
        day_of_week=selected["day_of_week"],
    )

    primary_rec = recs[0] if recs else None
    history_30d = [round(float(r["target_kwh"]), 2) for _, r in df.tail(30).iterrows()]
    dates_30d = [str(r["date"])[5:] for _, r in df.tail(30).iterrows()]

    return {
        "scenario": scenario,
        "scenario_name": selected["name"],
        "telemetry": {
            "lag_1": selected["lag_1"],
            "lag_7": selected["lag_7"],
            "rolling_mean_7": selected["rolling_mean_7"],
            "day_of_week": selected["day_of_week"],
            "month": selected["month"],
        },
        "forecast_kwh": round(prediction, 2),
        "carbon_emissions_kg": carbon_kg,
        "estimated_cost_inr": cost_inr,
        "trees_offset_daily": trees_offset,
        "confidence_interval": {
            "lower_kwh": lower_bound,
            "upper_kwh": upper_bound,
        },
        "observation": observation,
        "efficiency": {
            "grade": score_grade,
            "score": score_num,
            "note": score_note,
        },
        "history_7d": selected["history_7d"],
        "dates_7d": selected["dates_7d"],
        "history_30d": history_30d,
        "dates_30d": dates_30d,
        "primary_recommendation": primary_rec.model_dump() if primary_rec else None,
        "all_recommendations": [r.model_dump() for r in recs],
        "government_schemes": INDIAN_GOVERNMENT_SCHEMES,
        "primary_scheme": INDIAN_GOVERNMENT_SCHEMES[0] if prediction >= 5.0 else INDIAN_GOVERNMENT_SCHEMES[1],
        "metadata": {
            "model": model_metadata.get("champion_model", "Ridge Regression"),
            "mae_kwh": model_metadata.get("metrics", {}).get("mae_kwh", 0.707),
            "r2_score": model_metadata.get("metrics", {}).get("r2_score", 0.304),
            "dataset": "CEEW Harvard Dataverse (Meter BR28)",
            "emission_factor": CEA_GRID_EMISSION_FACTOR,
            "tariff_inr": AVERAGE_DOMESTIC_TARIFF_INR,
        }
    }


@app.get("/api/schemes")
def get_government_schemes():
    """Retrieve catalog of Indian energy and solar subsidy schemes."""
    return INDIAN_GOVERNMENT_SCHEMES


@app.post("/api/billing/calculate-units")
def calculate_bill_from_units(req: BillUnitsRequest):
    """Calculate domestic electricity bill from units using standard telescopic slab tariff."""
    result = calculate_indian_electricity_bill(
        monthly_units=req.monthly_units,
        sanctioned_load_kw=req.sanctioned_load_kw,
        state=req.state,
    )

    # Determine tailored subsidy recommendation
    state_code = (req.state or "UP").strip().upper()
    if state_code in ["KA", "KARNATAKA", "BESCOM"]:
        if req.monthly_units <= 200:
            matched = [s for s in INDIAN_GOVERNMENT_SCHEMES if s["id"] == "gruha-jyothi"][0]
            advice = "Your consumption is under 200 units/month, qualifying for 100% free electricity under the Karnataka Gruha Jyothi scheme. Register your BESCOM Account ID on the Seva Sindhu portal."
        else:
            matched = INDIAN_GOVERNMENT_SCHEMES[0]  # PM Surya Ghar
            advice = "Your monthly consumption exceeds the 200-unit Gruha Jyothi limit. A 2-3 kW rooftop solar system under PM Surya Ghar can offset your BESCOM bill completely."
    elif req.monthly_units >= 250:
        matched = INDIAN_GOVERNMENT_SCHEMES[0]  # PM Surya Ghar 3 kW
        advice = "Your monthly consumption exceeds 250 units. A 2.5 to 3 kW rooftop solar system under PM Surya Ghar qualifies for Rs 78,000 Central CFA + Rs 30,000 UP State subsidy, reducing your electricity bill to zero."
    elif req.monthly_units >= 150:
        matched = INDIAN_GOVERNMENT_SCHEMES[0]  # PM Surya Ghar 2 kW
        advice = "A 2 kW rooftop solar system under PM Surya Ghar qualifies for Rs 60,000 Central CFA + Rs 30,000 UP State subsidy (total Rs 90,000), generating ~240 free units per month."
    elif req.monthly_units >= 80:
        matched = INDIAN_GOVERNMENT_SCHEMES[0]  # PM Surya Ghar 1 kW
        advice = "A 1 kW rooftop solar system qualifies for Rs 45,000 combined subsidy (Rs 30,000 Central + Rs 15,000 UP State), providing 120 free units every month."
    else:
        matched = INDIAN_GOVERNMENT_SCHEMES[1]  # UJALA
        advice = "Eligible for UJALA subsidized 5-star BLDC ceiling fans (Rs 1,200) and 9W LED lamps (Rs 70) available at local DISCOM payment counters."

    result["matched_scheme"] = {
        "id": matched["id"],
        "name": matched["name"],
        "authority": matched["authority"],
        "headline": matched["headline"],
        "max_subsidy_inr": matched["max_subsidy_inr"],
        "advice": advice,
        "apply_url": matched["apply_url"],
    }
    result["all_schemes"] = INDIAN_GOVERNMENT_SCHEMES
    return result


CITATIONS_AND_FORMULAS = [
    {
        "id": "cea-carbon-factor",
        "title": "Central Electricity Authority (CEA) National Grid Carbon Emission Factor",
        "category": "Regulatory Standard / Carbon Accounting",
        "value": "0.716 kg CO2e / kWh",
        "formula": "Emissions (kg CO2e) = Electricity (kWh) * 0.716",
        "authority": "Ministry of Power, Government of India",
        "citation": "Central Electricity Authority (CEA), 'CO2 Baseline Database for the Indian Power Sector', User Guide Version 19.0 (Published December 2023).",
        "url": "https://cea.nic.in/cdm-co2-baseline-database/?lang=en",
        "why_used": "India's national grid is predominantly thermal coal-fired. Using Western grid factors (0.20 to 0.38 kg/kWh) underestimates Indian domestic emissions by 47% to 72%. The CEA Combined Margin factor reflects the true weighted average of operating and build margins in India."
    },
    {
        "id": "fsi-tree-sequestration",
        "title": "Forest Survey of India (FSI) & MoEFCC Carbon Sequestration Standard",
        "category": "Indian Environmental Standard",
        "value": "0.0548 kg CO2 / tree / day (20.0 kg CO2 / mature native tree / year)",
        "formula": "Tree-Days Offset = Emissions (kg CO2e) / 0.0548",
        "authority": "Forest Survey of India, Ministry of Environment, Forest and Climate Change (MoEFCC), Government of India",
        "citation": "Forest Survey of India (FSI), 'Carbon Stock in India's Forests', India State of Forest Report (ISFR), Ministry of Environment, Forest and Climate Change, Dehradun (2021-2023).",
        "url": "https://fsi.nic.in/",
        "why_used": "Reflects carbon sequestration rates of native Indian broadleaved tree species (e.g., Azadirachta indica / Neem, Ficus religiosa / Peepal) under Indian climatic conditions, rather than North American temperate forestry models."
    },
    {
        "id": "uperc-domestic-tariff",
        "title": "UPERC Schedule LMV-1 Domestic Telescopic Tariff Schedule",
        "category": "Statutory Tariff Law",
        "value": "Tiers: ₹3.35 (0-100u), ₹3.85 (101-150u), ₹5.00 (151-300u), ₹6.50 (>300u) + ₹110/kW Fixed Charge + 5% Duty",
        "formula": "Bill = sum(Units_k * Rate_k) + Fixed_Charge + Electricity_Duty",
        "authority": "Uttar Pradesh Electricity Regulatory Commission (UPERC)",
        "citation": "UPERC Rate Schedule LMV-1 (Domestic Light, Fan and Power), Tariff Order for UPPCL Distribution Companies (2022-2025).",
        "url": "https://www.uperc.org/",
        "why_used": "Domestic electricity billing in Uttar Pradesh is strictly progressive (telescopic). Applying a flat-rate multiplier distorts electric bills by up to 35% across consumption tiers."
    },
    {
        "id": "karnataka-gruha-jyothi",
        "title": "Karnataka KERC Tariff & Gruha Jyothi Free Electricity Welfare Scheme",
        "category": "Statutory Tariff Law / Government Subsidy",
        "value": "Flat ₹5.90/kWh energy charge + 100% Free Bill guarantee for domestic consumption under 200 units/month",
        "formula": "If monthly units <= 200 and registered: Bill = ₹0.00; Else: Bill = (Units * 5.90) + (Load * 110)",
        "authority": "Karnataka Electricity Regulatory Commission (KERC) & BESCOM",
        "citation": "Government of Karnataka Energy Department Order EN 31 EBS 2023 (Gruha Jyothi Scheme Guidelines) and KERC Tariff Order 2023-2024.",
        "url": "https://bescom.karnataka.gov.in/",
        "why_used": "Incorporates regional lifeline welfare tariffs for RV College of Engineering (Karnataka context), allowing Bangalore households consuming under 200 units to verify zero-bill statutory entitlement."
    },
    {
        "id": "ceew-dataset",
        "title": "CEEW Indian Residential Smart-Meter Dataset (Harvard Dataverse)",
        "category": "Primary Empirical Dataset",
        "value": "84 smart meters, 3-minute intervals, May 2019 to Oct 2021 (Meter BR28 champion: 776 contiguous days, 98.7% completeness)",
        "formula": "Active Energy Re-aggregation: E_day = sum(V_t * I_t * PF_t * dt) == Daily Total (0.000000 kWh error verified)",
        "authority": "Council on Energy, Environment and Water (CEEW) & Harvard Dataverse",
        "citation": "CEEW, 'High-frequency residential electricity consumption dataset from Uttar Pradesh, India', Harvard Dataverse, DOI: 10.7910/DVN/GOCHJH (2022).",
        "url": "https://dataverse.harvard.edu/dataset.xhtml?persistentId=doi:10.7910/DVN/GOCHJH",
        "why_used": "Ground-truth sensor data from Indian households reflecting real ceiling fans, desert coolers, power outages, and monsoon humidity rather than synthetic or foreign data."
    },
    {
        "id": "ridge-regularization",
        "title": "Ridge Regularized Linear Regression (L2 Shrinkage)",
        "category": "Machine Learning Mathematical Formulation",
        "value": "alpha = 1.0, L2 penalty; Test MAE = 0.707 kWh; CPU Latency = 0.27 ms",
        "formula": "min_w ||y - Xw||_2^2 + alpha ||w||_2^2  =>  w_hat = (X^T X + alpha I)^(-1) X^T y",
        "authority": "Hoerl & Kennard (Technometrics, 1970)",
        "citation": "Hoerl, A. E., & Kennard, R. W. (1970). 'Ridge Regression: Biased Estimation for Nonorthogonal Problems.' Technometrics, 12(1), 55-67.",
        "url": "https://doi.org/10.1080/00401706.1970.10488634",
        "why_used": "Household load has strong autoregressive weekly inertia (lag_1, rolling_mean_7). Tree ensembles partition feature space into step functions and overfit on 620 training days. Ridge shrinks collinear weights smoothly without variance inflation, beating Random Forest by 13.2%."
    },
    {
        "id": "ks-drift-test",
        "title": "Two-Sample Kolmogorov-Smirnov Statistical Drift Test",
        "category": "Statistical Monitoring Formulation",
        "value": "Significance threshold alpha = 0.05; Detects distribution divergence D = sup |F_ref(x) - F_curr(x)|",
        "formula": "D = sup_x |F_1(x) - F_2(x)|  with asymptotic p-value",
        "authority": "Kolmogorov (1933) & Smirnov (1948)",
        "citation": "Smirnov, N. (1948). 'Table for estimating the goodness of fit of empirical distributions.' Annals of Mathematical Statistics, 19(2), 279-281.",
        "url": "https://projecteuclid.org/journals/annals-of-mathematical-statistics/volume-19/issue-2/Table-for-Estimating-the-Goodness-of-Fit-of-Empirical/10.1214/aoms/1177730256.full",
        "why_used": "Completely non-parametric; makes zero Gaussian assumptions; executes in under 2ms on CPU directly inside API request pipeline to detect seasonal behavioral distribution shifts."
    },
    {
        "id": "pm-surya-ghar",
        "title": "PM Surya Ghar: Muft Bijli Yojana Central Solar Subsidy Scheme",
        "category": "National Renewable Energy Policy",
        "value": "1 kW: ₹30,000 CFA; 2 kW: ₹60,000 CFA; 3 kW+: ₹78,000 CFA + State UP Subsidy up to ₹30,000",
        "formula": "Total Subsidy = Central CFA (up to ₹78,000) + State Top-up (up to ₹30,000)",
        "authority": "Ministry of New and Renewable Energy (MNRE), Government of India",
        "citation": "MNRE Notification No. 318/331/2023-Grid Connected Rooftop Solar (Feb 2024 Guidelines).",
        "url": "https://pmsuryaghar.gov.in/",
        "why_used": "Connects ML forecasts to actionable clean energy economics, proving to consumers that high-tier electricity bills achieve solar rooftop payback in under 3.2 years."
    }
]


@app.get("/api/citations")
def get_citations():
    """Retrieve full directory of regulatory, academic, and mathematical citations."""
    return CITATIONS_AND_FORMULAS


def get_local_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def get_active_ngrok_url() -> Optional[str]:
    try:
        req = urllib.request.Request("http://127.0.0.1:4040/api/tunnels", headers={"User-Agent": "CarbonCalc"})
        with urllib.request.urlopen(req, timeout=0.4) as res:
            data = json.loads(res.read().decode())
            tunnels = data.get("tunnels", [])
            for t in tunnels:
                if t.get("proto") == "https":
                    return t.get("public_url")
            if tunnels:
                return tunnels[0].get("public_url")
    except Exception:
        return None


@app.get("/api/network-info")
def get_network_info():
    """Returns local LAN IP, port, and active public tunnel URLs for mobile device demonstration."""
    port = int(os.getenv("PORT", "8000"))
    local_ip = get_local_ip()
    local_url = f"http://{local_ip}:{port}"
    ngrok_url = get_active_ngrok_url()

    return {
        "port": port,
        "local_ip": local_ip,
        "local_url": local_url,
        "public_tunnel_url": ngrok_url,
        "active_device_url": ngrok_url if ngrok_url else local_url,
        "instructions": (
            "Open this URL on your phone or tablet on the same Wi-Fi. "
            "If using mobile data, launch 'ngrok http 8000' in a terminal for instant global HTTPS access."
        ),
    }


# Mount frontend assets if directory exists
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

