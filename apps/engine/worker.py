import os
from celery import Celery
from dotenv import load_dotenv

load_dotenv()

redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "rag_worker",
    broker=redis_url,
    backend=redis_url
)

@celery_app.task(name="process-document")
def process_document(data):
    workspace_id = data.get("workspaceId")
    content = data.get("content")
    metadata = data.get("metadata")
    
    print(f"Processing document for workspace {workspace_id}")
    # TODO: Implement chunking, embedding, and vector storage
    
    return {"status": "processed", "workspace_id": workspace_id}
