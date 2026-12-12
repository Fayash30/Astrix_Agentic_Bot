
import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone

from app.rag.vectorstore import get_vectorstore
from app.core.sources import source_filename


TOP_K = 4

QUESTIONS = {
    "kb_001": "Which VPN client should I use?",
    "kb_002": "What is the minimum length for a company password?",
    "kb_003": "How do I reset my company password?",
    "kb_004": "What should I do if NovaSecure VPN fails to connect?",
    "kb_005": "When does a remote access session expire?",
    "kb_006": "Where should I register my device for remote access?",
    "kb_007": "What is the emergency remote access support extension?",
    "kb_008": "Who approves new remote access requests?",
    "kb_009": "What MFA methods are approved by the company?",
    "kb_010": "When can I use SMS for MFA?",
    "kb_011": "How do I request software unavailable in the Software Portal?",
    "kb_012": "What should I do if my company laptop is stolen?",
    "kb_013": "How should IT handle a widespread email outage?",
    "kb_014": "When should laptop performance issues be escalated?",
    "kb_015": "What ticket priority is assigned to a company-wide outage?",
}


def chunk_id(document):
    source = source_filename(
        document.metadata.get("source")
    )

    content = document.page_content.strip()
    fingerprint = f"{source}\n{content}"

    return hashlib.sha256(
        fingerprint.encode("utf-8")
    ).hexdigest()


def main():
    retriever = get_vectorstore().as_retriever(
        search_kwargs={"k": TOP_K}
    )

    results = []
    unique_chunks = {}
    errors = 0

    for case_id, question in QUESTIONS.items():
        print("\n" + "=" * 70)
        print(f"{case_id}: {question}")
        print("=" * 70)

        try:
            documents = retriever.invoke(question)

            retrieved = []

            for rank, document in enumerate(documents, 1):
                identifier = chunk_id(document)

                chunk = {
                    "chunk_id": identifier,
                    "source": source_filename(
                        document.metadata.get("source")
                    ),
                    "content": document.page_content,
                }

                unique_chunks[identifier] = chunk

                retrieved.append({
                    "rank": rank,
                    **chunk,
                })

                print(f"\nRank: {rank}")
                print(f"Source: {chunk['source']}")
                print(f"Chunk ID: {identifier[:16]}")
                print(f"Content: {chunk['content']}")

            results.append({
                "case_id": case_id,
                "question": question,
                "retrieved_count": len(retrieved),
                "retrieved_chunks": retrieved,
                "status": "completed",
            })

        except Exception as exc:
            errors += 1

            results.append({
                "case_id": case_id,
                "question": question,
                "status": "failed",
                "error_type": type(exc).__name__,
            })

            print(f"ERROR: {type(exc).__name__}")

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "top_k": TOP_K,
        "total_queries": len(QUESTIONS),
        "successful_queries": len(QUESTIONS) - errors,
        "failed_queries": errors,
        "unique_retrieved_chunks": len(unique_chunks),
        "sources_found": sorted({
            chunk["source"]
            for chunk in unique_chunks.values()
        }),
        "chunks": list(unique_chunks.values()),
        "results": results,
    }

    output = (
        Path(__file__).resolve().parent
        / "reports"
        / "retrieval_inspection.json"
    )

    output.parent.mkdir(parents=True, exist_ok=True)

    output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\n" + "=" * 70)
    print("RETRIEVAL INSPECTION SUMMARY")
    print("=" * 70)

    print(f"Total queries: {len(QUESTIONS)}")
    print(f"Successful queries: {len(QUESTIONS) - errors}")
    print(f"Failed queries: {errors}")
    print(f"Unique retrieved chunks: {len(unique_chunks)}")

    print("\nSources found:")

    for source in report["sources_found"]:
        print(f"  - {source}")

    print(f"\nReport saved to: {output}")
    print("No Gemini or Tavily calls were made.")

    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
