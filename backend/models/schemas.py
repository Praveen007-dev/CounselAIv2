from pydantic import BaseModel, Field
from typing import Optional


class ConsultationRequest(BaseModel):
    issue: str = Field(..., min_length=5)
    jurisdiction: str = Field(default="India")


class DocumentUploadRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None


class ChatMessage(BaseModel):
    role: str
    content: str
