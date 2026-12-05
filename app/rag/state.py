from typing import Annotated, List, Literal
from typing_extensions import TypedDict

from pydantic import BaseModel, Field
from langchain_core.documents import Document
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages



class RouteDecision(BaseModel):
    route: Literal[
        "kb",
        "direct",
        "out_of_scope",
        "clarify"
    ] = Field(
        description=(
            "kb for IT support questions; "
            "direct for greetings and assistant identity; "
            "out_of_scope for unrelated requests; "
            "clarify for ambiguous requests"
        )
    )



class EvidenceGrade(BaseModel):
    grade: Literal["good", "weak"] = Field(
        description="Whether evidence is sufficient to answer"
    )

class ContextualizedQuestion(BaseModel):
    standalone_question: str = Field(
        min_length=1,
        description=(
            "A self-contained question that preserves "
            "the user's original intent and resolves "
            "references using conversation history."
        )
    )

class AgentState(TypedDict):
    # Conversation memory
    messages: Annotated[List[BaseMessage], add_messages]

    # Current request
    question: str
    contextualized_question: str
    current_query: str

    # Retrieved evidence
    kb_docs: List[Document]
    web_results: str
    kb_grade: str
    web_grade: str

    # Response
    answer: str
    source_used: str
    citations: List[dict]

    # Execution tracking
    retry_count: int
    trace: List[str]
