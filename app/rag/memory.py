
import os
import sqlite3

from pathlib import Path

import psycopg

from psycopg.rows import dict_row
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.postgres import PostgresSaver

from app.core.config import get_settings


settings = get_settings()

PROJECT_ROOT = Path(__file__).resolve().parents[2]


if settings.database_backend == "postgres":

    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is required")

    connection = psycopg.connect(
        settings.database_url,
        autocommit=True,
        prepare_threshold=0,
        row_factory=dict_row,
        connect_timeout=15,
    )

    checkpointer = PostgresSaver(connection)

else:

    DB_PATH = Path(
        os.getenv(
            "ASTRIX_MEMORY_DB",
            str(
                PROJECT_ROOT
                / "data"
                / "astrix_memory.db"
            ),
        )
    )

    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(
        str(DB_PATH),
        check_same_thread=False,
        timeout=30,
    )

    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA busy_timeout=30000")

    checkpointer = SqliteSaver(connection)


checkpointer.setup()
