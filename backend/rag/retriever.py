from __future__ import annotations

import asyncio
import re
import logging
import time
from typing import Any

from backend.rag.embedder import LegalEmbedder
from backend.rag.index_manager import IndexManager
from backend.rag.vector_store import FAISSVectorStore

logger = logging.getLogger("counselai")


class LegalRetriever:
    """Semantic retriever for legal chunks backed by FAISS and NVIDIA embeddings."""

    def __init__(self, vector_store: FAISSVectorStore | None = None, embedder: LegalEmbedder | None = None) -> None:
        self.vector_store = vector_store or FAISSVectorStore()
        self.embedder = embedder or LegalEmbedder()
        self.index_manager = IndexManager(vector_store=self.vector_store, embedder=self.embedder)

    async def async_retrieve(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        start_time = time.perf_counter()
        embedding = await self.embedder.embed_text(query)
        results = self.vector_store.search(embedding, top_k=max(top_k * 4, top_k))
        results = self._rerank_results(query, results)
        logger.info("Retrieval completed in %.2fs for top_k=%s", time.perf_counter() - start_time, top_k)
        return results[:top_k]

    def retrieve(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        return asyncio.run(self.async_retrieve(query, top_k=top_k))

    def _rerank_results(self, query: str, results: list[dict[str, Any]]) -> list[dict[str, Any]]:
        query_tokens = self._tokenize(query)

        def score(item: dict[str, Any]) -> tuple[float, float]:
            text = str(item.get("text", ""))
            metadata = item.get("metadata", {}) or {}
            text_tokens = self._tokenize(text)
            overlap = len(query_tokens & text_tokens)
            metadata_text = " ".join(str(metadata.get(key, "")) for key in ("document_name", "category", "title", "act", "section", "article"))
            metadata_tokens = self._tokenize(metadata_text)
            metadata_overlap = len(query_tokens & metadata_tokens)
            penalty = 0.0
            lowered = text.lower()
            if self._looks_like_noise(lowered):
                penalty = 8.0
            distance = float(item.get("score", 0.0))
            return (distance + penalty - (overlap * 1.5) - (metadata_overlap * 2.0), distance)

        return sorted(results, key=score)

    def _tokenize(self, text: str) -> set[str]:
        return {token for token in re.findall(r"[a-z0-9]+", text.lower()) if len(token) > 2}

    def _looks_like_noise(self, text: str) -> bool:
        noise_markers = [
            "foot notes below the text indicate",
            "list of abbreviations",
            "table of contents",
            "preamble",
            "amendment) act, 2023",
            "as on 1st may, 2026",
        ]
        return any(marker in text for marker in noise_markers)
