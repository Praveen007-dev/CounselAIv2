from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

import fitz
import pdfplumber
from docx import Document as DocxDocument

from backend.rag.metadata import DocumentMetadata
from backend.utils.config import LEGAL_DATA_DIR
from backend.utils.exceptions import DocumentProcessingError


class LegalDocumentParser:
    """Parses supported legal documents into normalized text and metadata."""

    SUPPORTED_SUFFIXES = {".pdf", ".docx", ".txt"}

    def parse_file(self, file_path: Path) -> tuple[str, DocumentMetadata]:
        text = self.extract_text(file_path)
        normalized = self.normalize_text(text)
        metadata = self.build_metadata(file_path, normalized)
        return normalized, metadata

    def extract_text(self, file_path: Path) -> str:
        suffix = file_path.suffix.lower()
        if suffix == ".pdf":
            return self._extract_pdf(file_path)
        if suffix == ".docx":
            return self._extract_docx(file_path)
        if suffix == ".txt":
            return file_path.read_text(encoding="utf-8")
        raise DocumentProcessingError(f"Unsupported file type: {file_path.suffix}")

    def normalize_text(self, text: str) -> str:
        text = re.sub(r"\r\n?", "\n", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r"\n {2,}", "\n", text)
        return text.strip()

    def build_metadata(self, file_path: Path, text: str) -> DocumentMetadata:
        relative_path = file_path.relative_to(Path(LEGAL_DATA_DIR)).as_posix() if self._is_under_legal_data(file_path) else file_path.name
        category = Path(relative_path).parts[0] if Path(relative_path).parts else "misc"
        document_name = file_path.stem.replace("_", " ")
        hierarchy_parts = [part for part in Path(relative_path).parts[:-1] if part not in {".", ".."}]
        hierarchy = " → ".join(hierarchy_parts) if hierarchy_parts else category
        document_hash = hashlib.sha256(file_path.read_bytes()).hexdigest() if file_path.is_file() else hashlib.sha256(text.encode("utf-8")).hexdigest()
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        act = self._find_heading(lines, [r"^The\s+.*\bAct\b", r"^.*\bAct\b$", r"Adhiniyam", r"Sanhita", r"Rules", r"Code"], regex=True, kind="act")
        section = self._find_heading(lines, [r"Section", r"Sections"], kind="section")
        article = self._find_heading(lines, [r"Article", r"Articles"], kind="article")
        part = self._find_heading(lines, [r"^Part\s+[IVXLC]+", r"Part\s+[IVXLC]+"], regex=True, kind="part")
        chapter = self._find_heading(lines, [r"^Chapter\s+[IVXLC]+", r"Chapter\s+[IVXLC]+"], regex=True, kind="chapter")
        if not act:
            act = document_name if category != "judgements" else ""
        return DocumentMetadata(
            document_name=document_name,
            source="legal_data",
            category=category,
            act=act or "",
            part=part or "",
            chapter=chapter or "",
            section=section or "",
            article=article or "",
            title=document_name,
            file_path=str(file_path),
            file_type=file_path.suffix.lower().lstrip("."),
            relative_path=relative_path,
            document_hash=document_hash,
            hierarchy=hierarchy,
        )

    def _extract_pdf(self, file_path: Path) -> str:
        try:
            with fitz.open(file_path) as document:
                text_blocks: list[str] = []
                for page in document:
                    page_text = page.get_text("text")
                    if page_text:
                        text_blocks.append(page_text)
                if text_blocks:
                    return "\n\n".join(text_blocks)
        except Exception:
            pass

        try:
            with pdfplumber.open(file_path) as document:
                pages = []
                for page in document.pages:
                    extracted = page.extract_text() or ""
                    if extracted:
                        pages.append(extracted)
                if pages:
                    return "\n\n".join(pages)
        except Exception as exc:
            raise DocumentProcessingError(f"Unable to extract text from PDF: {file_path.name}") from exc

        raise DocumentProcessingError(f"No text could be extracted from {file_path.name}")

    def _extract_docx(self, file_path: Path) -> str:
        try:
            document = DocxDocument(file_path)
            paragraphs = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
            return "\n\n".join(paragraphs)
        except Exception as exc:
            raise DocumentProcessingError(f"Unable to extract text from DOCX: {file_path.name}") from exc

    def _is_under_legal_data(self, file_path: Path) -> bool:
        try:
            file_path.relative_to(Path(LEGAL_DATA_DIR))
            return True
        except ValueError:
            return False

    def _find_heading(self, lines: list[str], patterns: list[str], regex: bool = False, kind: str | None = None) -> str:
        for line in lines:
            for pattern in patterns:
                if regex:
                    if re.search(pattern, line, re.IGNORECASE):
                        cleaned = self._clean_heading(line, kind)
                        if cleaned:
                            return cleaned
                elif pattern.lower() in line.lower():
                    cleaned = self._clean_heading(line, kind)
                    if cleaned:
                        return cleaned
        return ""

    def _clean_heading(self, line: str, kind: str | None = None) -> str:
        text = re.sub(r"\s+", " ", line).strip()
        lowered = text.lower()
        if "...." in text or text.count(".") > 6:
            return ""
        if any(marker in lowered for marker in ["foot notes below the text indicate", "list of abbreviations used", "preface", "table of contents", "statement of objects"]):
            return ""

        if kind == "act":
            match = re.search(r"(?:The\s+)?[A-Z][A-Za-z0-9&'(),\-/ ]{2,60}?\bAct(?:,?\s*\d{4})?", text)
            if match:
                matched_act = match.group(0).strip()
                lowered_act = matched_act.lower()
                invalid_acts = {"the following act", "an act", "an act to", "an act of", "short title", "statement of objects"}
                if any(invalid in lowered_act for invalid in invalid_acts):
                    return ""
                if "amendment" in lowered_act and "constitution" in lowered_act:
                    return "Constitution of India"
                return matched_act
        elif kind == "section":
            match = re.search(r"\bSection\s+(\d+[A-Z]?(?:\s*\([0-9a-z]+\))?)", text, re.IGNORECASE)
            if match:
                return f"Section {match.group(1).upper()}"
        elif kind == "article":
            match = re.search(r"\bArticle\s+(\d+[A-Z]?(?:\s*\([0-9a-z]+\))?)", text, re.IGNORECASE)
            if match:
                return f"Article {match.group(1).upper()}"
        elif kind in {"part", "chapter"}:
            match = re.search(r"\b(?:Part|Chapter)\s+([IVXLC0-9]+)", text, re.IGNORECASE)
            if match:
                return f"{kind.capitalize()} {match.group(1).upper()}"

        return ""
