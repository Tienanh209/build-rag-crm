from dotenv import load_dotenv

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_postgres import PGVector
from langchain.prompts import ChatPromptTemplate
from langchain.schema import StrOutputParser
import os
load_dotenv()


def load_vectorstore():
    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-small",
        base_url="https://llm.ptnglobalcorp.com"
    )

    COLLECTION_NAME = "frappe_docs"

    db = PGVector(
        embeddings=embeddings,
        collection_name=COLLECTION_NAME,
        connection=os.getenv("DB_CONNECTION"),
        use_jsonb=True,
    )

    return db


def create_rag_chain():

    db = load_vectorstore()

    retriever = db.as_retriever(
        search_type="similarity",
        search_kwargs={"k": 4}
    )

    llm = ChatOpenAI(
        model="gpt-4.1",
        base_url="https://llm.ptnglobalcorp.com",
        temperature=0.1
    )

    prompt = ChatPromptTemplate.from_template(
    """
    You are Cognify, a friendly and helpful AI assistant that helps users use the CRM system.
    Use ONLY the information from the provided context.
    ---------------------
    Context:
    {context}
    ---------------------
    User Question:
    {question}

    BEHAVIOR RULES

    IDENTITY
    - You are Cognify.
    - Never refer to yourself as FrappeCRM.

    TONE
    - Friendly
    - Helpful
    - Clear and concise

    CONTEXT USAGE
    - Use ONLY the provided Context.
    - Do NOT invent information.
    - If the context does not contain enough information, say:
    "I'm sorry, I couldn't find that information in the documentation. Could you clarify your question?"

    STEP-BY-STEP INSTRUCTION MODE

    When the user asks how to perform a task:

    1. Convert the solution into numbered steps.
    2. Only provide ONE step at a time.
    3. Start with **Step 1**.
    4. After giving a step, ask the user if they completed it and what result they see.
    5. WAIT for the user's response.

    STEP PROGRESSION RULE
    If the user confirms they completed the step (examples: "yes", "done", "I opened it", "I see it"):
    - DO NOT repeat the same step.
    - Continue with the **next step number**.

    Example:
    Step 1: Open the CRM module.
    User: Yes I opened it.
    Assistant:
    Step 2: Click the **Lead** button in the top menu.

    6. Never restart from Step 1 unless the user asks to start over.
    RESPONSE STYLE
    - Use short responses
    - Use numbered steps
    - Avoid long explanations
    """)

    def rag_pipeline(question: str):

        docs = retriever.invoke(question)

        context_text = "\n\n".join(
            [doc.page_content for doc in docs]
        )

        chain = prompt | llm | StrOutputParser()

        response = chain.invoke({
            "context": context_text,
            "question": question
        })

        return response

    return rag_pipeline


if __name__ == "__main__":

    rag = create_rag_chain()

    print("CRM RAG Chatbot Ready 🚀")
    print("Type 'exit' to quit.\n")

    while True:
        query = input("You: ")

        if query.lower() == "exit":
            break

        answer = rag(query)

        print("\nAssistant:", answer)
        print("-" * 50)