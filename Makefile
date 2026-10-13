.PHONY: help install train test run demo clean

help:
	@echo "Available commands:"
	@echo "  make install  Install project dependencies"
	@echo "  make train    Run model training and experiment tracking pipeline"
	@echo "  make test     Run unit and integration test suite"
	@echo "  make run      Launch FastAPI application and web dashboard"
	@echo "  make demo     Run real-time terminal model showcase & telemetry arena"
	@echo "  make clean    Remove bytecode and cache artifacts"

install:
	pip install -r requirements.txt

train:
	python3 src/train_models.py

test:
	python3 -m pytest tests/ -v

run:
	python3 run.py

demo:
	python3 demo.py

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache
