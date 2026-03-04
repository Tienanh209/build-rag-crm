# from ingest.index import build_index
# from rag.chat import load_rag_chain

from ingest.index_proressive import build_index
from rag.chat_progressive import load_rag_chain

# ===== BUILD INDEX (RUN ONCE) =====
# build_index("crawl_data/crm_docs.json")

qa = load_rag_chain()

while True:
    question = input("Ask: ")

    if question.lower() == "exit":
        break

    # LCEL 
    answer = qa.invoke(question)

    print("\nAnswer:\n", answer)