
import os
from uuid import uuid4

os.environ["DATABASE_BACKEND"] = "sqlite"

from app.rag.workflow import ask, agent_graph


thread_a = str(uuid4())
thread_b = str(uuid4())


def print_history(thread_id):
    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    snapshot = agent_graph.get_state(config)
    messages = snapshot.values.get("messages", [])

    print("\n" + "=" * 60)
    print(f"Thread: {thread_id}")
    print(f"Total messages: {len(messages)}")
    print("=" * 60)

    for message in messages:
        print(f"{message.type.upper()}: {message.content}")

    return messages


# Conversation A - First turn
ask(
    "Which VPN client should I use?",
    conversation_id=thread_a
)

# Conversation A - Second turn
ask(
    "What are the VPN troubleshooting steps?",
    conversation_id=thread_a
)

# Conversation B - Independent conversation
ask(
    "Hello, how are you?",
    conversation_id=thread_b
)


history_a = print_history(thread_a)
history_b = print_history(thread_b)


# Validate memory
assert len(history_a) == 4
assert len(history_b) == 2

assert [m.type for m in history_a] == [
    "human", "ai", "human", "ai"
]

assert [m.type for m in history_b] == [
    "human", "ai"
]

assert history_a[0].content == (
    "Which VPN client should I use?"
)

assert history_b[0].content == (
    "Hello, how are you?"
)

assert history_a[2].content == (
    "What are the VPN troubleshooting steps?"
)

print("\nALL MEMORY TESTS PASSED")
