# ⚖️ CounselAI

> **AI-powered Indian legal assistant** — grounded entirely in real statutory documents.  
> Gives personalized, victim-centered legal guidance citing specific acts, sections, and case law.

CounselAI combines **FastAPI**, **FAISS vector search**, **local GPU embeddings**, and **NVIDIA NIM LLMs** to deliver accurate legal consultations, document analysis, and lawyer-ready case briefs — all grounded in the actual text of Indian law.

---

## ✨ Features

- 🔍 **RAG-based Legal Consultation** — answers grounded in retrieved legal text, never hallucinated
- 📄 **Document Upload & Analysis** — upload contracts, FIRs, agreements; get plain-English summaries
- 💬 **Session Chat** — multi-turn legal conversation with full context
- 📋 **Case Brief Generator** — structured briefs exportable as PDF
- ⚡ **GPU-accelerated Indexing** — embed 5,000+ chunks on your GPU in ~3 minutes (vs. 3+ hours via API)
- 🇮🇳 **40+ Indian Legal Documents** — DV Act, BNS, POSH, Constitution, IPC successor, and more
- 🛡️ **Out-of-Scope Detection** — says "not applicable" instead of hallucinating
- 📊 **Database Auditing & Logging** — tracks all user queries, referenced sections, and AI explanations (accessible via `show_logs.py`)

---

## 🏗️ Architecture

```
User Query
    │
    ▼
Frontend (React + Vite)
    │  HTTP
    ▼
Backend (FastAPI)
    ├── /api/ask          → Legal consultation
    ├── /api/chat         → Multi-turn chat
    ├── /api/summarize    → Document summary
    ├── /api/upload       → Document upload
    └── /api/generate-case-brief → PDF brief
    │
    ├── RAG Pipeline
    │   ├── LegalDocumentParser  (PyMuPDF / pdfplumber)
    │   ├── LegalChunker         (section-aware splitting)
    │   ├── LocalGPUEmbedder     (BAAI/bge-large-en-v1.5 on CUDA)
    │   ├── FAISSVectorStore     (1024-dim flat L2 index)
    │   └── LegalRetriever       (semantic + intent reranking)
    │
    └── NVIDIA NIM (chat completions only)
        └── meta/llama-3.1-70b-instruct
```

---


## 🛠️ Tech Stack

### 🔧 Backend

| Category | Technology |
|---|---|
| **Framework** | FastAPI (Python) |
| **ORM / Database** | SQLAlchemy + PostgreSQL |
| **Vector DB** | FAISS (flat L2 index, 1024-dim) |
| **Embeddings** | `BAAI/bge-large-en-v1.5` via PyTorch + CUDA |
| **LLM** | NVIDIA NIM — `meta/llama-3.1-70b-instruct` |
| **Document Parsing** | PyMuPDF, pdfplumber, python-docx |
| **PDF Generation** | ReportLab |
| **HTTP Client** | httpx (async) |
| **Server** | Uvicorn (ASGI) |
| **Env Management** | python-dotenv |
| **Auth Tokens** | JWT (PyJWT) |
| **File Uploads** | python-multipart |
| **Testing** | pytest |

### 🎨 Frontend

| Category | Technology |
|---|---|
| **Framework** | React 18 |
| **Language** | TypeScript |
| **Build Tool** | Vite |
| **Styling** | Tailwind CSS |
| **HTTP** | Fetch API / Axios |
| **Component count** | 37 `.tsx` / `.ts` files |

### ⚡ AI / ML Layer

| Component | Technology |
|---|---|
| **Local GPU Embedder** | PyTorch + CUDA (fp16 precision), `transformers` |
| **ONNX Runtime** | `onnxruntime-gpu` — TensorRT + CUDAExecutionProvider |
| **Embedding Model** | `BAAI/bge-large-en-v1.5` (~1.3 GB, cached locally) |
| **LLM API** | NVIDIA NIM REST API — `meta/llama-3.1-70b-instruct` |
| **Model Caching** | HuggingFace Hub (`.model_cache/`) |
| **GPU Support** | NVIDIA RTX 30xx / 40xx series (CUDA 12+) |


---

## 📋 Prerequisites

