from app.services.access import can_access
from uuid import UUID
from app.rag.memory import checkpointer
from app.rag.workflow import agent_graph


def conversation_config(conversation_id: str):
    return {
        "configurable": {
            "thread_id": str(conversation_id)
        }
    }


def serialize_message(message):
    metadata = message.additional_kwargs or {}

    return {
        "id": message.id,

        "role": (
            "user"
            if message.type == "human"
            else "assistant"
        ),

        "content": message.content,

        "source_used": metadata.get(
            "source_used", ""
        ),

        "citations": metadata.get(
            "citations", []
        ),

        "trace": metadata.get(
            "trace", []
        ),

        "contextualized_question": metadata.get(
            "contextualized_question", ""
        ),

        "rewritten_query": metadata.get(
            "rewritten_query", ""
        )
    }


def generate_title(messages):
    for message in messages:
        if message.type == "human":
            title = " ".join(
                str(message.content).split()
            )

            if len(title) > 50:
                return title[:47] + "..."

            return title or "New conversation"

    return "New conversation"


def get_conversation(conversation_id: str):

    snapshot = agent_graph.get_state(
        conversation_config(conversation_id)
    )

    if not snapshot.values:
        return None

    messages = [
        message
        for message in snapshot.values.get(
            "messages", []
        )
        if message.type in {"human", "ai"}
    ]

    if not messages:
        return None

    return {
        "conversation_id": str(conversation_id),

        "title": generate_title(messages),

        "updated_at": snapshot.created_at,

        "message_count": len(messages),

        "messages": [
            serialize_message(message)
            for message in messages
        ]
    }

def list_conversations(limit: int = 50, owner_id: str= "owner"):

    conversations = []
    seen = set()
    thread_ids = []

    # Phase 1: Collect thread IDs.
    for checkpoint in checkpointer.list(None):

        configurable = checkpoint.config.get(
            "configurable", {}
        )

        if configurable.get("checkpoint_ns", ""):
            continue

        thread_id = configurable.get("thread_id")

        if not thread_id or thread_id in seen:
            continue

        seen.add(thread_id)

        try:
            UUID(thread_id)
        except (ValueError, TypeError):
            continue

        thread_ids.append(thread_id)

    # Phase 2: The checkpoint iterator has finished.
    # Its lock should now be released.
    for thread_id in thread_ids:

        if not can_access(thread_id, owner_id):
            continue
        
        conversation = get_conversation(thread_id)

        if conversation is None:
            continue

        conversations.append({
            "conversation_id":
                conversation["conversation_id"],

            "title":
                conversation["title"],

            "updated_at":
                conversation["updated_at"],

            "message_count":
                conversation["message_count"]
        })

    conversations.sort(
        key=lambda item: item["updated_at"] or "",
        reverse=True
    )

    return conversations[:limit]


def delete_conversation(conversation_id: str):

    config = conversation_config(conversation_id)

    if checkpointer.get_tuple(config) is None:
        return False

    checkpointer.delete_thread(
        str(conversation_id)
    )

    return True
