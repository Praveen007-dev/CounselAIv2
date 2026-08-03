import asyncio

import httpx
from datetime import datetime, timezone

from backend.api.dependencies import kb_service, legal_service, document_service
from backend.main import app


class AsyncNoop:
    async def __call__(self, *args, **kwargs):
        return None


class FakeHealthKB:
    async def health_snapshot(self):
        return {
            'status': 'ok',
            'service': 'counselai-backend',
            'timestamp': datetime.now(timezone.utc),
            'backend': {'status': 'ok', 'detail': 'FastAPI is running'},
            'postgres': {'status': 'ok', 'detail': 'PostgreSQL connection verified'},
            'faiss': {'status': 'ok', 'detail': 'FAISS index contains 1 chunks'},
            'nvidia': {'status': 'unconfigured', 'detail': 'NVIDIA credentials are missing'},
            'knowledge_base': {
                'ready': True,
                'indexing': False,
                'progress': 1.0,
                'documents_indexed': 1,
                'total_documents': 1,
                'skipped_documents': 0,
                'message': 'Knowledge base ready',
            },
        }

    async def require_ready(self):
        return None


class FakeLegalService:
    async def ask(self, query: str, session_id: str | None = None):
        return {
            'legal_domain': 'General Legal Consultation',
            'issue_summary': query,
            'applicable_acts': ['Indian Contract Act'],
            'relevant_sections': ['Section 10'],
            'constitutional_articles': ['Article 21'],
            'explanation': 'Grounded answer.',
            'evidence_required': ['Original documents'],
            'authorities': ['District legal services authority'],
            'next_steps': ['Consult a lawyer'],
            'disclaimer': 'Disclaimer.',
        }

    async def chat(self, query: str, session_id: str | None = None):
        return await self.ask(query, session_id=session_id)

    async def generate_case_brief(self, query: str, session_id: str | None = None):
        return {
            'case_summary': 'Brief summary.',
            'timeline': [],
            'facts': [],
            'applicable_laws': ['Indian Contract Act'],
            'relevant_sections': ['Section 10'],
            'relevant_constitutional_articles': ['Article 21'],
            'evidence_checklist': ['Original documents'],
            'suggested_questions_for_lawyer': ['What happened?'],
            'pdf_base64': '',
        }


class FakeDocumentService:
    async def process_upload(self, *args, **kwargs):
        return {'document_id': 1, 'title': 'sample', 'filename': 'sample.txt', 'source': 'manual_upload', 'chunks_indexed': 1}

    async def summarize_document(self, document_id: int):
        return {
            'document_id': document_id,
            'title': 'sample',
            'executive_summary': 'Summary',
            'parties': [],
            'key_clauses': [],
            'financial_obligations': [],
            'deadlines': [],
            'termination_clauses': [],
            'confidentiality': [],
            'arbitration': [],
            'liability': [],
            'risks': [],
        }

    async def ingest_directory(self, *args, **kwargs):
        return {'documents_processed': 1, 'chunks_created': 1, 'embeddings_generated': 1, 'processing_time': '0.10s', 'status': 'success', 'skipped_files': []}


async def _run_api_health_and_ask_endpoints(monkeypatch):
    monkeypatch.setattr(kb_service, 'health_snapshot', FakeHealthKB().health_snapshot)
    monkeypatch.setattr(kb_service, 'require_ready', FakeHealthKB().require_ready)
    monkeypatch.setattr(legal_service, 'ask', FakeLegalService().ask)
    monkeypatch.setattr(legal_service, 'chat', FakeLegalService().chat)
    monkeypatch.setattr(legal_service, 'generate_case_brief', FakeLegalService().generate_case_brief)
    monkeypatch.setattr(document_service, 'process_upload', FakeDocumentService().process_upload)
    monkeypatch.setattr(document_service, 'summarize_document', FakeDocumentService().summarize_document)
    monkeypatch.setattr(document_service, 'ingest_directory', FakeDocumentService().ingest_directory)

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url='http://test') as client:
        health = await client.get('/health')
        assert health.status_code == 200
        assert health.json()['knowledge_base']['ready'] is True

        ask = await client.post('/api/ask', json={'query': 'What is section 10?', 'session_id': 'session-1'})
        assert ask.status_code == 200
        assert ask.json()['data']['applicable_acts'] == ['Indian Contract Act']

        chat = await client.post('/api/chat', json={'query': 'Follow up question?', 'session_id': 'session-1'})
        assert chat.status_code == 200

        brief = await client.post('/api/generate-case-brief', json={'query': 'Please draft a brief.', 'session_id': 'session-1'})
        assert brief.status_code == 200
        assert brief.json()['data']['case_summary'] == 'Brief summary.'


def test_api_health_and_ask_endpoints(monkeypatch):
    asyncio.run(_run_api_health_and_ask_endpoints(monkeypatch))
