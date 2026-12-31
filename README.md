# AegisRAG — Multi-Tenant Enterprise RAG & Document Intelligence Platform

A production-ready SaaS platform where organizations securely upload internal **PDFs**, **Notion pages**, and **SQL/CSV/JSON database dumps** and query them through a tenant-isolated **Hybrid RAG pipeline (BM25 + Dense Vector Search + Reciprocal Rank Fusion)**.

---

## Key Architecture Highlights

| Layer | Implementation | Enterprise Benefit |
|---|---|---|
| **API & Auth** | **FastAPI** + **JWT (Access/Refresh)** + **RBAC** (`owner`, `admin`, `member`, `viewer`) | Every request cryptographically binds to an immutable `tenant_id` claim; cross-tenant access is architecturally blocked. |
| **Vector Search & Filtering** | Pluggable `VectorStoreProvider` (**Pinecone Namespaces**, **Supabase `pgvector` + RLS**, or **Zero-Config Local SQLite**) | Strict tenant namespace isolation + metadata pre-filtering by `source_type`, `department`, and `confidentiality`. |
| **Hybrid Retrieval** | **BM25Okapi** lexical ranker + **Dense Embeddings** fused via **Weighted Reciprocal Rank Fusion (RRF)** | Combines exact keyword/code recall (e.g. `CB-409`, `VB-774`) with semantic similarity for high-precision retrieval. |
| **Multi-Source Ingestion** | PDF (`pypdf`), Notion (Markdown/HTML/JSON), and DB Dumps (SQL/CSV/JSON) with recursive overlap chunking | Normalizes heterogeneous enterprise data into metadata-rich vector chunks. |
| **Compliance & Telemetry** | Immutable per-tenant **Audit Logs**, latency metrics, and live Retrieval Score Inspector | Neutralizes enterprise buyer concerns around SOC2, HIPAA, data privacy, and system stability. |
| **RAG Faithfulness & Eval Suite** | Real-time claim-level **Faithfulness / Hallucination Risk** scoring + tenant-scoped **Golden QA Regression Benchmarks** (`BM25` vs `Dense` vs `Hybrid RRF`) | Proves answer groundedness, citation coverage, and Context Recall@K quantitatively with zero external API keys required. |

---

## Architecture Flow

```text
[React SaaS Dashboard]
        │  Bearer JWT (sub, tenant_id, role)
        ▼
[FastAPI Backend + RBAC Middleware]
        │
        ├──► Ingestion Pipeline (PDF / Notion / SQL-CSV-JSON) ──► Recursive Chunker ──► Embedder
        │                                                                                  │
        ├──► Hybrid Search Engine                                                          ▼
        │      ├── BM25Okapi Lexical Index (Tenant-Scoped)                     [Vector Store Adapter]
        │      ├── Dense Vector Search (Metadata Filtered)                     • Local SQLite (default)
        │      └── Weighted Reciprocal Rank Fusion (RRF)                       • Pinecone (Namespaces)
        │                                                                      • Supabase (pgvector + RLS)
        ├──► Grounded RAG Synthesizer (Gemini / OpenAI / Offline Extractive)
        │      └── Real-Time Faithfulness Evaluator (Claim Entailment, Citation Coverage, Hallucination Risk)
        │
        └──► Automated Eval Suite (Golden QA Datasets, BM25 vs. Dense vs. Hybrid Benchmarks) + Immutable Audit Logger
```

---

## Quickstart (Zero External Keys Required)

The platform runs **100% out of the box** using the local SQLite vector store, deterministic 384-dim dense semantic embedder, and grounded extractive synthesizer. Two isolated enterprise demo tenants (**Acme FinTech Corp** and **Vanguard BioLabs**) are auto-seeded on startup.

### 1. Start the FastAPI Backend
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8005
```
API docs are available at `http://localhost:8000/docs`.

### 2. Start the React SaaS Dashboard
```powershell
cd frontend
npm run dev
```
Open `http://localhost:5173` and click either **Acme FinTech Corp** or **Vanguard BioLabs** on the login screen to test strict multi-tenant isolation immediately.

### 3. Production Cloud Switching (`.env`)
Copy `.env.example` to `.env` and set:
- **Google Gemini (Primary AI):** Set `GEMINI_API_KEY` (get one at [Google AI Studio](https://aistudio.google.com/apikey)) to power chat synthesis with `gemini-2.5-flash` and dense embeddings with `gemini-embedding-001`.
- **Pinecone:** `VECTOR_STORE_PROVIDER=pinecone`, `PINECONE_API_KEY`, `PINECONE_INDEX_HOST`
- **Supabase pgvector:** Run `supabase/schema.sql`, then set `VECTOR_STORE_PROVIDER=supabase`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`
- **OpenAI (Optional Fallback):** Set `OPENAI_API_KEY` if you prefer `gpt-4o-mini` / `text-embedding-3-small`.

### 4. Docker Deployment
```bash
cp .env.example .env
docker compose up --build
```

### 5. Cloud Deployment (Render Backend + Vercel Frontend)
- **Backend (Render):** Deploy directly via the root [`render.yaml`](render.yaml) Blueprint (Python web service with `rootDir: backend`, auto-generated `JWT_SECRET_KEY`, `/api/health` check, and zero external API keys required). Optionally add `GEMINI_API_KEY` in Render's Environment tab to enable live Gemini synthesis.
- **Frontend (Vercel):** Deploy the `frontend/` directory to Vercel with environment variable `VITE_API_BASE` set to your live Render API URL (e.g. `https://aegisrag-api.onrender.com`).

---

## RAG Faithfulness Scoring & Automated Eval Suite

Every RAG query and chatbot response is automatically audited in real time with zero external API dependencies:
- **Real-Time Faithfulness Report:** Computes claim-level **Faithfulness**, **Citation Coverage**, **Answer Relevance**, **Context Precision**, and **Hallucination Risk** (`low` / `medium` / `high`), verifying exact numeric values, percentages, currencies, and enterprise codes (`CB-409`, `VB-774`, `AES-256-GCM`) against cited chunks.
- **Automated Golden QA Eval Suite (`/api/evaluations`):** Manage tenant-isolated Golden QA test cases (seeded for both demo tenants + single/bulk JSON import), run regression evaluations (`POST /api/evaluations/runs`), and benchmark **BM25 vs. Dense vs. Hybrid RRF** side-by-side (`POST /api/evaluations/compare-modes`) in the **Eval & Faithfulness** dashboard tab.

---

## Running Automated Tests

The test suite verifies JWT enforcement, strict cross-tenant isolation, metadata filtering, hybrid BM25+Dense RRF retrieval, multi-source ingestion, real-time faithfulness/hallucination detection, and automated 3-mode eval benchmarks:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

