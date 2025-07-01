import os
from typing import List, Optional
from qdrant_client import QdrantClient
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Qdrant
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.docstore.document import Document
from langchain.chains import RetrievalQA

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

        # Initialize Vector Store
        self.vector_store = Qdrant(
            client=self.client,
            collection_name="rag_documents",
            embeddings=self.embeddings,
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
        if not self.openai_api_key:
            return "Error: OPENAI_API_KEY is required for querying."

        llm = ChatOpenAI(temperature=0, openai_api_key=self.openai_api_key, model_name="gpt-3.5-turbo")
        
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
        
        qa_chain = RetrievalQA.from_chain_type(llm=llm, chain_type="stuff", retriever=retriever)
        return qa_chain.run(query_text)
