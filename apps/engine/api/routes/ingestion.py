from fastapi import APIRouter
from pydantic import BaseModel
from worker import process_document

router = APIRouter()

class IngestRequest(BaseModel):
    workspace_id: str
    document_id: str
    content: str | None = None
    file_path: str | None = None
    file_type: str | None = None
    metadata: dict = {}

@router.post("/ingest")
def ingest_document(request: IngestRequest):
    task = process_document.delay(request.model_dump())
    return {"status": "queued", "task_id": task.id}
