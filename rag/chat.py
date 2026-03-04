from dotenv import load_dotenv
import os
from langchain_openai import ChatOpenAI

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from .hierarchical_retrieval import hierarchical_retriever

load_dotenv()


def load_rag_chain():

    llm = ChatOpenAI(
        model="gpt-4.1",
        temperature=0,
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        base_url="https://llm.ptnglobalcorp.com",
    )

    prompt = ChatPromptTemplate.from_template("""
You are a helpful assistant answering questions about Frappe CRM.

Use ONLY the context below to answer.
If the answer is not in the context, say you don't know.

Context:
{context}

Question:
{question}
""")
    
    chain = (
        {
            "context": hierarchical_retriever,
            "question": lambda x: x
        }
        | prompt
        | llm
        | StrOutputParser()
    )

    return chain
