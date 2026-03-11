from fastapi import APIRouter, HTTPException

from app.services.rag_service import RAGService, RetrievalServiceError
from app.api.schemas import (
    ChatRequest,
    ChatResponse,
    RetrievalRequest,
    RetrievalResponse,
)

router = APIRouter()

rag_service = RAGService()


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):

    return rag_service.ask(request.question)


@router.post("/retrieve", response_model=RetrievalResponse, tags=["retrieval"])
def retrieve(request: RetrievalRequest):
    try:
        return rag_service.retrieve(
            query=request.query,
            top_k=request.top_k,
            filters=request.filters,
            include_metadata=request.include_metadata,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RetrievalServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc