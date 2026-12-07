
import json

from datetime import datetime, timezone

from app.core.config import get_settings
from app.core.database import (
    database_connection,
    using_postgres,
)


settings = get_settings()


def init_db() -> None:

    id_column = (
        "BIGSERIAL PRIMARY KEY"
        if using_postgres()
        else "INTEGER PRIMARY KEY AUTOINCREMENT"
    )

    with database_connection(
        settings.audit_db_path
    ) as conn:

        conn.execute(f"""
            CREATE TABLE IF NOT EXISTS query_audit (
                id {id_column},
                created_at TEXT NOT NULL,
                question TEXT NOT NULL,
                source_used TEXT NOT NULL,
                trace_json TEXT NOT NULL
            )
        """)


def write_audit(
    question: str,
    source_used: str,
    trace: list[str]
) -> None:

    with database_connection(
        settings.audit_db_path
    ) as conn:

        conn.execute(
            """
            INSERT INTO query_audit (
                created_at,
                question,
                source_used,
                trace_json
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(),
                question,
                source_used,
                json.dumps(trace),
            ),
        )
