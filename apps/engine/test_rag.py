import unittest
from unittest.mock import MagicMock, patch
from rag import RAGService

class TestRAGService(unittest.TestCase):
    @patch('rag.QdrantClient')
    @patch('rag.OpenAIEmbeddings')
    @patch('rag.Qdrant')
    def setUp(self, mock_qdrant_store, mock_embeddings, mock_client):
        self.mock_vector_store = MagicMock()
        mock_qdrant_store.return_value = self.mock_vector_store

        # Mock environment variables
        with patch.dict('os.environ', {'OPENAI_API_KEY': 'test-key'}):
            self.rag_service = RAGService()

    def test_ingest_text(self):
        self.rag_service.ingest_text("workspace-1", "test content")
        self.mock_vector_store.add_documents.assert_called_once()

        # Verify metadata
        call_args = self.mock_vector_store.add_documents.call_args
        docs = call_args[0][0]
        self.assertEqual(docs[0].metadata['workspace_id'], 'workspace-1')

    @patch('rag.RetrievalQA')
    @patch('rag.ChatOpenAI')
    def test_query(self, mock_chat, mock_qa):
        mock_chain = MagicMock()
        mock_qa.from_chain_type.return_value = mock_chain
        mock_chain.run.return_value = "Test Answer"

        answer = self.rag_service.query("workspace-1", "question")

        self.assertEqual(answer, "Test Answer")
        mock_qa.from_chain_type.assert_called_once()

if __name__ == '__main__':
    unittest.main()
