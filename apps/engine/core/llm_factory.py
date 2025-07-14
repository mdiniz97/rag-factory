from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_huggingface import HuggingFaceEmbeddings
from .config import settings

class LLMFactory:
    @staticmethod
    def create_llm():
        if settings.llm_provider == "gemini":
            return ChatGoogleGenerativeAI(
                model="gemini-flash-latest",
                google_api_key=settings.google_api_key,
                temperature=0
            )
        elif settings.llm_provider == "openai" or settings.openai_api_key:
            return ChatOpenAI(
                temperature=0,
                openai_api_key=settings.openai_api_key,
                model_name="gpt-4o-mini"
            )
        else:
            # Fallback to Ollama
            return ChatOllama(
                model=settings.ollama_model,
                base_url=settings.ollama_base_url
            )

    @staticmethod
    def create_embeddings():
        if settings.embedding_provider == "openai" and settings.openai_api_key:
            return OpenAIEmbeddings(openai_api_key=settings.openai_api_key)
        elif settings.embedding_provider == "gemini" and settings.google_api_key:
            return GoogleGenerativeAIEmbeddings(model="models/text-embedding-004", google_api_key=settings.google_api_key)
        elif settings.embedding_provider == "ollama":
            return OllamaEmbeddings(
                model=settings.ollama_embedding_model,
                base_url=settings.ollama_base_url
            )
        else:
            return HuggingFaceEmbeddings(model_name=settings.embedding_model)
