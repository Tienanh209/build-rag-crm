# build-rag-crm

FastAPI service for CRM retrieval using PGVector.

## 1) Prerequisites

- Python 3.12+
- `uv` (for local development)
- Docker + Docker Compose (for container run)
- OpenAI-compatible API key

## 2) Environment variables

Create `.env` at project root:

```env
OPENAI_API_KEY=your-api-key
OPENAI_BASE_URL=your_base_url
DB_CONNECTION=postgresql+psycopg2://postgres:postgres@localhost:[port]/[name_db]
```

Notes:

- Local run uses `DB_CONNECTION` from `.env`.
- Docker Compose overrides `DB_CONNECTION` inside container to use `vector-db`.

## 3) Run locally (without app container)

1. Create and activate virtual environment:

```bash
uv venv
source .venv/bin/activate
```

2. Install dependencies from `pyproject.toml`:

```bash
uv sync
```

3. Start PostgreSQL + pgvector:

```bash
docker run -d \
  --name pgvector \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=[name_db] \
  -p [port]:[port] \
  pgvector/pgvector:pg16
```

4. Start API:

```bash
uv run uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

## 4) Run with Docker Compose (recommended)

From project root:

```bash
docker compose -f docker/docker-compose.yml up --build
```

This starts:

- `vector-db` (pgvector)
- `ai-service` (FastAPI app)

`ai-service` runs `docker/init.sh`, which:

- waits for DB readiness
- installs app dependencies via `pip install .`
- initializes vector store
- evaluates ingestion policy and runs ingestion if needed
- starts FastAPI on port `8001`

Useful env flag for startup behavior:

- `RUN_INGESTION_ON_STARTUP=auto|true|false` (default `auto`)

## 5) API quick check

Health check:

```bash
curl http://localhost:8001/health
```

Retrieval API:

```bash
curl -X POST http://localhost:8001/api/retrieve \
  -H "Content-Type: application/json" \
  -d '{
    "query": "How to create a lead?",
    "top_k": 4,
    "filters": null,
    "include_metadata": true
  }'
```

## 6) Stop services

- If using `docker run` for DB:

```bash
docker rm -f pgvector
```

- If using Compose:

```bash
docker compose -f docker/docker-compose.yml down
```
