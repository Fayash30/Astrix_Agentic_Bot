
import os

from pathlib import Path

from langchain_core.messages import (
    HumanMessage,
    AIMessage,
)


DB_PATH = (
   Path(__file__).resolve().parents[1]
    / "data"
    / "test_ui_history.db"
)

os.environ["ASTRIX_MEMORY_DB"] = str(DB_PATH)


from app.rag.workflow import agent_graph


fixtures = [
    {
        "id": "11111111-1111-4111-8111-111111111111",
        "question": "Which VPN client should I use?",
        "answer": (
            "Use the approved **NovaSecure VPN** "
            "client from the internal Software Portal."
        ),
    },
    {
        "id": "22222222-2222-4222-8222-222222222222",
        "question": "How do I reset my company password?",
        "answer": (
            "Use the self-service identity portal. "
            "Passwords must contain at least "
            "**14 characters**."
        ),
    },
]


for fixture in fixtures:

    config = {
        "configurable": {
            "thread_id": fixture["id"]
        }
    }

    agent_graph.update_state(
        config,
        {
            "messages": [
                HumanMessage(
                    id=f"{fixture['id']}-human",
                    content=fixture["question"]
                ),

                AIMessage(
                    id=f"{fixture['id']}-assistant",
                    content=fixture["answer"],

                    additional_kwargs={
                        "source_used": "private_kb",

                        "citations": [
                            {
                                "title": "company_it_handbook.md",
                                "url": "",
                                "type": "private_kb"
                            }
                        ],

                        "trace": [
                            "Router → KB",
                            "Private KB retrieval → 4 chunks",
                            "KB evidence grade → GOOD",
                            "Answer generation → PRIVATE KB",
                            "Conversation memory updated"
                        ],

                        "contextualized_question":
                            fixture["question"],

                        "rewritten_query":
                            fixture["question"]
                    }
                )
            ]
        },
        as_node="save_response"
    )

    print("SEEDED:", fixture["question"])


print("\nTest database:", DB_PATH)
print("No LLM calls were made.")
