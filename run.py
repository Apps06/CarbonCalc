#!/usr/bin/env python3
"""
CarbonCalc Execution Launcher
Starts the FastAPI application and serves the frontend dashboard.
"""
import sys
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "champion_model.joblib"


def ensure_model_exists():
    if not MODEL_PATH.exists():
        print("⚠️ Champion model not found. Running training pipeline first...")
        subprocess.run([sys.executable, "src/train_models.py"], check=True)


def main():
    ensure_model_exists()
    print("=" * 70)
    print("🌿 CarbonCalc: Smart-Meter Electricity & Carbon MLOps Platform")
    print("=" * 70)
    print("Starting server at: http://localhost:8000")
    print("API Documentation:  http://localhost:8000/docs")
    print("Press Ctrl+C to terminate.")
    print("=" * 70)

    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=False)


if __name__ == "__main__":
    main()
