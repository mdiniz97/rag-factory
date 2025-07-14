import os
import tempfile
from celery import Celery
from dotenv import load_dotenv
from minio import Minio
from services.rag_service import RAGService
from pypdf import PdfReader
from loguru import logger

# Disable tokenizers parallelism to avoid deadlocks/segfaults in Celery
os.environ["TOKENIZERS_PARALLELISM"] = "false"

load_dotenv()

redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
minio_endpoint = os.getenv("MINIO_ENDPOINT", "localhost:9000")
minio_access_key = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
minio_secret_key = os.getenv("MINIO_SECRET_KEY", "minioadmin")
minio_bucket = "rag-documents"

celery_app = Celery(
    "rag_worker",
    broker=redis_url,
    backend=redis_url
)

# Initialize Services
rag_service = RAGService()
minio_client = Minio(
    minio_endpoint,
    access_key=minio_access_key,
    secret_key=minio_secret_key,
    secure=False
)

@celery_app.task(name="process-document")
def process_document(data):
    workspace_id = data.get("workspaceId") or data.get("workspace_id")
    document_id = data.get("documentId") or data.get("document_id")
    content = data.get("content")
    file_path = data.get("filePath") or data.get("file_path")
    file_type = data.get("fileType") or data.get("file_type")
    metadata = data.get("metadata") or {}

    logger.info(f"Processing document {document_id} for workspace {workspace_id}")

    try:
        text_content = ""

        if content:
            text_content = content
        elif file_path:
            # Download file from MinIO
            with tempfile.NamedTemporaryFile(delete=False) as tmp_file:
                minio_client.fget_object(minio_bucket, file_path, tmp_file.name)
                local_path = tmp_file.name

            try:
                if file_type == "application/pdf":
                    reader = PdfReader(local_path)
                    text_content = ""
                    for page in reader.pages:
                        text_content += page.extract_text() + "\n"
                    logger.debug(f"Extracted text length: {len(text_content)}")
                    logger.trace(f"First 500 chars: {text_content[:500]}")
                else:
                    # Default to text/plain or try to read as text
                    with open(local_path, 'r', encoding='utf-8', errors='ignore') as f:
                        text_content = f.read()
            finally:
                os.remove(local_path)
        if text_content:
            rag_service.ingest_text(workspace_id, text_content, {
                "document_id": document_id,
                "source": file_path or "raw_text",
                **metadata
            })
            return {"status": "completed", "document_id": document_id}
        else:
            return {"status": "failed", "reason": "No content extracted"}

    except Exception as e:
        logger.error(f"Error processing document: {e}")
        return {"status": "failed", "reason": str(e)}
