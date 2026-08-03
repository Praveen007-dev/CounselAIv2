from dataclasses import dataclass
from typing import Optional


@dataclass
class NVIDIAConfig:
    base_url: str
    api_key: str
    model: str
    embedding_model: str


class NVIDIAService:
    def __init__(self, config: NVIDIAConfig):
        self.config = config

    async def generate(self, prompt: str) -> str:
        return f"[NVIDIA NIM placeholder] {prompt}"

    async def embed(self, text: str) -> list[float]:
        return [0.0] * 3
