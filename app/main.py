from fastapi import FastAPI

from app.api.routes import router


app = FastAPI(
    title="CRM RAG AI Service",
    version="1.0"
)

app.include_router(router)


@app.get("/")
def health():
    return {"status": "ok"}