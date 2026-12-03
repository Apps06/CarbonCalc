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


def get_local_ip():
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def main():
    ensure_model_exists()
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    local_ip = get_local_ip()

    print("=" * 80)
    print("CarbonCalc MLOps Platform — Deployed & Serving Live Telemetry")
    print("=" * 80)
    print(f"  Local Browser:     http://localhost:{port}")
    print(f"  Interactive OpenAPI: http://localhost:{port}/docs")
    print(f"  Mobile / Same Wi-Fi: http://{local_ip}:{port}  (Open on any phone/tablet)")
    print(f"  Public 4G/5G Access: Run 'ngrok http {port}' for instant worldwide HTTPS")
    print("=" * 80)
    print("Press Ctrl+C to terminate server.\n")

    import uvicorn
    uvicorn.run("backend.main:app", host=host, port=port, reload=False)



if __name__ == "__main__":
    main()
