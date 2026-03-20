import os

import psycopg2

from app.repositories.vector_repository import (
    get_db_connection_for_psycopg2,
    get_default_collection_name,
)
from app.services.indexer import run_indexing

DEFAULT_LOCK_ID = 94612031
USE_INGEST_LOCK = True


def should_ingest(cur, ingest_mode: str, collection_name: str) -> bool:
    """Return whether ingestion should run for the current startup."""
    if ingest_mode == "true":
        return True
    if ingest_mode == "false":
        return False

    cur.execute("SELECT to_regclass('public.langchain_pg_collection')")
    collection_table = cur.fetchone()[0]
    cur.execute("SELECT to_regclass('public.langchain_pg_embedding')")
    embedding_table = cur.fetchone()[0]

    if not collection_table or not embedding_table:
        return True

    cur.execute(
        """
        SELECT COUNT(*)
        FROM langchain_pg_embedding AS embedding
        JOIN langchain_pg_collection AS collection
          ON embedding.collection_id = collection.uuid
        WHERE collection.name = %s
        """,
        (collection_name,),
    )
    return cur.fetchone()[0] == 0


def run_startup_ingestion() -> None:
    lock_id = DEFAULT_LOCK_ID
    ingest_mode = os.environ.get("RUN_INGESTION_ON_STARTUP", "auto").strip().lower()
    collection_name = get_default_collection_name()

    connection = get_db_connection_for_psycopg2()

    with psycopg2.connect(connection) as conn:
        with conn.cursor() as cur:
            if USE_INGEST_LOCK:
                cur.execute("SELECT pg_advisory_lock(%s)", (lock_id,))

            try:
                if should_ingest(cur, ingest_mode, collection_name):
                    print("[init] Running document ingestion...")
                    run_indexing()
                else:
                    print("[init] Skipping ingestion.")
            finally:
                if USE_INGEST_LOCK:
                    cur.execute("SELECT pg_advisory_unlock(%s)", (lock_id,))


if __name__ == "__main__":
    run_startup_ingestion()
