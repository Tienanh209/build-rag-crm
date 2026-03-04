from dotenv import load_dotenv
import os
import pickle
from pathlib import Path

from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS

from .loader import load_json_dict
from .chunker import create_parent_docs, create_child_chunks

load_dotenv()


def build_index(json_path: str):

    data = load_json_dict(json_path)

    parent_docs = create_parent_docs(data)
    child_docs = create_child_chunks(parent_docs)


    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-small",
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        base_url="https://llm.ptnglobalcorp.com",
    )

    base_path = Path("faiss_index_progressive")
    base_path.mkdir(parents=True, exist_ok=True)

    # Build parent vectorstore
    parent_vectorstore = FAISS.from_documents(
        documents=parent_docs,
        embedding=embeddings
    )

    parent_vectorstore.save_local(str(base_path / "faiss_parent"))

    # Build child vectorstore
    child_vectorstore = FAISS.from_documents(
        documents=child_docs,
        embedding=embeddings
    )

    child_vectorstore.save_local(str(base_path / "faiss_child"))

    print("Progressive FAISS index built successfully!")