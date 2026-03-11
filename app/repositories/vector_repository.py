from langchain_postgres import PGVector
from langchain_openai import OpenAIEmbeddings
from dotenv import load_dotenv

load_dotenv()

from app.config.config import (
    DB_CONNECTION,
    EMBEDDING_MODEL,
    OPENAI_BASE_URL,
    COLLECTION_NAME
)


def load_vectorstore():

    embeddings = OpenAIEmbeddings(
        model=EMBEDDING_MODEL,
        base_url=OPENAI_BASE_URL
    )

    db = PGVector(
        embeddings=embeddings,
        collection_name=COLLECTION_NAME,
        connection=DB_CONNECTION,
        use_jsonb=True
    )

    return db