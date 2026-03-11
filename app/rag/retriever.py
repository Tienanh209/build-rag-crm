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

    context = "\n\n".join(
        [doc.page_content for doc in docs]
    )

    return context