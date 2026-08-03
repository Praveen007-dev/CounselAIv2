"""
GPU-accelerated ingestion script.
Embeds ALL documents locally on your RTX 4050 — no API calls, no rate limits.
Should complete in ~2-5 minutes total vs 2+ hours via NVIDIA NIM API.

Run with: .venv\Scripts\python scripts/gpu_ingest.py
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.StreamHandler()],
)
logger = logging.getLogger("gpu_ingest")

PRIORITY_FILES = [
    "family/Domestic_Violence_Act.pdf",
    "criminal/Bharatiya_Nyaya_Sanhita_2023.pdf",
    "criminal/Bharatiya_Nagarik_Suraksha_Sanhita_2023.pdf",
    "criminal/Bharatiya_Sakshya_Adhiniyam_2023.pdf",
    "labour/POSH_Act_2013.pdf",
    "judgements/Vishaka.pdf",
    "judgements/Maneka_Gandhi.pdf",
    "family/Hindu_Marriage_Act_1955.pdf",
    "family/Special_Marriage_Act_1954.pdf",
    "family/Guardians_and_Wards_Act_1890.pdf",
    "family/Hindu_Adoptions_and_Maintenance_Act_1956.pdf",
    "consumer/Consumer_Protection_Act_2019.pdf",
    "property/Real_Estate_RERA_Act_2016.pdf",
    "property/Transfer_of_Property_Act_1882.pdf",
    "property/Registration_Act_1908.pdf",
    "property/Indian_Stamp_Act_1899.pdf",
    "contract/Indian_Contract_Act_1872.pdf",
    "contract/Specific_Relief_Act_1963.pdf",
    "contract/Sale_of_Goods_Act_1930.pdf",
    "cyber/Digital_Personal_Data_Protection_Act_2023.pdf",
    "cyber/Information_Technology_Act_2000.pdf",
    "cyber/IT_Intermediary_Guidelines_2021.pdf",
    "corporate/Negotiable_Instruments_Act_1881.pdf",
    "corporate/Arbitration_and_Conciliation_Act_1996.pdf",
    "corporate/Insolvency_and_Bankruptcy_Code_2016.pdf",
    "labour/Code_on_Wages_2019.pdf",
    "labour/Industrial_Disputes_Act_1947.pdf",
    "labour/Labour_Laws.pdf",
    "environmental/Right_to_Information_Act_2005.pdf",
    "environmental/National_Green_Tribunal_Act_2010.pdf",
    "ipr/Copyright_Act_1957.pdf",
    "ipr/Trademarks_Act_1999.pdf",
    "ipr/Patents_Act_1970.pdf",
    "tax/PMLA_2002.pdf",
    "tax/CGST_Act_2017.pdf",
    "tax/Income_Tax_Act_1961.pdf",
    "judgements/Kesavananda_Bharati.pdf",
    "constitution/Constitution_of_India.pdf",
    "corporate/Companies_Act_2013.pdf",
    "motor/Motor_Vehicles_Act_1988.pdf",
]

LEGAL_DATA_DIR = Path(__file__).parent.parent / "legal_data"


async def main() -> None:
    from backend.rag.local_embedder import LocalGPUEmbedder
    from backend.rag.chunker import LegalChunker
    from backend.rag.parser import LegalDocumentParser
    from backend.rag.vector_store import FAISSVectorStore

    # Load GPU embedder (one-time model download ~800MB on first run)
    logger.info("=" * 60)
    logger.info("Loading GPU embedder (BAAI/bge-large-en-v1.5)...")
    gpu = LocalGPUEmbedder.get()
    if gpu._session is None:
        logger.error("GPU embedder failed to load. Check ONNX Runtime GPU installation.")
        sys.exit(1)
    logger.info("GPU embedder ready on: %s", gpu.device)
    logger.info("=" * 60)

    parser = LegalDocumentParser()
    chunker = LegalChunker()
    vector_store = FAISSVectorStore()

    total_chunks = 0
    total_docs = 0
    start_all = time.perf_counter()

    for rel_path in PRIORITY_FILES:
        file_path = LEGAL_DATA_DIR / rel_path
        if not file_path.exists():
            logger.warning("SKIP (not found): %s", rel_path)
            continue

        doc_hash = hashlib.sha256(file_path.read_bytes()).hexdigest()
        if vector_store.has_document(doc_hash):
            logger.info("SKIP (already indexed): %s", rel_path)
            continue

        logger.info("Ingesting: %s", rel_path)
        t0 = time.perf_counter()
        try:
            text, metadata = parser.parse_file(file_path)
            if not text.strip():
                logger.warning("  Empty, skipping")
                continue

            chunks = chunker.chunk(text, metadata)
            texts = [c["text"] for c in chunks]

            logger.info("  Embedding %d chunks on GPU...", len(chunks))
            t_embed = time.perf_counter()
            embeddings = gpu.embed(texts, batch_size=64)
            embed_time = time.perf_counter() - t_embed
            logger.info("  Embedded in %.2fs (%.0f chunks/s)", embed_time, len(chunks) / embed_time)

            records = [
                {"text": c["text"], "metadata": c["metadata"], "embedding": emb}
                for c, emb in zip(chunks, embeddings)
            ]
            vector_store.add_batch(records)

            total_chunks += len(chunks)
            total_docs += 1
            elapsed = time.perf_counter() - t0
            logger.info("  ✅ Done in %.2fs — total indexed: %d chunks", elapsed, total_chunks)

        except Exception as exc:
            logger.exception("  FAILED: %s — %s", rel_path, exc)

    logger.info("=" * 60)
    logger.info("✅ Ingestion complete!")
    logger.info("   Documents: %d  |  Chunks: %d  |  Time: %.1fs",
                total_docs, total_chunks, time.perf_counter() - start_all)
    logger.info("   Vector store ready at: %s", vector_store.metadata_path)


if __name__ == "__main__":
    asyncio.run(main())
