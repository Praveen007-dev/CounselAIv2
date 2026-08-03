# CounselAI

CounselAI is a legal-tech SaaS prototype focused on Indian statutory law and the Constitution of India. It combines FastAPI, PostgreSQL, FAISS, and NVIDIA NIM to deliver grounded legal consultations, document analysis, and lawyer-ready case briefs from uploaded documents and an auto-indexed legal knowledge base.

## Project Overview

The application follows a retrieval-augmented generation workflow:

1. The backend checks the knowledge base on startup.
2. If the FAISS index is empty, it automatically scans `legal_data/` and ingests every supported document.
3. Users can upload documents, ask questions, chat with uploaded material, summarize documents, and generate case briefs.
4. Responses are grounded in retrieved legal context and always include a disclaimer.

## Features

- Grounded legal consultation using retrieved legal context only
- Upload and ingest PDF, DOCX, and TXT documents
- Auto-bootstrap of the legal knowledge base from `legal_data/`
- Live indexing progress exposed through `/health`
- Session-scoped chat history for the current browser session
- Structured legal responses with highlighted acts, sections, and articles
- Document analysis summaries for contracts and legal documents
- Lawyer-ready case brief generation with PDF export
- Centralized error handling and logging
- Health checks for PostgreSQL, FAISS, and NVIDIA NIM connectivity

## Technology Stack

- Backend: FastAPI, SQLAlchemy, PostgreSQL, FAISS
- AI: NVIDIA NIM chat and embeddings
- Document parsing: PyMuPDF, pdfplumber, python-docx
- PDF generation: ReportLab
- Frontend: React, Vite, TypeScript, Tailwind CSS
- Testing: pytest

## Architecture

- `backend/api` exposes REST endpoints
- `backend/services` orchestrates retrieval, uploads, and legal response generation
- `backend/rag` handles parsing, chunking, embeddings, retrieval, and vector storage
- `backend/database` stores uploaded documents and conversation records
- `frontend/src/pages` renders consultation, upload, chat, and case brief workflows

## Installation

### Backend

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### Frontend

```bash
cd frontend
npm install
```

## Environment Variables

Copy `.env.example` to `.env` and fill in the values:

```env
NVIDIA_API_KEY=
NVIDIA_BASE_URL=
NVIDIA_CHAT_MODEL=
NVIDIA_EMBED_MODEL=
DATABASE_URL= 
```

Optional values:

```env
API_PREFIX=/api
BACKEND_PORT=8000
VITE_API_BASE_URL=http://127.0.0.1:8000/api
```

## Running Backend

```bash
uvicorn backend.main:app --reload --port 8000
```

The backend exposes:

- `GET /health`
- `POST /api/ask`
- `POST /api/chat`
- `POST /api/summarize`
- `POST /api/upload`
- `POST /api/generate-case-brief`
- `POST /api/ingest-laws`

## Running Frontend

```bash
cd frontend
npm run dev
```

Set `VITE_API_BASE_URL` if your backend is running on a different host or port.

## Legal Document Setup

Place your legal source documents under `legal_data/` using folders such as:

- `legal_data/constitution/`
- `legal_data/contract/`
- `legal_data/criminal/`
- `legal_data/cyber/`

Supported formats:

- `.pdf`
- `.docx`
- `.txt`

## Building the Vector Database

The vector database is created automatically when the backend starts if the FAISS index is empty. You can also trigger ingestion manually with `POST /api/ingest-laws`.

The backend tracks indexing progress in `GET /health` and the frontend uses it to disable querying until the knowledge base is ready.

## Using NVIDIA NIM

Set these environment variables to enable remote chat and embeddings:

- `NVIDIA_API_KEY`
- `NVIDIA_BASE_URL`
- `NVIDIA_CHAT_MODEL`
- `NVIDIA_EMBED_MODEL`

If these values are not configured, CounselAI falls back to local-safe behavior and health checks report the NVIDIA status accordingly.

## API Documentation

### Health

`GET /health`

Returns structured JSON with:

- Backend status
- PostgreSQL status
- FAISS status
- NVIDIA connectivity
- Legal knowledge base readiness and indexing progress

### Consultation

`POST /api/ask`

```json
{
  "query": "My employer has not paid my salary.",
  "session_id": "browser-session-id"
}
```

### Chat

`POST /api/chat`

Use the same session id to continue the browser conversation.

### Summarize

`POST /api/summarize`

```json
{ "document_id": 1 }
```

### Generate Case Brief

`POST /api/generate-case-brief`

Returns structured brief content and a base64-encoded PDF payload.

### Upload

`POST /api/upload`

Multipart form data with a `file` field and optional `title`.

### Ingest Laws

`POST /api/ingest-laws`

Manually rebuilds the legal knowledge base from `legal_data/`.

## Screenshots

Add production screenshots here:

- Home dashboard
- Consultation page
- Upload and document analysis view
- Chat workflow
- Case brief PDF export

## Future Scope

- Authentication and multi-user workspaces
- User-specific document collections
- Citation formatting and source traceability
- Review workflows for lawyers
- Search filters for acts, sections, and articles
- Better OCR for scanned PDF documents
