from functools import lru_cache
from app.repositories.vector_repository import load_vectorstore


db = load_vectorstore()

retriever = db.as_retriever(
    search_type="similarity",
    search_kwargs={"k": 4}
)


@lru_cache(maxsize=128)
def cached_retrieve(query: str):

    docs = retriever.invoke(query)

    context_blocks = []
    chunk_url_map = {}

    for index, doc in enumerate(docs, start=1):

        chunk_id = f"CHUNK_{index}"
        url = doc.metadata.get("source_url", "Unknown")

        chunk_url_map[chunk_id] = url

        context_blocks.append(
            f"[{chunk_id}]\n"
            f"URL: {url}\n"
            f"{doc.page_content}"
        )

    context = "\n\n---\n\n".join(context_blocks)

    return context, chunk_url_map