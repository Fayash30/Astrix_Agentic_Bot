import os
import tempfile
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

os.environ["DATABASE_BACKEND"] = "sqlite"

with tempfile.TemporaryDirectory() as directory:

    root = Path(directory)

    os.environ.update({
        "ASTRIX_MEMORY_DB": str(root / "memory.db"),
        "AUDIT_DB_PATH": str(root / "audit.db"),
        "ACCESS_DB_PATH": str(root / "access.db"),
        "DEMO_PASSWORD": "test-demo-password",
        "SESSION_SECRET": "test-secret-" * 5,
        "ADMIN_API_KEY": "test-admin-key",
        "SESSION_HTTPS_ONLY": "false",
        "GUEST_ACCESS_ENABLED": "true",
        "GUEST_QUESTION_LIMIT": "2",
        "GUEST_DAILY_QUESTION_LIMIT": "3",
        "WEB_SEARCH_ENABLED": "true",
    })

    from fastapi.testclient import TestClient

    from app.main import app
    from app.rag.memory import connection
    from app.rag.workflow import agent_graph

    from langchain_core.messages import (
        HumanMessage,
        AIMessage,
    )

    from app.services.access import claim_conversation

    def seed(conversation_id, owner_id=None):

        agent_graph.update_state(
            {
                "configurable": {
                    "thread_id": conversation_id
                }
            },
            {
                "messages": [
                    HumanMessage(content="Test question"),
                    AIMessage(content="Test answer"),
                ]
            },
            as_node="save_response"
        )

        if owner_id:
            claim_conversation(
                conversation_id,
                owner_id
            )


    try:

        with (
            TestClient(app) as owner,
            TestClient(app) as guest_a,
            TestClient(app) as guest_b,
        ):

            owner_id = str(uuid4())
            guest_a_thread = str(uuid4())
            guest_b_thread = str(uuid4())

            seed(owner_id)

            assert owner.post(
                "/api/auth/login",
                json={"password": "test-demo-password"}
            ).status_code == 200

            print("PASS: Owner login")

            for guest in (guest_a, guest_b):

                response = guest.post("/api/auth/guest")

                assert response.status_code == 200
                assert response.json()["role"] == "guest"

            print("PASS: Guest login without password")

            mock_result = {
                "answer": "Mock answer",
                "source_used": "direct",
                "trace": [],
                "citations": [],
            }

            with patch(
                "app.api.routes.ask",
                return_value=mock_result
            ) as mock_ask:

                # Guest A cannot claim a legacy owner chat.
                response = guest_a.post(
                    "/api/chat",
                    json={
                        "question": "Test question",
                        "conversation_id": owner_id
                    }
                )

                assert response.status_code == 404
                mock_ask.assert_not_called()

                print("PASS: Owner conversation protected")

                # Guest A creates an owned conversation.
                response = guest_a.post(
                    "/api/chat",
                    json={
                        "question": "Test question",
                        "conversation_id": guest_a_thread
                    }
                )

                assert response.status_code == 200

                seed(guest_a_thread)

                print("PASS: Guest conversation created")

                # Guest B creates a different conversation.
                response = guest_b.post(
                    "/api/chat",
                    json={
                        "question": "Test question",
                        "conversation_id": guest_b_thread
                    }
                )

                assert response.status_code == 200

                seed(guest_b_thread)

                print("PASS: Independent guest conversation")

                # Each guest sees only their own history.
                for guest, thread in [
                    (guest_a, guest_a_thread),
                    (guest_b, guest_b_thread),
                ]:

                    response = guest.get("/api/conversations")

                    assert response.status_code == 200

                    ids = {
                        item["conversation_id"]
                        for item in response.json()["conversations"]
                    }

                    assert ids == {thread}

                print("PASS: Guest history isolation")

                assert guest_b.get(
                    f"/api/conversations/{guest_a_thread}"
                ).status_code == 404

                print("PASS: Cross-guest restoration blocked")

                assert guest_b.delete(
                    f"/api/conversations/{guest_a_thread}"
                ).status_code == 404

                print("PASS: Cross-guest deletion blocked")

                assert guest_a.post(
                    "/api/ingest",
                    headers={
                        "x-admin-key": "test-admin-key"
                    },
                    files={
                        "file": (
                            "test.txt",
                            b"test content",
                            "text/plain"
                        )
                    }
                ).status_code == 403

                print("PASS: Guest upload blocked")

                # Guest A consumes the final global allowance.
                response = guest_a.post(
                    "/api/chat",
                    json={
                        "question": "Follow-up question",
                        "conversation_id": guest_a_thread
                    }
                )

                assert response.status_code == 200

                assert guest_a.get(
                    "/api/auth/session"
                ).json()["remaining_questions"] == 0

                print("PASS: Guest allowance exhausted")

                response = guest_b.post(
                    "/api/chat",
                    json={
                        "question": "Another question",
                        "conversation_id": guest_b_thread
                    }
                )

                assert response.status_code == 429

                assert mock_ask.call_count == 3

                print("PASS: Global demo budget enforced")

                # Owner history excludes guest conversations.
                response = owner.get("/api/conversations")

                ids = {
                    item["conversation_id"]
                    for item in response.json()["conversations"]
                }

                assert ids == {owner_id}

                print("PASS: Owner history isolation")

            print("\n" + "=" * 60)
            print("ALL 12 GUEST ACCESS TESTS PASSED")
            print("No external API calls were made.")
            print("=" * 60)

    finally:
        connection.close()
