from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class DocumentMetadata:
    """Structured metadata for a legal document and its chunks."""

    document_name: str
    source: str
    category: str
    act: str
    part: str
    chapter: str
    section: str
    article: str
    title: str
    file_path: str
    file_type: str
    relative_path: str
    document_hash: str
    hierarchy: str = ""
    language: str = "en"

    def to_dict(self) -> dict[str, Any]:
        return {
            "document_name": self.document_name,
            "source": self.source,
            "category": self.category,
            "act": self.act,
            "part": self.part,
            "chapter": self.chapter,
            "section": self.section,
            "article": self.article,
            "title": self.title,
            "file_path": self.file_path,
            "file_type": self.file_type,
            "relative_path": self.relative_path,
            "document_hash": self.document_hash,
            "hierarchy": self.hierarchy,
            "language": self.language,
        }

    @classmethod
    def from_dict(cls, values: dict[str, Any]) -> "DocumentMetadata":
        return cls(
            document_name=values.get("document_name", ""),
            source=values.get("source", "legal_data"),
            category=values.get("category", "misc"),
            act=values.get("act", ""),
            part=values.get("part", ""),
            chapter=values.get("chapter", ""),
            section=values.get("section", ""),
            article=values.get("article", ""),
            title=values.get("title", ""),
            file_path=values.get("file_path", ""),
            file_type=values.get("file_type", ""),
            relative_path=values.get("relative_path", ""),
            document_hash=values.get("document_hash", ""),
            hierarchy=values.get("hierarchy", ""),
            language=values.get("language", "en"),
        )
