# CargoMind – Agentic AI Logistics Operations Assistant

> **Independent Synthetic Prototype:** CargoMind is a full-stack Agentic AI portfolio prototype built on 100% synthetic logistics data (`is_synthetic = true`). All customers, shipments, carriers, SOPs, users, drafts, and audit trails are fictional demonstration records.

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-14-000000?logo=next.js&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-1C3C3C)
![Qdrant](https://img.shields.io/badge/Qdrant-Vector_DB-DC244C)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-14_Tools-6B46C1)

---

## Overview

**CargoMind** is an enterprise-grade Agentic AI operations platform for freight and supply chain teams. Rather than a single-prompt chatbot, it coordinates specialized AI agents, an **MCP tool server**, a **Qdrant semantic RAG pipeline**, **deterministic risk scoring**, **PostgreSQL-persisted multi-turn memory**, **server-side RBAC**, **human-in-the-loop (HITL) approvals**, and **Langfuse v5 OTEL observability**.

### Key Capabilities
- **LLM Supervisor & Minimal Routing:** Groq (`openai/gpt-oss-120b` with fallback chain `openai/gpt-oss-20b,llama-3.1-8b-instant`) dynamically selects only the minimal specialist agents needed per query (e.g., `['risk_agent']` for stale tracking, `['analytics_agent']` for carrier rates, or all 4 specialists for full delay investigations).
- **14-Tool MCP Server (`mcp_server/server.py`):** Exposes PostgreSQL queries, SOP-007 risk scoring, Qdrant semantic search, safe read-only SQL, and HITL-gated draft/task creation over both `stdio` and `sse` transports.
- **Semantic RAG with Citations:** Ingests 17 logistics SOPs & reference guides (`205` heading-aware chunks) into Qdrant using **`gemini-embedding-001` (`3072` dims, Cosine)** with metadata filtering, idempotent content hashing, and explicit lexical fallback.
- **Deterministic SOP-007 Risk Engine:** Computes transparent, non-probabilistic heuristic risk scores (`0–120`, `HIGH >= 60`, `MEDIUM 30–59`, `LOW < 30`) with exact rule attribution.
- **Persistent Multi-Turn Memory:** Stores conversations, messages, agent traces, and citations in PostgreSQL (`conversations` + `conversation_messages`) with a chat history sidebar and automatic follow-up pronoun resolution (`it`, `its`, `those`, `them`).
- **Human-in-the-Loop (HITL) & RBAC:** Action Agent creates real `PENDING_APPROVAL` drafts in PostgreSQL (zero auto-send) with inline **Approve / Reject** cards in the chat UI. Backend enforces `ANALYST`, `MANAGER`, `ADMIN`, and `AUDITOR` permissions with append-only `audit_logs`.
- **Grounding Critic / Verifier:** Validates cited SOP/REF IDs against retrieved chunks, heuristic risk disclaimers, and draft-only wording before streaming to the user.
- **Real-Time SSE Streaming & Rich Markdown UI:** Next.js 14 dashboard with Recharts analytics, live `status`/`token`/`done` SSE streaming, and formatted Markdown tables.
- **Full Observability:** Structured JSON logging + **Langfuse v5 OTEL** nested trace trees (root trace → `supervisor_plan` → `agent:*` with exact evidence payloads → `generation:groq:*` with token usage → `verifier_grounding`).

---

## Architecture

```mermaid
flowchart TB
    UI["Next.js 14 Dashboard & AI Assistant (SSE + Markdown)"]
    API["FastAPI Backend (/api/v1) + JWT RBAC + JSON Logs"]
    OBS["Langfuse v5 (OTEL Nested Spans & Token Usage)"]

    subgraph GRAPH["LangGraph Multi-Agent Orchestrator"]
        SUP["LLM Supervisor (Minimal Dynamic Routing)"]
        SHP["Shipment Agent"]
        RSK["Risk Agent (SOP-007 Heuristic)"]
        ANA["Analytics Agent (Safe Queries)"]
        RAG["RAG Agent (Qdrant + Citations)"]
        ACT["Action Agent (HITL Drafts/Tasks)"]
        SYN["Synthesizer (Groq LLM + Fallback)"]
        VER["Grounding Verifier"]
    end

    MCP["CargoMind MCP Server (14 Tools · stdio / SSE)"]
    PG[("PostgreSQL 16 (8 Dataset + 2 History Tables)")]
    QD[("Qdrant (17 SOP/REF Docs · 205 Gemini Vectors)")]

    UI -->|REST / SSE + JWT| API
    API --> OBS
    API --> SUP
    SUP --> SHP & RSK & ANA & RAG & ACT
    SHP & RSK & ANA & RAG & ACT --> SYN --> VER --> API
    SHP & RSK & ANA & ACT --> MCP
    MCP --> PG
    MCP --> QD
    RAG --> QD
```

---

## Verified Benchmarks & Test Results

| Check | Result |
|---|---|
| **Pytest Suite** (`tests/unit`, `tests/agent`, `tests/integration`) | **`18 / 18 PASS`** |
| **36-Question Live AI Benchmark** (`evaluation_questions.csv`) | **`36 / 36 PASS (100.0%)`** (`35` × `gpt-oss-120b`, `1` × `gpt-oss-20b` failover) |
| **Hero Risk Scores (SOP-007)** | `SHP-000123 = 105 (HIGH)`, `SHP-000204 = 105 (HIGH)`, `SHP-000317 = 95 (HIGH)`, `SHP-000688 = 55 (MEDIUM)`, `SHP-000442 = 45 (MEDIUM)`, `SHP-000512 = 0 (LOW)` |
| **Database Integrity** | All 8 dataset tables exact row counts, **`0` FK orphans** |
| **Qdrant Vector Store** | **`17 / 17` docs**, **`205` chunks**, **`3072` dims** (`gemini-embedding-001`), idempotent re-run skips `17 / 17` |
| **Security & Failure Checks** | `401` unauth/inactive/wrong password, `403` `ANALYST` & `AUDITOR` restricted actions, `404` missing shipment, `409` double-approval conflict, `422` malformed input |
| **Frontend Build & Typecheck** | Next.js 14 production build (`11` routes) & `tsc --noEmit` → **`0` errors** |

---

## Project Structure

```text
cargomind/
├── frontend/               # Next.js 14 (App Router), TypeScript, Tailwind CSS, Recharts, react-markdown
│   ├── app/                # dashboard, shipments (+[id]), assistant, analytics, tasks, approvals, settings
│   ├── components/         # AppShell layout, MarkdownRenderer
│   ├── services/api.ts     # Typed REST + SSE client with JWT auth
│   └── types/
├── backend/
│   └── app/
│       ├── main.py         # FastAPI entrypoint (/api/v1)
│       ├── config.py       # Pydantic BaseSettings + dotenv
│       ├── api/routes/     # health, auth, assistant (SSE + history), shipments, analytics, tasks, notifications, knowledge, evaluation
│       ├── core/           # security (JWT/RBAC), logging (JSON stdout), observability (Langfuse v5 OTEL), exceptions
│       └── middleware/     # Request ID + structured access logs
├── agents/
│   ├── graph/              # state, routing, supervisor (LLM + fallback), workflow (LangGraph + spans), verifier
│   ├── shipment_agent/     # Shipment, event timeline & customer portfolio lookups
│   ├── risk_agent/         # Exact SOP-007 heuristic + stale tracking scanner
│   ├── analytics_agent/    # Carrier, OTD, mode, task, draft & audit metrics
│   ├── rag_agent/          # Qdrant semantic retrieval + citations
│   ├── action_agent/       # HITL-gated DB draft/task creation
│   ├── prompts/            # Externalized Markdown prompts
│   └── tools/              # SQLAlchemy tools + read-only SQL validator
├── mcp_server/
│   └── server.py           # 14-tool MCPServer (stdio & SSE transports)
├── rag/
│   ├── loaders/            # rag_manifest.json parser + path traversal guard + MD/PDF loader
│   ├── chunking/           # Heading-aware Markdown chunker
│   ├── embeddings/         # Gemini, local fastembed, and OpenAI providers
│   ├── retrieval/          # Qdrant client + metadata filters + lexical fallback
│   ├── citations/          # Citation formatter & deduplicator
│   └── ingestion/run.py    # Idempotent CLI ingestion pipeline
├── database/
│   ├── connection.py       # SQLAlchemy 2.x pooling (PostgreSQL + SQLite test support)
│   ├── schema/models.py    # 8 dataset tables + 2 conversation history tables
│   ├── repositories/       # Domain repositories + ConversationRepository
│   ├── queries/analytics.py# Exact SOP-007 risk & analytical aggregations
│   └── init_db.py          # Schema init, seed, row-count & FK verification
├── shared/                 # Enums, constants, DTO schemas, SQL/path/UTC utilities
├── dataset/CargoMind_Sample_Dataset/
├── tests/                  # unit, agent, integration, and 36-question evaluation runner
├── docs/                   # architecture, api_design, agent_workflows, rag_design, security, setup_guide, phase4 report
├── docker-compose.yml
├── .env.example
└── Makefile
```

---

## Installation & Setup

### Prerequisites
- **Docker Desktop** (for PostgreSQL 16 and Qdrant)
- **Python 3.12+** (or 3.13)
- **Node.js 20+** and `npm`
- Free API keys:
  - **Groq API Key** (LLM chat & routing: `openai/gpt-oss-120b`)
  - **Google Gemini API Key** (Embeddings: `gemini-embedding-001`, 3072 dims)
  - **Langfuse Cloud Keys** *(optional, recommended for nested tracing)*

### 1. Clone & Configure Environment
```bash
git clone <your-repo-url>
cd cargomind
cp .env.example .env
```

Fill in `.env` (never commit `.env`):
```env
LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
GROQ_FALLBACK_MODELS=openai/gpt-oss-20b,llama-3.1-8b-instant

EMBEDDING_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_api_key
EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSION=3072

JWT_SECRET_KEY=generate_a_long_random_secret
DEMO_AUTH_PASSWORD=CargoMindDemo!2026

# Optional Langfuse v5 OTEL tracing
LANGFUSE_PUBLIC_KEY=your_langfuse_public_key
LANGFUSE_SECRET_KEY=your_langfuse_secret_key
LANGFUSE_HOST=https://us.cloud.langfuse.com
```

### 2. Start PostgreSQL & Qdrant (Docker)
```bash
docker compose up -d postgres qdrant
```

### 3. Install Backend Dependencies & Initialize Database
```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

pip install -r backend/requirements.txt
python -m database.init_db --reset --seed --verify
```

### 4. Ingest SOP & Reference Documents into Qdrant
```bash
python -m rag.ingestion.run
```
Expected output: `17` documents processed, `205` vectors stored (`0` failures). Re-running skips all `17` unchanged documents idempotently.

### 5. Run Backend & Frontend
**Terminal 1 — FastAPI Backend:**
```bash
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 — Next.js Frontend:**
```bash
cd frontend
npm install
npm run dev
```

Open:
- **Frontend Dashboard:** http://localhost:3000
- **API Docs (Swagger):** http://localhost:8000/api/v1/docs
- **Qdrant Dashboard:** http://localhost:6333/dashboard

*(Optional) Full Docker Compose startup:* `docker compose up --build -d`

### 6. Run the MCP Server (Optional Standalone Mode)
```bash
# stdio mode (for Cursor / Claude Desktop / Antigravity)
python -m mcp_server.server --transport stdio

# SSE HTTP server
python -m mcp_server.server --transport sse --host 127.0.0.1 --port 8001
```

---

## Authentication & Role-Based Access Control (RBAC)

CargoMind uses real **bcrypt-hashed password authentication** stored in PostgreSQL (`auth_credentials` table) with JWT bearer tokens and server-side RBAC enforcement. There is **no passwordless role-picker** on login.

### Default Admin Account
- **Username:** `admin`
- **Password:** `Admin@1234`
- **Role:** `ADMIN`

Sign in at **`http://localhost:3000/settings`**. Once signed in as **`admin`**, you can create any new user (`ANALYST`, `MANAGER`, `AUDITOR`, or `ADMIN`), assign their password, and activate/deactivate accounts.

### Role Permissions Matrix (Enforced in Both Backend API & UI)

| Capability / UI Feature | `ADMIN` | `MANAGER` | `ANALYST` | `AUDITOR` |
|---|:---:|:---:|:---:|:---:|
| Operations Dashboard, Shipments & Analytics | ✅ | ✅ | ✅ | ✅ |
| AI Logistics Assistant (SSE + Saved History) | ✅ | ✅ | ✅ | ✅ |
| Create / Update Operational Tasks | ✅ | ✅ | ✅ | ❌ |
| Create `PENDING_APPROVAL` Notification Drafts | ✅ | ✅ | ✅ | ❌ |
| Approve / Reject Notification Drafts (HITL) | ✅ | ✅ | ❌ (`403`) | ❌ (`403`) |
| View Audit Logs & Evaluation Results | ✅ | ✅ | ❌ (`403`) | ✅ |
| Trigger RAG Ingestion & Evaluations | ✅ | ❌ (`403`) | ❌ (`403`) | ❌ (`403`) |
| Create / Manage Users & Roles | ✅ | ❌ (`403`) | ❌ (`403`) | ❌ (`403`) |

> *Note:* Synthetic business records in the dataset (`operational_tasks`, `notification_drafts`, `audit_logs`) remain intact for referential integrity, while login access is strictly restricted to bcrypt-authenticated accounts in `auth_credentials`.

---

## Testing & Evaluation

```bash
# Unit, agent, and API integration tests (18 tests)
pytest -v

# Full 36-question live benchmark + grounding checks + Langfuse traces
python -m tests.evaluation.run_evaluation --database-url postgresql+psycopg://cargomind:cargomind_dev_password@localhost:5432/cargomind
```

---

## Screenshots

Add captured screenshots of your running UI to `docs/screenshots/` to showcase the live platform:
- `docs/screenshots/dashboard.png` — Operations Dashboard with KPIs, carrier delay chart, and SOP-007 risk distribution
- `docs/screenshots/assistant.png` — AI Logistics Assistant with SSE streaming, Markdown tables, grounding verifier badge, inline HITL Approve/Reject card, and saved PostgreSQL chat history sidebar
- `docs/screenshots/shipment-detail.png` — `SHP-000123` timeline and SOP-007 heuristic risk breakdown
- `docs/screenshots/langfuse-trace.png` — Nested Langfuse v5 trace tree (`supervisor_plan` → `agent:*` → `generation:groq:openai/gpt-oss-120b` → `verifier_grounding`)

---

## Documentation
- [System Architecture](docs/architecture.md)
- [API Design (`/api/v1`)](docs/api_design.md)
- [Agent Workflows](docs/agent_workflows.md)
- [RAG Pipeline Design](docs/rag_design.md)
- [Security & RBAC](docs/security.md)
- [Setup Guide](docs/setup_guide.md)
- [Phase 4 Live AI Evaluation Report](docs/phase4_live_evaluation_report.md)
