from langchain_core.prompts import ChatPromptTemplate

prompt = ChatPromptTemplate.from_template(
"""
You are a CRM documentation assistant.

Use the context below to answer the question.

Context:
{context}

Question:
{question}

Instructions:
- Answer clearly using natural language.
- If the answer involves instructions, present them as numbered steps.
- Always include the relevant documentation link from the context.
- When citing a source, write it as: (Source: URL)

Answer:
"""
)