# AegisRAG — Multi-Tenant Enterprise RAG & Document Intelligence Platform

[![CI](https://github.com/mahbubshaun/enterprise-rag-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/mahbubshaun/enterprise-rag-platform/actions/workflows/ci.yml)

A tenant-isolated **Hybrid RAG (BM25 + Dense Vector + Reciprocal Rank Fusion)** platform built with **FastAPI**, **React + TypeScript**, and **automated faithfulness evaluation**. Designed for European (DACH/EU) and global B2B teams that need verifiable citations, German & English retrieval accuracy, EU/self-hosted LLM deployment options, and measurable accuracy benchmarks before rolling out internal AI assistants.

---

## Business Problems Solved (Client Use Cases)

- **Technical Support & Industrial Manuals (DACH Mittelstand / SaaS):** Hybrid BM25 + Dense search retrieves exact error codes (`AW-404`, `CB-409`), part numbers (`ET-8821`), and DIN/ISO specs that pure vector search frequently misses.
- **RFP / Tender (*Ausschreibung*) & Compliance Q&A:** Claim-level **Faithfulness & Literal Verification** flags fabricated numbers, currencies (`€`/`$`), percentages, or invalid `[n]` citations before answers leave the organization.
- **Multi-Client Knowledge Vaults (Agencies, Consultancies, Legal/Tax):** Each client or business unit operates in an isolated tenant vault (`tenant_id` + vector namespace + RBAC) with PII-redacted audit logs and DSGVO Art. 20 data export.
- **RAG Accuracy Audits & PoC Benchmarks:** Built-in **Golden QA Eval Suite** benchmarks **BM25 vs. Dense vs. Hybrid RRF** side-by-side and exports executive **CSV / Markdown / JSON** reports.

---

## Key Architecture Highlights

| Layer | Implementation | Practical Benefit |
|---|---|---|
| **Auth, RBAC & Hardening** | **FastAPI** + **JWT Access/Refresh** (auto-refresh in UI) + **RBAC** (`owner`, `admin`, `member`, `viewer`) + sliding-window rate limits + upload size cap (`413`) + production secret startup guard | Enforces tenant scoping (`tenant_id` claim) and least-privilege roles; refuses insecure default secrets in `ENVIRONMENT=production`. |
| **Bilingual Hybrid Search (EN + DE)** | Unicode-aware tokenizer (preserving German `ä, ö, ü, ß`) + **BM25Okapi** / **SQLite FTS5** (>1,500 chunks) + **Dense Embeddings** fused via **Weighted RRF** | High recall on both exact enterprise codes/German compound words and semantic phrasing. |
| **EU / Self-Hosted & Cloud LLMs** | Pluggable **OpenAI-Compatible EU/On-Prem** (**Ollama**, **vLLM**, **Mistral EU**, **Azure OpenAI Frankfurt**), **Google Gemini**, **OpenAI**, or zero-key **Offline Grounded Synthesizer** | Supports zero-US-transfer DSGVO deployments on-prem or in EU VPCs without code changes. |
| **Multi-Source + Live URL Ingestion** | PDF (`pypdf`), Notion (Markdown/HTML/JSON), SQL/CSV/JSON dumps, and **SSRF-protected Web/Docs URL Connector** with 1-click re-sync | Normalizes heterogeneous company knowledge with metadata filters (`source_type`, `department`, `confidentiality`). |
| **Real-Time Streaming & Citations** | **Server-Sent Events (SSE)** token streaming (`/messages/stream`) + XSS-safe Markdown & interactive citation pills + paginated Chunk Inspector | Snappy production UX where users verify every sentence against the exact source passage in 1 click. |
| **DSGVO / GDPR & Observability** | Automatic PII redaction in audit telemetry (emails, IBANs, cards, phone numbers), **Art. 20 JSON Data Export**, `X-Request-ID` structured logging, and explicit fallback notices | Transparent governance and zero silent provider degradation. |
| **Automated Faithfulness & Eval Suite** | Real-time claim entailment + numeric/code verification + tenant-scoped **Golden QA Regression Suite** with downloadable **CSV / Markdown / JSON** benchmark reports | Proves answer groundedness, Context Recall@K, and latency quantitatively. |

---

## Architecture Flow

```text
[React + TypeScript Dashboard (White-Label Ready)]
        │  Bearer JWT + Auto Refresh + SSE Stream
        ▼
[FastAPI Backend + Request-ID + Security Headers + Rate Limiter + RBAC]
        │
        ├──► Ingestion Pipeline (PDF / Notion / SQL-CSV-JSON / SSRF-Safe Web URL + Re-Sync)
        │      └── Recursive Overlap Chunker ──► Embedder (EU OpenAI-Compat / Gemini / OpenAI / Local 384d)
        │                                                                      │
        ├──► Bilingual Hybrid Search Engine (EN + DE Unicode)                  ▼
        │      ├── BM25Okapi / SQLite FTS5 Lexical Index          [Vector Store Adapter]
        │      ├── Dense Vector Search (Metadata Filtered)         • Local SQLite (default)
        │      └── Weighted Reciprocal Rank Fusion (RRF)           • Pinecone (Namespaces)
        │                                                          • PostgreSQL / Supabase (pgvector + RLS)
        ├──► Grounded RAG Synthesizer + SSE Streaming
        │      ├── EU/On-Prem OpenAI-Compatible (Ollama / vLLM / Mistral EU)
        │      ├── Google Gemini / OpenAI / Offline Extractive Fallback
        │      └── Real-Time Faithfulness & Literal Verifier (Prompt-Injection Guarded)
        │
        └──► Golden QA Eval Suite (CSV/MD/JSON Export) + PII-Redacted Audit Log + DSGVO Art. 20 Export
```

---

## Pre-Seeded Demo Workspaces (Zero External Keys Required)

When `ENABLE_DEMO_MODE=true` (default for local/demo hosting), startup idempotently seeds **3 isolated enterprise tenants** (each with an `owner` and a read-only `viewer` account so you can verify both tenant isolation and RBAC `403` enforcement immediately):

1. **Acme FinTech Corp (`en`)** — Enterprise Payments & Treasury (12 docs: SOC2/PCI-DSS PDFs, `CB-409` failover runbook, EU SEPA postmortem, PostgreSQL contracts dump).
2. **Vanguard BioLabs (`en`)** — Clinical Genomics & Therapeutics (12 docs: `VB-774` clinical trial, `CAPA-418`, `SOP-LAB-309`, assay CSV, patent JSON).
3. **AlpenWerk Maschinenbau GmbH (`de`)** — German Mittelstand CNC Manufacturer (4 native German docs: *DSGVO-Datenschutzrichtlinie & AVV*, *Wartungshandbuch AW-500X & Störungscode AW-404*, *DACH Wartungsverträge CSV*, *ISO 9001 & 8D-Report* + German Golden QA suite).

---

## Quickstart

### 1. Start the FastAPI Backend
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8005
```
OpenAPI docs: `http://localhost:8005/docs` | Health & residency telemetry: `http://localhost:8005/api/health`.

### 2. Start the React Dashboard
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` and click any of the 3 workspaces (including **AlpenWerk Maschinenbau GmbH [DE]**) to test tenant isolation, SSE streaming, live URL ingestion, and Golden QA benchmarking.

### 3. Configuring EU / On-Prem or Cloud LLMs (`.env`)
Copy `.env.example` to `.env`:

- **Self-Hosted Ollama (Zero External Data Transfer / DSGVO On-Prem):**
  ```env
  LLM_PROVIDER=openai_compat
  OPENAI_COMPAT_BASE_URL=http://localhost:11434/v1
  OPENAI_COMPAT_CHAT_MODEL=mistral-nemo:12b
  OPENAI_COMPAT_EMBEDDING_MODEL=bge-m3
  ```
- **Mistral EU / Azure OpenAI Frankfurt (EU Sovereign API):**
  ```env
  LLM_PROVIDER=openai_compat
  OPENAI_COMPAT_BASE_URL=https://api.mistral.ai/v1
  OPENAI_COMPAT_API_KEY=your-mistral-key
  OPENAI_COMPAT_CHAT_MODEL=mistral-small-latest
  OPENAI_COMPAT_REGION_LABEL=EU Sovereign (Mistral Paris)
  ```
- **Google Gemini:** Set `GEMINI_API_KEY` (`gemini-2.5-flash` + `gemini-embedding-001` at 384d).
- **Private Production Client Deployment:** Set `ENVIRONMENT=production`, a 256-bit `JWT_SECRET_KEY`, and `ENABLE_DEMO_MODE=false`.

### 4. Docker Deployment (Standard, `pgvector`, and Local `ollama` Profiles)
```bash
cp .env.example .env

# Zero-config local stack (FastAPI + React/Nginx)
docker compose up --build

# With PostgreSQL + pgvector initialized from supabase/schema.sql
docker compose --profile pgvector up --build

# With local on-prem Ollama container for air-gapped / EU inference
docker compose --profile pgvector --profile ollama up --build
```

### 5. Cloud Deployment (Render + Vercel)
- **Backend (Render):** Deploy via [`render.yaml`](render.yaml) (auto-generated `JWT_SECRET_KEY`, `/api/health` check, zero keys required).
- **Frontend (Vercel):** Deploy `frontend/` with `VITE_API_BASE` pointing to your API URL. Optionally set `VITE_BRAND_NAME` and `VITE_BRAND_SUBTITLE` for white-labeled client PoCs.

---

## Running Tests & Linting

The automated suite (18 integration & unit tests) verifies JWT auth, strict cross-tenant isolation, German Unicode tokenization & retrieval, RBAC `403` enforcement, production secret validation, upload size caps (`413`), rate limiting (`429`), PII audit redaction, EU OpenAI-compatible routing, SSRF-protected URL ingestion/re-sync, SSE chat streaming, and CSV/Markdown/JSON eval exports:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

Frontend typecheck and production build:
```powershell
cd frontend
npm run build
```

---

## Architecture Decisions & Production Trade-offs

A deliberate engineering goal of AegisRAG is **zero-friction reproducibility** for demos and PoCs, paired with clear migration paths for high-scale production deployments:

1. **Default Local SQLite + FTS5 vs. Distributed Multi-Replica Storage:** SQLite + FTS5 enables sub-15ms hybrid search with zero external infrastructure. For multi-replica horizontal scaling, switch to PostgreSQL + `pgvector` (included via `--profile pgvector` and [`supabase/schema.sql`](supabase/schema.sql)) or Qdrant, and move lexical search from the local SQLite mirror to Postgres `tsvector`/BM25 or Qdrant sparse vectors.
2. **PostgreSQL RLS vs. Service-Role Keys:** [`supabase/schema.sql`](supabase/schema.sql) defines `tenant_isolation_policy` on `app.current_tenant_id`. Note that Supabase service-role credentials bypass Postgres RLS by design; production deployments requiring database-enforced RLS should connect via a restricted non-superuser application role calling `SET LOCAL app.current_tenant_id` per transaction.
3. **Deterministic Faithfulness Scoring vs. LLM-as-a-Judge:** The built-in faithfulness evaluator runs deterministically in <10ms with zero extra LLM token cost and excels at verifying inline citations and exact numbers/codes. For subjective tone or multi-hop reasoning audits on large enterprise rollouts, it can be paired with an offline LLM-as-a-judge pass in CI.
4. **Synchronous Ingestion vs. Background Task Queue:** File and URL ingestion runs inline (capped at 15 MB) so PoC demos return immediately. For high-volume enterprise connectors (SharePoint, Confluence, 500-page OCR PDFs), move `IngestionService.ingest_document` onto an async worker queue (Celery / Dramatiq / Temporal) with webhook status updates.
5. **In-Memory Rate Limiting:** The built-in sliding-window limiter protects single-instance deployments without requiring Redis; multi-instance deployments should back rate limiting and token revocation lists with Redis.
