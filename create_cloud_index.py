
from pinecone import Pinecone, ServerlessSpec
from app.core.config import get_settings

settings = get_settings()

pc = Pinecone(api_key=settings.pinecone_api_key)

INDEX_NAME = "astrix-cloud-vectors"

if INDEX_NAME not in pc.list_indexes().names():

    pc.create_index(
        name=INDEX_NAME,
        vector_type="dense",
        dimension=1024,
        metric="cosine",
        spec=ServerlessSpec(
            cloud="aws",
            region="us-east-1",
        ),
    )

    print("Vector index created successfully")

else:
    print("Index already exists")

print(pc.describe_index(INDEX_NAME))
