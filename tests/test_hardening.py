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
        "UPLOAD_DIR": str(root / "uploads"),
        "DEMO_PASSWORD": "test-demo-password",
        "SESSION_SECRET": "test-secret-" * 5,
        "ADMIN_API_KEY": "test-admin-key",
        "SESSION_HTTPS_ONLY": "false",
        "WEB_SEARCH_ENABLED": "false",
        "MAX_UPLOAD_BYTES": "1024",
    })

    from fastapi.testclient import TestClient
    from app.main import app
    from app.api.routes import operation_lock
    from app.rag.memory import connection
    from app.rag import workflow

    try:
        with TestClient(app) as client:

            headers = {
                "x-admin-key": "test-admin-key"
            }

            response = client.post(
                "/api/auth/login",
                json={"password": "test-demo-password"}
            )

            assert response.status_code == 200

            with (
                patch("app.api.routes.ask") as mock_ask,
                patch("app.api.routes.add_documents") as mock_add,
                patch.object(workflow, "llm") as mock_llm,
                patch.object(
                    workflow, "web_search_tool"
                ) as mock_web,
            ):

                # 1. Reject cross-origin requests.
                response = client.post(
                    "/api/chat",
                    headers={
                        "Origin": "https://untrusted.example"
                    },
                    json={"question": "Hello Astrix"}
                )

                assert response.status_code == 403, (
                    f"Expected 403, received {response.status_code}. "
                    f"Response: {response.text}"
                )

                mock_ask.assert_not_called()
                print("PASS: Cross-origin request blocked")

                # 2. Security headers.
                response = client.get("/api/health")

                assert response.headers[
                    "X-Content-Type-Options"
                ] == "nosniff"

                assert response.headers[
                    "Cache-Control"
                ] == "no-store"

                print("PASS: Security headers")

                # 3. Unsupported upload.
                response = client.post(
                    "/api/ingest",
                    headers=headers,
                    files={
                        "file": (
                            "test.exe",
                            b"test",
                            "application/octet-stream"
                        )
                    }
                )

                assert response.status_code == 400
                print("PASS: Unsupported upload rejected")

                # 4. Oversized upload.
                response = client.post(
                    "/api/ingest",
                    headers=headers,
                    files={
                        "file": (
                            "large.txt",
                            b"x" * 1025,
                            "text/plain"
                        )
                    }
                )

                assert response.status_code == 413
                print("PASS: Oversized upload rejected")

                # 5. Empty upload.
                response = client.post(
                    "/api/ingest",
                    headers=headers,
                    files={
                        "file": (
                            "empty.txt",
                            b"",
                            "text/plain"
                        )
                    }
                )

                assert response.status_code == 400
                print("PASS: Empty upload rejected")

                # 6. Failed uploads cleaned up.
                assert not list(
                    (root / "uploads").glob("*")
                )

                print("PASS: Failed upload cleanup")

                # 7. Ingestion rate limiting.
                response = client.post(
                    "/api/ingest",
                    headers=headers,
                    files={
                        "file": (
                            "another.txt",
                            b"test",
                            "text/plain"
                        )
                    }
                )

                assert response.status_code == 429
                print("PASS: Ingestion rate limit enforced")

                # 8 and 9. Concurrent operations.
                operation_lock.acquire()

                try:
                    response = client.post(
                        "/api/chat",
                        json={"question": "Hello Astrix"}
                    )

                    assert response.status_code == 409
                    print("PASS: Concurrent chat blocked")

                    response = client.delete(
                        f"/api/conversations/{uuid4()}"
                    )

                    assert response.status_code == 409
                    print("PASS: Concurrent deletion blocked")

                finally:
                    operation_lock.release()

                # 10. Empty retrieval skips LLM grading.
                result = workflow.grade_kb({
                    "kb_docs": [],
                    "trace": [],
                })

                assert result["kb_grade"] == "weak"
                print("PASS: Empty retrieval skips LLM")

                # 11. Disabled web fallback.
                assert workflow.after_kb({
                    "kb_grade": "weak"
                }) == "insufficient"

                print("PASS: External fallback disabled")

                # 12. Direct web invocation blocked.
                try:
                    workflow.search_web({
                        "current_query": "test"
                    })
                except RuntimeError:
                    print("PASS: Disabled web search blocked")
                else:
                    raise AssertionError(
                        "Web search should be disabled"
                    )

                mock_ask.assert_not_called()
                mock_add.assert_not_called()
                mock_llm.assert_not_called()
                mock_web.assert_not_called()

                print("\n" + "=" * 60)
                print("ALL 12 HARDENING TESTS PASSED")
                print("No external API calls were made.")
                print("=" * 60)

    finally:
        connection.close()
