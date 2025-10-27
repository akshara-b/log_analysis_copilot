# Multi-stage Dockerfile for Log Copilot
FROM python:3.11-slim as base

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Backend stage
FROM base as backend

WORKDIR /app/backend

# Copy backend requirements
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend code
COPY backend/ .

# Expose backend port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# Run backend
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]

# Frontend stage
FROM base as frontend

WORKDIR /app

# Copy frontend requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy frontend code
COPY app.py .

# Expose Streamlit port
EXPOSE 8501

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

# Run Streamlit
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]

# Indexer stage
FROM base as indexer

WORKDIR /app

# Copy indexer requirements
COPY indexer/requirements.txt ./indexer/
RUN pip install --no-cache-dir -r indexer/requirements.txt

# Copy indexer code
COPY indexer/ ./indexer/

# Health check - verify indexer is running
HEALTHCHECK --interval=60s --timeout=10s --start-period=30s --retries=3 \
    CMD pgrep -f indexer.py || exit 1

# Run indexer
WORKDIR /app/indexer
CMD ["python", "indexer.py"]
