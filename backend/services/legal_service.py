from __future__ import annotations

import json
import logging
import base64
import re
from io import BytesIO
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.prompts.legal_prompt import CASE_BRIEF_PROMPT, LEGAL_GUIDANCE_PROMPT
from backend.rag.retriever import LegalRetriever
from backend.services.nim_service import NIMService
from backend.utils.exceptions import RetrievalError

logger = logging.getLogger("counselai")


class LegalService:
    """Coordinates grounded legal consultations and case brief generation."""

    def __init__(self, retriever: LegalRetriever | None = None, nim_service: NIMService | None = None) -> None:
        self.retriever = retriever or LegalRetriever()
        self.nim_service = nim_service or NIMService()
        self._conversation_history: dict[str, list[dict[str, str]]] = {}

    async def ask(self, query: str, session_id: str | None = None) -> dict[str, Any]:
        retrieved = await self.retriever.async_retrieve(query, top_k=5)
        if not retrieved:
            return self._insufficient_context_response()

        context_text = self._build_context_excerpt(retrieved)
        conversation_context = self._conversation_context(session_id)
        retrieved_summary, call_to_action = await self._summarize_retrieved_context(query, context_text)
        prompt = (
            f"{LEGAL_GUIDANCE_PROMPT}\n\nRetrieved Context:\n{context_text}\n\nConversation Context:\n{conversation_context}\n\nUser Query:\n{query}\n\nUse the retrieved context to give a concise answer in plain language."
        )
        response_text = await self.nim_service.chat_completion(prompt)
        self._append_history(session_id, query, response_text)
        return {
            "legal_domain": self._detect_domain(retrieved),
            "issue_summary": query,
            "retrieved_summary": retrieved_summary,
            "applicable_acts": self._collect_metadata(retrieved, "act"),
            "relevant_sections": self._collect_metadata(retrieved, "section"),
            "constitutional_articles": self._collect_metadata(retrieved, "article"),
            "explanation": response_text,
            "call_to_action": call_to_action,
            "evidence_required": self._evidence_from_context(retrieved),
            "authorities": self._authorities_from_context(retrieved),
            "next_steps": self._next_steps(retrieved),
            "disclaimer": "This response is based only on retrieved legal context and should be verified by a qualified legal professional.",
        }

    async def chat(self, query: str, session_id: str | None = None) -> dict[str, Any]:
        return await self.ask(query, session_id=session_id)

    async def summarize(self, text: str) -> dict[str, Any]:
        summary_text = await self.nim_service.summarize_document(text)
        return {
            "executive_summary": summary_text,
            "parties": [],
            "key_clauses": [],
            "financial_obligations": [],
            "deadlines": [],
            "termination_clauses": [],
            "confidentiality": [],
            "arbitration": [],
            "liability": [],
            "risks": [],
        }

    async def generate_case_brief(self, query: str, session_id: str | None = None) -> dict[str, Any]:
        retrieved = await self.retriever.async_retrieve(query, top_k=5)
        if not retrieved:
            return self._insufficient_context_response()

        context_text = "\n\n".join(chunk["text"] for chunk in retrieved)
        prompt = (
            f"{CASE_BRIEF_PROMPT}\n\nRetrieved Context:\n{context_text}\n\nUser Query:\n{query}"
        )
        response_text = await self.nim_service.generate_case_brief(prompt)
        brief = {
            "case_summary": response_text,
            "timeline": [],
            "facts": [],
            "applicable_laws": self._collect_metadata(retrieved, "act"),
            "relevant_sections": self._collect_metadata(retrieved, "section"),
            "relevant_constitutional_articles": self._collect_metadata(retrieved, "article"),
            "evidence_checklist": ["Original document", "Supporting correspondence", "Identity proof"],
            "suggested_questions_for_lawyer": ["What is the precise legal issue?", "What evidence is needed?"],
        }
        brief["pdf_base64"] = self._build_case_brief_pdf(brief, query)
        return brief

    def _insufficient_context_response(self) -> dict[str, Any]:
        return {
            "legal_domain": "",
            "issue_summary": "",
            "retrieved_summary": "The knowledge base does not contain enough relevant legal context to produce a reliable summary.",
            "applicable_acts": [],
            "relevant_sections": [],
            "constitutional_articles": [],
            "explanation": "The knowledge base does not contain sufficient legal context to answer this safely.",
            "call_to_action": "Upload more relevant legal documents or wait for indexing to complete, then ask again.",
            "evidence_required": [],
            "authorities": [],
            "next_steps": [],
            "disclaimer": "No legal conclusion should be drawn without retrieved legal context.",
        }

    async def _summarize_retrieved_context(self, query: str, context_text: str) -> tuple[str, str]:
        prompt = (
            "Summarize the retrieved legal context for the user's issue in simple language. "
            "Then provide a clear call to action with exactly one concrete next step the client should take. "
            "Do not invent facts. Use only the supplied context.\n\n"
            f"User Query: {query}\n\n"
            f"Retrieved Context:\n{context_text[:5000]}\n\n"
            "Return exactly these labels on separate lines:\n"
            "Retrieved Summary: <2-3 short sentences>\n"
            "Call to Action: <one sentence>"
        )
        response_text = await self.nim_service.chat_completion(prompt)
        summary = self._extract_labeled_value(response_text, "Retrieved Summary")
        call_to_action = self._extract_labeled_value(response_text, "Call to Action")

        if not summary:
            summary = self._fallback_retrieved_summary(context_text)
        if not call_to_action:
            call_to_action = "Review the cited legal sections, gather the relevant documents, and consult a qualified lawyer."
        return summary, call_to_action

    def _extract_labeled_value(self, text: str, label: str) -> str:
        match = re.search(rf"{re.escape(label)}\s*:\s*(.+?)(?:\n[A-Z][A-Za-z ]+\s*:|\Z)", text, re.DOTALL)
        if match:
            return re.sub(r"\s+", " ", match.group(1)).strip()
        return ""

    def _fallback_retrieved_summary(self, context_text: str) -> str:
        sentences = re.split(r"(?<=[.!?])\s+", context_text)
        cleaned = [sentence.strip() for sentence in sentences if sentence.strip()]
        if not cleaned:
            return "The retrieved documents mention the issue, but the summary is not clear enough to rely on directly."
        return " ".join(cleaned[:2])[:320]

    def _collect_metadata(self, retrieved: list[dict[str, Any]], key: str) -> list[str]:
        values: list[str] = []
        for chunk in retrieved:
            value = str(chunk.get("metadata", {}).get(key, "")).strip()
            if value and value not in {"Unknown", "Unknown Act", "Unknown Section", "Unknown Article"} and value not in values:
                values.append(value)
        return values

    def _detect_domain(self, retrieved: list[dict[str, Any]]) -> str:
        acts = self._collect_metadata(retrieved, "act")
        if acts:
            return acts[0]
        return "General Legal Consultation"

    def _evidence_from_context(self, retrieved: list[dict[str, Any]]) -> list[str]:
        evidence = ["Original documents", "Identity proof", "Relevant correspondence"]
        if self._collect_metadata(retrieved, "section"):
            evidence.insert(0, "Document copies matching the retrieved statutory sections")
        return evidence

    def _authorities_from_context(self, retrieved: list[dict[str, Any]]) -> list[str]:
        if self._collect_metadata(retrieved, "act"):
            return ["Qualified legal counsel", "District legal services authority", "Relevant tribunal or court"]
        return ["Qualified legal counsel", "District legal services authority"]

    def _next_steps(self, retrieved: list[dict[str, Any]]) -> list[str]:
        steps = ["Review the retrieved acts and sections carefully", "Collect supporting documents", "Consult a qualified lawyer"]
        if not retrieved:
            steps.insert(0, "The knowledge base needs more legal context before a reliable opinion can be formed")
        return steps

    def _build_context_excerpt(self, retrieved: list[dict[str, Any]]) -> str:
        excerpts: list[str] = []
        for chunk in retrieved[:3]:
            text = str(chunk.get("text", ""))
            cleaned = re.sub(r"\s+", " ", text).strip()
            if not cleaned:
                continue
            metadata = chunk.get("metadata", {}) or {}
            label_parts = [part for part in [metadata.get("document_name"), metadata.get("act"), metadata.get("section"), metadata.get("article")] if part]
            label = " | ".join(label_parts)
            if label:
                excerpts.append(f"[{label}] {cleaned[:1200]}")
            else:
                excerpts.append(cleaned[:1200])
        return "\n\n".join(excerpts)

    def _conversation_context(self, session_id: str | None) -> str:
        if not session_id or session_id not in self._conversation_history:
            return ""
        return "\n\n".join(f"User: {entry['user']}\nAssistant: {entry['assistant']}" for entry in self._conversation_history[session_id][-3:])

    def _append_history(self, session_id: str | None, user_message: str, assistant_message: str) -> None:
        if not session_id:
            return
        self._conversation_history.setdefault(session_id, []).append({"user": user_message, "assistant": assistant_message})

    def _build_case_brief_pdf(self, brief: dict[str, Any], query: str) -> str:
        buffer = BytesIO()
        document = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=0.7 * inch, rightMargin=0.7 * inch, topMargin=0.7 * inch, bottomMargin=0.7 * inch)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle("CouncilAITitle", parent=styles["Title"], fontSize=18, leading=22, textColor=colors.HexColor("#0B1F3A"))
        body_style = ParagraphStyle("CounselAIBody", parent=styles["BodyText"], fontSize=10.5, leading=14)
        elements: list[Any] = [Paragraph("CounselAI Case Brief", title_style), Spacer(1, 0.2 * inch), Paragraph(f"Query: {query}", body_style), Spacer(1, 0.15 * inch)]

        rows = [["Section", "Details"], ["Case Summary", brief.get("case_summary", "")], ["Applicable Laws", ", ".join(brief.get("applicable_laws", []))], ["Relevant Sections", ", ".join(brief.get("relevant_sections", []))], ["Relevant Articles", ", ".join(brief.get("relevant_constitutional_articles", []))], ["Evidence Checklist", ", ".join(brief.get("evidence_checklist", []))], ["Questions for Lawyer", ", ".join(brief.get("suggested_questions_for_lawyer", []))]]
        table = Table([[Paragraph(cell, body_style) for cell in row] for row in rows], colWidths=[1.8 * inch, 4.8 * inch])
        table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B1F3A")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("BACKGROUND", (0, 1), (-1, -1), colors.whitesmoke), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")])]))
        elements.append(table)
        elements.append(Spacer(1, 0.15 * inch))
        elements.append(Paragraph("Disclaimer: This brief is informational and should be verified by a qualified legal professional.", body_style))
        document.build(elements)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")
