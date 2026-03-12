#!/bin/bash

set -e

log() {
    echo "[init] $1"
}

log "Waiting for PostgreSQL..."
for attempt in $(seq 1 30); do
    if python -c "import psycopg; psycopg.connect(host='db', port=5432, user='postgres', password='postgres', dbname='rag_db', connect_timeout=3).close()" >/dev/null 2>&1; then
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
pip install -e .

log "Initializing vector store..."
python -c "from app.repositories.vector_repository import load_vectorstore; load_vectorstore()" || true

INGEST_MODE="${RUN_INGESTION_ON_STARTUP:-auto}"
SHOULD_INGEST="false"

if [ "$INGEST_MODE" = "true" ]; then
    SHOULD_INGEST="true"
elif [ "$INGEST_MODE" != "false" ] && python -c "
import os
import psycopg

connection = os.environ['DB_CONNECTION'].replace('postgresql+psycopg://', 'postgresql://', 1)

with psycopg.connect(connection) as conn:
    with conn.cursor() as cur:
        cur.execute(\"SELECT to_regclass('public.langchain_pg_collection')\")
        collection_table = cur.fetchone()[0]
        cur.execute(\"SELECT to_regclass('public.langchain_pg_embedding')\")
        embedding_table = cur.fetchone()[0]

        if not collection_table or not embedding_table:
            raise SystemExit(0)

        cur.execute(
            \"\"\"
            SELECT COUNT(*)
            FROM langchain_pg_embedding AS embedding
            JOIN langchain_pg_collection AS collection
              ON embedding.collection_id = collection.uuid
            WHERE collection.name = %s
            \"\"\",
            ('frappe_docs',),
        )
        raise SystemExit(0 if cur.fetchone()[0] == 0 else 1)
"; then
    SHOULD_INGEST="true"
fi

if [ "$SHOULD_INGEST" = "true" ]; then
    log "Running document ingestion..."
    python -m app.scripts.ingest_docs
else
    log "Skipping ingestion."
fi

log "Starting FastAPI on http://localhost:8000"
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
