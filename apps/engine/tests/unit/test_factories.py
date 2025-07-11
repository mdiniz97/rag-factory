import pytest
from unittest.mock import patch, MagicMock
from core.llm_factory import LLMFactory
from core.vector_store_factory import VectorStoreFactory
from core.config import settings

class TestLLMFactory:
    @patch('core.llm_factory.ChatOpenAI')
    def test_create_llm_openai(self, mock_openai):
        # Simulate OpenAI Key present
        with patch.object(settings, 'openai_api_key', 'test-key'):
            llm = LLMFactory.create_llm()
            mock_openai.assert_called_once()
            assert llm == mock_openai.return_value

    @patch('core.llm_factory.ChatOllama')
    def test_create_llm_ollama(self, mock_ollama):
        # Simulate No OpenAI Key
        with patch.object(settings, 'openai_api_key', None):
            llm = LLMFactory.create_llm()
            mock_ollama.assert_called_once_with(model=settings.ollama_model)
            assert llm == mock_ollama.return_value

    @patch('langchain_openai.OpenAIEmbeddings')
    def test_create_embeddings_openai(self, mock_openai_emb):
        with patch.object(settings, 'openai_api_key', 'test-key'):
            emb = LLMFactory.create_embeddings()
            mock_openai_emb.assert_called_once()
            assert emb == mock_openai_emb.return_value

    @patch('langchain_huggingface.HuggingFaceEmbeddings')
    def test_create_embeddings_huggingface(self, mock_hf_emb):
        with patch.object(settings, 'openai_api_key', None):
            emb = LLMFactory.create_embeddings()
            mock_hf_emb.assert_called_once_with(model_name=settings.embedding_model)
            assert emb == mock_hf_emb.return_value

class TestVectorStoreFactory:
    @patch('core.vector_store_factory.QdrantClient')
    @patch('core.vector_store_factory.QdrantVectorStore')
    def test_create_vector_store(self, mock_vector_store, mock_client):
        mock_embeddings = MagicMock()
        mock_client_instance = mock_client.return_value
        mock_client_instance.collection_exists.return_value = False

        store = VectorStoreFactory.create_vector_store(mock_embeddings)

        # Check client creation
        mock_client.assert_called_once_with(url=settings.qdrant_url)
        
        # Check collection creation
        mock_client_instance.create_collection.assert_called_once()
        
        # Check store creation
        mock_vector_store.assert_called_once_with(
            client=mock_client_instance,
            collection_name=settings.collection_name,
            embedding=mock_embeddings
        )
        assert store == mock_vector_store.return_value
