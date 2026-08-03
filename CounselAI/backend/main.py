from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import router as api_router
from backend.api.dependencies import kb_service
from backend.schemas.responses import HealthResponse
from backend.database import models  # noqa: F401
from backend.database.session import Base, engine, initialize_database
from backend.utils.config import API_PREFIX
from backend.utils.error_handlers import register_exception_handlers
from backend.utils.logging_config import LOGGER

logger = logging.getLogger("counselai")


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    await kb_service.bootstrap()
    logger.info("CounselAI backend started")
    yield
    logger.info("CounselAI backend shutdown")


app = FastAPI(title="CounselAI API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
register_exception_handlers(app)
app.include_router(api_router, prefix=API_PREFIX)


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    snapshot = await kb_service.health_snapshot()
    return HealthResponse(**snapshot)
