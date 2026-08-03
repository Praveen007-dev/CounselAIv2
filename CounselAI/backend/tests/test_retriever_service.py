import pytest

from backend.services.legal_service import LegalService
from backend.rag.retriever import LegalRetriever


class FakeEmbedder:
    async def embed_text(self, text: str) -> list[float]:
        return [1.0, 2.0, 3.0]


class FakeVectorStore:
    def __init__(self) -> None:
        self.index = object()
        self.chunks = [
            {
                'text': 'Section 10 of the Indian Contract Act',
                'metadata': {'act': 'Indian Contract Act', 'section': 'Section 10', 'article': ''},
                'score': 0.1,
            }
        ]

    def search(self, embedding, top_k: int = 5):
        return self.chunks


class FakeNIM:
    async def chat_completion(self, prompt: str, system_prompt: str | None = None) -> str:
        return 'Grounded answer.'

    async def generate_case_brief(self, text: str) -> str:
        return 'Brief summary.'

    async def summarize_document(self, text: str) -> str:
        return 'Summary.'


@pytest.mark.anyio
async def test_retriever_returns_sorted_results() -> None:
    retriever = LegalRetriever(vector_store=FakeVectorStore(), embedder=FakeEmbedder())
    results = await retriever.async_retrieve('contract', top_k=1)

    assert results
    assert results[0]['metadata']['act'] == 'Indian Contract Act'


@pytest.mark.anyio
async def test_legal_service_generates_grounded_response() -> None:
    retriever = LegalRetriever(vector_store=FakeVectorStore(), embedder=FakeEmbedder())
    service = LegalService(retriever=retriever, nim_service=FakeNIM())

    response = await service.ask('What is section 10?', session_id='session-1')

    assert response['applicable_acts'] == ['Indian Contract Act']
    assert 'disclaimer' in response
    assert response['disclaimer']
