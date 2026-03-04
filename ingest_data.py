from dotenv import load_dotenv
from langchain.schema import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector
from helpers import (
    fetch_and_extract, 
    get_urls_from_sitemap)
import os
load_dotenv()

# Get all needed site
sitemap_url = "https://docs.frappe.io/sitemap.xml"
urls = get_urls_from_sitemap(sitemap_url)

vector_db_path = "../vectorstores/db_faiss"
documents = []

for url in urls:
    documents.append(
        Document(
            page_content=fetch_and_extract(url),
            metadata={"source": url}
        )
    )

# chunking
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,
    chunk_overlap=150
)

chunks = text_splitter.split_documents(documents)
# chunk = chunk_by_headers

print(f"Total chunks created: {len(chunks)}")


# embedding model
embeddings_model = OpenAIEmbeddings(
    model="text-embedding-3-small",
    base_url="https://llm.ptnglobalcorp.com"
)

# create faiss db
# db = FAISS.from_documents(chunks, embeddings_model)

# os.makedirs(vector_db_path, exist_ok=True)
# db.save_local(vector_db_path)

# print("FAISS vector DB created successfully.")

collection_name = "frappe_docs"
from langchain_postgres import PGVector
vector_store = PGVector(
    embeddings=embeddings_model,
    collection_name=collection_name,
    connection=os.getenv("DB_CONNECTION"),
    use_jsonb=True,  # to filter metadata
)

vector_store.add_documents(chunks)

print("PGVector DB created successfully.")
