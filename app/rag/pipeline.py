import re

from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import StrOutputParser

from app.rag.prompt import prompt
from app.rag.retriever import cached_retrieve
from app.config.config import LLM_MODEL, OPENAI_BASE_URL


llm = ChatOpenAI(
    model=LLM_MODEL,
    base_url=OPENAI_BASE_URL,
    temperature=0.1
)

chain = prompt | llm | StrOutputParser()


def run_rag(question: str):

    context, chunk_url_map = cached_retrieve(question)

    response = chain.invoke({
        "context": context,
        "question": question
    })

    # Extract cited chunks
    used_chunks = re.findall(r"\[CHUNK_\d+\]", response)

    if not used_chunks:
        return {
            "answer": response,
            "sources": []
        }

    used_urls = set()

    for chunk in used_chunks:
        chunk_id = chunk.strip("[]")
        url = chunk_url_map.get(chunk_id)

        if url and url != "Unknown":
            used_urls.add(url)
    
    response =  re.sub(r"\[CHUNK_\d+\]", "", response).strip()

    return {
        "question": question,
        "answer": response,
        "sources": list(used_urls),

    }


# def run_rag(question: str):

#     context = cached_retrieve(question)

#     print("\n===== USER QUESTION =====")
#     print(question)

#     print("\n===== RETRIEVED CONTEXT =====")
#     print(context[:1000])  # tránh spam terminal

#     response = chain.invoke({
#         "context": context,
#         "question": question
#     })

#     print("\n===== LLM ANSWER =====")
#     print(response)

#     return response