from qdrant_client import QdrantClient
from qdrant_client.http import models
from langchain_qdrant import QdrantVectorStore
from .config import settings

class VectorStoreFactory:
    @staticmethod
    def create_vector_store(embeddings):
        client = QdrantClient(url=settings.qdrant_url)
        
        # Ensure collection exists
        if not client.collection_exists(settings.collection_name):
            client.create_collection(
                collection_name=settings.collection_name,
                vectors_config=models.VectorParams(
                    size=settings.vector_size, 
                    distance=models.Distance.COSINE
                ),
            )
            
        return QdrantVectorStore(
            client=client,
            collection_name=settings.collection_name,
            embedding=embeddings,
        )
