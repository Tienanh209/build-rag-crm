# AI Instruction Service

FastAPI service for retrieval and chat over indexed Frappe documentation using PGVector and LangChain.

## Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- Docker (required for Docker flow, optional for local flow if you use external Postgres)
- OpenAI-compatible API key and base URL

## 1. Configure environment variables

Create a `.env` file in the project root:

```env
DB_CONNECTION=postgresql+psycopg://postgres:postgres@localhost:5433/rag_db
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_API_KEY=your_api_key_here
```

Notes:

- `COLLECTION_NAME`, `EMBEDDING_MODEL`, and `LLM_MODEL` are defined in `app/config/config.py`.
- Default collection is `frappe_docs`.

## 2. Local setup and start

### 2.1 Install dependencies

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

### 2.2 Start database (if you want local app + Docker DB)

From the `docker` folder:

```bash
cd docker
docker compose up -d db
```

### 2.3 Ingest documents (local)

From the project root:

```bash
uv run python -m app.scripts.ingest_docs
```

### 2.4 Start API (local)

From the project root:

```bash
uv run uvicorn app.main:app --reload
```

API endpoints:

- API root: `http://localhost:8000/`
- Swagger UI: `http://localhost:8000/docs`

## 3. Docker setup and start

The Docker setup has 2 services:

- `db`: PostgreSQL + PGVector (`pgvector/pgvector:pg16`), exposed at `localhost:5433`
- `app`: FastAPI server with automatic initialization, exposed at `localhost:8000`

The `app` service automatically:

- Waits for the database to be ready
- Installs dependencies
- Initializes vector store
- Runs ingestion automatically when the collection is empty
- Starts the FastAPI application

Main Docker files:

- `docker/docker-compose.yml`: Orchestration configuration
- `docker/Dockerfile.app`: Application container image
- `docker/init.sh`: Startup script for initialization and application launch

### 3.1 Start with Docker Compose

**Start the entire project**:

```bash
cd docker
docker compose up -d
```

That's it! Docker will:

1. Build the application image
2. Start PostgreSQL database
3. Wait for database readiness
4. Start the FastAPI application

Check status:

```bash
docker compose ps
```

View logs:

```bash
docker compose logs -f app
```

API endpoints:

- API root: `http://localhost:8000/`
- Swagger UI: `http://localhost:8000/docs`
- Health check: `curl http://localhost:8000/`

### 3.2 Run ingestion manually (Docker)

If you want to force re-ingestion while containers are running:

```bash
docker compose exec app python -m app.scripts.ingest_docs
```

### 3.3 Stop and cleanup

Stop services:

```bash
docker compose down
```

Stop and remove data volumes:

```bash
docker compose down -v
```

### 3.4 Common Docker operations

Restart only API service:

```bash
docker compose restart app
```

Stop all services:

```bash
docker compose down
```

Stop and remove DB volume (this deletes all indexed data):

```bash
docker compose down -v
```

Rebuild app image after code/dependency changes:

```bash
docker compose build --no-cache app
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
docker compose ps
```

- If API is up but request fails, inspect logs:

```bash
docker compose logs -f app
```

