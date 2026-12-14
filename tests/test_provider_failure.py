import os
import tempfile
from pathlib import Path
from unittest.mock import patch

from google.genai.errors import APIError

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)

    os.environ.update({
        "DATABASE_BACKEND": "sqlite",
        "ASTRIX_MEMORY_DB": str(root / "memory.db"),
        "AUDIT_DB_PATH": str(root / "audit.db"),
        "ACCESS_DB_PATH": str(root / "access.db"),
        "DEMO_PASSWORD": "test-demo-password",
        "SESSION_SECRET": "test-secret-" * 5,
        "ADMIN_API_KEY": "test-admin-key",
        "SESSION_HTTPS_ONLY": "false",
        "WEB_SEARCH_ENABLED": "false",
    })

    from fastapi.testclient import TestClient
    from app.main import app
    from app.api.routes import operation_lock
    from app.rag.memory import connection

    try:
        with TestClient(app) as client:

            response = client.post(
                "/api/auth/login",
                json={"password": "test-demo-password"},
            )
            assert response.status_code == 200

            with patch("app.api.routes.ask") as mock_ask:

                cases = [
                    (503, 503, "temporarily unavailable"),
                    (429, 503, "usage limit"),
                    (400, 502, "could not process"),
                ]

                for provider_code, expected_status, message in cases:

                    mock_ask.side_effect = APIError(
                        provider_code,
                        {
                            "error": {
                                "message": "Simulated provider failure"
                            }
                        },
                    )

                    response = client.post(
                        "/api/chat",
                        json={"question": "How do I reset my password?"},
                    )

                    assert response.status_code == expected_status, (
                        response.text
                    )

                    assert message in response.json()["detail"]

                    assert "Simulated provider failure" not in response.text

                    assert not operation_lock.locked()

                    print(
                        f"PASS: Provider {provider_code} "
                        f"handled as HTTP {expected_status}"
                    )

                # Verify normal operation after provider recovery.
                mock_ask.side_effect = None
                mock_ask.return_value = {
                    "answer": "Use the self-service identity portal.",
                    "source_used": "private_kb",
                    "trace": [],
                    "citations": [],
                }

                response = client.post(
                    "/api/chat",
                    json={"question": "How do I reset my password?"},
                )

                assert response.status_code == 200
                assert response.json()["source_used"] == "private_kb"
                assert not operation_lock.locked()

                print("PASS: Normal operation after provider recovery")

            print("\nALL 4 PROVIDER FAILURE TESTS PASSED")
            print("No external API calls were made.")

    finally:
        connection.close()