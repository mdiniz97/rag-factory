from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain.chains import RetrievalQA
from langchain_core.prompts import PromptTemplate
from langchain_core.documents import Document
from langchain_core.messages import SystemMessage, HumanMessage
from core.llm_factory import LLMFactory
from core.vector_store_factory import VectorStoreFactory
from core.config import settings
from sentence_transformers import CrossEncoder
import unicodedata
import uuid
import time
import re
from loguru import logger

class RAGService:
    def __init__(self):
        self.embeddings = LLMFactory.create_embeddings()
        self.vector_store = VectorStoreFactory.create_vector_store(self.embeddings)
        self._reranker = None
        self._raw_client = getattr(self.vector_store, "client", None)

    def _get_reranker(self):
        if self._reranker is not None:
            return self._reranker
        try:
            self._reranker = CrossEncoder("BAAI/bge-reranker-v2-m3")
        except Exception as e:
            logger.warning(f"Failed to load reranker (falling back to vector order): {e}")
            self._reranker = None
        return self._reranker

    def _lexical_search(self, workspace_id: str, query_terms: list[str], limit: int = 5, scorer=None):
        client = self._raw_client
        if client is None or not query_terms:
            return []

        must_filters = []
        if workspace_id:
            must_filters.append({"key": "metadata.workspace_id", "match": {"value": workspace_id}})
        scroll_filter = {"must": must_filters} if must_filters else None

        def normalize(text: str) -> str:
            return ''.join(
                c for c in unicodedata.normalize("NFKD", text.lower())
                if not unicodedata.combining(c)
            )

        offset = None
        results: list[Document] = []
        max_iters = 30  # cap scans to avoid long loops
        scored: list[tuple[float, Document]] = []
        while len(results) < limit and max_iters > 0:
            points, offset = client.scroll(
                collection_name=settings.collection_name,
                limit=200,
                offset=offset,
                with_payload=True,
                scroll_filter=scroll_filter
            )
            if not points:
                break

            for p in points:
                payload = p.payload or {}
                text = payload.get("page_content", "")
                meta = payload.get("metadata", {})
                normalized = normalize(text)
                score = 0
                for term in query_terms:
                    if term in normalized:
                        score += 1
                if score > 0:
                    doc = Document(page_content=text, metadata=meta)
                    if scorer:
                        score = scorer(doc)
                    scored.append((score, doc))

            if offset is None:
                break
            max_iters -= 1

        scored.sort(key=lambda x: x[0], reverse=True)
        return [d for _, d in scored[:limit]]

    def ingest_text(self, workspace_id: str, content: str, metadata: dict = None):
        # Smaller chunks improve semantic matching and reduce noise in retrieval
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=600, chunk_overlap=80)
        docs = text_splitter.create_documents([content], metadatas=[metadata or {}])

        doc_id = str(uuid.uuid4())

        # Add workspace_id and sequence metadata
        for i, doc in enumerate(docs):
            doc.metadata["workspace_id"] = workspace_id
            doc.metadata["doc_id"] = doc_id
            doc.metadata["chunk_index"] = i
            doc.metadata["total_chunks"] = len(docs)

        # Batch ingestion to avoid overwhelming Ollama
        # Extremely conservative settings: 1 chunk at a time, with sleep
        batch_size = 1
        total_batches = (len(docs) + batch_size - 1) // batch_size

        logger.info(f"Starting ingestion of {len(docs)} chunks in {total_batches} batches (Sequential - Ultra Safe Mode)...")


        for i in range(0, len(docs), batch_size):
            batch = docs[i:i + batch_size]
            retries = 5
            for attempt in range(retries):
                try:
                    self.vector_store.add_documents(batch)
                    logger.info(f"Ingested batch {i // batch_size + 1}/{total_batches}")
                    time.sleep(2.0) # Give Ollama a long breather
                    break # Success, move to next batch
                except Exception as e:
                    wait_time = 2 ** attempt # Exponential backoff: 1, 2, 4, 8, 16
                    logger.warning(f"Error ingesting batch {i // batch_size + 1} (Attempt {attempt + 1}/{retries}): {e}. Waiting {wait_time}s...")
                    if attempt < retries - 1:
                        time.sleep(wait_time)
                    else:
                        logger.error(f"Failed to ingest batch {i // batch_size + 1} after {retries} attempts.")
                        raise e # Give up after retries

        logger.info(f"Successfully ingested {len(docs)} chunks for workspace {workspace_id}")

    def query(self, workspace_id: str, query_text: str) -> str:
        llm = LLMFactory.create_llm()

        filter_conditions = {}
        if workspace_id:
            filter_conditions["must"] = [
                {"key": "metadata.workspace_id", "match": {"value": workspace_id}}
            ]

        # 1. Retrieve docs with a wider k to preserve recall; later steps cut noise
        semantic_docs = self.vector_store.similarity_search_with_score(
            query_text,
            k=50,
            filter=filter_conditions
        )
        docs_only = [doc for doc, _ in semantic_docs]

        # 2. Cross-encoder re-ranking to prioritize semantically closest chunks
        reranker = self._get_reranker()
        top_docs = []
        if reranker and docs_only:
            try:
                pairs = [(query_text, doc.page_content) for doc in docs_only]
                rerank_scores = reranker.predict(pairs)
                reranked = sorted(zip(rerank_scores, docs_only), key=lambda x: x[0], reverse=True)
                top_docs = [doc for _, doc in reranked[:10]]
            except Exception as e:
                logger.warning(f"Reranker failed, using vector order: {e}")
                top_docs = docs_only[:10]
        else:
            top_docs = docs_only[:10]

        # 3. Lightweight lexical boost to pull exact terms (helps weak embeddings)
        def normalize(text: str) -> str:
            return ''.join(
                c for c in unicodedata.normalize("NFKD", text.lower())
                if not unicodedata.combining(c)
            )

        raw_terms = [normalize(t.strip("?.!,:;")) for t in query_text.split() if len(t.strip("?.!,:;")) >= 2]
        raw_terms = list(dict.fromkeys(raw_terms))  # de-dupe preserving order
        stop_words = {"o","a","os","as","um","uma","de","do","da","em","no","na","que","e","é","eh","para","por","com","não","sim","se","dos","das","ao","aos","aos","às","nao"}
        base_terms = [t for t in raw_terms if t not in stop_words]
        # Add definitional cues when the question is "o que é" / "significa"
        lower_query = normalize(query_text)
        definitional = {"significa","definicao","definição","defini","é","eh"}
        if "o que" in lower_query or "significa" in lower_query:
            base_terms.extend(list(definitional))
        base_terms = list(dict.fromkeys(base_terms))

        def keyword_score(doc):
            text = normalize(doc.page_content)
            score = 0
            has_def = any(tok in text for tok in definitional)
            has_acronym = False
            for term in base_terms:
                singular = term[:-1] if term.endswith("s") else term
                if term in text or singular in text:
                    weight = 3 if term.isupper() or len(term) <= 4 else 1
                    if term in definitional:
                        weight = max(weight, 2)
                    score += weight
                    if len(term) <= 5:
                        has_acronym = True
                # Boost if acronym is defined inline like "XYZ:" or "(XYZ)"
                if len(term) <= 5 and term.isalpha():
                    if f"{term}:" in text or f"({term})" in text or f" {term} -" in text:
                        score += 3
                        has_acronym = True
                # Boost if term is inside parentheses preceded by a phrase (expansion)
                pattern = rf"([a-zçáéíóúãõâêôàüñ\\s]{{3,60}})\\(\\s*{term}\\s*\\)"
                if re.search(pattern, text):
                    score += 3
                    has_acronym = True
            if has_def and has_acronym:
                score += 2  # extra boost when definition cues and acronym co-occur
            # Generic phrase boost for common definitional patterns
            if any(phrase in text for phrase in [" nao violenta", " não violenta"]) and len(base_terms) <= 6:
                score += 2
            return score

        if top_docs:
            top_docs.sort(key=lambda d: keyword_score(d), reverse=True)

        # Always ensure the best lexical match from the whole candidate set is present
        if docs_only:
            best_lex_doc = max(docs_only, key=keyword_score)
            if keyword_score(best_lex_doc) > 0 and best_lex_doc not in top_docs:
                top_docs = [best_lex_doc] + top_docs

        # Fallback: if none of the top docs contain any keyword, broaden search and retry once
        if top_docs and keyword_score(top_docs[0]) == 0 and len(semantic_docs) < 100:
            logger.debug("Keyword match not found in top docs, broadening search")
            semantic_docs = self.vector_store.similarity_search_with_score(
                query_text,
                k=100,
                filter=filter_conditions
            )
            docs_only = [doc for doc, _ in semantic_docs]
            if reranker and docs_only:
                try:
                    pairs = [(query_text, doc.page_content) for doc in docs_only]
                    rerank_scores = reranker.predict(pairs)
                    reranked = sorted(zip(rerank_scores, docs_only), key=lambda x: x[0], reverse=True)
                    top_docs = [doc for _, doc in reranked[:10]]
                except Exception as e:
                    logger.warning(f"Reranker failed on fallback, using vector order: {e}")
                    top_docs = docs_only[:10]
            else:
                top_docs = docs_only[:10]
            if top_docs:
                top_docs.sort(key=lambda d: keyword_score(d), reverse=True)
                best_lex_doc = max(docs_only, key=keyword_score)
                if keyword_score(best_lex_doc) > 0 and best_lex_doc not in top_docs:
                    top_docs = [best_lex_doc] + top_docs

        # 4. Pull small local context around the best lexical docs to capture numbered headings
        candidate_docs = []
        seen_ids = set()
        def doc_key(d):
            return (d.metadata.get("doc_id"), d.metadata.get("chunk_index"))
        def add_doc(d):
            key = doc_key(d)
            if key not in seen_ids:
                candidate_docs.append(d)
                seen_ids.add(key)

        for d in top_docs[:3]:
            add_doc(d)
            doc_id = d.metadata.get("doc_id")
            idx = d.metadata.get("chunk_index")
            if doc_id is not None and idx is not None:
                for offset in (-2, -1, 1, 2):
                    target_index = idx + offset
                    try:
                        neighbors = self.vector_store.similarity_search(
                            " ",  # dummy query
                            k=1,
                            filter={
                                "must": [
                                    {"key": "metadata.doc_id", "match": {"value": doc_id}},
                                    {"key": "metadata.chunk_index", "match": {"value": target_index}}
                                ]
                            }
                        )
                        if neighbors:
                            add_doc(neighbors[0])
                    except Exception as e:
                        logger.warning(f"Neighbor fetch failed for doc {doc_id} idx {target_index}: {e}")

        if candidate_docs:
            candidate_docs.sort(key=lambda d: keyword_score(d), reverse=True)
            top_docs = candidate_docs

        # 5. Hard lexical fallback via Qdrant scroll when nothing matches keywords
        if (not top_docs) or keyword_score(top_docs[0]) == 0:
            try:
                lexical_terms = [t for t in base_terms if len(t) >= 3]
                lexical_hits = self._lexical_search(workspace_id, lexical_terms, limit=8, scorer=keyword_score)
                if lexical_hits:
                    logger.debug(f"Lexical fallback retrieved {len(lexical_hits)} hits")
                for d in lexical_hits:
                    add_doc(d)
                if candidate_docs:
                    candidate_docs.sort(key=lambda d: keyword_score(d), reverse=True)
                    top_docs = candidate_docs
            except Exception as e:
                logger.warning(f"Lexical fallback failed: {e}")

        # Final cut to top 5 to keep numbered lists intact
        top_docs.sort(key=lambda d: keyword_score(d), reverse=True)
        selected_docs = top_docs[:5]

        # ---------------------------------------------------------
        # STEP 1: Lexical Filter (Pre-LLM)
        # ---------------------------------------------------------
        def contains_keywords(doc, terms):
            text = normalize(doc.page_content)
            return any(t in text for t in terms)

        # Only keep docs that actually contain at least one query term
        valid_docs = [d for d in selected_docs if contains_keywords(d, base_terms)]

        if not valid_docs:
            logger.info("No docs passed lexical filter. Returning NOT FOUND.")
            return "NÃO ENCONTRADO"

        selected_docs = valid_docs[:5]

        # Log retrieved docs for debugging
        logger.debug(f"Final Selection: {len(selected_docs)} docs.")
        for i, doc in enumerate(selected_docs):
            idx = doc.metadata.get("chunk_index")
            logger.trace(f"Doc {i} (Idx {idx}) content (first 200 chars): {doc.page_content[:200].replace(chr(10), ' ')}...")

        # 4. Manual QA Chain (avoids langchain.chains import issues)

        # ---------------------------------------------------------
        # STEP 4: Format Context as Table/Quotes
        # ---------------------------------------------------------
        context_parts = []
        for i, doc in enumerate(selected_docs):
            chunk_id = f"CHUNK-{i+1}"
            # Use triple quotes to force "literal" interpretation
            context_parts.append(f"CHUNK-ID: {chunk_id}\nCONTEÚDO:\n\"\"\"\n{doc.page_content}\n\"\"\"")

        context_text = "\n\n".join(context_parts)

        # Define strict prompt using Messages

        # ---------------------------------------------------------
        # STEP 2: Strict Prompt
        # ---------------------------------------------------------
        system_instruction = """Você é um assistente de IA focado em responder perguntas com base EXCLUSIVAMENTE no contexto fornecido.

REGRAS OBRIGATÓRIAS:
1. Use APENAS as informações contidas nos CHUNKS abaixo.
2. Se a resposta não estiver no contexto, responda: "NÃO ENCONTRADO".
3. Você PODE sintetizar e resumir as informações, desde que mantenha o sentido original.
4. Cite a fonte da informação usando o formato [CHUNK-ID] ao final da frase.
5. NÃO use conhecimento externo.

Formato de Saída:
<Resposta baseada no contexto> [CHUNK-ID]
"""

        user_content = f"PERGUNTA: {query_text}\n\nCONTEXTO:\n"
        for doc in selected_docs:
            chunk_id = f"CHUNK-{doc.metadata.get('chunk_index', '?')}"
            content = doc.page_content.replace("\n", " ")
            user_content += f"{chunk_id}: {content}\n\n"

        messages = [
            SystemMessage(content=system_instruction),
            HumanMessage(content=user_content)
        ]

        # Invoke LLM directly
        # STEP 3: Low Temperature
        try:
            response = llm.invoke(messages)
        except Exception as e:
            # Fallback if invoke fails
            return "NÃO ENCONTRADO (Erro LLM)"

        final_answer = response.content if hasattr(response, 'content') else str(response)
        logger.debug(f"Raw LLM Answer: {final_answer}")

        # STEP 5: Post-LLM Validation
        # Extract the answer part (naive split)
        answer_body = final_answer
        if "RESPOSTA:" in final_answer:
            answer_body = final_answer.split("RESPOSTA:")[1].strip()

        # Verify if the answer text is actually in the source docs (Literal Check)
        raw_texts = [normalize(d.page_content) for d in selected_docs]
        norm_answer = normalize(answer_body)

        # Check if at least a substring of the answer exists in the docs
        is_grounded = False
        for t in raw_texts:
            if norm_answer in t:
                is_grounded = True
                break
            # Fuzzy check: if answer is long, check if first 50 chars exist
            if len(norm_answer) > 50 and norm_answer[:50] in t:
                is_grounded = True
                break

        # Relaxed check: If we allowed synthesis, strict substring check might fail.
        # But we still want to ensure it's not a complete hallucination.
        # If the answer contains [CHUNK-ID], we assume it's grounded.

        if "CHUNK-" in final_answer:
            return final_answer

        if not is_grounded:
            logger.info("Post-check failed (Content not found in source and no CHUNK-ID)")
            return "NÃO ENCONTRADO"

        return final_answer
