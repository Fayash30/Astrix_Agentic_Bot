import argparse
import os
from pathlib import Path
from langchain_core.messages import HumanMessage, AIMessage

os.environ["DATABASE_BACKEND"] = "sqlite"
# Use a separate database to avoid polluting
# actual Astrix conversations.
TEST_DB = (
   Path(__file__).resolve().parents[1]
    / "data"
    / "test_memory.db"
)

os.environ["ASTRIX_MEMORY_DB"] = str(TEST_DB)


from app.rag.workflow import agent_graph


THREAD_A = "11111111-1111-4111-8111-111111111111"
THREAD_B = "22222222-2222-4222-8222-222222222222"
THREAD_C = "33333333-3333-4333-8333-333333333333"


def config(thread_id):
    return {
        "configurable": {
            "thread_id": thread_id
        }
    }


def write_test():

    agent_graph.update_state(
        config(THREAD_A),
        {
            "messages": [
                HumanMessage(
                    id="test-human-a",
                    content="Which VPN client should I use?"
                ),
                AIMessage(
                    id="test-ai-a",
                    content="Use NovaSecure VPN."
                )
            ]
        },
        as_node="save_response"
    )

    agent_graph.update_state(
        config(THREAD_B),
        {
            "messages": [
                HumanMessage(
                    id="test-human-b",
                    content="How do I reset my password?"
                ),
                AIMessage(
                    id="test-ai-b",
                    content="Use the self-service identity portal."
                )
            ]
        },
        as_node="save_response"
    )

    print("PASS: Conversation A stored")
    print("PASS: Conversation B stored")
    print("Database:", TEST_DB)
    print("Write process completed.")
    print("No LLM calls were made.")


def read_test():

    state_a = agent_graph.get_state(
        config(THREAD_A)
    )

    state_b = agent_graph.get_state(
        config(THREAD_B)
    )

    state_c = agent_graph.get_state(
        config(THREAD_C)
    )

    messages_a = state_a.values.get("messages", [])
    messages_b = state_b.values.get("messages", [])
    messages_c = state_c.values.get("messages", [])

    assert len(messages_a) == 2
    assert len(messages_b) == 2

    assert messages_a[0].content == (
        "Which VPN client should I use?"
    )

    assert messages_a[1].content == (
        "Use NovaSecure VPN."
    )

    assert messages_b[0].content == (
        "How do I reset my password?"
    )

    assert messages_b[1].content == (
        "Use the self-service identity portal."
    )

    assert len(messages_c) == 0

    print("PASS: Conversation A restored")
    print("PASS: Conversation B restored")
    print("PASS: Conversation isolation")
    print("PASS: Unknown thread has no history")

    print("\nCONVERSATION A")

    for message in messages_a:
        print(f"{message.type}: {message.content}")

    print("\nCONVERSATION B")

    for message in messages_b:
        print(f"{message.type}: {message.content}")

    print("\nALL PERSISTENCE TESTS PASSED")
    print("No LLM calls were made.")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "mode",
        choices=["write", "read"]
    )

    args = parser.parse_args()

    if args.mode == "write":
        write_test()
    else:
        read_test()
