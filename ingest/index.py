from dotenv import load_dotenv
import os
import pickle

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

    # Build FAISS from child chunks
    vectorstore = FAISS.from_documents(
        documents=child_docs,
        embedding=embeddings
    )

    vectorstore.save_local("faiss_index")


    # Save parent mapping
    parent_dict = {
        doc.metadata["parent_id"]: doc
        for doc in parent_docs
    }

    with open("parent_store.pkl", "wb") as f:
        pickle.dump(parent_dict, f)

    print("Hierarchical FAISS index built successfully!")