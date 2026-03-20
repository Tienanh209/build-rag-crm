from app.schemas.retrieval import (
	RetrievalRequest,
	RetrievalResponse,
)
from app.services.retriever import RetrievalServiceError, RetrievalService
from fastapi import APIRouter, HTTPException

router = APIRouter()

@router.post("/retrieve", response_model=RetrievalResponse, tags=["retrieval"])
def retrieve(request: RetrievalRequest):
	try:
		service = RetrievalService()
		return service.retrieve(
			query=request.query,
			top_k=request.top_k,
			filters=request.filters,
			include_metadata=request.include_metadata,
		)
	except ValueError as exc:
		raise HTTPException(status_code=400, detail=str(exc)) from exc
	except RetrievalServiceError as exc:
		raise HTTPException(status_code=503, detail=str(exc)) from exc
