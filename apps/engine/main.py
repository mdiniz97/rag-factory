from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from rag import RAGService
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()
rag_service = RAGService()

class QueryRequest(BaseModel):
    workspace_id: str
    query: str

class IngestRequest(BaseModel):
    workspace_id: str
    document_id: str
    content: str = None
    file_path: str = None
    file_type: str = None
    metadata: dict = {}

@app.post("/ingest")
def ingest_document(request: IngestRequest):
    from worker import process_document
    task = process_document.delay(request.dict())
    return {"status": "queued", "task_id": task.id}

@app.get("/")
def read_root():
    return {"status": "ok", "service": "rag-engine"}

@app.post("/query")
def query_rag(request: QueryRequest):
    try:
        answer = rag_service.query(request.workspace_id, request.query)
        return {"answer": answer}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
