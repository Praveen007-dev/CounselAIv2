import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).resolve().parents[2] / ".env")

APP_ENV = os.getenv("APP_ENV", "development")
API_PREFIX = os.getenv("API_PREFIX", "/api")
BACKEND_PORT = int(os.getenv("BACKEND_PORT", "8000"))

DATABASE_URL = os.getenv("DATABASE_URL", "")
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
NVIDIA_BASE_URL = os.getenv("NVIDIA_BASE_URL", "")
NVIDIA_CHAT_MODEL = os.getenv("NVIDIA_CHAT_MODEL", "")
NVIDIA_EMBED_MODEL = os.getenv("NVIDIA_EMBED_MODEL", "")

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "backend/uploads")
LEGAL_DATA_DIR = os.getenv("LEGAL_DATA_DIR", "legal_data")
FAISS_INDEX_PATH = os.getenv("FAISS_INDEX_PATH", "backend/vector_db/faiss_index")
