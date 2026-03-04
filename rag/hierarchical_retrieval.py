import pickle
from langchain_openai import  OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
import os

with open("parent_store.pkl", "rb") as f:
        parent_store = pickle.load(f)


embeddings = OpenAIEmbeddings(
        model="text-embedding-3-small",
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        base_url="https://llm.ptnglobalcorp.com",
    )

vectorstore = FAISS.load_local(
        "faiss_index",
        embeddings,
        allow_dangerous_deserialization=True
    )
    

def hierarchical_retriever(query):

    child_docs = vectorstore.similarity_search(query, k=4)

    parent_ids = list(
        {doc.metadata["parent_id"] for doc in child_docs}
    )

    parents = [
        parent_store[parent_id]
        for parent_id in parent_ids
        if parent_id in parent_store
    ]

    return parents