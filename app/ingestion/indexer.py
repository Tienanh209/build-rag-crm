from datetime import datetime, timezone
import uuid

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.ingestion.crawler import fetch_and_extract
from app.ingestion.sitemap import get_urls_from_sitemap
from app.repositories.vector_repository import load_vectorstore
from urllib.parse import urlparse


def generate_document_id(url: str) -> str:
    path = urlparse(url).path
    slug = path.strip("/").replace("/", "_")
    return f"doc_frappe{slug}"

def run_indexing():

    sitemap_url = "https://docs.frappe.io/sitemap.xml"

    urls = get_urls_from_sitemap(sitemap_url)

    urls.append(
        "https://docs.frappe.io/crm/introduction/installation"
    )

    documents = []

    for url in urls:

        content, title = fetch_and_extract(url)

        document_id =  generate_document_id(url)
        documents.append(
            Document(
                page_content=content,
                metadata={
                    "document_id": document_id,
                    "source_url": url,
                    "section_title": title if title else "Untitled",
                    "ingestion_timestamp": datetime.now(timezone.utc).isoformat()
                }
            )
        )

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )

    chunks = text_splitter.split_documents(documents)

    # Add chunk_id and chunk_index
    doc_chunk_counter = {}
    chunk_counter = 0
    
    for chunk in chunks:

        doc_id = chunk.metadata["document_id"]

        if doc_id not in doc_chunk_counter:
            doc_chunk_counter[doc_id] = 0

        chunk_index = doc_chunk_counter[doc_id]

        chunk.metadata["chunk_index"] = chunk_index

        chunk.metadata["chunk_id"] = f"chunk_{chunk_counter}"

        doc_chunk_counter[doc_id] += 1
        chunk_counter += 1

    db = load_vectorstore()

    db.add_documents(chunks)

    print(f"Indexed {len(chunks)} chunks")