| Requirement | Version |
|---|---|
| Python | 3.11 – 3.14 |
| Node.js | 18+ |
| PostgreSQL | 14+ |
| NVIDIA GPU *(optional)* | Any CUDA-capable GPU (RTX 3050+) |
| NVIDIA NIM API Key | [Get free key →](https://build.nvidia.com) |

> **No GPU?** The system works on CPU too — ingestion just takes longer (~30–60 min for all 40 docs via NVIDIA NIM embeddings API).

---

## 🚀 Quick Start

### 1. Clone the repo

```bash
git clone https://github.com/YOUR_USERNAME/CounselAI_v2.git
cd CounselAI_v2
```

### 2. Set up the Python environment

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

**If you have an NVIDIA GPU (recommended)** — install PyTorch with CUDA for fast local embeddings:

```bash
# CUDA 12.8 (RTX 30xx / 40xx series)
pip install torch --index-url https://download.pytorch.org/whl/cu128

# Then install the embedding runtime
pip install onnxruntime-gpu transformers optimum
```

**CPU-only (no GPU):**
```bash
# Embeddings will use NVIDIA NIM API instead — slower but works
# No extra install needed
```

### 4. Install frontend dependencies

```bash
cd frontend
npm install
cd ..
```

### 5. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env`:

```env
# ── NVIDIA NIM (required for chat completions) ──────────────────────
# Get your free API key at https://build.nvidia.com
NVIDIA_API_KEY=nvapi-xxxxxxxxxxxxxxxxxxxxxxxxxxxx
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_CHAT_MODEL=meta/llama-3.1-70b-instruct
NVIDIA_EMBED_MODEL=nvidia/nv-embedqa-e5-v5

# ── Database ─────────────────────────────────────────────────────────
DATABASE_URL=postgresql+psycopg2://counselai:counselai@localhost:5432/counselai

# ── Optional ─────────────────────────────────────────────────────────
API_PREFIX=/api
BACKEND_PORT=8000
FAISS_INDEX_PATH=backend/vector_db/faiss_index
UPLOAD_DIR=backend/uploads
LEGAL_DATA_DIR=legal_data
```

### 6. Set up PostgreSQL

```sql
-- Run in psql
CREATE USER counselai WITH PASSWORD 'counselai';
CREATE DATABASE counselai OWNER counselai;
```

### 7. Add legal documents

The `legal_data/` folder structure is included in the repo but the PDF files are **not** (too large for GitHub). Populate them yourself:

```
legal_data/
├── constitution/     → Constitution_of_India.pdf
├── criminal/         → Bharatiya_Nyaya_Sanhita_2023.pdf
│                       Bharatiya_Nagarik_Suraksha_Sanhita_2023.pdf
│                       Bharatiya_Sakshya_Adhiniyam_2023.pdf
├── family/           → Domestic_Violence_Act.pdf
│                       Hindu_Marriage_Act_1955.pdf
│                       Special_Marriage_Act_1954.pdf
│                       Hindu_Adoptions_and_Maintenance_Act_1956.pdf
│                       Guardians_and_Wards_Act_1890.pdf
├── labour/           → POSH_Act_2013.pdf
│                       Code_on_Wages_2019.pdf
│                       Industrial_Disputes_Act_1947.pdf
│                       Labour_Laws.pdf
├── consumer/         → Consumer_Protection_Act_2019.pdf
├── property/         → Real_Estate_RERA_Act_2016.pdf
│                       Transfer_of_Property_Act_1882.pdf
│                       Registration_Act_1908.pdf
│                       Indian_Stamp_Act_1899.pdf
├── contract/         → Indian_Contract_Act_1872.pdf
│                       Specific_Relief_Act_1963.pdf
│                       Sale_of_Goods_Act_1930.pdf
├── cyber/            → Information_Technology_Act_2000.pdf
│                       Digital_Personal_Data_Protection_Act_2023.pdf
│                       IT_Intermediary_Guidelines_2021.pdf
├── corporate/        → Companies_Act_2013.pdf
│                       Negotiable_Instruments_Act_1881.pdf
│                       Arbitration_and_Conciliation_Act_1996.pdf
│                       Insolvency_and_Bankruptcy_Code_2016.pdf
├── ipr/              → Copyright_Act_1957.pdf
│                       Trademarks_Act_1999.pdf
│                       Patents_Act_1970.pdf
├── tax/              → Income_Tax_Act_1961.pdf
│                       CGST_Act_2017.pdf
│                       PMLA_2002.pdf
├── environmental/    → Right_to_Information_Act_2005.pdf
│                       National_Green_Tribunal_Act_2010.pdf
├── motor/            → Motor_Vehicles_Act_1988.pdf
└── judgements/       → Vishaka.pdf
                        Maneka_Gandhi.pdf
                        Kesavananda_Bharati.pdf
```

> All documents are freely available from [India Code](https://www.indiacode.nic.in) and [Legislative Department](https://legislative.gov.in).

### 8. Build the vector database

**With GPU (fast — ~3 minutes for all 40 docs):**

```bash
.venv\Scripts\python scripts/gpu_ingest.py        # Windows
# or
.venv/bin/python scripts/gpu_ingest.py            # macOS/Linux
```

This downloads the `BAAI/bge-large-en-v1.5` model (~1.3GB) on first run and caches it in `.model_cache/`.

**Without GPU (uses NVIDIA NIM API — ~30-60 minutes):**

```bash
.venv\Scripts\python scripts/priority_ingest.py   # Windows
.venv/bin/python scripts/priority_ingest.py       # macOS/Linux
```

> The backend also auto-ingests on startup if the FAISS index is empty.

---

## ▶️ Running the Application

### Start the backend

```bash
# Windows
.venv\Scripts\python -m uvicorn backend.main:app --reload --port 8000

# macOS / Linux
.venv/bin/uvicorn backend.main:app --reload --port 8000
```

Backend available at: **http://127.0.0.1:8000**  
API docs (Swagger): **http://127.0.0.1:8000/docs**

### Start the frontend

```bash
cd frontend
npm run dev
```

Frontend available at: **http://localhost:5173**

---

## 🌐 API Reference

| Endpoint | Method | Description |
|---|---|---|
| `/health` | GET | System health + index status |
| `/api/ask` | POST | Legal consultation query |
| `/api/chat` | POST | Multi-turn chat |
| `/api/summarize` | POST | Summarize uploaded document |
| `/api/upload` | POST | Upload PDF/DOCX/TXT |
| `/api/generate-case-brief` | POST | Generate downloadable PDF brief |
| `/api/ingest-laws` | POST | Manually trigger re-ingestion |

**Example consultation request:**
```bash
curl -X POST http://127.0.0.1:8000/api/ask \
  -H "Content-Type: application/json" \
  -d '{"query": "I was harassed by my husband and in-laws. What are my legal rights?", "session_id": "abc123"}'
```

---

## ⚡ GPU vs CPU Performance

| Mode | Embedding speed | Time for 40 docs (~5,600 chunks) |
|---|---|---|
| NVIDIA RTX 4050 (GPU) | ~55 chunks/sec | **~3 minutes** |
| CPU only | ~5 chunks/sec | ~20 minutes |
| NVIDIA NIM API (free tier) | ~1 chunk/sec | ~90 minutes |

---

## 📁 Project Structure

```
CounselAI_v2/
├── backend/
│   ├── api/              # FastAPI route handlers
│   ├── database/         # SQLAlchemy models & session
│   ├── rag/              # RAG pipeline
│   │   ├── parser.py         # PDF/DOCX/TXT parsing
│   │   ├── chunker.py        # Section-aware chunking
│   │   ├── embedder.py       # GPU-first embedder (NIM fallback)
│   │   ├── local_embedder.py # PyTorch CUDA embedder
│   │   ├── vector_store.py   # FAISS index management
│   │   ├── index_manager.py  # Batch ingestion orchestrator
│   │   └── retriever.py      # Semantic retrieval + reranking
│   ├── services/         # Business logic
│   │   ├── legal_service.py  # Main consultation service
│   │   └── nim_service.py    # NVIDIA NIM client
│   └── utils/            # Config, logging, helpers
├── frontend/
│   └── src/
│       ├── pages/        # Consultation, Upload, Chat, Brief
│       └── components/   # Reusable UI components
├── legal_data/           # Legal PDFs (not tracked in git)
├── scripts/
│   ├── gpu_ingest.py     # Fast GPU ingestion (recommended)
│   └── priority_ingest.py # NIM API ingestion (CPU fallback)
├── .env.example          # Environment variable template
├── requirements.txt      # Python dependencies
└── README.md
```

---

## 🔑 Getting a Free NVIDIA NIM API Key

1. Go to [https://build.nvidia.com](https://build.nvidia.com)
2. Sign up for a free account
3. Navigate to any model (e.g., Llama 3.1 70B)
4. Click **"Get API Key"**
5. Copy the key starting with `nvapi-...` into your `.env`

> The free tier includes ~1,000 inference credits/month — sufficient for development and testing.

---

## 🐛 Troubleshooting

**`ModuleNotFoundError: No module named 'torch'`**
```bash
pip install torch --index-url https://download.pytorch.org/whl/cu128
```

**`CUDA: False` even with a GPU**
- Ensure NVIDIA drivers are up to date
- Check CUDA version: `nvidia-smi` — then install matching torch build

**Backend starts but returns empty results**
- The FAISS index may be empty — run `scripts/gpu_ingest.py` first
- Check `/health` endpoint for `faiss_chunks` count

**PostgreSQL connection refused**
```bash
# Make sure PostgreSQL is running and the user/db exist
psql -U postgres -c "CREATE USER counselai WITH PASSWORD 'counselai';"
psql -U postgres -c "CREATE DATABASE counselai OWNER counselai;"
```

**HuggingFace download is slow**
```bash
# Set your HF token for faster authenticated downloads
export HF_TOKEN=hf_xxxxxxxxxxxx   # macOS/Linux
set HF_TOKEN=hf_xxxxxxxxxxxx      # Windows
```

---

## 🗺️ Roadmap

- [ ] Authentication & multi-user workspaces
- [ ] Source citation with page numbers
- [ ] OCR support for scanned PDFs
- [ ] Lawyer review workflow
- [ ] Mobile-responsive UI improvements
- [ ] Hindi language support

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

## ⚠️ Disclaimer

CounselAI is an AI tool for **informational purposes only**. It does not constitute legal advice. Always consult a qualified lawyer for legal matters.
