from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector

from app.core.config import (
    COLLECTION_NAME,
    DB_CONNECTION,
    EMBEDDING_MODEL,
    OPENAI_BASE_URL,
)


def get_default_collection_name() -> str:
    return COLLECTION_NAME


def get_db_connection_for_psycopg2() -> str:
    """Return psycopg2-compatible PostgreSQL DSN."""
    if not DB_CONNECTION:
        raise ValueError("DB_CONNECTION is missing")

    return (
        DB_CONNECTION.replace("postgresql+psycopg://", "postgresql://", 1)
        .replace("postgresql+psycopg2://", "postgresql://", 1)
    )


def _build_embeddings() -> OpenAIEmbeddings:
    if not OPENAI_BASE_URL:
        raise ValueError("OPENAI_BASE_URL is missing")

    return OpenAIEmbeddings(
        model=EMBEDDING_MODEL,
        base_url=OPENAI_BASE_URL,
    )


def load_vectorstore() -> PGVector:
    """Create and return PGVector store configured for the CRM knowledge base."""
    if not DB_CONNECTION:
        raise ValueError("DB_CONNECTION is missing")

    embeddings = _build_embeddings()

    return PGVector(
        embeddings=embeddings,
        collection_name=COLLECTION_NAME,
        connection=DB_CONNECTION,
        use_jsonb=True,
    )
