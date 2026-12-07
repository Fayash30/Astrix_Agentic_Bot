import time
from pinecone import Pinecone , ServerlessSpec
from langchain_core.embeddings import Embeddings
from langchain_pinecone import PineconeVectorStore
from app.core.config import get_settings
from app.core.sources import source_filename

settings = get_settings()


_embeddings = None
_vectorstore = None


EMBEDDING_DIMENSIONS = {
    "llama-text-embed-v2": 1024,
}


def get_embedding_dimension(
    model_name: str | None = None
) -> int:

    name = (
        model_name or settings.embedding_model
    ).strip().lower()

    if name not in EMBEDDING_DIMENSIONS:
        raise ValueError(
            f"Unsupported embedding model: {name}"
        )

    return EMBEDDING_DIMENSIONS[name]


class PineconeHostedEmbeddings(Embeddings):

    def __init__(self):
        self.client = Pinecone(
            api_key=settings.pinecone_api_key
        )
        self.model = settings.embedding_model
        self.dimension = get_embedding_dimension()
        self.batch_size = 32

    def _embed(
        self,
        texts: list[str],
        input_type: str
    ) -> list[list[float]]:

        vectors = []

        for start in range(
            0, len(texts), self.batch_size
        ):

            batch = texts[
                start:start + self.batch_size
            ]

            response = self.client.inference.embed(
                model=self.model,
                inputs=batch,
                parameters={
                    "input_type": input_type,
                    "truncate": "END",
                    "dimension": self.dimension,
                },
            )

            for item in response.data:

                vector = list(item.values)

                if len(vector) != self.dimension:
                    raise RuntimeError(
                        "Unexpected embedding dimension"
                    )

                vectors.append(vector)

        if len(vectors) != len(texts):
            raise RuntimeError(
                "Embedding response count mismatch"
            )

        return vectors

    def embed_documents(
        self,
        texts: list[str]
    ) -> list[list[float]]:

        return self._embed(
            texts,
            input_type="passage"
        )

    def embed_query(
        self,
        text: str
    ) -> list[float]:

        return self._embed(
            [text],
            input_type="query"
        )[0]


def get_embeddings():

    global _embeddings

    if _embeddings is None:
        _embeddings = PineconeHostedEmbeddings()

    return _embeddings

def ensure_index():
    if not settings.pinecone_api_key:
        raise RuntimeError("PINECONE_API_KEY is missing")

    desired_dimension = get_embedding_dimension()
    pc = Pinecone(api_key=settings.pinecone_api_key)
    names = [x["name"] for x in pc.list_indexes()]

    if settings.pinecone_index_name in names:
        index_info = pc.describe_index(settings.pinecone_index_name)
        current_dimension = getattr(index_info, "dimension", None)
        if current_dimension is None and isinstance(index_info, dict):
            current_dimension = index_info.get("dimension")

        if current_dimension is not None and current_dimension != desired_dimension:
            raise RuntimeError(
                f"Pinecone index '{settings.pinecone_index_name}' has dimension "
                f"{current_dimension}, but embedding model '{settings.embedding_model}' "
                f"requires {desired_dimension}. To preserve existing data, configure a "
                "new Pinecone index with the required dimension and re-ingest documents."
            )

    if settings.pinecone_index_name not in [x["name"] for x in pc.list_indexes()]:
        pc.create_index(
            name=settings.pinecone_index_name,
            dimension=desired_dimension,
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1"),
        )
        while not pc.describe_index(settings.pinecone_index_name).status["ready"]:
            time.sleep(1)

    return pc.Index(settings.pinecone_index_name)





def get_vectorstore():
    global _vectorstore
    if _vectorstore is None:
        index = ensure_index()
        _vectorstore = PineconeVectorStore(
            index=index,
            embedding=get_embeddings(),
            namespace=settings.pinecone_namespace,
        )
    return _vectorstore



def get_retriever():
    return get_vectorstore().as_retriever(search_kwargs={"k": settings.top_k})



def add_documents(chunks):

    for chunk in chunks:
        chunk.metadata["source"] = source_filename(
            chunk.metadata.get("source")
        )

    store = get_vectorstore()

    return store.add_documents(chunks)