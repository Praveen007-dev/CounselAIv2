from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import time
from pathlib import Path
from typing import Any, Callable, Awaitable

from backend.rag.chunker import LegalChunker
from backend.rag.index_manager import IndexManager
from backend.rag.parser import LegalDocumentParser
from backend.utils.config import LEGAL_DATA_DIR
from backend.utils.exceptions import DocumentProcessingError

logger = logging.getLogger("counselai")


class LegalIngestionService:
    """Scans the legal_data tree, parses legal documents, chunks them, and indexes them in FAISS."""

    def __init__(self, parser: LegalDocumentParser | None = None, chunker: LegalChunker | None = None, index_manager: IndexManager | None = None) -> None:
        self.parser = parser or LegalDocumentParser()
        self.chunker = chunker or LegalChunker()
        self.index_manager = index_manager or IndexManager()

    async def ingest(
        self,
        directory: str | None = None,
        progress_callback: Callable[[dict[str, Any]], Awaitable[None] | None] | None = None,
    ) -> dict[str, Any]:
        start_time = time.perf_counter()
        base_dir = Path(directory or LEGAL_DATA_DIR)
        base_dir.mkdir(parents=True, exist_ok=True)

        files = self._collect_files(base_dir)
        if not files:
            result = self._build_result(0, 0, 0, start_time, "success")
            if progress_callback:
                await self._emit_progress(progress_callback, result)
            return result

        processed_documents = 0
        chunks_created = 0
        embeddings_generated = 0
        skipped_files: list[str] = []

        if progress_callback:
            await self._emit_progress(
                progress_callback,
                {
                    "documents_processed": 0,
                    "chunks_created": 0,
                    "embeddings_generated": 0,
                    "processing_time": "0.00s",
                    "status": "indexing",
                    "skipped_files": [],
                    "total_documents": len(files),
                },
            )

        for index, file_path in enumerate(files, start=1):
            try:
                document_hash = self._hash_file(file_path)
                if self.index_manager.vector_store.has_document(document_hash):
                    logger.info("Skipping already indexed document: %s", file_path)
                    continue

                text, metadata = self.parser.parse_file(file_path)
                if not text.strip():
                    logger.warning("Skipping empty document: %s", file_path)
                    continue

                chunks = self.chunker.chunk(text, metadata)
                if not chunks:
                    logger.warning("No chunks generated for %s", file_path)
                    continue

                indexed_chunks = await self.index_manager.index_chunks(chunks)
                processed_documents += 1
                chunks_created += len(indexed_chunks)
                embeddings_generated += len(indexed_chunks)
                logger.info("Indexed document %s with %s chunks", file_path, len(indexed_chunks))
            except Exception as exc:
                logger.exception("Failed to ingest %s", file_path)
                skipped_files.append(str(file_path))

            if progress_callback:
                await self._emit_progress(
                    progress_callback,
                    {
                        "documents_processed": processed_documents,
                        "chunks_created": chunks_created,
                        "embeddings_generated": embeddings_generated,
                        "processing_time": f"{time.perf_counter() - start_time:.2f}s",
                        "status": "indexing",
                        "skipped_files": skipped_files,
                        "total_documents": len(files),
                        "current_document": str(file_path),
                        "documents_completed": index,
                    },
                )

        result = self._build_result(processed_documents, chunks_created, embeddings_generated, start_time, "success", skipped_files=skipped_files)
        if progress_callback:
            await self._emit_progress(progress_callback, result)
        return result

    def _collect_files(self, base_dir: Path) -> list[Path]:
        all_files = [path for path in base_dir.rglob("*") if path.is_file() and path.suffix.lower() in self.parser.SUPPORTED_SUFFIXES]
        priority_folders = {"family", "criminal", "labour", "property", "cyber"}

        def priority_key(path: Path) -> tuple[int, str]:
            rel_parts = [p.lower() for p in path.relative_to(base_dir).parts]
            for part in rel_parts:
                if part in priority_folders:
                    return (0, str(path))
            return (1, str(path))

        return sorted(all_files, key=priority_key)

    def _hash_file(self, file_path: Path) -> str:
        return hashlib.sha256(file_path.read_bytes()).hexdigest()

    def _build_result(
        self,
        documents_processed: int,
        chunks_created: int,
        embeddings_generated: int,
        start_time: float,
        status: str,
        skipped_files: list[str] | None = None,
    ) -> dict[str, Any]:
        elapsed = time.perf_counter() - start_time
        return {
            "documents_processed": documents_processed,
            "chunks_created": chunks_created,
            "embeddings_generated": embeddings_generated,
            "processing_time": f"{elapsed:.2f}s",
            "status": status,
            "skipped_files": skipped_files or [],
        }

    async def _emit_progress(
        self,
        progress_callback: Callable[[dict[str, Any]], Awaitable[None] | None],
        payload: dict[str, Any],
    ) -> None:
        result = progress_callback(payload)
        if asyncio.iscoroutine(result):
            await result
