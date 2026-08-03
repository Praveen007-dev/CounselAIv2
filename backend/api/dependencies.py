from __future__ import annotations

from backend.rag.retriever import LegalRetriever
from backend.services.document_service import DocumentService
from backend.services.knowledge_base_service import KnowledgeBaseService
from backend.services.legal_service import LegalService
from backend.services.nim_service import NIMService

retriever = LegalRetriever()
document_service = DocumentService(retriever=retriever)
legal_service = LegalService(retriever=retriever)
nim_service = NIMService()
kb_service = KnowledgeBaseService(retriever=retriever, document_service=document_service, nim_service=nim_service)
