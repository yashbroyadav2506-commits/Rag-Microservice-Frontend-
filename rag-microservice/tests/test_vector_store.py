import os
import unittest
from unittest.mock import Mock, patch

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from qdrant_client import QdrantClient, models

from app.db import vector_store


class FixedEmbeddings(Embeddings):
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0, 0.0] for _ in texts]

    def embed_query(self, text: str) -> list[float]:
        return [1.0, 0.0, 0.0]


class VectorStoreTests(unittest.TestCase):
    def setUp(self):
        vector_store.get_vector_store.cache_clear()
        vector_store._get_embeddings.cache_clear()

    def tearDown(self):
        vector_store.get_vector_store.cache_clear()
        vector_store._get_embeddings.cache_clear()

    def test_qdrant_backend_creates_collection_and_owner_index(self):
        client = Mock()
        client.collection_exists.return_value = False
        client.create_collection.return_value = True
        with (
            patch.dict(
                os.environ,
                {
                    "QDRANT_URL": "https://example.qdrant.io",
                    "QDRANT_API_KEY": "test-key",
                },
            ),
            patch.object(vector_store, "HuggingFaceEmbeddings") as embeddings,
            patch.object(vector_store, "QdrantClient", return_value=client),
            patch.object(vector_store, "QdrantVectorStore", return_value=Mock()) as qdrant,
        ):
            embeddings.return_value.embed_query.return_value = [0.0] * 384
            instance = vector_store.get_vector_store("alice")

        client.create_collection.assert_called_once_with(
            collection_name="user_alice_docs",
            vectors_config=models.VectorParams(size=384, distance=models.Distance.COSINE),
        )
        client.create_payload_index.assert_called_once_with(
            collection_name="user_alice_docs",
            field_name="metadata.user_id",
            field_schema=models.PayloadSchemaType.KEYWORD,
        )
        self.assertEqual(qdrant.call_args.kwargs["collection_name"], "user_alice_docs")
        self.assertIs(instance, qdrant.return_value)

    def test_qdrant_configuration_errors_are_explicit(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            patch.object(vector_store, "HuggingFaceEmbeddings"),
            self.assertRaisesRegex(RuntimeError, "QDRANT_URL and QDRANT_API_KEY"),
        ):
            vector_store.get_vector_store("alice")

    def test_qdrant_owner_filter_is_applied_to_metadata_payload(self):
        client = QdrantClient(":memory:")
        try:
            with (
                patch.dict(
                    os.environ,
                    {
                        "QDRANT_URL": "https://example.qdrant.io",
                        "QDRANT_API_KEY": "test-key",
                    },
                ),
                patch.object(vector_store, "HuggingFaceEmbeddings", return_value=FixedEmbeddings()),
                patch.object(vector_store, "QdrantClient", return_value=client),
            ):
                alice_store = vector_store.get_vector_store("alice")
                bob_store = vector_store.get_vector_store("bob")
                alice_store.add_documents(
                    [
                        Document(
                            page_content="Alice's private document",
                            metadata={"user_id": "alice"},
                        ),
                    ]
                )
                bob_store.add_documents(
                    [
                        Document(
                            page_content="Bob's private document",
                            metadata={"user_id": "bob"},
                        )
                    ]
                )
                results = alice_store.similarity_search(
                    "private document", k=2, filter=vector_store.get_user_filter("alice")
                )
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0].metadata["user_id"], "alice")
            self.assertEqual(alice_store.collection_name, "user_alice_docs")
            self.assertEqual(bob_store.collection_name, "user_bob_docs")
        finally:
            client.close()


if __name__ == "__main__":
    unittest.main()
