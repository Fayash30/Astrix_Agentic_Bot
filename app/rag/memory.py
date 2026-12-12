
import os
import sqlite3
import atexit
from pathlib import Path

from psycopg_pool import ConnectionPool

from psycopg.rows import dict_row
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.postgres import PostgresSaver

from app.core.config import get_settings


settings = get_settings()

PROJECT_ROOT = Path(__file__).resolve().parents[2]

if settings.database_backend == "postgres":

    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is required")

    connection = ConnectionPool(
        conninfo=settings.database_url,
        min_size=0,
        max_size=3,
        timeout=20,
        max_idle=120,
        max_lifetime=900,
        check=ConnectionPool.check_connection,
        kwargs={
            "autocommit": True,
            "prepare_threshold": 0,
            "row_factory": dict_row,
            "connect_timeout": 15,
        },
        open=True,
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


# Release database resources when the process exits.
atexit.register(connection.close)

checkpointer.setup()
