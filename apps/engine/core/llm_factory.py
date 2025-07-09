from langchain_openai import ChatOpenAI
from langchain_community.chat_models import ChatOllama
from .config import settings

class LLMFactory:
    @staticmethod
    def create_llm():
        if settings.openai_api_key:
            return ChatOpenAI(
                temperature=0, 
                openai_api_key=settings.openai_api_key, 
                model_name="gpt-3.5-turbo"
            )
        else:
            # Fallback to Ollama
            return ChatOllama(model=settings.ollama_model)

    @staticmethod
    def create_embeddings():
        if settings.openai_api_key:
            from langchain_openai import OpenAIEmbeddings
            return OpenAIEmbeddings(openai_api_key=settings.openai_api_key)
        else:
            from langchain_huggingface import HuggingFaceEmbeddings
            return HuggingFaceEmbeddings(model_name=settings.embedding_model)
