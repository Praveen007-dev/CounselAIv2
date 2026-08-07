from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import relationship

from .session import Base


class UploadedDocument(Base):
    """Represents a legal document ingested into the knowledge base."""

    __tablename__ = "uploaded_documents"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    filename = Column(String(255), nullable=False)
    content_type = Column(String(100), nullable=False)
    source = Column(String(100), nullable=False, default="manual_upload")
    act = Column(String(255), nullable=True)
    chapter = Column(String(255), nullable=True)
    section = Column(String(255), nullable=True)
    article = Column(String(255), nullable=True)
    text = Column(Text, nullable=False)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    case_briefs = relationship("CaseBrief", back_populates="document")
    chat_sessions = relationship("ChatSession", back_populates="document")


class ChatSession(Base):
    """Represents a chat conversation initiated by a user."""

    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=True)
    document_id = Column(Integer, ForeignKey("uploaded_documents.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    document = relationship("UploadedDocument", back_populates="chat_sessions")
    messages = relationship("ConversationHistory", back_populates="session", cascade="all, delete-orphan")
    case_briefs = relationship("CaseBrief", back_populates="session")


class ConversationHistory(Base):
    """Stores the conversation history for a chat session."""

    __tablename__ = "conversation_history"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=False)
    role = Column(String(50), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    session = relationship("ChatSession", back_populates="messages")


class CaseBrief(Base):
    """Stores generated lawyer-ready case briefs."""

    __tablename__ = "case_briefs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=True)
    document_id = Column(Integer, ForeignKey("uploaded_documents.id"), nullable=True)
    title = Column(String(255), nullable=False)
    summary = Column(Text, nullable=False)
    content_json = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    session = relationship("ChatSession", back_populates="case_briefs")
    document = relationship("UploadedDocument", back_populates="case_briefs")


class QueryLog(Base):
    """Stores detailed user queries and the AI-generated structured legal responses."""

    __tablename__ = "query_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=True)
    query = Column(Text, nullable=False)
    legal_domain = Column(String(255), nullable=True)
    applicable_acts = Column(JSON, nullable=True)
    relevant_sections = Column(JSON, nullable=True)
    constitutional_articles = Column(JSON, nullable=True)
    explanation = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    session = relationship("ChatSession")

