from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from backend.rag.embedder import LegalEmbedder
from backend.rag.vector_store import FAISSVectorStore
from backend.utils.config import LEGAL_DATA_DIR

logger = logging.getLogger("counselai")


class IndexManager:
    """Coordinates incremental indexing and rebuild operations for the legal vector store."""

    def __init__(self, vector_store: FAISSVectorStore | None = None, embedder: LegalEmbedder | None = None) -> None:
        self.vector_store = vector_store or FAISSVectorStore()
        self.embedder = embedder or LegalEmbedder()

    async def index_chunks(self, chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
        indexed_chunks: list[dict[str, Any]] = []
        for chunk in chunks:
            embedding = await self.embedder.embed_text(chunk["text"])
            chunk_record = {
                "text": chunk["text"],
                "metadata": chunk["metadata"],
                "embedding": embedding,
            }
            self.vector_store.add(chunk_record, embedding)
            indexed_chunks.append(chunk_record)
        return indexed_chunks

    def rebuild(self, chunks: list[dict[str, Any]]) -> None:
        self.vector_store.rebuild(chunks)
