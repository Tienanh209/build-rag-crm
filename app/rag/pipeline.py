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

    context = cached_retrieve(question)

    response = chain.invoke({
        "context": context,
        "question": question
    })

    return response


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