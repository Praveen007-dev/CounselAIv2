from __future__ import annotations

import hashlib
import logging
from typing import Any

logger = logging.getLogger("counselai")

# Try local GPU embedder first; fall back to NVIDIA NIM if unavailable
_LOCAL_EMBEDDER_AVAILABLE: bool | None = None


def _try_local_embedder() -> Any | None:
    global _LOCAL_EMBEDDER_AVAILABLE
    if _LOCAL_EMBEDDER_AVAILABLE is False:
        return None
    try:
        from backend.rag.local_embedder import LocalGPUEmbedder
        embedder = LocalGPUEmbedder.get()
        if embedder.is_ready:
            _LOCAL_EMBEDDER_AVAILABLE = True
            return embedder
        _LOCAL_EMBEDDER_AVAILABLE = False
        return None
    except Exception as exc:
        logger.warning("Local GPU embedder unavailable: %s — falling back to NVIDIA NIM", exc)
        _LOCAL_EMBEDDER_AVAILABLE = False
        return None


class LegalEmbedder:
    """
    Generates embeddings for legal chunks.
    Uses local GPU (RTX 4050) via ONNX Runtime when available.
    Falls back to NVIDIA NIM API if GPU embedder is not loaded.
    """

    def __init__(self, nim_service: Any | None = None) -> None:
        from backend.services.nim_service import NIMService
        self.nim_service = nim_service or NIMService()
        self._embedding_cache: dict[str, list[float]] = {}
        self._local: Any | None = _try_local_embedder()
        if self._local is not None:
            logger.info("LegalEmbedder: using local GPU (%s)", self._local.device)
        else:
            logger.info("LegalEmbedder: using NVIDIA NIM API")

    async def embed_text(self, text: str, input_type: str = "passage") -> list[float]:
        cache_key = f"{input_type}:{text}"
        if cache_key in self._embedding_cache:
            return self._embedding_cache[cache_key]

        if self._local is not None:
            try:
                embedding = self._local.embed_one(text)
                self._embedding_cache[cache_key] = embedding
                return embedding
            except Exception as exc:
                logger.warning("Local GPU embed failed: %s — falling back to NIM", exc)

        # Fallback: NVIDIA NIM API
        embedding = await self.nim_service.generate_embeddings(text, input_type=input_type)
        self._embedding_cache[cache_key] = embedding
        return embedding

    def embed_batch_sync(self, texts: list[str]) -> list[list[float]]:
        """Synchronous batch embed — uses GPU if available (fastest for ingestion)."""
        if self._local is not None:
            return self._local.embed(texts)
        # Local embedder not available — return zero vectors as placeholder
        # (async NIM path is handled in index_manager via _embed_with_retry)
        logger.warning("embed_batch_sync called without local embedder — returning zero vectors")
        return [[0.0] * 1024 for _ in texts]

    def chunk_signature(self, text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def build_context(self, chunk: dict) -> str:
        metadata = chunk.get("metadata", {})
        parts = [metadata.get("title", ""), metadata.get("act", ""), metadata.get("section", ""), metadata.get("article", "")]
        return " | ".join(part for part in parts if part)
