
from pathlib import Path

from app.core.config import get_settings
from app.rag.vectorstore import (
    add_documents,
    ensure_index,
)
from app.api.routes import (
    load_file,
    chunk_documents,
    SUPPORTED,
)


settings = get_settings()


def main():

    if settings.pinecone_index_name != "astrix-cloud-vectors":
        raise RuntimeError(
            "Re-indexing is restricted to astrix-cloud-vectors"
        )

    kb_dir = Path(settings.sample_kb_dir)

    if not kb_dir.is_dir():
        raise RuntimeError(
            f"Knowledge base not found: {kb_dir}"
        )

    files = sorted(
        path for path in kb_dir.rglob("*")
        if path.is_file()
        and path.suffix.lower() in SUPPORTED
    )

    if not files:
        raise RuntimeError(
            "No supported documents found"
        )

    print(f"Index: {settings.pinecone_index_name}")
    print(f"Namespace: {settings.pinecone_namespace}")
    print(f"Documents found: {len(files)}")

    index = ensure_index()
    stats = index.describe_index_stats()

    namespace_stats = stats.namespaces.get(
        settings.pinecone_namespace
    )

    if (
        namespace_stats
        and namespace_stats.vector_count > 0
    ):
        raise RuntimeError(
            "Namespace already contains vectors. "
            "Stopping to avoid duplicate ingestion."
        )

    total_chunks = 0

    for path in files:

        print(f"\nProcessing: {path.name}")

        documents = load_file(path)
        chunks = chunk_documents(documents)

        if not chunks:
            print("Skipped: no readable content")
            continue

        ids = add_documents(chunks)

        total_chunks += len(ids)

        print(f"Indexed chunks: {len(ids)}")

    print("\n" + "=" * 50)
    print("CLOUD KNOWLEDGE BASE INDEXED")
    print(f"Total chunks: {total_chunks}")
    print("=" * 50)


if __name__ == "__main__":
    main()
