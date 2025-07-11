import pytest
from unittest.mock import patch, MagicMock
from services.rag_service import RAGService

class TestRAGService:
    @patch('services.rag_service.LLMFactory')
    @patch('services.rag_service.VectorStoreFactory')
    def test_init(self, mock_vs_factory, mock_llm_factory):
        service = RAGService()
        mock_llm_factory.create_embeddings.assert_called_once()
        mock_vs_factory.create_vector_store.assert_called_once()

    @patch('services.rag_service.LLMFactory')
    @patch('services.rag_service.VectorStoreFactory')
    def test_ingest_text(self, mock_vs_factory, mock_llm_factory):
        mock_store = mock_vs_factory.create_vector_store.return_value
        service = RAGService()

        service.ingest_text("ws-1", "content", {"meta": "data"})

        mock_store.add_documents.assert_called_once()
        call_args = mock_store.add_documents.call_args
        docs = call_args[0][0]
        assert len(docs) > 0
        assert docs[0].page_content == "content"
        assert docs[0].metadata["workspace_id"] == "ws-1"
        assert docs[0].metadata["meta"] == "data"

    @patch('services.rag_service.RetrievalQA')
    @patch('services.rag_service.LLMFactory')
    @patch('services.rag_service.VectorStoreFactory')
    def test_query(self, mock_vs_factory, mock_llm_factory, mock_qa):
        mock_store = mock_vs_factory.create_vector_store.return_value
        mock_retriever = mock_store.as_retriever.return_value
        mock_chain = mock_qa.from_chain_type.return_value
        mock_chain.invoke.return_value = {"result": "answer", "source_documents": []}

        service = RAGService()
        answer = service.query("ws-1", "question")

        assert answer == "answer"
        mock_llm_factory.create_llm.assert_called_once()
        mock_store.as_retriever.assert_called_once()

        # Check filter in retriever
        kwargs = mock_store.as_retriever.call_args[1]
        assert kwargs['search_kwargs']['filter']['must'][0]['match']['value'] == "ws-1"
