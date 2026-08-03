from pathlib import Path

from backend.rag.chunker import LegalChunker
from backend.rag.metadata import DocumentMetadata
from backend.rag.parser import LegalDocumentParser


def test_parser_builds_metadata_and_normalizes(tmp_path: Path) -> None:
    file_path = tmp_path / 'sample.txt'
    file_path.write_text('The Indian Contract Act\n\nSection 10\n\nArticle 21', encoding='utf-8')

    parser = LegalDocumentParser()
    text, metadata = parser.parse_file(file_path)

    assert 'Indian Contract Act' in text
    assert metadata.section == 'Section 10'
    assert metadata.article == 'Article 21'


def test_chunker_preserves_sections() -> None:
    metadata = DocumentMetadata(
        document_name='sample',
        source='legal_data',
        category='contract',
        act='Indian Contract Act',
        part='',
        chapter='',
        section='Section 10',
        article='',
        title='sample',
        file_path='sample.txt',
        file_type='txt',
        relative_path='sample.txt',
        document_hash='hash',
    )
    chunker = LegalChunker(chunk_size=20, overlap=5)
    chunks = chunker.chunk('Section 10\n\nThis agreement is valid and enforceable under law.', metadata)

    assert chunks
    assert chunks[0]['metadata']['act'] == 'Indian Contract Act'
    assert chunks[0]['text'].startswith('Section 10')
