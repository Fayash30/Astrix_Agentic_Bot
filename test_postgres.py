
from uuid import uuid4

from fastapi import HTTPException
from langchain_core.messages import (
    HumanMessage,
    AIMessage,
)

from app.core.config import get_settings
from app.core.database import (
    database_connection,
    acquire_write_lock,
)

from app.rag.memory import (
    checkpointer,
    connection,
)

from app.rag.workflow import agent_graph

from app.services.access import (
    claim_conversation,
    can_access,
    remaining_questions,
    consume_guest_question,
)

from app.services.audit import (
    init_db,
    write_audit,
)


settings = get_settings()

assert settings.database_backend == "postgres"

thread_id = str(uuid4())
guest_id = str(uuid4())
other_guest = str(uuid4())

audit_marker = f"postgres-test-{uuid4()}"

config = {
    "configurable": {
        "thread_id": thread_id
    }
}

try:

    assert type(checkpointer).__name__ == "PostgresSaver"

    print("PASS: PostgreSQL checkpointer")

    agent_graph.update_state(
        config,
        {
            "messages": [
                HumanMessage(
                    content="PostgreSQL test question"
                ),
                AIMessage(
                    content="PostgreSQL test answer"
                ),
            ]
        },
        as_node="save_response",
    )

    state = agent_graph.get_state(config)

    assert len(state.values["messages"]) == 2

    print("PASS: Conversation stored and retrieved")

    claim_conversation(thread_id, guest_id)

    assert can_access(thread_id, guest_id)

    print("PASS: Conversation ownership")

    assert not can_access(thread_id, other_guest)
    assert not can_access(thread_id, "owner")

    print("PASS: Conversation isolation")

    try:

        claim_conversation(
            thread_id,
            other_guest,
            already_exists=True,
        )

        raise AssertionError(
            "Unauthorized ownership claim succeeded"
        )

    except HTTPException as exc:

        assert exc.status_code == 404

    print("PASS: Unauthorized claim rejected")

    # Test guest counters without consuming
    # the actual daily demo allowance.

    with database_connection(
        settings.access_db_path
    ) as conn:

        acquire_write_lock(conn)

        conn.execute(
            """
            INSERT INTO guest_usage (
                guest_id, questions
            )
            VALUES (?, ?)
            """,
            (
                guest_id,
                settings.guest_question_limit,
            ),
        )

    assert remaining_questions(guest_id) == 0

    print("PASS: Persistent guest allowance")

    try:

        consume_guest_question(guest_id)

        raise AssertionError(
            "Exhausted guest was allowed to chat"
        )

    except HTTPException as exc:

        assert exc.status_code == 429

    print("PASS: Guest quota enforcement")

    init_db()

    write_audit(
        audit_marker,
        "direct",
        ["PostgreSQL test"],
    )

    with database_connection(
        settings.audit_db_path
    ) as conn:

        row = conn.execute(
            """
            SELECT source_used
            FROM query_audit
            WHERE question = ?
            """,
            (audit_marker,),
        ).fetchone()

    assert row is not None
    assert row[0] == "direct"

    print("PASS: PostgreSQL audit logging")

    print("\n" + "=" * 55)
    print("ALL 8 POSTGRESQL TESTS PASSED")
    print("No LLM or retrieval calls were made.")
    print("=" * 55)

finally:

    try:

        checkpointer.delete_thread(thread_id)

        with database_connection(
            settings.access_db_path
        ) as conn:

            acquire_write_lock(conn)

            conn.execute(
                """
                DELETE FROM conversation_owners
                WHERE conversation_id = ?
                """,
                (thread_id,),
            )

            conn.execute(
                """
                DELETE FROM guest_usage
                WHERE guest_id = ?
                """,
                (guest_id,),
            )

        with database_connection(
            settings.audit_db_path
        ) as conn:

            conn.execute(
                """
                DELETE FROM query_audit
                WHERE question = ?
                """,
                (audit_marker,),
            )

        print("Test records cleaned up")

    finally:

        connection.close()
