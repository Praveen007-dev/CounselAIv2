from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class DependencyStatus(BaseModel):
    status: str
    detail: str | None = None


class KnowledgeBaseStatus(BaseModel):
    ready: bool
    indexing: bool
    progress: float
    documents_indexed: int
    total_documents: int
    skipped_documents: int
    message: str


class HealthResponse(BaseModel):
    status: str
    service: str
    timestamp: datetime
    backend: DependencyStatus
    postgres: DependencyStatus
    faiss: DependencyStatus
    nvidia: DependencyStatus
    knowledge_base: KnowledgeBaseStatus


class ApiResponse(BaseModel):
    success: bool
    data: Any | None = None
    error: str | None = None
