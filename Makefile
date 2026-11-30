.PHONY: help install train test run demo clean docker-build docker-run quality-check drift-check drift-experiment retrain governance

help:
	@echo "Available commands:"
	@echo "  make install          Install project dependencies"
	@echo "  make train            Run model training, quality gates & MLflow registry pipeline"
	@echo "  make test             Run unit, integration & model-risk test suite"
	@echo "  make quality-check    Validate model performance quality gates"
	@echo "  make drift-check      Run statistical Kolmogorov-Smirnov data drift analysis"
	@echo "  make drift-experiment Run degradation benchmark across noise/bias/surge scenarios"
	@echo "  make retrain          Execute automated retraining trigger pipeline"
	@echo "  make governance       Run Pandera, Skops & Evidently governance audit"
	@echo "  make run              Launch FastAPI application and web dashboard"
	@echo "  make demo             Run real-time terminal model showcase & telemetry arena"
	@echo "  make docker-build     Build production Docker container"
	@echo "  make docker-run       Run production container on http://localhost:8000"
	@echo "  make clean            Remove bytecode and cache artifacts"

install:
	pip install -r requirements.txt

train:
	python3 src/train_models.py

test:
	python3 -m pytest tests/ -v

quality-check:
	python3 -c "import json; m=json.load(open('models/model_metadata.json')); qg=m.get('quality_gate', {}); print('Status:', qg.get('status')); assert qg.get('status') == 'PASSED'"

drift-check:
	python3 src/monitor_drift.py

drift-experiment:
	python3 src/drift_experiment.py

retrain:
	python3 src/trigger_retraining.py --force

governance:
	python3 src/governance_audit.py

run:
	python3 run.py

demo:
	python3 demo.py

docker-build:
	docker build -t carboncalc:latest .

docker-run:
	docker run -p 8000:8000 --name carboncalc-service carboncalc:latest

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache

