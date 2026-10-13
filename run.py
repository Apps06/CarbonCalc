#!/usr/bin/env python3
import sys
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "champion_model.joblib"


def ensure_model_exists():
    if not MODEL_PATH.exists():
        print("No trained model found. Running training pipeline...")
        subprocess.run([sys.executable, "src/train_models.py"], check=True)


def main():
    ensure_model_exists()
    print("Starting CarbonCalc at http://localhost:8000")
    print("API docs at http://localhost:8000/docs")
    print("Press Ctrl+C to stop.")

    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=False)


if __name__ == "__main__":
    main()
