import asyncio
from pathlib import Path
from datetime import datetime, timezone

import httpx

from backend.api.dependencies import kb_service
from backend.main import app


async def _run_upload_to_response_flow(monkeypatch, tmp_path: Path):
    class FakeKB:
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

    class FakeDocumentService:
        async def process_upload(self, *args, **kwargs):
            return {'document_id': 99, 'title': 'agreement', 'filename': 'agreement.txt', 'source': 'manual_upload', 'chunks_indexed': 4}

        async def summarize_document(self, document_id: int):
            return {
                'document_id': document_id,
                'title': 'agreement',
                'executive_summary': 'Agreement summary',
                'parties': ['Party A', 'Party B'],
                'key_clauses': ['Term'],
                'financial_obligations': ['Payment'],
                'deadlines': ['30 days'],
                'termination_clauses': ['Termination'],
                'confidentiality': ['Confidentiality'],
                'arbitration': ['Arbitration'],
                'liability': ['Liability'],
                'risks': ['Risk'],
            }

        async def ingest_directory(self, *args, **kwargs):
            return {'documents_processed': 1, 'chunks_created': 1, 'embeddings_generated': 1, 'processing_time': '0.10s', 'status': 'success', 'skipped_files': []}

    class FakeLegalService:
        async def ask(self, query: str, session_id: str | None = None):
            return {
                'legal_domain': 'Contract Law',
                'issue_summary': query,
                'applicable_acts': ['Indian Contract Act'],
                'relevant_sections': ['Section 10'],
                'constitutional_articles': ['Article 21'],
                'explanation': 'Response from NVIDIA NIM.',
                'evidence_required': ['Contract copies'],
                'authorities': ['District legal services authority'],
                'next_steps': ['Consult counsel'],
                'disclaimer': 'Disclaimer.',
            }

        async def chat(self, query: str, session_id: str | None = None):
            return await self.ask(query, session_id=session_id)

        async def generate_case_brief(self, query: str, session_id: str | None = None):
            return {
                'case_summary': 'Case summary.',
                'timeline': ['Day 1'],
                'facts': ['Fact 1'],
                'applicable_laws': ['Indian Contract Act'],
                'relevant_sections': ['Section 10'],
                'relevant_constitutional_articles': ['Article 21'],
                'evidence_checklist': ['Contract copies'],
                'suggested_questions_for_lawyer': ['What happened?'],
                'pdf_base64': '',
            }

    monkeypatch.setattr(kb_service, 'health_snapshot', FakeKB().health_snapshot)
    monkeypatch.setattr(kb_service, 'require_ready', FakeKB().require_ready)

    from backend.api.dependencies import document_service, legal_service
    monkeypatch.setattr(document_service, 'process_upload', FakeDocumentService().process_upload)
    monkeypatch.setattr(document_service, 'summarize_document', FakeDocumentService().summarize_document)
    monkeypatch.setattr(document_service, 'ingest_directory', FakeDocumentService().ingest_directory)
    monkeypatch.setattr(legal_service, 'ask', FakeLegalService().ask)
    monkeypatch.setattr(legal_service, 'chat', FakeLegalService().chat)
    monkeypatch.setattr(legal_service, 'generate_case_brief', FakeLegalService().generate_case_brief)

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url='http://test') as client:
        uploaded = await client.post('/api/upload', files={'file': ('agreement.txt', b'Agreement text', 'text/plain')})
        assert uploaded.status_code == 200
        document_id = uploaded.json()['data']['document_id']

        summary = await client.post('/api/summarize', json={'document_id': document_id})
        assert summary.status_code == 200
        assert summary.json()['data']['executive_summary'] == 'Agreement summary'

        ask = await client.post('/api/ask', json={'query': 'What is the legal issue?', 'session_id': 'session-x'})
        assert ask.status_code == 200
        assert ask.json()['data']['legal_domain'] == 'Contract Law'

        brief = await client.post('/api/generate-case-brief', json={'query': 'Generate a brief.', 'session_id': 'session-x'})
        assert brief.status_code == 200
        assert brief.json()['data']['case_summary'] == 'Case summary.'


def test_upload_to_response_flow(monkeypatch, tmp_path: Path):
    asyncio.run(_run_upload_to_response_flow(monkeypatch, tmp_path))
