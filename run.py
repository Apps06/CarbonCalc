#!/usr/bin/env python3
import os
import subprocess
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "champion_model.joblib"


def ensure_model_exists():
    if not MODEL_PATH.exists():
        print("No trained model found. Running training pipeline...")
        subprocess.run([sys.executable, "src/train_models.py"], check=True)


def main():
    ensure_model_exists()
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))

    print(f"Starting CarbonCalc at http://{host}:{port}")
    print(f"API docs at http://{host}:{port}/docs")
    print("Press Ctrl+C to stop.")

    import uvicorn
    uvicorn.run("backend.main:app", host=host, port=port, reload=False)



if __name__ == "__main__":
    main()
