
import sqlite3

from contextlib import contextmanager, closing
from datetime import datetime, timezone
from pathlib import Path

from fastapi import HTTPException

from app.core.config import get_settings


settings = get_settings()


@contextmanager
def database():

    path = Path(settings.access_db_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(path, timeout=10)) as conn:
        with conn:

            conn.execute("""
                CREATE TABLE IF NOT EXISTS conversation_owners (
                    conversation_id TEXT PRIMARY KEY,
                    owner_id TEXT NOT NULL
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS guest_usage (
                    guest_id TEXT PRIMARY KEY,
                    questions INTEGER NOT NULL DEFAULT 0
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS daily_usage (
                    day TEXT PRIMARY KEY,
                    questions INTEGER NOT NULL DEFAULT 0
                )
            """)

            yield conn


def can_access(conversation_id, owner_id):

    with database() as conn:

        row = conn.execute(
            """
            SELECT owner_id
            FROM conversation_owners
            WHERE conversation_id = ?
            """,
            (conversation_id,)
        ).fetchone()

    if row is None:
        # Legacy conversations belong to the owner.
        return owner_id == "owner"

    return row[0] == owner_id


def claim_conversation(
    conversation_id,
    owner_id,
    already_exists=False
):

    with database() as conn:

        conn.execute("BEGIN IMMEDIATE")

        row = conn.execute(
            """
            SELECT owner_id
            FROM conversation_owners
            WHERE conversation_id = ?
            """,
            (conversation_id,)
        ).fetchone()

        if row is not None:

            if row[0] != owner_id:
                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found"
                )

            return

        if already_exists and owner_id != "owner":
            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )

        conn.execute(
            """
            INSERT INTO conversation_owners
            (conversation_id, owner_id)
            VALUES (?, ?)
            """,
            (conversation_id, owner_id)
        )


def remaining_questions(guest_id):

    today = datetime.now(timezone.utc).date().isoformat()

    with database() as conn:

        guest = conn.execute(
            """
            SELECT questions FROM guest_usage
            WHERE guest_id = ?
            """,
            (guest_id,)
        ).fetchone()

        daily = conn.execute(
            """
            SELECT questions FROM daily_usage
            WHERE day = ?
            """,
            (today,)
        ).fetchone()

    guest_used = guest[0] if guest else 0
    daily_used = daily[0] if daily else 0

    return max(
        0,
        min(
            settings.guest_question_limit - guest_used,
            settings.guest_daily_question_limit - daily_used
        )
    )


def consume_guest_question(guest_id):

    today = datetime.now(timezone.utc).date().isoformat()

    with database() as conn:

        conn.execute("BEGIN IMMEDIATE")

        guest = conn.execute(
            """
            SELECT questions FROM guest_usage
            WHERE guest_id = ?
            """,
            (guest_id,)
        ).fetchone()

        daily = conn.execute(
            """
            SELECT questions FROM daily_usage
            WHERE day = ?
            """,
            (today,)
        ).fetchone()

        guest_used = guest[0] if guest else 0
        daily_used = daily[0] if daily else 0

        if guest_used >= settings.guest_question_limit:
            raise HTTPException(
                status_code=429,
                detail="Guest question limit reached."
            )

        if daily_used >= settings.guest_daily_question_limit:
            raise HTTPException(
                status_code=429,
                detail="Today's demo allowance has been reached."
            )

        conn.execute(
            """
            INSERT INTO guest_usage (guest_id, questions)
            VALUES (?, 1)
            ON CONFLICT(guest_id)
            DO UPDATE SET questions = questions + 1
            """,
            (guest_id,)
        )

        conn.execute(
            """
            INSERT INTO daily_usage (day, questions)
            VALUES (?, 1)
            ON CONFLICT(day)
            DO UPDATE SET questions = questions + 1
            """,
            (today,)
        )
