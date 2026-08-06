from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

from backend.rag.embedder import LegalEmbedder
from backend.rag.vector_store import FAISSVectorStore

logger = logging.getLogger("counselai")

_EMBED_DELAY_SECONDS = 0.5  # Only used for NIM API fallback


class IndexManager:
    """Coordinates incremental indexing and rebuild operations for the legal vector store."""

    def __init__(self, vector_store: FAISSVectorStore | None = None, embedder: LegalEmbedder | None = None) -> None:
        self.vector_store = vector_store or FAISSVectorStore()
        self.embedder = embedder or LegalEmbedder()

    async def index_chunks(self, chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Embed all chunks and batch-persist once at the end."""
        if not chunks:
            return []

        texts = [chunk["text"] for chunk in chunks]

        # --- Fast path: local GPU batch embedding (synchronous, no rate limits) ---
        if self.embedder._local is not None and self.embedder._local.is_ready:
            t0 = time.perf_counter()
            logger.info("  GPU batch embedding %d chunks...", len(chunks))
            embeddings = self.embedder.embed_batch_sync(texts)
            elapsed = time.perf_counter() - t0
            logger.info("  GPU embed done in %.2fs (%.1f chunks/s)", elapsed, len(chunks) / elapsed)
        else:
            # --- Slow path: NVIDIA NIM API one-by-one with rate-limit throttle ---
            logger.info("  NIM API embedding %d chunks (throttled)...", len(chunks))
            embeddings = []
            for i, text in enumerate(texts):
                if i > 0:
                    await asyncio.sleep(_EMBED_DELAY_SECONDS)
                emb = await self._embed_with_retry(text)
                embeddings.append(emb)

        indexed_chunks: list[dict[str, Any]] = []
        for chunk, embedding in zip(chunks, embeddings):
            indexed_chunks.append({
                "text": chunk["text"],
                "metadata": chunk["metadata"],
                "embedding": embedding,
            })

        self.vector_store.add_batch(indexed_chunks)
        return indexed_chunks

    async def _embed_with_retry(self, text: str, max_retries: int = 5) -> list[float]:
        for attempt in range(max_retries):
            try:
                return await self.embedder.embed_text(text)
            except Exception as exc:
                err = str(exc)
                if "429" in err:
                    wait = 3 * (attempt + 1)
                    logger.warning("NIM rate-limited (429), retry in %ds (%d/%d)", wait, attempt + 1, max_retries)
                    await asyncio.sleep(wait)
                else:
                    logger.warning("Embed failed: %s — using zero vector", exc)
                    return [0.0] * 1024
        logger.error("Embed failed after %d retries", max_retries)
        return [0.0] * 1024

    def rebuild(self, chunks: list[dict[str, Any]]) -> None:
        self.vector_store.rebuild(chunks)
