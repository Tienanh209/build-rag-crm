from time import perf_counter
import hashlib

from app.rag.pipeline import run_rag
from app.config.config import COLLECTION_NAME
from app.repositories.vector_repository import load_vectorstore


class RetrievalServiceError(Exception):
    """Raised when vector retrieval cannot be completed."""


class RAGService:

    @staticmethod
    def _extract_module_feature(source_url: str | None) -> tuple[str | None, str | None]:
        if not source_url:
            return None, None

        # Expected URLs look like: https://docs.frappe.io/crm/lead
        parts = [p for p in source_url.strip("/").split("/") if p]
        if len(parts) < 2:
            return None, None

        module = parts[-2].upper()
        feature = parts[-1].replace("-", " ").title()
        return module, feature

    def __init__(self):
        self.db = load_vectorstore()

    def ask(self, question: str):

        result = run_rag(question)

        return {
            "question": result["question"],
            "answer": result["answer"],
            "sources": result["sources"]
        }

    def retrieve(
        self,
        query: str,
        top_k: int,
        filters: dict | None,
        include_metadata: bool,
    ):
        start_time = perf_counter()
        fallback_used = False
        retrieval_note = None

        try:
            # primary search
            scored_docs = self.db.similarity_search_with_relevance_scores(
                query=query,
                k=top_k,
                filter=filters,
            )

            # fallback if filter doesn't match
            if filters is not None and len(scored_docs) == 0:
                fallback_used = True
                retrieval_note = (
                    "No results matched provided filters; returned nearest results without filters."
                )
                scored_docs = self.db.similarity_search_with_relevance_scores(
                    query=query,
                    k=top_k,
                )

        except Exception as exc:
            raise RetrievalServiceError(
                f"Vector retrieval failed. Verify DB connection, collection, and filters. Root cause: {exc}"
            ) from exc

        elapsed_ms = int((perf_counter() - start_time) * 1000)

        results = []

        for doc, score in scored_docs:

            metadata = dict(doc.metadata or {})

            source_url = metadata.get("source_url") or metadata.get("source")

            module, feature = self._extract_module_feature(source_url)

            document_id = metadata.get("document_id") or metadata.get("doc_id")
            
            chunk_id = metadata.get("chunk_id") or metadata.get("id")

            chunk_index = metadata.get("chunk_index")

            normalized_metadata = {
                "section_title": metadata.get("section_title") or feature,
                "source_url": source_url,
                "chunk_index": chunk_index,
                "module": metadata.get("module") or module,
                "feature": metadata.get("feature") or feature,
            }

            results.append(
                {
                    "chunk_id": chunk_id,
                    "document_id": document_id,
                    "text": doc.page_content,
                    "score": float(score),
                    "metadata": normalized_metadata if include_metadata else None,
                }
            )

        return {
            "query": query,
            "results": results,
            "retrieval_metadata": {
                "top_k_requested": top_k,
                "results_returned": len(results),
                "search_time_ms": elapsed_ms,
                "knowledge_base": COLLECTION_NAME,
                "applied_filters": filters,
                "fallback_used": fallback_used,
                "retrieval_note": retrieval_note,
            },
        }