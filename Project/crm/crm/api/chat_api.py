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



# ── Save message after streaming completes (called by onFinish in ChatView) ───
@frappe.whitelist()
def save_message(conversation_id, role, content):
    """Aligns with the new bubble-per-row schema"""
    user = _current_user()

    if not conversation_id:
        return {"success": False}

    owner = frappe.db.get_value("Chat AI Conversation", conversation_id, "user")
    if owner != user:
        frappe.throw("Not authorised", frappe.PermissionError)

    try:
        frappe.get_doc({
            "doctype":      "Chat AI Message",
            "user":         user,
            "conversation": conversation_id,
            "role":         role,        # 'user' or 'assistant'
            "content":      (content or "").strip(),
        }).insert(ignore_permissions=True)
        frappe.db.commit()
    except Exception as exc:
        frappe.db.rollback()
        frappe.log_error(str(exc), "Chat AI – save_message")

    return {"success": True}

# ── Conversation CRUD 

@frappe.whitelist()
def get_conversations():
    user = _current_user()
    rows = frappe.get_all(
        "Chat AI Conversation",
        filters={"user": user},
        fields=["name as id", "title as name", "creation as createdAt"],
        order_by="creation asc",
    )
    return {"conversations": rows}


@frappe.whitelist()
def create_conversation(name="New Conversation"):
    user = _current_user()
    doc = frappe.get_doc({
        "doctype": "Chat AI Conversation",
        "user":    user,
        "title":   (name or "New Conversation").strip(),
    })
    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    return {"conversation": {"id": doc.name, "name": doc.title, "createdAt": str(doc.creation)}}


@frappe.whitelist()
def rename_conversation(conversation_id, name):
    user = _current_user()
    doc = frappe.get_doc("Chat AI Conversation", conversation_id)
    if doc.user != user:
        frappe.throw("Not authorised", frappe.PermissionError)
    doc.title = (name or "").strip()
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    return {"conversation": {"id": doc.name, "name": doc.title}}


@frappe.whitelist()
def delete_conversation(conversation_id):
    user = _current_user()
    owner = frappe.db.get_value("Chat AI Conversation", conversation_id, "user")
    if not owner:
        return {"success": True}
    if owner != user:
        frappe.throw("Not authorised", frappe.PermissionError)
    try:
        frappe.db.delete("Chat AI Message",      {"conversation": conversation_id})
        frappe.db.delete("Chat AI Conversation", {"name": conversation_id})
        frappe.db.commit()
    except Exception as exc:
        frappe.db.rollback()
        frappe.log_error(str(exc), "Chat AI – delete_conversation")
        frappe.throw("Could not delete conversation — please try again.")
    return {"success": True}


@frappe.whitelist()
def get_chat_history(conversation_id):
    user = _current_user()
    # Verify ownership via the Conversation
    owner = frappe.db.get_value("Chat AI Conversation", conversation_id, "user")
    if not owner:
        frappe.throw("Conversation not found", frappe.DoesNotExistError)
    if owner != user:
        frappe.throw("Not authorised", frappe.PermissionError)

    return frappe.get_all(
        "Chat AI Message",
        filters={"conversation": conversation_id},  # ownership already verified above
        fields=["name as id", "role", "content", "creation as createdAt"],
        order_by="creation asc",
    )

# ── One-time bootstrap ────────────────────────────────────────────────────────
def setup_doctypes():
    #  Chat AI Conversation (The 'Conversations' table)
    if not frappe.db.exists("DocType", "Chat AI Conversation"):
        frappe.get_doc({
            "doctype": "DocType",
            "name": "Chat AI Conversation",
            "module": "FCRM",
            "custom": 1,
            "fields": [
                {"fieldname": "user", "fieldtype": "Link", "options": "User", "label": "User", "reqd": 1},
                {"fieldname": "title", "fieldtype": "Data", "label": "Title", "reqd": 1},
            ],
            "permissions": [
                {"role": "Accounts User", "read": 1, "write": 1, "create": 1, "delete": 1},
            ],
        }).insert(ignore_permissions=True)

    #  Chat AI Message (The 'Messages' table)
    # a 'role' field and change 'message/reply' to a single 'content' field automatically, avoid garbage data
    if not frappe.db.exists("DocType", "Chat AI Message"):
        frappe.get_doc({
            "doctype": "DocType",
            "name": "Chat AI Message",
            "module": "FCRM",
            "custom": 1,
            "fields": [
                {"fieldname": "user", "fieldtype": "Link", "options": "User", "label": "User", "reqd": 1},
                {"fieldname": "conversation", "fieldtype": "Link", "options": "Chat AI Conversation", "label": "Conversation", "reqd": 1},
                {
                    "fieldname": "role", 
                    "fieldtype": "Select", 
                    "options": "user\nassistant", # This maps to 'role' TEXT column
                    "label": "Role", 
                    "reqd": 1
                },
                {"fieldname": "content", "fieldtype": "Long Text", "label": "Content", "reqd": 1},
            ],
            "permissions": [
                {"role": "Accounts User", "read": 1, "write": 1, "create": 1, "delete": 1},
            ],
        }).insert(ignore_permissions=True)

    frappe.db.commit()