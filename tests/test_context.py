import os
from uuid import uuid4

os.environ["DATABASE_BACKEND"] = "sqlite"

from app.rag.workflow import ask, agent_graph


thread_a = str(uuid4())
thread_b = str(uuid4())


def test_question(question, thread_id):
    result = ask(
        question,
        conversation_id=thread_id
    )

    print("\n" + "=" * 70)

    print("ORIGINAL QUESTION:")
    print(result["question"])

    print("\nCONTEXTUALIZED QUESTION:")
    print(result["contextualized_question"])

    print("\nFINAL RETRIEVAL QUERY:")
    print(result["current_query"])

    print("\nSOURCE:")
    print(result["source_used"])

    print("\nANSWER:")
    print(result["answer"])

    print("\nAGENT TRACE:")

    for step in result["trace"]:
        print(f"  → {step}")

    return result


# TEST 1: First-turn question
first = test_question(
    "Which VPN client should I use?",
    thread_a
)

# TEST 2: Ambiguous follow-up
follow_up = test_question(
    "What if it doesn't connect?",
    thread_a
)

# TEST 3: Topic switching
topic_switch = test_question(
    "How do I reset my company password?",
    thread_a
)

# TEST 4: Casual conversation
greeting = test_question(
    "Thanks for your help!",
    thread_a
)

# TEST 5: Independent conversation
isolated = test_question(
    "What if it doesn't connect?",
    thread_b
)


# Deterministic assertions

assert first["contextualized_question"] == first["question"]

assert follow_up["question"] == (
    "What if it doesn't connect?"
)

assert isolated["contextualized_question"] == (
    isolated["question"]
)

assert isolated["trace"][0] == (
    "Contextualization → no previous history"
)


# Verify conversation history

history_a = agent_graph.get_state({
    "configurable": {"thread_id": thread_a}
}).values["messages"]

history_b = agent_graph.get_state({
    "configurable": {"thread_id": thread_b}
}).values["messages"]

assert len(history_a) == 8
assert len(history_b) == 2

print("\nDETERMINISTIC CONTEXT TESTS PASSED")
print("Review contextualized queries and answers manually.")
