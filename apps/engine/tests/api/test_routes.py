import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock
from main import app
from api.deps import get_rag_service

client = TestClient(app)

@pytest.fixture
def mock_rag_service():
    mock = MagicMock()
    app.dependency_overrides[get_rag_service] = lambda: mock
    yield mock
    app.dependency_overrides = {}

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "rag-engine"}

def test_ingest_document(mock_rag_service):
    # Ingestion is async via Celery, so we mock the worker task
    with patch('api.routes.ingestion.process_document') as mock_task:
        mock_task.delay.return_value.id = "task-id"

        response = client.post("/ingest", json={
            "workspace_id": "ws-1",
            "document_id": "doc-1",
            "content": "text"
        })

        assert response.status_code == 200
        assert response.json() == {"status": "queued", "task_id": "task-id"}
        mock_task.delay.assert_called_once()

def test_query_rag(mock_rag_service):
    mock_rag_service.query.return_value = "Answer"

    response = client.post("/query", json={
        "workspace_id": "ws-1",
        "query": "question"
    })

    assert response.status_code == 200
    assert response.json() == {"answer": "Answer"}
    mock_rag_service.query.assert_called_once_with("ws-1", "question")

from unittest.mock import patch
