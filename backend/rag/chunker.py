from __future__ import annotations

import re
from typing import Any

from backend.rag.metadata import DocumentMetadata


class LegalChunker:
    """Splits parsed legal text into semantic chunks while protecting headings and sections."""

    def __init__(self, chunk_size: int = 700, overlap: int = 100) -> None:
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk(self, text: str, metadata: DocumentMetadata) -> list[dict[str, Any]]:
        normalized_text = self._normalize(text)
        sections = self._split_sections(normalized_text)
        chunks: list[dict[str, Any]] = []
        for section in sections:
            if not section.strip():
                continue
            if len(section.split()) <= self.chunk_size:
                chunks.append(self._build_chunk(section, metadata, len(chunks)))
                continue
            sub_sections = self._split_long_section(section)
            for sub_section in sub_sections:
                if sub_section.strip():
                    chunks.append(self._build_chunk(sub_section, metadata, len(chunks)))
        return chunks

    def _build_chunk(self, text: str, metadata: DocumentMetadata, index: int) -> dict[str, Any]:
        return {
            "text": text.strip(),
            "metadata": {
                **metadata.to_dict(),
                "chunk_index": index,
                "chunk_size": len(text.split()),
            },
        }

    def _normalize(self, text: str) -> str:
        text = re.sub(r"\r\n?", "\n", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def _split_sections(self, text: str) -> list[str]:
        blocks = re.split(r"\n(?=(?:Part|Chapter|Section|Article|Clause)\b)", text, flags=re.IGNORECASE)
        if len(blocks) > 1:
            return [block.strip() for block in blocks if block.strip()]
        return [text]

    def _split_long_section(self, section: str) -> list[str]:
        paragraphs = [paragraph.strip() for paragraph in re.split(r"\n\s*", section) if paragraph.strip()]
        if not paragraphs:
            return []

        chunks: list[str] = []
        current: list[str] = []
        current_words = 0
        for paragraph in paragraphs:
            paragraph_words = len(paragraph.split())
            if current_words and current_words + paragraph_words > self.chunk_size:
                chunks.append("\n\n".join(current))
                current = [paragraph]
                current_words = paragraph_words
            else:
                current.append(paragraph)
                current_words += paragraph_words
        if current:
            chunks.append("\n\n".join(current))
        return chunks
