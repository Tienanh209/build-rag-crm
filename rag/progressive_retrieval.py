from dotenv import load_dotenv
import os
from pathlib import Path
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

embeddings = OpenAIEmbeddings(
    model="text-embedding-3-small",
    openai_api_key=os.getenv("OPENAI_API_KEY"),
    base_url="https://llm.ptnglobalcorp.com",
)

parent_vectorstore = FAISS.load_local(
    str(BASE_DIR / "faiss_index_progressive/faiss_parent"),
    embeddings,
    allow_dangerous_deserialization=True
)

child_vectorstore = FAISS.load_local(
    str(BASE_DIR / "faiss_index_progressive/faiss_child"),
    embeddings,
    allow_dangerous_deserialization=True
)

def progressive_retriever(query):
    # STEP 1 — coarse
    parent_docs = parent_vectorstore.similarity_search(query, k=3)

    if not parent_docs:
        return []

    parent_ids = [doc.metadata["parent_id"] for doc in parent_docs]

    # STEP 2 — fine
    fine_docs = child_vectorstore.similarity_search(
        query,
        k=6,
        filter={"parent_id": {"$in": parent_ids}}
    )

    return fine_docs