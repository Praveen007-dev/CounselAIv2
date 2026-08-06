from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any

from backend.database.session import engine
from backend.rag.retriever import LegalRetriever
from backend.services.document_service import DocumentService
from backend.services.nim_service import NIMService
from backend.utils.config import LEGAL_DATA_DIR
from backend.utils.exceptions import CounselAIError

logger = logging.getLogger("counselai")


class KnowledgeBaseService:
    def __init__(self, retriever: LegalRetriever, document_service: DocumentService, nim_service: NIMService) -> None:
        self.retriever = retriever
        self.document_service = document_service
        self.nim_service = nim_service
        self.legal_data_dir = Path(LEGAL_DATA_DIR)
        self._index_lock = asyncio.Lock()
        self._state: dict[str, Any] = {
            "ready": False,
            "indexing": False,
            "progress": 0.0,
            "documents_indexed": 0,
            "total_documents": 0,
            "skipped_documents": 0,
            "message": "Preparing legal knowledge base",
            "last_error": None,
        }
        self._index_task: asyncio.Task[dict[str, Any]] | None = None
        self._refresh_cached_state()

    def _refresh_cached_state(self) -> None:
        has_chunks = bool(self.retriever.vector_store.chunks)
        self._state.update(
            {
                "ready": has_chunks,
                "indexing": False if has_chunks else self._state["indexing"],
                "message": "Knowledge base ready" if has_chunks else "Legal knowledge base is building",
            }
        )

    async def bootstrap(self) -> dict[str, Any]:
        if self.retriever.vector_store.chunks:
            self._refresh_cached_state()
            return self.snapshot()

        if self._index_task and not self._index_task.done():
            await self._index_task
            return self.snapshot()

        async with self._index_lock:
            if self.retriever.vector_store.chunks:
                self._refresh_cached_state()
                return self.snapshot()

            self._state.update({"indexing": True, "ready": False, "progress": 0.0, "message": "Indexing legal_data"})
            self._index_task = asyncio.create_task(self._index_legal_data())

        await self._index_task
        return self.snapshot()

    async def _index_legal_data(self) -> dict[str, Any]:
        try:
            result = await self.document_service.ingest_directory(self.legal_data_dir, progress_callback=self.update_progress)
            self._state.update(
                {
                    "ready": True,
                    "indexing": False,
                    "progress": 1.0 if result.get("documents_processed") else 0.0,
                    "documents_indexed": int(result.get("documents_processed", 0)),
                    "total_documents": int(result.get("documents_processed", 0)),
                    "skipped_documents": len(result.get("skipped_files", [])),
                    "message": "Legal knowledge base ready",
                    "last_error": None,
                }
            )
            return result
        except Exception as exc:
            self._state.update({"indexing": False, "ready": False, "last_error": str(exc), "message": "Knowledge base indexing failed"})
            logger.exception("Knowledge base bootstrap failed")
            raise

    async def update_progress(self, progress: dict[str, Any]) -> None:
        total_documents = int(progress.get("total_documents", self._state.get("total_documents", 0)) or 0)
        completed = int(progress.get("documents_completed", progress.get("documents_processed", 0)) or 0)
        indexed = int(progress.get("documents_processed", 0) or 0)
        self._state.update(
            {
                "indexing": progress.get("status") == "indexing",
                "ready": False,
                "progress": round(completed / total_documents, 2) if total_documents else 0.0,
                "documents_indexed": indexed,
                "total_documents": total_documents,
                "skipped_documents": len(progress.get("skipped_files", [])),
                "message": "Indexing legal_data" if progress.get("status") == "indexing" else "Knowledge base ready",
            }
        )

    async def require_ready(self) -> None:
        if self.retriever.vector_store.chunks:
            self._refresh_cached_state()
            return
        await self.bootstrap()

    async def health_snapshot(self) -> dict[str, Any]:
        try:
            postgres_status = await asyncio.wait_for(asyncio.to_thread(self._check_postgres), timeout=3.0)
        except asyncio.TimeoutError:
            postgres_status = {"status": "timeout", "detail": "PostgreSQL health check timed out"}
        faiss_status = self._check_faiss()
        try:
            nvidia_status = await asyncio.wait_for(self.nim_service.verify_connectivity(), timeout=5.0)
        except asyncio.TimeoutError:
            nvidia_status = {"status": "timeout", "detail": "NVIDIA connectivity check timed out"}
        kb = self.snapshot()
        kb.update({
            "total_documents": max(kb.get("total_documents", 0), len(self.retriever.vector_store.chunks)),
            "documents_indexed": len(self.retriever.vector_store.chunks),
        })
        return {
            "status": "ok" if postgres_status["status"] != "error" and faiss_status["status"] != "error" else "degraded",
            "service": "counselai-backend",
            "timestamp": __import__("datetime").datetime.now(__import__("datetime").timezone.utc),
            "backend": {"status": "ok", "detail": "FastAPI is running"},
            "postgres": postgres_status,
            "faiss": faiss_status,
            "nvidia": nvidia_status,
            "knowledge_base": kb,
        }

    def snapshot(self) -> dict[str, Any]:
        return dict(self._state)

    def _check_faiss(self) -> dict[str, Any]:
        if self.retriever.vector_store.index is None:
            return {"status": "building", "detail": "FAISS index is not loaded yet"}
        return {"status": "ok", "detail": f"FAISS index contains {len(self.retriever.vector_store.chunks)} chunks"}

    def _check_postgres(self) -> dict[str, Any]:
        try:
            with engine.connect() as connection:
                connection.exec_driver_sql("SELECT 1")
            db_type = "SQLite" if engine.dialect.name == "sqlite" else "PostgreSQL"
            return {"status": "ok", "detail": f"{db_type} database connection verified"}
        except Exception as exc:
            logger.warning("Database health check failed: %s", exc)
            return {"status": "error", "detail": "Database is unavailable"}
