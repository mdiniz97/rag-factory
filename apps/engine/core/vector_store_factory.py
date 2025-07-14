from qdrant_client import QdrantClient
from qdrant_client.http import models
from langchain_qdrant import QdrantVectorStore
from .config import settings
from loguru import logger

class VectorStoreFactory:
    @staticmethod
    def create_vector_store(embeddings):
        client = QdrantClient(url=settings.qdrant_url)

        # Ensure collection exists
        if not client.collection_exists(collection_name=settings.collection_name):
            try:
                client.create_collection(
                    collection_name=settings.collection_name,
                    vectors_config=models.VectorParams(size=settings.vector_size, distance=models.Distance.COSINE),
                )
            except Exception as e:
                logger.warning(f"Could not create collection (might already exist): {e}")

        return QdrantVectorStore(
            client=client,
            collection_name=settings.collection_name,
            embedding=embeddings,
        )
