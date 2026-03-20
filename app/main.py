from fastapi import FastAPI

from app.api.retrieval import router as retrieval_router

app = FastAPI(title="AI Service API", version="1.0.0")

app.include_router(retrieval_router, prefix="/api")


@app.get("/health", tags=["health"])
def health_check():
	return {"status": "ok"}
