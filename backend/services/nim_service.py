from __future__ import annotations

import asyncio
import logging
import os
import time
from dataclasses import dataclass
from typing import Any, Optional

import httpx

from backend.utils.config import NVIDIA_API_KEY, NVIDIA_BASE_URL, NVIDIA_CHAT_MODEL, NVIDIA_EMBED_MODEL
from backend.utils.exceptions import ExternalServiceError

logger = logging.getLogger("counselai")


@dataclass(slots=True)
class NIMConfig:
    api_key: str
    base_url: str
    chat_model: str
    embed_model: str


class NIMService:
    """Wrapper for NVIDIA NIM chat and embedding endpoints."""

    def __init__(self, config: Optional[NIMConfig] = None) -> None:
        self.config = config or NIMConfig(
            api_key=NVIDIA_API_KEY,
            base_url=NVIDIA_BASE_URL,
            chat_model=NVIDIA_CHAT_MODEL,
            embed_model=NVIDIA_EMBED_MODEL,
        )

    async def chat_completion(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        start_time = time.perf_counter()
        if not self.config.api_key or not self.config.base_url or not self.config.chat_model:
            return self._fallback_chat_response(prompt)

        payload = {
            "model": self.config.chat_model,
            "messages": [
                {"role": "system", "content": system_prompt or "You are CounselAI."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
        }
        try:
            response = await self._request_with_retries("/v1/chat/completions", payload)
            choices = response.get("choices") or []
            if not choices:
                raise ExternalServiceError("NVIDIA NIM returned no chat choices")
            message = choices[0].get("message", {})
            content = message.get("content", "").strip() or self._fallback_chat_response(prompt)
            logger.info("NVIDIA chat completion completed in %.2fs", time.perf_counter() - start_time)
            return content
        except ExternalServiceError as exc:
            logger.warning("Chat completion failed: %s", exc)
            return self._fallback_chat_response(prompt)

    async def generate_embeddings(self, text: str, input_type: str = "passage") -> list[float]:
        start_time = time.perf_counter()
        if not self.config.api_key or not self.config.base_url or not self.config.embed_model:
            return self._fallback_embedding(text)

        truncated_text = text[:700].strip() or "legal context"
        payload = {"model": self.config.embed_model, "input": truncated_text}
        if "embedqa" in self.config.embed_model or "nv-embed" in self.config.embed_model:
            payload["input_type"] = input_type
        try:
            response = await self._request_with_retries("/v1/embeddings", payload)
            data = response.get("data") or []
            if not data:
                raise ExternalServiceError("NVIDIA NIM returned no embeddings")
            embedding = data[0].get("embedding") or []
            vector = [float(value) for value in embedding]
            logger.info("Embedding generation completed in %.2fs", time.perf_counter() - start_time)
            return vector
        except ExternalServiceError as exc:
            logger.warning("Embedding generation failed: %s", exc)
            return self._fallback_embedding(text)

    async def summarize_document(self, text: str) -> str:
        prompt = (
            "Summarize the legal document in concise, structured language. "
            "Highlight the key legal issues, obligations, deadlines, and risk areas."
        )
        return await self.chat_completion(prompt + "\n\nDocument:\n" + text[:4000])

    async def summarize_document_structured(self, text: str) -> dict[str, Any]:
        prompt = (
            "You are an expert Indian legal analyst. Analyze the following legal document (which could be a court judgment, contract, FIR, legal notice, or petition).\n"
            "Respond ONLY with a valid JSON object matching the exact schema below. Do NOT add markdown code blocks or extra conversational text.\n\n"
            "Schema:\n"
            "{\n"
            '  "executive_summary": "Detailed, clear summary of the background, key facts, legal issues, court decision/holding, or core legal terms.",\n'
            '  "parties": ["List of all key parties, coram/judges, appellants, respondents, or contracting parties"],\n'
            '  "key_clauses": ["Key acts, sections, statutory provisions, or contractual clauses cited (e.g. Section 56 FERA 1973, Section 49 FEMA 1999)"],\n'
            '  "financial_obligations": ["Financial amounts, monetary transactions, penalties, or damages mentioned (e.g. Non-convertible Rupee Funds of Rs. 1,15,00,000/-)"],\n'
            '  "deadlines": ["Key dates, timeline events, show cause notices, or statutory deadlines mentioned"],\n'
            '  "termination_clauses": ["Quashing details, termination clauses, sunset clauses, or disposition of proceedings"],\n'
            '  "confidentiality": ["Confidentiality, non-disclosure, or account secrecy details, or N/A"],\n'
            '  "arbitration": ["Court, bench, forum, jurisdiction, or arbitration mechanism"],\n'
            '  "liability": ["Details of liability, allegations, consent, connivance, or negligence"],\n'
            '  "risks": ["Key legal risks, implications, or precedents"]\n'
            "}\n\n"
            f"Document Text:\n{text[:7000]}"
        )
        response_raw = await self.chat_completion(
            prompt,
            system_prompt="You are a legal AI that outputs strictly valid JSON without code block wrappers."
        )
        try:
            import json
            import re
            cleaned = re.sub(r"^```(?:json)?\s*", "", response_raw.strip(), flags=re.MULTILINE)
            cleaned = re.sub(r"\s*```$", "", cleaned.strip(), flags=re.MULTILINE)
            data = json.loads(cleaned)
            if isinstance(data, dict):
                def _clean_list(items: list[Any]) -> list[str]:
                    result = []
                    for x in items:
                        val = str(x).strip()
                        if val and val.upper() != "N/A" and val not in ("N", "/", "A"):
                            result.append(val)
                    return result

                return {
                    "executive_summary": str(data.get("executive_summary", response_raw)),
                    "parties": _clean_list(data.get("parties", [])),
                    "key_clauses": _clean_list(data.get("key_clauses", [])),
                    "financial_obligations": _clean_list(data.get("financial_obligations", [])),
                    "deadlines": _clean_list(data.get("deadlines", [])),
                    "termination_clauses": _clean_list(data.get("termination_clauses", [])),
                    "confidentiality": _clean_list(data.get("confidentiality", [])),
                    "arbitration": _clean_list(data.get("arbitration", [])),
                    "liability": _clean_list(data.get("liability", [])),
                    "risks": _clean_list(data.get("risks", [])),
                }
        except Exception as exc:
            logger.warning("Failed to parse structured summary JSON: %s", exc)

        return {
            "executive_summary": response_raw,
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

    async def generate_case_brief(self, text: str) -> str:
        prompt = (
            "Generate a concise lawyer-ready case brief using the provided legal text. "
            "Return the summary, facts, issues, applicable laws, and suggested questions."
        )
        return await self.chat_completion(prompt + "\n\nDocument:\n" + text[:4000])

    async def _request_with_retries(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }
        base_url = self.config.base_url.rstrip("/")
        if base_url.endswith("/v1") and path.startswith("/v1"):
            base_url = base_url[:-3]
        url = base_url + path
        for attempt in range(3):
            try:
                async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0)) as client:
                    response = await client.post(url, headers=headers, json=payload)
                    if response.status_code == 200:
                        return response.json()
                    if response.status_code == 401:
                        raise ExternalServiceError("NVIDIA NIM authentication failed")
                    if response.status_code == 403:
                        raise ExternalServiceError("NVIDIA NIM access forbidden")
                    if response.status_code == 404:
                        raise ExternalServiceError("NVIDIA NIM endpoint not found")
                    if response.status_code == 429:
                        logger.warning("NVIDIA NIM rate limited (429), retrying in %ds...", 2 * (attempt + 1))
                        await asyncio.sleep(2 * (attempt + 1))
                        continue
                    if response.status_code >= 500:
                        raise ExternalServiceError("NVIDIA NIM server error")
                    response.raise_for_status()
                    return response.json()
            except httpx.HTTPStatusError as exc:
                logger.warning("NVIDIA NIM HTTP error %s: %s", exc.response.status_code, exc.response.text)
                raise ExternalServiceError(f"NVIDIA NIM HTTP error {exc.response.status_code}: {exc.response.text}") from exc
            except httpx.TimeoutException as exc:
                if attempt == 2:
                    raise ExternalServiceError("NVIDIA NIM request timed out") from exc
                await asyncio.sleep(1 + attempt)
            except httpx.RequestError as exc:
                if attempt == 2:
                    raise ExternalServiceError("NVIDIA NIM request failed") from exc
                await asyncio.sleep(1 + attempt)
        raise ExternalServiceError("NVIDIA NIM request failed")

    async def verify_connectivity(self) -> dict[str, Any]:
        if not self.config.api_key or not self.config.base_url:
            return {"status": "unconfigured", "detail": "NVIDIA credentials are missing"}
        try:
            payload = {
                "model": self.config.chat_model,
                "messages": [
                    {"role": "system", "content": "You are a connectivity check."},
                    {"role": "user", "content": "Respond with the single word ok."},
                ],
                "temperature": 0.0,
            }
            response = await self._request_with_retries("/v1/chat/completions", payload)
            choices = response.get("choices") or []
            if not choices:
                raise ExternalServiceError("NVIDIA NIM returned no chat choices")
            return {"status": "ok", "detail": "NVIDIA NIM is reachable"}
        except Exception as exc:  # pragma: no cover - defensive, surfaced in health response
            logger.warning("NVIDIA connectivity check failed: %s", exc)
            return {"status": "error", "detail": "NVIDIA NIM is unavailable"}

    def _fallback_chat_response(self, prompt: str) -> str:
        """Return a meaningful response from the retrieved context when NIM API is unavailable."""
        if "Summarize" in prompt:
            return "Document summary unavailable — the AI service is currently unreachable. The retrieved legal text has been indexed and is ready for queries."
        if "case brief" in prompt.lower():
            return "Case brief generation unavailable — the AI service is currently unreachable. Please try again shortly."
        # Extract the retrieved context block from the prompt and surface it directly
        context_marker = "Retrieved Context:"
        if context_marker in prompt:
            context_block = prompt.split(context_marker)[-1].split("Conversation Context:")[0].strip()
            if context_block:
                return (
                    "The AI response service (NVIDIA NIM) is currently unreachable or rate-limited.\n\n"
                    "However, the following relevant legal text was retrieved from the knowledge base:\n\n"
                    + context_block[:1500]
                    + "\n\n[Please try again in a moment for a full AI-generated explanation.]"
                )
        return (
            "The AI response service is temporarily unavailable. "
            "Your query was understood and relevant legal sections were retrieved. "
            "Please try again in a moment."
        )

    def _fallback_embedding(self, text: str) -> list[float]:
        total = sum(ord(char) for char in text) % 97
        return [float(total + index) / 100.0 for index in range(8)]
