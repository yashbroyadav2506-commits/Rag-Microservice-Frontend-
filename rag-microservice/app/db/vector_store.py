import os
from functools import lru_cache

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.vectorstores import VectorStore
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient, models
from qdrant_client.http.exceptions import UnexpectedResponse


@lru_cache(maxsize=1)
def _get_embeddings() -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")


@lru_cache(maxsize=128)
def get_vector_store(user_id: str) -> VectorStore:
    """Returns the Qdrant collection assigned to one user."""
    url = os.getenv("QDRANT_URL")
    api_key = os.getenv("QDRANT_API_KEY")
    if not url or not api_key:
        raise RuntimeError("QDRANT_URL and QDRANT_API_KEY are required.")

    embeddings = _get_embeddings()
    collection_name = f"user_{user_id}_docs"
    client = QdrantClient(url=url, api_key=api_key)
    if not client.collection_exists(collection_name):
        vector_size = len(embeddings.embed_query("Qdrant collection dimension check"))
        try:
            collection_created = client.create_collection(
                collection_name=collection_name,
                vectors_config=models.VectorParams(
                    size=vector_size,
                    distance=models.Distance.COSINE,
                ),
            )
        except UnexpectedResponse:
            if not client.collection_exists(collection_name):
                raise
            collection_created = False
        if collection_created:
            client.create_payload_index(
                collection_name=collection_name,
                field_name="metadata.user_id",
                field_schema=models.PayloadSchemaType.KEYWORD,
            )

    return QdrantVectorStore(
        client=client,
        collection_name=collection_name,
        embedding=embeddings,
    )


def get_user_filter(user_id: str) -> models.Filter:
    return models.Filter(
        must=[
            models.FieldCondition(
                key="metadata.user_id",
                match=models.MatchValue(value=user_id),
            )
        ]
    )