# ==============================================================================
# CarbonCalc Production Containerization (Python 3.12 Slim)
# Multi-stage lightweight, non-root, security-hardened Dockerfile
# ==============================================================================

FROM python:3.12-slim AS base

# Prevent Python from writing .pyc files and enable unbuffered logging
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    APP_HOME=/app

WORKDIR ${APP_HOME}

# Install essential runtime libraries
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies first for layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    grep -v '^pywin32' requirements.txt > reqs.txt && \
    pip install --no-cache-dir -r reqs.txt && \
    rm reqs.txt

# Copy application source code and artifacts
COPY backend/ ./backend/
COPY src/ ./src/
COPY frontend/ ./frontend/
COPY models/ ./models/
COPY data/processed/ ./data/processed/
COPY reports/ ./reports/
COPY run.py .

# Create non-root system user for container security (least privilege)
RUN useradd -u 10001 -m -s /bin/bash appuser && \
    chown -R appuser:appuser ${APP_HOME}

USER appuser

# Expose FastAPI HTTP service port
EXPOSE 8000

# Docker healthcheck using the native FastAPI /health endpoint
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Launch production server via run.py (automatically respects cloud dynamic PORT env var)
CMD ["python", "run.py"]
