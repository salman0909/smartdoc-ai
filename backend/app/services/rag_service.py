"""
RAG Service — ChromaDB + fastembed (no torch, no CUDA, CPU-optimized ONNX).
fastembed uses ONNX runtime — 10x faster than torch on CPU, 150MB vs 2.5GB.
"""

import chromadb
import logging
from typing import List, Dict, Optional
from fastembed import TextEmbedding
from app.core.config import settings

logger = logging.getLogger(__name__)


class RAGService:
    def __init__(self):
        self._client = None
        self._collection = None
        # BAAI/bge-small-en-v1.5 — 38MB model, excellent quality, fast on CPU
        self._embedder = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")
        logger.info("RAG Service initialized with fastembed BAAI/bge-small-en-v1.5")

    async def _get_collection(self):
        if self._collection is None:
            self._client = chromadb.HttpClient(
                host=settings.CHROMA_HOST,
                port=settings.CHROMA_PORT,
            )
            self._collection = self._client.get_or_create_collection(
                name=settings.CHROMA_COLLECTION_NAME,
                metadata={"hnsw:space": "cosine"},
            )
            logger.info(f"ChromaDB collection '{settings.CHROMA_COLLECTION_NAME}' ready")
        return self._collection

    def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            if chunk.strip():
                chunks.append(chunk.strip())
            start = end - overlap
        return chunks

    def _embed(self, texts: List[str]) -> List[List[float]]:
        """fastembed returns generator — convert to list of lists."""
        embeddings = list(self._embedder.embed(texts))
        return [e.tolist() for e in embeddings]

    async def index_document(self, doc_id: str, filename: str, text: str) -> int:
        collection = await self._get_collection()
        chunks = self._chunk_text(text)
        if not chunks:
            return 0

        embeddings = self._embed(chunks)
        ids       = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
        metadatas = [{"doc_id": doc_id, "filename": filename, "chunk_idx": i}
                     for i in range(len(chunks))]

        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas,
        )
        logger.info(f"Indexed {len(chunks)} chunks | doc={doc_id} | file={filename}")
        return len(chunks)

    async def retrieve(self, query: str, top_k: int = None) -> List[Dict]:
        collection = await self._get_collection()
        top_k = top_k or settings.RAG_TOP_K

        count = collection.count()
        if count == 0:
            return []

        query_embedding = self._embed([query])

        results = collection.query(
            query_embeddings=query_embedding,
            n_results=min(top_k, count),
            include=["documents", "metadatas", "distances"],
        )

        retrieved = []
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            score = 1 - dist
            if score >= settings.RAG_SIMILARITY_THRESHOLD:
                retrieved.append({
                    "document": meta.get("filename", "Unknown"),
                    "chunk": doc,
                    "score": round(score, 3),
                    "doc_id": meta.get("doc_id", ""),
                })

        logger.info(f"RAG retrieved {len(retrieved)} chunks")
        return retrieved

    def format_context(self, retrieved_chunks: List[Dict]) -> str:
        if not retrieved_chunks:
            return ""
        parts = []
        for i, chunk in enumerate(retrieved_chunks, 1):
            parts.append(
                f"[Source {i}: {chunk['document']} (relevance: {chunk['score']})]\n"
                f"{chunk['chunk']}"
            )
        return "\n\n".join(parts)

    async def delete_document(self, doc_id: str):
        collection = await self._get_collection()
        results = collection.get(where={"doc_id": doc_id})
        if results["ids"]:
            collection.delete(ids=results["ids"])
            logger.info(f"Deleted {len(results['ids'])} chunks for doc={doc_id}")


rag_service = RAGService()
