from __future__ import annotations

import hashlib
import logging
from typing import Any

from backend.services.nim_service import NIMService

logger = logging.getLogger("counselai")


class LegalEmbedder:
    """Generates embeddings for legal chunks via the NVIDIA NIM integration."""

    def __init__(self, nim_service: NIMService | None = None) -> None:
        self.nim_service = nim_service or NIMService()
        self._embedding_cache: dict[str, list[float]] = {}

    async def embed_text(self, text: str) -> list[float]:
        if text in self._embedding_cache:
            return self._embedding_cache[text]
        embedding = await self.nim_service.generate_embeddings(text)
        self._embedding_cache[text] = embedding
        return embedding

    def chunk_signature(self, text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def build_context(self, chunk: dict[str, Any]) -> str:
        metadata = chunk.get("metadata", {})
        parts = [metadata.get("title", ""), metadata.get("act", ""), metadata.get("section", ""), metadata.get("article", "")]
        return " | ".join(part for part in parts if part)
