import os
from typing import Any
from loguru import logger
import chromadb
from sentence_transformers import SentenceTransformer
from langchain_text_splitters import RecursiveCharacterTextSplitter


class RAGPipeline:
    DEFAULT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
    DEFAULT_CHUNK_SIZE = 500
    DEFAULT_CHUNK_OVERLAP = 50

    def __init__(
        self,
        chroma_persist_directory: str = "./data/chroma",
        embedding_model: str | None = None,
        collection_name: str = "documents",
        chunk_size: int | None = None,
        chunk_overlap: int | None = None,
    ):
        os.makedirs(chroma_persist_directory, exist_ok=True)

        self._chroma = chromadb.PersistentClient(path=chroma_persist_directory)
        self._collection = self._chroma.get_or_create_collection(name=collection_name)

        model_name = embedding_model or self.DEFAULT_MODEL
        self._embedding_model = SentenceTransformer(model_name)
        logger.info(f"Model loaded: {model_name}")

        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size or self.DEFAULT_CHUNK_SIZE,
            chunk_overlap=chunk_overlap or self.DEFAULT_CHUNK_OVERLAP,
        )

    def add_documents(
        self,
        texts: list[str],
        metadatas: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        if not texts:
            return {"status": "skipped", "chunks_added": 0}

        metadatas = metadatas or [{}] * len(texts)
        chunks, chunk_metas, chunk_ids = [], [], []

        for idx, (text, meta) in enumerate(zip(texts, metadatas)):
            splits = self._splitter.split_text(text)
            for i, chunk in enumerate(splits):
                chunks.append(chunk)
                chunk_metas.append({**meta, "chunk_id": f"doc_{idx}_{i}"})
                chunk_ids.append(f"doc_{idx}_{i}")

        embeddings = self._embedding_model.encode(chunks, convert_to_numpy=True).tolist()

        self._collection.add(
            embeddings=embeddings,
            documents=chunks,
            metadatas=chunk_metas,
            ids=chunk_ids,
        )

        logger.info(f"Added {len(chunks)} chunks")

        return {
            "status": "success",
            "chunks_added": len(chunks),
            "documents_processed": len(texts),
            "collection_count": self._collection.count(),
        }

    def search_similar(
        self,
        query: str,
        limit: int = 3,
    ) -> list[dict[str, Any]]:
        if not query.strip():
            return []

        query_emb = self._embedding_model.encode(query, convert_to_numpy=True).tolist()

        results = self._collection.query(
            query_embeddings=[query_emb],
            n_results=limit,
            include=["documents", "metadatas", "distances"],
        )

        similar = []
        if results["documents"] and results["documents"][0]:
            for doc, meta, dist in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            ):
                similar.append({
                    "document": doc,
                    "metadata": meta,
                    "score": float(1 - dist),
                })

        return similar

    def generate_answer(self, query: str) -> dict[str, Any]:
        if not query.strip():
            return {"answer": "Please enter a query.", "sources": [], "context_used": False}

        docs = self.search_similar(query, limit=3)

        if not docs:
            return {
                "answer": "No relevant documents found.",
                "sources": [],
                "context_used": False,
            }

        context = "\n\n".join(d["document"] for d in docs)
        sources = [d["metadata"].get("source", "unknown") for d in docs]

        prompt = f"Context:\n{context}\n\nQuestion: {query}\n\nAnswer based on the context above:"

        answer = self._generate_from_context(prompt)

        return {
            "answer": answer,
            "sources": sources,
            "context_used": True,
        }

    def _generate_from_context(self, prompt: str) -> str:
        try:
            ctx_start = prompt.find("Context:") + 8
            ctx_end = prompt.find("\n\nQuestion:")
            context = prompt[ctx_start:ctx_end].strip()

            q_start = prompt.find("Question:") + 9
            q_end = prompt.find("\n\nAnswer:")
            query = prompt[q_start:q_end].strip()

            query_words = [w for w in query.lower().split() if len(w) > 3]
            sentences = context.split(". ")
            relevant = [s for s in sentences if any(w in s.lower() for w in query_words)]

            if relevant:
                return ". ".join(relevant[:3]) + "."

            return ". ".join(sentences[:2]) + "."

        except Exception:
            return "Based on the retrieved documents."

    def get_collection_stats(self) -> dict[str, Any]:
        return {
            "total_documents": self._collection.count(),
            "collection_name": self._collection.name,
        }
