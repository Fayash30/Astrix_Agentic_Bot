
import math

from app.rag.vectorstore import (
    get_embeddings,
    get_embedding_dimension,
    ensure_index,
)


def cosine_similarity(a, b):

    dot = sum(x * y for x, y in zip(a, b))

    norm_a = math.sqrt(
        sum(x * x for x in a)
    )

    norm_b = math.sqrt(
        sum(y * y for y in b)
    )

    return dot / (norm_a * norm_b)


def main():

    embeddings = get_embeddings()
    dimension = get_embedding_dimension()

    print(f"Expected dimension: {dimension}")

    query = embeddings.embed_query(
        "How do I reset my company password?"
    )

    assert len(query) == 1024
    assert all(math.isfinite(x) for x in query)

    print("PASS: Hosted query embedding")

    documents = embeddings.embed_documents([
        "Employees can reset their password "
        "using the company identity portal.",

        "Biryani is a rice dish prepared "
        "with spices and vegetables.",
    ])

    assert len(documents) == 2

    assert all(
        len(vector) == dimension
        for vector in documents
    )

    print("PASS: Hosted document embeddings")

    relevant_score = cosine_similarity(
        query, documents[0]
    )

    irrelevant_score = cosine_similarity(
        query, documents[1]
    )

    print(
        f"Relevant similarity: "
        f"{relevant_score:.4f}"
    )

    print(
        f"Irrelevant similarity: "
        f"{irrelevant_score:.4f}"
    )

    assert relevant_score > irrelevant_score

    print("PASS: Semantic relevance")

    index = ensure_index()
    stats = index.describe_index_stats()

    assert stats.dimension == dimension

    print("PASS: Pinecone index compatibility")

    print("\n" + "=" * 50)
    print("ALL 4 CLOUD EMBEDDING TESTS PASSED")
    print("No Gemini or Tavily calls were made.")
    print("=" * 50)


if __name__ == "__main__":
    main()
