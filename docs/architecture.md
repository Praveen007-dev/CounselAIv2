# CounselAI Architecture

## Overview

CounselAI is structured around a modular clean architecture pattern with clear separation between API, services, business logic, AI orchestration, RAG retrieval, document ingestion, and persistence.

## High-level layers

- Presentation: React + Vite + Tailwind + shadcn-inspired UI patterns
- API layer: FastAPI routes and Pydantic request/response models
- Service layer: domain services for document processing, NVIDIA NIM integration, retrieval, and case brief generation
- Data layer: PostgreSQL + SQLAlchemy models and storage abstractions
- AI/RAG layer: embeddings, vector DB, retrieval, prompt templates, and grounding constraints

## Core modules

- backend/api: API route definitions
- backend/services: service interfaces and orchestrators
- backend/rag: retrieval and vector indexing logic
- backend/models: schemas and data models
- backend/database: database session and persistence setup
- backend/prompts: prompt templates that enforce grounded legal responses
- backend/utils: configuration and shared helpers

## Future development roadmap

1. Implement PostgreSQL persistence and document metadata models.
2. Integrate NVIDIA NIM inference and embedding endpoints.
3. Build ingestion pipeline for PDF, DOCX, and TXT files.
4. Implement FAISS indexing and legal retrieval flow.
5. Add grounded chat and case brief generation endpoints.
6. Introduce authentication and user workspaces.
