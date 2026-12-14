
import json

from app.rag.workflow import (
    llm,
    message_text,
    ASTRIX_IDENTITY,
    EVIDENCE_SECURITY,
)
from app.core.retry import invoke_with_retry
from app.rag.vectorstore import get_retriever
from app.core.sources import source_filename


def ask_baseline(question: str) -> dict:
    """
    Traditional stateless RAG baseline.

    Retrieve -> Generate -> Return

    No contextualization, routing, evidence grading,
    web fallback, query rewriting or persistent memory.
    """

    documents = get_retriever().invoke(question)

    evidence = [
        {
            "source": source_filename(
                document.metadata.get("source")
            ),
            "content": document.page_content,
        }
        for document in documents
    ]

    payload = {
        "question": question,
        "retrieved_evidence": evidence,
    }

    prompt = f"""
{ASTRIX_IDENTITY}

{EVIDENCE_SECURITY}

Answer the user's question using the retrieved
knowledge base evidence.

Rules:
- Use only facts supported by the evidence.
- Do not invent company-specific information.
- If the evidence is insufficient, explain that
  the requested information is unavailable.
- Ask for clarification if the question is ambiguous.
- Politely refuse requests outside your IT support role.
- Respond naturally to greetings and identity questions.
- Cite relevant document names for factual answers.
- Do not cite irrelevant documents.

Input data:
{json.dumps(payload, ensure_ascii=False)}

Provide a concise and helpful answer.
"""

    response = invoke_with_retry(llm(),prompt)

    answer = message_text(response)

    return {
        "question": question,
        "answer": answer,
        "architecture": "traditional_rag",
        "kb_docs": documents,
        "retrieved_evidence": "\n\n".join(
            document.page_content
            for document in documents
        ),
        "retrieved_sources": list(dict.fromkeys(
            item["source"] for item in evidence
        )),
        "llm_calls": 1,
        "retrieval_calls": 1,
    }

