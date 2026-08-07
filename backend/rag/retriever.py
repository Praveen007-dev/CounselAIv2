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
        embedding = await self.embedder.embed_text(query, input_type="query")
        results = self.vector_store.search(embedding, top_k=max(top_k * 4, top_k))
        results = self._rerank_results(query, results)
        logger.info("Retrieval completed in %.2fs for top_k=%s", time.perf_counter() - start_time, top_k)
        return results[:top_k]

    def retrieve(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        return asyncio.run(self.async_retrieve(query, top_k=top_k))

    def _rerank_results(self, query: str, results: list[dict[str, Any]]) -> list[dict[str, Any]]:
        query_tokens = self._tokenize(query)
        dv_keywords = {"husband", "in-laws", "laws", "domestic", "harassment", "harassed", "cruelty", "dowry", "wife", "abuse", "married"}
        posh_keywords = {"posh", "workplace", "boss", "colleague", "office"}
        cheque_keywords = {"cheque", "bounce", "dishonor", "138", "promissory"}
        property_keywords = {"builder", "flat", "possession", "rera", "rent", "tenant", "landlord"}

        is_dv = bool(query_tokens & dv_keywords)
        is_posh = bool(query_tokens & posh_keywords)
        is_cheque = bool(query_tokens & cheque_keywords)
        is_prop = bool(query_tokens & property_keywords)

        def score(item: dict[str, Any]) -> tuple[float, float]:
            text = str(item.get("text", ""))
            metadata = item.get("metadata", {}) or {}
            category = str(metadata.get("category", "")).lower()
            doc_name = str(metadata.get("document_name", "")).lower()

            text_tokens = self._tokenize(text)
            overlap = len(query_tokens & text_tokens)
            metadata_text = " ".join(str(metadata.get(key, "")) for key in ("document_name", "category", "title", "act", "section", "article"))
            metadata_tokens = self._tokenize(metadata_text)
            metadata_overlap = len(query_tokens & metadata_tokens)

            boost = 0.0
            penalty = 0.0

            source = str(metadata.get("source", "")).lower()
            if source in ("manual_upload", "user_upload") or "manual" in source:
                boost += 150.0

            if self._looks_like_noise(text.lower()):
                penalty += 15.0

            if is_dv:
                if category in {"family", "criminal"} or "domestic" in doc_name or "nyaya" in doc_name:
                    boost += 30.0
                if "amendment" in doc_name or "hundredth" in doc_name:
                    penalty += 50.0

            if is_posh and (category in {"labour", "criminal"} or "posh" in doc_name):
                boost += 30.0

            if is_cheque and (category in {"corporate", "contract"} or "negotiable" in doc_name):
                boost += 30.0

            if is_prop and (category in {"property", "contract"} or "rera" in doc_name):
                boost += 30.0

            distance = float(item.get("score", 0.0))
            final_score = distance + penalty - boost - (overlap * 2.0) - (metadata_overlap * 3.0)
            return (final_score, distance)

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
