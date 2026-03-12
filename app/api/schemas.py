from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str


class ChatResponse(BaseModel):
    question: str
    answer: str
    sources: list[str]
    # chunks_used: list[str] | None = None

class RetrievalRequest(BaseModel):
    query: str = Field(..., description="Natural language query from the user")
    top_k: int = Field(default=5, ge=1, le=50, description="Maximum number of chunks to return")
    filters: dict[str, Any] | None = Field(
        default=None,
        description="Optional metadata filter for vector search (jsonb fields)",
    )
    include_metadata: bool = Field(
        default=True,
        description="Include chunk metadata in the response",
    )


class ChunkMetadata(BaseModel):
    section_title: str | None = None
    source_url: str | None = None
    chunk_index: int | None = None
    module: str | None = None
    feature: str | None = None


class RetrievedChunk(BaseModel):
    chunk_id: str | None = None
    document_id: str | None = None
    text: str
    score: float 
    metadata: ChunkMetadata | None = None


class RetrievalMetadata(BaseModel):
    top_k_requested: int
    results_returned: int
    search_time_ms: int
    knowledge_base: str
    applied_filters: dict[str, Any] | None = None
    fallback_used: bool = False
    retrieval_note: str | None = None


class RetrievalResponse(BaseModel):
    query: str
    results: list[RetrievedChunk]
    retrieval_metadata: RetrievalMetadata