import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    qdrant_url: str = "http://localhost:6333"
    openai_api_key: str | None = None
    google_api_key: str | None = None
    llm_provider: str = "ollama"  # ollama, openai, gemini
    embedding_provider: str = "huggingface"
    embedding_model: str = "nomic-embed-text"
    ollama_model: str = "llama3.2"
    ollama_base_url: str = "http://host.docker.internal:11434"
    ollama_embedding_model: str = "nomic-embed-text"
    collection_name: str = "rag_documents_v4"
    vector_size: int = 768
    redis_url: str = "redis://localhost:6379/0"
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
