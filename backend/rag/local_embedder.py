"""
GPU-accelerated local embedder using PyTorch + CUDA.
Runs BAAI/bge-large-en-v1.5 directly on your RTX 4050 — no API calls, no rate limits.

Model: BAAI/bge-large-en-v1.5 (1024-dim embeddings, same quality as nv-embedqa-e5-v5)
Fits in ~2GB VRAM; your 6GB RTX 4050 handles batches of 64+ chunks simultaneously.

Falls back to CPU if CUDA is not available.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np

logger = logging.getLogger("counselai")

MODEL_NAME = "BAAI/bge-large-en-v1.5"
CACHE_DIR = Path(__file__).parent.parent.parent / ".model_cache"
EMBEDDING_DIM = 1024


class LocalGPUEmbedder:
    """
    Fast local GPU embeddings via PyTorch + CUDA (RTX 4050).
    No API calls. No rate limits. ~200x faster than NVIDIA NIM free tier.
    """

    _instance: "LocalGPUEmbedder | None" = None
    _model: Any = None
    _tokenizer: Any = None
    _device: str = "cpu"

    @classmethod
    def get(cls) -> "LocalGPUEmbedder":
        if cls._instance is None:
            cls._instance = cls()
            cls._instance._load()
        return cls._instance

    def _load(self) -> None:
        try:
            import torch
            from transformers import AutoTokenizer, AutoModel

            CACHE_DIR.mkdir(parents=True, exist_ok=True)

            self._device = "cuda" if torch.cuda.is_available() else "cpu"
            if self._device == "cuda":
                gpu_name = torch.cuda.get_device_name(0)
                vram_gb = round(torch.cuda.get_device_properties(0).total_memory / 1e9, 1)
                logger.info("✅ GPU detected: %s (%.1f GB VRAM)", gpu_name, vram_gb)
            else:
                logger.warning("⚠️  CUDA not available — using CPU for embeddings")

            logger.info("Loading %s ...", MODEL_NAME)
            self._tokenizer = AutoTokenizer.from_pretrained(
                MODEL_NAME, cache_dir=str(CACHE_DIR)
            )
            self._model = AutoModel.from_pretrained(
                MODEL_NAME, cache_dir=str(CACHE_DIR)
            )
            self._model.eval()
            self._model.to(self._device)

            # Use half-precision on GPU for 2x speed + half VRAM
            if self._device == "cuda":
                self._model = self._model.half()
                logger.info("Using fp16 on GPU (2x speed, half VRAM)")

            logger.info("LocalGPUEmbedder ready — device=%s, model=%s", self._device, MODEL_NAME)

        except Exception as exc:
            logger.error("Failed to load LocalGPUEmbedder: %s", exc)
            self._model = None

    @property
    def is_ready(self) -> bool:
        return self._model is not None

    @property
    def device(self) -> str:
        return self._device

    def embed(self, texts: list[str], batch_size: int = 64) -> list[list[float]]:
        """Embed a list of texts. Returns list of 1024-dim float vectors."""
        import torch

        if self._model is None:
            raise RuntimeError("LocalGPUEmbedder not loaded")

        all_embeddings: list[list[float]] = []

        with torch.no_grad():
            for i in range(0, len(texts), batch_size):
                batch = texts[i : i + batch_size]
                encoded = self._tokenizer(
                    batch,
                    padding=True,
                    truncation=True,
                    max_length=512,
                    return_tensors="pt",
                )
                input_ids = encoded["input_ids"].to(self._device)
                attention_mask = encoded["attention_mask"].to(self._device)

                outputs = self._model(
                    input_ids=input_ids,
                    attention_mask=attention_mask,
                )

                # Mean pooling
                token_embs = outputs.last_hidden_state  # (B, T, H)
                mask = attention_mask.unsqueeze(-1).float()
                summed = (token_embs.float() * mask).sum(dim=1)
                counts = mask.sum(dim=1).clamp(min=1e-9)
                mean_embs = summed / counts  # (B, H)

                # L2 normalize
                norms = mean_embs.norm(dim=1, keepdim=True).clamp(min=1e-9)
                normalized = mean_embs / norms  # (B, H)

                all_embeddings.extend(normalized.cpu().numpy().tolist())

        return all_embeddings

    def embed_one(self, text: str) -> list[float]:
        return self.embed([text])[0]
