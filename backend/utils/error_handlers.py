from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from backend.utils.exceptions import CounselAIError


def register_exception_handlers(app: FastAPI) -> None:
    """Register centralized exception handlers for the FastAPI app."""

    @app.exception_handler(CounselAIError)
    async def counsel_ai_exception_handler(request: Request, exc: CounselAIError) -> JSONResponse:
        return JSONResponse(status_code=400, content={"success": False, "error": str(exc)})

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"success": False, "error": "Validation failed", "details": exc.errors()})
