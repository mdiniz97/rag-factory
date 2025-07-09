from fastapi import FastAPI
from dotenv import load_dotenv
from api.routes import ingestion, query

load_dotenv()

app = FastAPI(title="RAG Engine API")

app.include_router(ingestion.router)
app.include_router(query.router)

@app.get("/")
def read_root():
    return {"status": "ok", "service": "rag-engine"}
