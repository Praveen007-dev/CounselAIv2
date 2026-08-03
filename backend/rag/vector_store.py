from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import faiss
import numpy as np

from backend.utils.config import FAISS_INDEX_PATH

logger = logging.getLogger("counselai")

INDEX_SCHEMA_VERSION = 2


class FAISSVectorStore:
    """Stores legal chunk embeddings in a FAISS index with metadata persistence."""

    def __init__(self, index_path: str | None = None) -> None:
        self.index_path = Path(index_path or FAISS_INDEX_PATH)
        self.index_path.mkdir(parents=True, exist_ok=True)
        self.metadata_path = self.index_path / "metadata.json"
        self.index: faiss.Index | None = None
        self.chunks: list[dict[str, Any]] = []
        self._load()

    def add(self, chunk: dict[str, Any], embedding: list[float]) -> None:
        """Add a single chunk. Persists and rebuilds immediately — use add_batch for bulk ingestion."""
        chunk_record = {
            "text": chunk["text"],
            "metadata": self._enrich_metadata(chunk["metadata"]),
            "embedding": embedding,
        }
        self.chunks.append(chunk_record)
        self._persist()
        self._rebuild_index()

    def add_batch(self, chunk_records: list[dict[str, Any]]) -> None:
        """Add many chunks at once. Only writes disk and rebuilds index once at the end."""
        for record in chunk_records:
            self.chunks.append({
                "text": record["text"],
                "metadata": self._enrich_metadata(record["metadata"]),
                "embedding": record["embedding"],
            })
        self._persist()
        self._rebuild_index()
        logger.info("add_batch: added %d chunks, total=%d", len(chunk_records), len(self.chunks))

    def has_document(self, document_hash: str) -> bool:
        return any(str(chunk.get("metadata", {}).get("document_hash", "")) == document_hash for chunk in self.chunks)

    def rebuild(self, chunks: list[dict[str, Any]]) -> None:
        self.chunks = []
        for chunk in chunks:
            self.chunks.append({
                "text": chunk["text"],
                "metadata": self._enrich_metadata(chunk["metadata"]),
                "embedding": chunk["embedding"],
            })
        self._persist()
        self._rebuild_index()

    def search(self, embedding: list[float], top_k: int = 5) -> list[dict[str, Any]]:
        if not self.chunks:
            return []
        if self.index is None or self.index.d != len(embedding):
            self.chunks = [c for c in self.chunks if isinstance(c.get("embedding"), list) and len(c["embedding"]) == len(embedding)]
            self._persist()
            self._rebuild_index()
            if self.index is None or not self.chunks:
                return []
        query_vector = np.array([embedding], dtype="float32")
        distances, indices = self.index.search(query_vector, min(top_k, len(self.chunks)))
        results: list[dict[str, Any]] = []
        for idx, distance in zip(indices[0], distances[0]):
            if idx < 0:
                continue
            chunk = self.chunks[int(idx)]
            results.append({
                "text": chunk["text"],
                "metadata": chunk["metadata"],
                "score": float(distance),
            })
        return results

    def _persist(self) -> None:
        self.metadata_path.write_text(json.dumps(self.chunks, ensure_ascii=False, indent=2), encoding="utf-8")

    def _load(self) -> None:
        if not self.metadata_path.exists():
            self.chunks = []
            self.index = None
            return
        try:
            serialized = json.loads(self.metadata_path.read_text(encoding="utf-8"))
            self.chunks = serialized or []
            if self._is_stale_index(self.chunks):
                logger.warning("Stale FAISS metadata detected; rebuilding legal index from source PDFs")
                self.chunks = []
                self.index = None
                self._persist()
                return
        except Exception:
            self.chunks = []
        self._rebuild_index()

    def _enrich_metadata(self, metadata: dict[str, Any]) -> dict[str, Any]:
        enriched = dict(metadata)
        enriched["schema_version"] = INDEX_SCHEMA_VERSION
        return enriched

    def _is_stale_index(self, chunks: list[dict[str, Any]]) -> bool:
        if not chunks:
            return False
        for chunk in chunks:
            metadata = chunk.get("metadata", {}) if isinstance(chunk, dict) else {}
            if metadata.get("schema_version") != INDEX_SCHEMA_VERSION:
                return True
        return False

    def _rebuild_index(self) -> None:
        if not self.chunks:
            self.index = None
            return
        latest_dim = len(self.chunks[-1]["embedding"])
        valid_chunks = [c for c in self.chunks if isinstance(c.get("embedding"), list) and len(c["embedding"]) == latest_dim]
        if len(valid_chunks) != len(self.chunks):
            logger.warning("Filtering out %d chunks with mismatched embedding dimensions", len(self.chunks) - len(valid_chunks))
            self.chunks = valid_chunks
            self._persist()
        if not self.chunks:
            self.index = None
            return
        vectors = np.array([chunk["embedding"] for chunk in self.chunks], dtype="float32")
        self.index = faiss.IndexFlatL2(vectors.shape[1])
        self.index.add(vectors)
