# AI Instruction Service

FastAPI service for retrieval and chat over indexed Frappe documentation using PGVector and LangChain.

## Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- Docker (for local PGVector)
- OpenAI-compatible API key and base URL

## 1. Install dependencies

From the project root:

```bash
uv venv
```

Activate the environment:

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Install project dependencies:

```bash
uv sync
```

## 2. Configure environment variables

Create a `.env` file in the project root:

```env
DB_CONNECTION=postgresql+psycopg://postgres:postgres@localhost:5433/rag_db
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_API_KEY=your_api_key_here
```

Notes:

- `COLLECTION_NAME`, `EMBEDDING_MODEL`, and `LLM_MODEL` are defined in `app/config/config.py`.
- Default collection is `frappe_docs`.

## 3. Docker architecture in this project

The Docker setup has 3 services:

- `db`: PostgreSQL + PGVector (`pgvector/pgvector:pg16`), exposed at `localhost:5433`
- `app`: FastAPI server (`uvicorn app.main:app`), exposed at `localhost:8000`
- `ingest`: one-shot indexing job (`python -m app.scripts.ingest_docs`), used only when initializing/re-indexing data

Main Docker files:

- `docker/docker-compose.yml`
- `docker/Dockerfile.app`
- `docker/Dockerfile.ingest`

## 4. Start DB and API

From the project root, build and start `db` + `app`:

```bash
docker compose -f docker/docker-compose.yml up -d --build db app
```

Check status:

```bash
docker compose -f docker/docker-compose.yml ps
```

View logs:

```bash
docker compose -f docker/docker-compose.yml logs -f db app
```

API endpoints:

- API root: `http://localhost:8000/`
- Swagger UI: `http://localhost:8000/docs`

## 5. Run ingestion (initial setup or re-index)

Run ingestion as a one-shot container (profile `setup`):

```bash
docker compose -f docker/docker-compose.yml --profile setup run --rm ingest
```

When finished successfully, the `ingest` container exits automatically.

If you want to ingest locally (outside Docker):

```bash
uv run python -m app.scripts.ingest_docs
```

## 6. Common Docker operations

Restart only API service:

```bash
docker compose -f docker/docker-compose.yml restart app
```

Stop all services:

```bash
docker compose -f docker/docker-compose.yml down
```

Stop and remove DB volume (this deletes all indexed data):

```bash
docker compose -f docker/docker-compose.yml down -v
```

Rebuild images after code/dependency changes:

```bash
docker compose -f docker/docker-compose.yml build --no-cache app ingest
```

## API usage

### POST `/chat`

Request:

```json
{
	"question": "How do I create a lead in Frappe CRM?"
}
```

Response:

```json
{
	"question": "How do I create a lead in Frappe CRM?",
	"answer": "..."
}
```

### POST `/retrieve`

Request:

```json
{
	"query": "How do I create a new lead in Frappe CRM?",
	"top_k": 5,
	"filters": {
		"module": "CRM"
	},
	"include_metadata": true
}
```

Response:

```json
{
	"query": "How do I create a new lead in Frappe CRM?",
	"results": [
		{
			"chunk_id": "chunk_10",
			"document_id": "doc_frappecrm_lead",
			"text": "...",
			"score": 0.91,
			"metadata": {
				"section_title": "Lead",
				"source_url": "https://docs.frappe.io/crm/lead",
				"chunk_index": 0,
				"module": "CRM",
				"feature": "Lead"
			}
		}
	],
	"retrieval_metadata": {
		"top_k_requested": 5,
		"results_returned": 1,
		"search_time_ms": 120,
		"knowledge_base": "frappe_docs",
		"applied_filters": {
			"module": "CRM"
		},
		"fallback_used": false,
		"retrieval_note": null
	}
}
```

## Troubleshooting

- If `/retrieve` returns empty results, run ingestion again.
- If metadata fields like `chunk_index` are `null`, old records may need re-ingestion.
- If DB connection fails, verify `DB_CONNECTION` in `.env` and check container health with:

```bash
docker compose -f docker/docker-compose.yml ps
```

- If API is up but request fails, inspect logs:

```bash
docker compose -f docker/docker-compose.yml logs -f app
```

