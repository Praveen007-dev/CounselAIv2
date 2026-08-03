from __future__ import annotations

import os
import re
import time
from pathlib import Path
from typing import Any, Awaitable, Callable, Optional

from backend.database.models import UploadedDocument
from backend.database.session import SessionLocal
from backend.rag.ingest import LegalIngestionService
from backend.rag.retriever import LegalRetriever
from backend.services.nim_service import NIMService
from backend.utils.config import LEGAL_DATA_DIR, UPLOAD_DIR
from backend.utils.exceptions import DocumentProcessingError


class DocumentService:
    """Processes uploaded legal documents and indexes them into the RAG pipeline."""

    def __init__(self, retriever: Optional[LegalRetriever] = None, nim_service: Optional[NIMService] = None) -> None:
        self.retriever = retriever or LegalRetriever()
        self.nim_service = nim_service or NIMService()
        self.ingestion_service = LegalIngestionService(index_manager=self.retriever.index_manager)

    def validate_upload(self, filename: str, content_type: str, size: int) -> None:
        if not filename:
            raise DocumentProcessingError("Filename is required")
        if size <= 0:
            raise DocumentProcessingError("Uploaded file is empty")
        max_size = int(os.getenv("MAX_UPLOAD_SIZE", "10485760"))
        if size > max_size:
            raise DocumentProcessingError(f"File exceeds maximum allowed size of {max_size} bytes")
        allowed_types = {"application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "text/plain"}
        if content_type not in allowed_types and not filename.lower().endswith((".pdf", ".docx", ".txt")):
            raise DocumentProcessingError("Unsupported file type")

    def sanitize_filename(self, filename: str) -> str:
        sanitized = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(filename).name)
        return sanitized.strip("._") or "document"

    async def process_upload(self, file_bytes: bytes, filename: str, content_type: str, title: Optional[str] = None) -> dict[str, Any]:
        start_time = time.perf_counter()
        self.validate_upload(filename, content_type, len(file_bytes))
        sanitized_name = self.sanitize_filename(filename)
        temp_dir = Path(UPLOAD_DIR) / "temp"
        temp_dir.mkdir(parents=True, exist_ok=True)
        temp_path = temp_dir / sanitized_name
        temp_path.write_bytes(file_bytes)
        try:
            text = self._extract_text(temp_path)
            if not text.strip():
                raise DocumentProcessingError("No text could be extracted from the uploaded file")
            metadata = self._infer_metadata(text, title or sanitized_name)
            chunks = self._chunk_text(text, metadata)
            await self._index_chunks(chunks)
            result = self._persist_document(temp_path, text, metadata, chunks)
            result["processing_time"] = f"{time.perf_counter() - start_time:.2f}s"
            return result
        finally:
            if temp_path.exists():
                temp_path.unlink(missing_ok=True)
            if temp_dir.exists() and not any(temp_dir.iterdir()):
                temp_dir.rmdir(missing_ok=True)

    async def ingest_directory(
        self,
        directory: Optional[Path] = None,
        progress_callback: Callable[[dict[str, Any]], Awaitable[None] | None] | None = None,
    ) -> dict[str, Any]:
        base_dir = directory or Path(LEGAL_DATA_DIR)
        base_dir.mkdir(parents=True, exist_ok=True)
        return await self.ingestion_service.ingest(str(base_dir), progress_callback=progress_callback)

    def _detect_content_type(self, path: Path) -> str:
        if path.suffix.lower() == ".pdf":
            return "application/pdf"
        if path.suffix.lower() == ".docx":
            return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        return "text/plain"

    def _extract_text(self, path: Path) -> str:
        if path.suffix.lower() == ".pdf":
            from backend.rag.parser import LegalDocumentParser
            return LegalDocumentParser().extract_text(path)
        if path.suffix.lower() == ".docx":
            from backend.rag.parser import LegalDocumentParser
            return LegalDocumentParser().extract_text(path)
        if path.suffix.lower() == ".txt":
            return path.read_text(encoding="utf-8")
        raise DocumentProcessingError("Unsupported file type")

    def _infer_metadata(self, text: str, title: str) -> dict[str, Any]:
        from backend.rag.parser import LegalDocumentParser

        parser = LegalDocumentParser()
        temp_path = Path(title)
        metadata = parser.build_metadata(temp_path, text)
        metadata.title = title
        metadata.document_name = title
        metadata.source = "manual_upload"
        metadata.file_type = temp_path.suffix.lower().lstrip(".") or "txt"
        metadata.relative_path = title
        return metadata.to_dict()

    def _chunk_text(self, text: str, metadata: dict[str, Any]) -> list[dict[str, Any]]:
        from backend.rag.metadata import DocumentMetadata
        from backend.rag.chunker import LegalChunker

        doc_metadata = DocumentMetadata.from_dict(metadata)
        return LegalChunker().chunk(text, doc_metadata)

    async def _index_chunks(self, chunks: list[dict[str, Any]]) -> None:
        await self.retriever.index_manager.index_chunks(chunks)

    def _persist_document(self, file_path: Path, text: str, metadata: dict[str, Any], chunks: list[dict[str, Any]]) -> dict[str, Any]:
        db = SessionLocal()
        try:
            document = UploadedDocument(
                title=metadata.get("title", file_path.stem),
                filename=file_path.name,
                content_type="application/octet-stream",
                source=metadata.get("source", "manual_upload"),
                act=metadata.get("act", ""),
                chapter=metadata.get("chapter", ""),
                section=metadata.get("section", ""),
                article=metadata.get("article", ""),
                text=text,
                metadata_json=metadata,
            )
            db.add(document)
            db.commit()
            db.refresh(document)
            return {
                "document_id": document.id,
                "title": document.title,
                "filename": document.filename,
                "source": document.source,
                "chunks_indexed": len(chunks),
            }
        finally:
            db.close()

    async def summarize_document(self, document_id: int) -> dict[str, Any]:
        db = SessionLocal()
        try:
            document = db.query(UploadedDocument).filter(UploadedDocument.id == document_id).first()
            if not document:
                raise DocumentProcessingError("Document not found")
            summary_text = await self.nim_service.summarize_document(document.text)
            return {
                "document_id": document_id,
                "title": document.title,
                "executive_summary": summary_text,
                "parties": [],
                "key_clauses": [],
                "financial_obligations": [],
                "deadlines": [],
                "termination_clauses": [],
                "confidentiality": [],
                "arbitration": [],
                "liability": [],
                "risks": [],
            }
        finally:
            db.close()
