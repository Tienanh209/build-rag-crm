import frappe
import requests
import json


def _current_user():
    user = frappe.session.user
    if not user or user == "Guest":
        frappe.throw("Authentication required", frappe.AuthenticationError)
    return user


def _rag_url():
    return frappe.conf.get("rag_api_url", "http://ai-app:8001")


@frappe.whitelist()
def chat_stream():

    # ------------------------------------------------------------------ #
    #  Receive POST, extract fields                               #
    # ------------------------------------------------------------------ #
    user = _current_user()
    payload = frappe.form_dict

    messages = payload.get("messages", [])
    if isinstance(messages, str):
        messages = json.loads(messages)

    conversation_id = (
        payload.get("conversation_id")
        or frappe.request.headers.get("X-Conversation-Id")
    )
    if not conversation_id:
        frappe.throw("conversation_id is required")

    current_msg_text = messages[-1].get("content", "") if messages else ""
    if not current_msg_text:
        frappe.throw("Message content is empty")

    # ------------------------------------------------------------------ #
    #  Insert user message to MariaDB                            #
    # ------------------------------------------------------------------ #
    frappe.get_doc({
        "doctype":      "Chat AI Message",
        "user":         user,
        "conversation": conversation_id,
        "role":         "user",
        "content":      current_msg_text,
    }).insert(ignore_permissions=True)
    frappe.db.commit()

    # ------------------------------------------------------------------ #
    #  Select last 4 history messages for this conversation       #
    # ------------------------------------------------------------------ #
    history_records = frappe.get_all(
        "Chat AI Message",
        filters={"conversation": conversation_id, "user": user},
        fields=["role", "content", "creation"],
        order_by="creation asc",
        limit=5,  # 4 history + the one just inserted
    )

    # Remove the message we just inserted to avoid duplication
    if history_records and history_records[-1].get("content") == current_msg_text:
        history_records = history_records[:-1]

    # Take only the last 4
    history_records = history_records[-4:]

    # ------------------------------------------------------------------ #
    # — Combine history + current message, | ; TODO: POST to /retrieve       #
    # ------------------------------------------------------------------ #
    query_parts = [record["content"] for record in history_records]
    query_parts.append(current_msg_text)
    combined_query = "\n".join(query_parts)

    try:
        retrieval_response = requests.post(
            f"{_rag_url()}/..TODO....",
            json={
                "query": combined_query,
                "top_k": 1,
            },
            timeout=15,
        )
        retrieval_response.raise_for_status()
        results = retrieval_response.json().get("results", [])

        if not results:
            frappe.throw("No results returned from RAG service")

        top_result = results[0]
        text       = top_result.get("text", "")
        source_url = top_result.get("metadata", {}).get("source_url", "")

    except requests.exceptions.Timeout:
        frappe.log_error("RAG API timed out", "Middleware Timeout")
        frappe.throw("The AI service took too long to respond. Please try again.")

    except requests.exceptions.RequestException:
        frappe.log_error(frappe.get_traceback(), "Middleware Request Error")
        frappe.throw("Could not reach the AI service. Please try again.")

    # ------------------------------------------------------------------ #
    # — TODO: Format result, return to frontend                     #
    # ------------------------------------------------------------------ #
    assistant_content = f"text: {text}\nsource: {source_url}"

    # ------------------------------------------------------------------ #
    #  — Save assistant reply to MariaDB                            #
    # ------------------------------------------------------------------ #
    frappe.get_doc({
        "doctype":      "Chat AI Message",
        "user":         user,
        "conversation": conversation_id,
        "role":         "assistant",
        "content":      assistant_content,
    }).insert(ignore_permissions=True)
    frappe.db.commit()

    return {"message": assistant_content}