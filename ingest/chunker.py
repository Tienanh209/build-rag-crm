import uuid
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


# =========================
# PARENT = 1 URL = 1 DOC
# =========================

def create_parent_docs(data: dict):

    parent_docs = []

    for url, content in data.items():

        parent_id = str(uuid.uuid4())

        # Get title
        title = "Unknown"
        if content.strip().startswith("#"):
            title = content.strip().split("\n")[0].replace("#", "").strip()

        metadata = {
            "parent_id": parent_id,
            "chunk_type": "parent",
            "title": title,
            "url": url
        }

        parent_docs.append(
            Document(
                page_content=content.strip(),
                metadata=metadata
            )
        )

    return parent_docs


# =========================
# CHILD CHUNK
# =========================

def create_child_chunks(parent_docs):

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=350,
        chunk_overlap=50
    )

    child_docs = []

    for parent_doc in parent_docs:

        splits = splitter.split_documents([parent_doc])

        for idx, split in enumerate(splits):
            split.metadata.update({
                "chunk_type": "child",
                "chunk_index": idx,
            })
            child_docs.append(split)

    return child_docs