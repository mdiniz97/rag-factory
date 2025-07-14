from fastapi import APIRouter, HTTPException, Depends
from loguru import logger
from pydantic import BaseModel
from api.deps import get_rag_service
from services.rag_service import RAGService

router = APIRouter()

class QueryRequest(BaseModel):
    workspace_id: str
    query: str

@router.post("/query")
def query_rag(request: QueryRequest, service: RAGService = Depends(get_rag_service)):
    try:
        answer = service.query(request.workspace_id, request.query)
        return {"answer": answer}
    except Exception as e:
        logger.exception("Error processing query")
        raise HTTPException(status_code=500, detail=str(e))
