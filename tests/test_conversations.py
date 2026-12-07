import os
from pathlib import Path
from uuid import uuid4
from langchain_core.messages import (
    HumanMessage,
    AIMessage,
)
from fastapi.testclient import TestClient

os.environ["DATABASE_BACKEND"] = "sqlite"

# Isolate API tests from real conversation data.
TEST_DB = (
   Path(__file__).resolve().parents[1]
    / "data"
    / "test_conversations.db"
)

os.environ["ASTRIX_MEMORY_DB"] = str(TEST_DB)

os.environ["DATABASE_BACKEND"] = "sqlite"

os.environ["ACCESS_DB_PATH"] = str(
    TEST_DB.parent / "test_conversations_access.db"
)

os.environ["AUDIT_DB_PATH"] = str(
    TEST_DB.parent / "test_conversations_audit.db"
)

os.environ["DEMO_PASSWORD"] = "conversation-test-password"
os.environ["SESSION_SECRET"] = "conversation-test-secret-" * 3
os.environ["SESSION_HTTPS_ONLY"] = "false"
os.environ["ADMIN_API_KEY"] = "conversation-test-admin-key"

from app.rag.workflow import agent_graph
from app.rag.memory import checkpointer
from app.main import app

client = TestClient(app)

THREAD_A = str(uuid4())
THREAD_B = str(uuid4())
UNKNOWN_THREAD = str(uuid4())


def config(thread_id):
    return {
        "configurable": {
            "thread_id": thread_id
        }
    }


def seed_conversation(thread_id, question, answer):

    agent_graph.update_state(
        config(thread_id),
        {
            "messages": [
                HumanMessage(content=question),

                AIMessage(
                    content=answer,
                    additional_kwargs={
                        "source_used": "private_kb",

                        "citations": [
                            {
                                "title": "it_handbook.md",
                                "url": "",
                                "type": "private_kb"
                            }
                        ],

                        "trace": [
                            "Router → KB",
                            "Conversation memory updated"
                        ],

                        "contextualized_question":
                            question,

                        "rewritten_query":
                            question
                    }
                )
            ]
        },
        as_node="save_response"
    )


def run_tests():

    response = client.post(
        "/api/auth/login",
        json={
            "password": "conversation-test-password"
        },
    )

    assert response.status_code == 200, response.text

    print("PASS: Owner authentication")
    seed_conversation(
        THREAD_A,
        "Which VPN client should I use?",
        "Use NovaSecure VPN."
    )

    seed_conversation(
        THREAD_B,
        "How do I reset my password?",
        "Use the self-service identity portal."
    )

    print("PASS: Test conversations seeded")

    # Test 1: List conversations.
    response = client.get("/api/conversations")

    assert response.status_code == 200

    conversations = response.json()["conversations"]

    ids = {
        item["conversation_id"]
        for item in conversations
    }

    assert THREAD_A in ids
    assert THREAD_B in ids

    print("PASS: List conversations")

    # Test 2: Restore conversation.
    response = client.get(
        f"/api/conversations/{THREAD_A}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["conversation_id"] == THREAD_A
    assert data["message_count"] == 2

    assert data["title"] == (
        "Which VPN client should I use?"
    )

    assert data["messages"][0]["role"] == "user"

    assert data["messages"][1]["role"] == (
        "assistant"
    )

    assert data["messages"][1]["content"] == (
        "Use NovaSecure VPN."
    )

    print("PASS: Restore conversation")

    # Test 3: Restore metadata.
    assistant = data["messages"][1]

    assert assistant["source_used"] == "private_kb"
    assert len(assistant["citations"]) == 1
    assert len(assistant["trace"]) == 2

    assert assistant["contextualized_question"] == (
        "Which VPN client should I use?"
    )

    print("PASS: Restore assistant metadata")

    # Test 4: Conversation isolation.
    response = client.get(
        f"/api/conversations/{THREAD_B}"
    )

    assert response.status_code == 200

    messages = response.json()["messages"]

    assert messages[0]["content"] == (
        "How do I reset my password?"
    )

    assert messages[1]["content"] == (
        "Use the self-service identity portal."
    )

    print("PASS: Conversation isolation")

    # Test 5: Unknown conversation.
    response = client.get(
        f"/api/conversations/{UNKNOWN_THREAD}"
    )

    assert response.status_code == 404

    print("PASS: Unknown conversation returns 404")

    # Test 6: Invalid UUID.
    response = client.get(
        "/api/conversations/invalid-id"
    )

    assert response.status_code == 422

    print("PASS: Invalid UUID returns 422")

    # Test 7: Pagination limit validation.
    response = client.get(
        "/api/conversations?limit=0"
    )

    assert response.status_code == 422

    response = client.get(
        "/api/conversations?limit=1"
    )

    assert response.status_code == 200

    assert len(
        response.json()["conversations"]
    ) == 1

    print("PASS: List limit validation")

    # Test 8: Delete conversation.
    response = client.delete(
        f"/api/conversations/{THREAD_A}"
    )

    assert response.status_code == 200

    response = client.get(
        f"/api/conversations/{THREAD_A}"
    )

    assert response.status_code == 404

    print("PASS: Delete conversation")

    # Test 9: Verify checkpoints were removed.
    assert checkpointer.get_tuple(
        config(THREAD_A)
    ) is None

    print("PASS: Checkpoints removed")

    # Test 10: Deletion isolation.
    response = client.get(
        f"/api/conversations/{THREAD_B}"
    )

    assert response.status_code == 200

    print("PASS: Other conversation preserved")

    # Test 11: Repeated deletion.
    response = client.delete(
        f"/api/conversations/{THREAD_A}"
    )

    assert response.status_code == 404

    print("PASS: Repeated deletion returns 404")

    print("\n" + "=" * 60)
    print("ALL 11 CONVERSATION API TESTS PASSED")
    print("No LLM calls were made.")
    print("=" * 60)


if __name__ == "__main__":

    try:
        run_tests()

    finally:
        # Remove synthetic test conversations.
        checkpointer.delete_thread(THREAD_A)
        checkpointer.delete_thread(THREAD_B)
