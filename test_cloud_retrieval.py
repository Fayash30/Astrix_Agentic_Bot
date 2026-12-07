
from app.rag.vectorstore import get_retriever


retriever = get_retriever()

questions = [
    "Which VPN client should I use?",
    "How do I reset my company password?",
    "What should I do if my VPN does not connect?",
]

for question in questions:

    print("\n" + "=" * 60)
    print(f"QUESTION: {question}")
    print("=" * 60)

    documents = retriever.invoke(question)

    assert documents, "No documents retrieved"

    for i, document in enumerate(documents, 1):

        print(f"\nRESULT {i}")
        print(
            "Source:",
            document.metadata.get("source", "Unknown")
        )
        print(document.page_content[:400])

print("\nCLOUD RETRIEVAL SMOKE TEST COMPLETED")
