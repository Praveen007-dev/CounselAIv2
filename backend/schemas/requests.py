from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    query: str = Field(..., min_length=5)
    session_id: Optional[str] = None


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=5)
    session_id: Optional[str] = None


class SummarizeRequest(BaseModel):
    document_id: int


class GenerateCaseBriefRequest(BaseModel):
    query: str = Field(..., min_length=5)
    session_id: Optional[str] = None


class UploadRequest(BaseModel):
    title: Optional[str] = None


class IngestLawsRequest(BaseModel):
    directory: Optional[str] = None
