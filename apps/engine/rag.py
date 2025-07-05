import os
from typing import List, Optional
from qdrant_client import QdrantClient
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_qdrant import QdrantVectorStore
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_classic.chains import RetrievalQA

from langchain_core.prompts import PromptTemplate

class RAGService:
    def __init__(self):
        self.qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333")
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        
        # Initialize Qdrant Client
        self.client = QdrantClient(url=self.qdrant_url)
        
        # Initialize Embeddings
        if self.openai_api_key:
            self.embeddings = OpenAIEmbeddings(openai_api_key=self.openai_api_key)
        else:
            # Fallback to local embeddings if no key provided
            print("No OPENAI_API_KEY found. Using local HuggingFace embeddings.")
            self.embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

        # Ensure collection exists
        if not self.client.collection_exists("rag_documents"):
            from qdrant_client.http import models
            self.client.create_collection(
                collection_name="rag_documents",
                vectors_config=models.VectorParams(size=384, distance=models.Distance.COSINE),
            )

        # Initialize Vector Store
        self.vector_store = QdrantVectorStore(
            client=self.client,
            collection_name="rag_documents",
            embedding=self.embeddings,
        )

    def ingest_text(self, workspace_id: str, content: str, metadata: dict = None):
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        docs = text_splitter.create_documents([content], metadatas=[metadata or {}])
        
        # Add workspace_id to metadata for filtering
        for doc in docs:
            doc.metadata["workspace_id"] = workspace_id
            
        self.vector_store.add_documents(docs)
        print(f"Ingested {len(docs)} chunks for workspace {workspace_id}")

    def query(self, workspace_id: str, query_text: str) -> str:
        if self.openai_api_key:
            llm = ChatOpenAI(temperature=0, openai_api_key=self.openai_api_key, model_name="gpt-3.5-turbo")
        else:
            # Fallback to Ollama
            from langchain_community.chat_models import ChatOllama
            # Ensure you have pulled the model: `ollama pull llama3`
            llm = ChatOllama(model="llama3")
        
        # Create a retriever with a filter for the specific workspace
        retriever = self.vector_store.as_retriever(
            search_kwargs={
                "filter": {
                    "must": [
                        {"key": "metadata.workspace_id", "match": {"value": workspace_id}}
                    ]
                }
            }
        )
        
        # Define strict prompt
        template = """Você é um assistente de IA honesto.
Sua tarefa é responder à pergunta usando APENAS as informações fornecidas no contexto abaixo.
Se a informação exata solicitada na pergunta não estiver escrita no contexto, você DEVE responder "Não sei".
Não tente adivinhar. Não use conhecimento externo.

Contexto:
{context}

Pergunta: {question}

Resposta:"""
        QA_CHAIN_PROMPT = PromptTemplate.from_template(template)

        try:
            qa_chain = RetrievalQA.from_chain_type(
                llm=llm, 
                chain_type="stuff", 
                retriever=retriever,
                chain_type_kwargs={"prompt": QA_CHAIN_PROMPT},
                return_source_documents=True
            )
            result = qa_chain.invoke(query_text)
            
            # Log retrieved docs for debugging
            print(f"DEBUG: Retrieved {len(result.get('source_documents', []))} docs")
            for doc in result.get('source_documents', []):
                print(f"DEBUG: Doc content: {doc.page_content[:100]}...")
                
            return result['result']
        except Exception as e:
            error_msg = str(e)
            if "Connection refused" in error_msg or "NewConnectionError" in error_msg:
                return "Error: Could not connect to Ollama. Please ensure Ollama is running (e.g., `ollama serve`) and the model is pulled (`ollama pull llama3`)."
            return f"Error: {error_msg}"
