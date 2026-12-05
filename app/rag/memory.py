
import os
import sqlite3

from pathlib import Path
from langgraph.checkpoint.sqlite import SqliteSaver


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DB_PATH = Path(
    os.getenv(
        "ASTRIX_MEMORY_DB",
        str(PROJECT_ROOT / "data" / "astrix_memory.db")
    )
)

DB_PATH.parent.mkdir(parents=True, exist_ok=True)


connection = sqlite3.connect(
    str(DB_PATH),
    check_same_thread=False,
    timeout=30
)

connection.execute("PRAGMA journal_mode=WAL")
connection.execute("PRAGMA busy_timeout=30000")


checkpointer = SqliteSaver(connection)

checkpointer.setup()
