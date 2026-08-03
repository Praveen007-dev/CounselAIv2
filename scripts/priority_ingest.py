"""
Priority ingest script: indexes the most critical legal documents first.
Run with: .venv\Scripts\python scripts/priority_ingest.py
"""
from __future__ import annotations

import asyncio
import logging
import sys
import time
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.rag.chunker import LegalChunker
from backend.rag.index_manager import IndexManager
from backend.rag.parser import LegalDocumentParser

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("ingest")

# Documents ordered by priority — most relevant to domestic violence / criminal queries first
PRIORITY_FILES = [
    "family/Domestic_Violence_Act.pdf",
    "criminal/Bharatiya_Nyaya_Sanhita_2023.pdf",
    "criminal/Bharatiya_Nagarik_Suraksha_Sanhita_2023.pdf",
    "criminal/Bharatiya_Sakshya_Adhiniyam_2023.pdf",
    "labour/POSH_Act_2013.pdf",
    "family/Hindu_Marriage_Act_1955.pdf",
    "family/Special_Marriage_Act_1954.pdf",
    "family/Guardians_and_Wards_Act_1890.pdf",
    "family/Hindu_Adoptions_and_Maintenance_Act_1956.pdf",
    "judgements/Vishaka.pdf",
    "judgements/Maneka_Gandhi.pdf",
    "consumer/Consumer_Protection_Act_2019.pdf",
    "property/Real_Estate_RERA_Act_2016.pdf",
    "contract/Indian_Contract_Act_1872.pdf",
    "cyber/Digital_Personal_Data_Protection_Act_2023.pdf",
    "cyber/Information_Technology_Act_2000.pdf",
    "corporate/Negotiable_Instruments_Act_1881.pdf",
    "labour/Code_on_Wages_2019.pdf",
    "labour/Industrial_Disputes_Act_1947.pdf",
    "environmental/Right_to_Information_Act_2005.pdf",
    "environmental/National_Green_Tribunal_Act_2010.pdf",
    "property/Transfer_of_Property_Act_1882.pdf",
    "property/Registration_Act_1908.pdf",
    "property/Indian_Stamp_Act_1899.pdf",
    "contract/Specific_Relief_Act_1963.pdf",
    "contract/Sale_of_Goods_Act_1930.pdf",
    # Large documents — index only if time permits
    "corporate/Arbitration_and_Conciliation_Act_1996.pdf",
    "ipr/Copyright_Act_1957.pdf",
    "ipr/Trademarks_Act_1999.pdf",
    "ipr/Patents_Act_1970.pdf",
    "corporate/Insolvency_and_Bankruptcy_Code_2016.pdf",
    "judgements/Kesavananda_Bharati.pdf",
    "labour/Labour_Laws.pdf",
    "constitution/Constitution_of_India.pdf",
    "corporate/Companies_Act_2013.pdf",
    "tax/PMLA_2002.pdf",
    "tax/CGST_Act_2017.pdf",
    "tax/Income_Tax_Act_1961.pdf",
    # Very large — skip for now
    # "motor/Motor_Vehicles_Act_1988.pdf",
]

LEGAL_DATA_DIR = Path(__file__).parent.parent / "legal_data"


async def main() -> None:
    parser = LegalDocumentParser()
    chunker = LegalChunker()
    index_manager = IndexManager()

    total_chunks = 0
    start = time.perf_counter()

    for rel_path in PRIORITY_FILES:
        file_path = LEGAL_DATA_DIR / rel_path
        if not file_path.exists():
            logger.warning("SKIP (not found): %s", rel_path)
            continue

        from backend.rag.index_manager import IndexManager as IM
        import hashlib
        doc_hash = hashlib.sha256(file_path.read_bytes()).hexdigest()
        if index_manager.vector_store.has_document(doc_hash):
            logger.info("SKIP (already indexed): %s", rel_path)
            continue

        logger.info("Ingesting: %s", rel_path)
        try:
            text, metadata = parser.parse_file(file_path)
            if not text.strip():
                logger.warning("  Empty document, skipping")
                continue

            chunks = chunker.chunk(text, metadata)
            logger.info("  Chunked into %d chunks, embedding...", len(chunks))

            indexed = await index_manager.index_chunks(chunks)
            total_chunks += len(indexed)
            logger.info("  Done. Total indexed so far: %d chunks", total_chunks)

            # Brief pause between documents to let rate limits recover
            await asyncio.sleep(2)

        except Exception as exc:
            logger.exception("  FAILED to ingest %s: %s", rel_path, exc)

    elapsed = time.perf_counter() - start
    logger.info("=" * 60)
    logger.info("Ingestion complete. Total chunks: %d | Time: %.1fs", total_chunks, elapsed)


if __name__ == "__main__":
    asyncio.run(main())
