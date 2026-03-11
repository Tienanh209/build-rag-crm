## AI Instruction Service

### Install 
uv init 
uv sync

docker ==> create pgvector

uv run python -m app.scripts.ingest_docs


### Run app

```bash
uvicorn app.main:app --reload
```

Swagger UI is available at `http://localhost:8000/docs`.

### Retrieval API (User Guide RAG)

- Method: `POST`
- Endpoint: `/retrieve`
- Purpose: orchestrate retrieval from vector database (PGVector)

#### Request body 

```json
{
	"query": "How do I create a new lead in FrappeCRM?",
	"query_embedding": [0.0183, -0.7821, 0.2911, 0.4872, -0.1029],
	"top_k": 5,
	"filters": {
		"product": "frappe_crm",
		"doc_type": "user_guide"
	},
	"include_metadata": true
}
```

#### Response body

```json
{
	"query": "How do I create a new lead in FrappeCRM?",
	"results": [
		{
			"chunk_id": "chunk_2103",
			"document_id": "doc_frappecrm_leads",
			"text": "To create a new Lead in FrappeCRM...",
			"score": 0.9421,
			"metadata": {
				"title": "Managing Leads in FrappeCRM",
				"section": "Creating a New Lead",
				"source_url": "https://docs.frappecrm.com/user-guide/leads"
			}
		}
	],
	"retrieval_metadata": {
		"top_k_requested": 5,
		"results_returned": 1,
		"search_time_ms": 128,
		"knowledge_base": "frappe_docs"
	}
}
```

#### cURL

```bash
curl -X POST "http://localhost:8000/retrieve" \
	-H "Content-Type: application/json" \
	-d '{
		"query": "How do I create a new lead in FrappeCRM?",
		"top_k": 5,
		"filters": {"product": "frappe_crm", "doc_type": "user_guide"},
		"include_metadata": true
	}'
```

### Notes

- If `query_embedding` is provided, retrieval uses vector-by-embedding search.
- If `query_embedding` is omitted, retrieval uses query-text similarity with relevance score.

