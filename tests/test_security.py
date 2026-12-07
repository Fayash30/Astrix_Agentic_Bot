import os
import tempfile
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

os.environ["DATABASE_BACKEND"] = "sqlite"

with tempfile.TemporaryDirectory() as directory:

    os.environ["ASTRIX_MEMORY_DB"] = str(
        Path(directory) / "memory.db"
    )

    os.environ["AUDIT_DB_PATH"] = str(
        Path(directory) / "audit.db"
    )

    os.environ["DEMO_PASSWORD"] = "test-demo-password"
    os.environ["SESSION_SECRET"] = "test-secret-" * 5
    os.environ["ADMIN_API_KEY"] = "test-admin-key"
    os.environ["SESSION_HTTPS_ONLY"] = "false"
    os.environ["WEB_SEARCH_ENABLED"] = "false"

    from fastapi.testclient import TestClient
    from app.main import app
    from app.rag.memory import connection

    try:
        with TestClient(app) as client:

            thread_id = str(uuid4())

            with patch("app.api.routes.ask") as mock_ask:

                assert client.get(
                    "/api/health"
                ).status_code == 200

                print("PASS: Public health endpoint")

                assert client.get(
                    "/api/conversations"
                ).status_code == 401

                print("PASS: Anonymous history blocked")

                assert client.get(
                    f"/api/conversations/{thread_id}"
                ).status_code == 401

                print("PASS: Anonymous restoration blocked")

                assert client.delete(
                    f"/api/conversations/{thread_id}"
                ).status_code == 401

                print("PASS: Anonymous deletion blocked")

                assert client.post(
                    "/api/chat",
                    json={"question": "Hello Astrix"}
                ).status_code == 401

                mock_ask.assert_not_called()

                print("PASS: Unauthorized LLM calls blocked")

                assert client.post(
                    "/api/auth/login",
                    json={"password": "wrong-password"}
                ).status_code == 401

                print("PASS: Invalid password rejected")

                response = client.post(
                    "/api/auth/login",
                    json={"password": "test-demo-password"}
                )

                assert response.status_code == 200

                assert "astrix_session" in client.cookies

                print("PASS: Valid login creates session")

                assert client.get(
                    "/api/auth/session"
                ).json()["authenticated"] is True

                print("PASS: Session recognized")

                assert client.get(
                    "/api/conversations"
                ).status_code == 200

                print("PASS: Authenticated history accessible")

                response = client.post(
                    "/api/ingest",
                    headers={"x-admin-key": "wrong-key"},
                    files={
                        "file": (
                            "test.txt",
                            b"test content",
                            "text/plain"
                        )
                    }
                )

                assert response.status_code == 401

                print("PASS: Invalid admin key rejected")

                assert client.post(
                    "/api/auth/logout"
                ).status_code == 200

                assert client.get(
                    "/api/conversations"
                ).status_code == 401

                print("PASS: Logout blocks protected API")

                mock_ask.assert_not_called()

                print("\nALL 11 AUTHENTICATION TESTS PASSED")
                print("No LLM calls were made.")

    finally:
        connection.close()
