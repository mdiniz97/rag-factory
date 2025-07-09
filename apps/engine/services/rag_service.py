from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_classic.chains import RetrievalQA
from langchain_core.prompts import PromptTemplate
from core.llm_factory import LLMFactory
from core.vector_store_factory import VectorStoreFactory

class RAGService:
    def __init__(self):
        self.embeddings = LLMFactory.create_embeddings()
        self.vector_store = VectorStoreFactory.create_vector_store(self.embeddings)

    def ingest_text(self, workspace_id: str, content: str, metadata: dict = None):
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        docs = text_splitter.create_documents([content], metadatas=[metadata or {}])

        # Add workspace_id to metadata for filtering
        for doc in docs:
            doc.metadata["workspace_id"] = workspace_id

        self.vector_store.add_documents(docs)
        print(f"Ingested {len(docs)} chunks for workspace {workspace_id}")

    def query(self, workspace_id: str, query_text: str) -> str:
        llm = LLMFactory.create_llm()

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
Você DEVE usar raciocínio lógico simples. Se o texto afirma algo (ex: "O céu é azul"), e a pergunta é o oposto (ex: "O céu é verde?"), você deve responder que não, com base no texto.
Se a informação não estiver no contexto e não puder ser deduzida, responda "Não sei".
Não use conhecimento externo.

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

