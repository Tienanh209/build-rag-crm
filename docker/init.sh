#!/bin/bash

set -e

log() {
    echo "[init] $1"
}

log "Waiting for PostgreSQL..."
for attempt in $(seq 1 30); do
    if python -c "import os, psycopg2; dsn = os.environ['DB_CONNECTION'].replace('postgresql+psycopg://', 'postgresql://', 1).replace('postgresql+psycopg2://', 'postgresql://', 1); conn = psycopg2.connect(dsn, connect_timeout=3); conn.close()" >/dev/null 2>&1; then
        break
    fi
    if [ "$attempt" -eq 30 ]; then
        echo "Database is not ready after 30 attempts" >&2
        exit 1
    fi
    sleep 2
done

log "Installing Python dependencies..."
pip install --upgrade pip setuptools
pip install .

log "Initializing vector store..."
python -c "from app.repositories.vector_repository import load_vectorstore; load_vectorstore()" || true

log "Evaluating ingestion policy..."
python -m app.services.startup_ingestion

log "Starting FastAPI on http://localhost:8001"
exec uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
