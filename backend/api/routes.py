from __future__ import annotations

import logging

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from backend.api.dependencies import document_service, legal_service
from backend.api.dependencies import kb_service
from backend.schemas.requests import AskRequest, ChatRequest, GenerateCaseBriefRequest, IngestLawsRequest, SummarizeRequest
from backend.schemas.responses import ApiResponse, HealthResponse
from backend.utils.exceptions import CounselAIError

logger = logging.getLogger("counselai")
router = APIRouter(tags=["counselai"])


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    snapshot = await kb_service.health_snapshot()
    return HealthResponse(**snapshot)


@router.post("/ask", response_model=ApiResponse)
async def ask(request: AskRequest) -> ApiResponse:
    try:
        await kb_service.require_ready()
        result = await legal_service.ask(request.query, session_id=request.session_id)
        return ApiResponse(success=True, data=result)
    except CounselAIError as exc:
        logger.exception("Ask request failed")
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Ask request failed")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="The legal knowledge base is still preparing or unavailable.") from exc


@router.post("/chat", response_model=ApiResponse)
async def chat(request: ChatRequest) -> ApiResponse:
    try:
        await kb_service.require_ready()
        result = await legal_service.chat(request.query, session_id=request.session_id)
        return ApiResponse(success=True, data=result)
    except CounselAIError as exc:
        logger.exception("Chat request failed")
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Chat request failed")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="The legal knowledge base is still preparing or unavailable.") from exc


@router.post("/summarize", response_model=ApiResponse)
async def summarize(request: SummarizeRequest) -> ApiResponse:
    try:
        result = await document_service.summarize_document(request.document_id)
        return ApiResponse(success=True, data=result)
    except CounselAIError as exc:
        logger.exception("Summarization failed")
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/generate-case-brief", response_model=ApiResponse)
async def generate_case_brief(request: GenerateCaseBriefRequest) -> ApiResponse:
    try:
        await kb_service.require_ready()
        result = await legal_service.generate_case_brief(request.query, session_id=request.session_id)
        return ApiResponse(success=True, data=result)
    except CounselAIError as exc:
        logger.exception("Case brief generation failed")
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Case brief generation failed")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="The legal knowledge base is still preparing or unavailable.") from exc


@router.post("/upload", response_model=ApiResponse)
async def upload(file: UploadFile = File(...), title: str | None = None) -> ApiResponse:
    try:
        content = await file.read()
        result = await document_service.process_upload(content, file.filename or "document", file.content_type or "application/octet-stream", title=title)
        return ApiResponse(success=True, data=result)
    except CounselAIError as exc:
        logger.warning("Upload validation error: %s", exc)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Upload failed unexpectedly")
        raise HTTPException(status_code=500, detail=f"Upload failed: {exc}") from exc


@router.post("/ingest-laws", response_model=ApiResponse)
async def ingest_laws(request: IngestLawsRequest) -> ApiResponse:
    try:
        result = await document_service.ingest_directory(request.directory)
        return ApiResponse(success=True, data=result)
    except CounselAIError as exc:
        logger.exception("Law ingestion failed")
        raise HTTPException(status_code=400, detail=str(exc)) from exc
