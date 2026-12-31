# CargoMind – Agentic AI Logistics Operations Assistant

> **Independent Synthetic Prototype:** CargoMind is a full-stack Agentic AI portfolio prototype built on 100% synthetic logistics data (`is_synthetic = true`). All customers, shipments, carriers, SOPs, drafts, and audit trails are fictional demonstration records.

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-14-000000?logo=next.js&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-1C3C3C)
![MCP](https://img.shields.io/badge/MCP-14_Tools-6B46C1)
![Qdrant](https://img.shields.io/badge/Qdrant-Vector_DB-DC244C)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)

---

## Overview

**CargoMind** is a modular, production-style Agentic AI platform for logistics operations teams. Rather than a single-prompt chatbot, it coordinates specialized AI agents through a **strictly decoupled MCP tool layer**, **Qdrant semantic RAG**, **deterministic risk scoring**, **input guardrails**, **persistent PostgreSQL multi-turn memory**, **defense-in-depth RBAC**, **human-in-the-loop (HITL) approvals**, and **Langfuse v5 OTEL observability**.

### Key Capabilities
- **Zero SQLAlchemy in `agents/`:** All 5 specialized agents call **`mcp_server`** tools exclusively (`mcp_server/db_tools.py` owns all SQLAlchemy access).
- **LLM Supervisor & Minimal Routing:** Centralized `infra/llm/` connector (Groq `openai/gpt-oss-120b` with automatic fallback chain `openai/gpt-oss-20b,llama-3.1-8b-instant`) dynamically selects only the minimal specialist agents needed per query.
- **Fast-Path Input Guardrails:** Handles `GREETING`, `OUT_OF_SCOPE`, and `GUARDRAIL_BLOCKED` (prompt injection / destructive SQL) immediately with **zero specialist-agent database, Qdrant, or LLM overhead** (`15/15` unit tests). *(Chat routes still persist conversation history in PostgreSQL.)*
- **14-Tool MCP Server (`mcp_server/server.py`):** Exposes PostgreSQL queries, SOP-007 risk scoring, Qdrant semantic search, safe read-only SQL, and HITL-gated draft/task creation over both `stdio` and `sse` transports.
- **Semantic RAG with Citations:** Ingests 17 SOPs & reference guides (`205` heading-aware chunks) into Qdrant using **`gemini-embedding-001` (`3072` dims, Cosine)** with metadata filters, idempotent SHA-256 skipping, and explicit lexical fallback.
- **Deterministic SOP-007 Risk Engine:** Transparent, non-probabilistic heuristic scoring (`0–120`, `HIGH >= 60`, `MEDIUM 30–59`, `LOW < 30`) with rule-by-rule evidence.
- **Persistent Multi-Turn Memory:** Stores conversations, messages, agent traces, citations, and Langfuse `trace_id`s in PostgreSQL (`conversations` + `conversation_messages`) with a saved history sidebar and singular/plural follow-up resolution (`it`, `its`, `those`, `them`).
- **Defense-in-Depth RBAC & HITL:** Real bcrypt-hashed credentials in PostgreSQL (`auth_credentials`), no dummy role-picker login, RBAC enforced across **REST APIs**, **`action_agent`**, **RAG template filtering** (restricted roles like `AUDITOR` never receive drafted emails even via retrieved SOP templates), and **UI controls**. Approvals show **Created date** and **Reviewer** metadata.
- **Grounding Critic / Verifier:** Validates cited SOP/REF IDs against retrieved chunks, heuristic risk disclaimers, and draft-only wording before streaming to the user.
- **Real-Time SSE Streaming & Rich Markdown UI:** Next.js 14 dashboard with Recharts analytics, live `status`/`token`/`done` SSE streaming, formatted Markdown tables, and inline Approve/Reject cards.
- **Full Observability:** Guaranteed stdout JSON logging (even under `uvicorn --reload`) + **Langfuse v5 OTEL** nested trace trees (`supervisor_plan` → `agent:*` with exact evidence → `generation:groq:*` with token counts → `verifier_grounding`).

---

## Architecture

```mermaid
flowchart TB
    UI["Next.js 14 Dashboard and AI Assistant (SSE + Markdown)"]
    API["FastAPI Backend (/api/v1) + JWT RBAC + JSON Logs"]
    OBS["Langfuse v5 (OTEL Nested Spans and Token Usage)"]
    LLM["infra/llm Connector (Groq Primary + Fallback Chain)"]

    subgraph GRAPH["LangGraph Multi-Agent Orchestrator (Zero SQLAlchemy)"]
        GRD["Input Guardrails (Greeting / Out-of-Scope / Safety)"]
        SUP["LLM Supervisor (Minimal Dynamic Routing)"]
        SHP["Shipment Agent"]
        RSK["Risk Agent (SOP-007 Heuristic)"]
        ANA["Analytics Agent (Safe Queries)"]
        RAG["RAG Agent (Qdrant + Citations)"]
        ACT["Action Agent (RBAC + HITL Drafts)"]
        SYN["Synthesizer (Template Strip + Grounded Format)"]
        VER["Grounding Verifier"]
    end

    MCP["CargoMind MCP Server (14 Tools - stdio / SSE)"]
    DBT["mcp_server/db_tools.py (SQLAlchemy 2.x)"]
    PG[("PostgreSQL 16 (8 Dataset + 3 App Tables)")]
    QD[("Qdrant (17 SOP/REF Docs - 205 Gemini Vectors)")]

    UI -->|REST / SSE + JWT| API
    API --> OBS
    API --> GRD
    GRD --> SUP
    SUP --> LLM
    SUP --> SHP
    SUP --> RSK
    SUP --> ANA
    SUP --> RAG
    SUP --> ACT
    SHP --> SYN
    RSK --> SYN
    ANA --> SYN
    RAG --> SYN
    ACT --> SYN
    SYN --> LLM
    SYN --> VER
    VER --> API
    SHP --> MCP
    RSK --> MCP
    ANA --> MCP
    ACT --> MCP
    MCP --> DBT
    DBT --> PG
    MCP --> QD
    RAG --> QD
```

---

## Verified Benchmarks & Quality Checks

| Check | Result |
|---|---|
| **Automated Tests** (`test_core.py`, `test_guardrails.py`, `test_agents.py`, `test_api.py`) | **`33 / 33 PASS`** (`10` core + `15` guardrails + `4` agent + `4` integration) |
| **36-Question Live AI Benchmark** (`evaluation_questions.csv`) | **`36 / 36 PASS (100.0%)`** (`35` × `gpt-oss-120b`, `1` × `gpt-oss-20b` failover) |
| **Hero Risk Scores (SOP-007)** | `SHP-000123 = 105 (HIGH)`, `SHP-000204 = 105 (HIGH)`, `SHP-000317 = 95 (HIGH)`, `SHP-000688 = 55 (MEDIUM)`, `SHP-000442 = 45 (MEDIUM)`, `SHP-000512 = 0 (LOW)` |
| **Minimal Supervisor Routing** | `5 / 5` exact (`risk_agent`, `analytics_agent`, `shipment_agent`, `rag_agent`, or full 4-agent chain) |
| **AUDITOR Draft Protection (Live HTTP)** | `HTTP_AUDITOR_DENIED: True`, `HTTP_DRAFTS_CREATED: 0`, `HTTP_EMAIL_LEAKED: False` |
| **Database Integrity** | All 8 dataset tables exact row counts, **`0` FK orphans** (+ `conversations`, `conversation_messages`, `auth_credentials`) |
| **Qdrant Vector Store** | **`17 / 17` docs**, **`205` chunks**, **`3072` dims** (`gemini-embedding-001`), idempotent skip `17 / 17` |
| **Zero SQLAlchemy in `agents/`** | Verified via import scan across all files in `agents/` |
| **Frontend Build & Typecheck** | Next.js 14 production build (`11` routes) & `tsc --noEmit` → **`0` errors** |
| **Docker Compose Config** | `docker compose config --quiet` → **Valid** |

---

## Project Structure

```text
cargomind/
├── frontend/                   # Next.js 14 (App Router), TypeScript, Tailwind, Recharts, react-markdown
│   ├── app/                    # dashboard, shipments (+[id]), assistant, analytics, tasks, approvals, settings
│   ├── components/             # AppShell (role-filtered nav), MarkdownRenderer
│   ├── services/api.ts         # Typed REST + SSE client with JWT session
│   └── types/
├── backend/
│   └── app/
│       ├── main.py             # FastAPI entrypoint (/api/v1) + startup banner log
│       ├── config.py           # Pydantic BaseSettings + dotenv
│       ├── api/routes/         # health, auth (bcrypt + CRUD), assistant (SSE + history), shipments, analytics, tasks, notifications, knowledge, evaluation
│       ├── core/               # security (JWT/RBAC), logging (stdout JSON), observability (Langfuse v5 OTEL), exceptions
│       └── middleware/         # Request ID + structured access logs
├── agents/                     # ZERO SQLAlchemy imports (calls mcp_server exclusively)
│   ├── graph/                  # state, routing, guardrails, supervisor, verifier, workflow
│   ├── shipment_agent/agent.py # Shipment, event timeline & customer lookups
│   ├── risk_agent/agent.py     # SOP-007 heuristic + stale tracking scanner
│   ├── analytics_agent/agent.py# Carrier, OTD, mode, task, draft & audit metrics
│   ├── rag_agent/agent.py      # Qdrant semantic retrieval + citations
│   ├── action_agent/agent.py   # RBAC-enforced HITL draft/task creation
│   ├── prompts/                # Externalized Markdown prompts
│   └── tools/                  # Pure MCP tool wrappers
├── mcp_server/
│   ├── server.py               # 14-tool MCPServer (stdio & SSE transports)
│   └── db_tools.py             # SQLAlchemy-backed DB helpers owned exclusively by MCP
├── rag/
│   ├── loaders/loader.py       # rag_manifest.json parser + path traversal guard + MD/PDF loader
│   ├── chunking/chunker.py     # Heading-aware Markdown chunker
│   ├── embeddings/service.py   # Gemini (3072d), local fastembed, and OpenAI providers
│   ├── retrieval/retriever.py  # Qdrant cosine search + metadata filters + lexical fallback
│   ├── citations/formatter.py  # Citation formatter & deduplicator
│   ├── ingestion/run.py        # Idempotent CLI ingestion pipeline
│   └── evaluation/rag_eval.py  # Standalone RAG retrieval hit-rate evaluator
├── infra/
│   ├── llm/client.py           # Centralized LLMConnector (Groq + OpenAI + fallback chain)
│   ├── docker/                 # Production multi-stage backend.Dockerfile & frontend.Dockerfile
│   └── scripts/                # init_all.ps1 & init_all.sh bootstrap scripts
├── database/
│   ├── connection.py           # SQLAlchemy 2.x pooling (PostgreSQL + SQLite test support)
│   ├── schema/models.py        # 8 dataset tables + conversations, conversation_messages, auth_credentials
│   ├── repositories/           # Domain & Conversation repositories
│   ├── queries/analytics.py    # Exact SOP-007 risk & analytical aggregations
│   └── init_db.py              # Schema init, seed, row-count & FK verification
├── shared/
│   ├── constants/constants.py  # Snapshot UTC, SOP-007 weights, ROLE_PERMISSIONS, SQL blocklist
│   ├── enums/enums.py          # Domain enums matching schema.sql
│   ├── schemas/dtos.py         # Shared Pydantic DTOs
│   └── utilities/helpers.py    # UTC helpers, safe_resolve_path, validate_readonly_sql
├── dataset/CargoMind_Sample_Dataset/
├── tests/                      # unit (core + guardrails), agent, integration, 36-question evaluation runner
├── docs/                       # architecture, api_design, agent_workflows, rag_design, security, setup_guide, phase4 report
├── docker-compose.yml
├── .dockerignore
├── .env.example
└── Makefile
```

---

## Installation & Setup (Docker Only)

### Prerequisites
- **Docker Desktop** (with Docker Compose v2)
- API keys:
  - **Groq API Key** (LLM chat & routing: `openai/gpt-oss-120b`)
  - **Google Gemini API Key** (Embeddings: `gemini-embedding-001`, 3072 dims)
  - **Langfuse Cloud Keys** *(optional, for nested OTEL trace trees)*

### 1. Clone, Place Dataset & Configure Environment
```bash
git clone <your-repo-url>
cd cargomind
# Ensure the sample dataset is extracted to dataset/CargoMind_Sample_Dataset/
# (required by the backend Docker image build).
cp .env.example .env
```

Edit `.env` and fill in your keys (never commit `.env`):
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

# Optional Langfuse v5 OTEL tracing
LANGFUSE_PUBLIC_KEY=your_langfuse_public_key
LANGFUSE_SECRET_KEY=your_langfuse_secret_key
LANGFUSE_HOST=https://us.cloud.langfuse.com
```

### 2. Build & Start All Services
```bash
docker compose up --build -d
```

This builds and starts all 4 containers using the production multi-stage Dockerfiles in `infra/docker/`:
- `cargomind-postgres` (PostgreSQL 16)
- `cargomind-qdrant` (Qdrant `v1.12.1`)
- `cargomind-backend` (FastAPI on port `8000`)
- `cargomind-frontend` (Next.js 14 production server on port `3000`)

### 3. Initialize Database & Seed Sample Data
```bash
docker compose exec backend python -m database.init_db --reset --seed --verify
```

### 4. Ingest SOP & Reference Documents into Qdrant
```bash
docker compose exec backend python -m rag.ingestion.run
```
Expected: `17` documents processed, `205` vectors stored (`0` failures). Re-running skips all `17` unchanged documents idempotently.

### 5. Open the Application
- **Frontend Dashboard:** http://localhost:3000
- **API Docs (Swagger):** http://localhost:8000/api/v1/docs
- **Backend Health:** http://localhost:8000/api/v1/health/ready
- **Qdrant Dashboard:** http://localhost:6333/dashboard

### 6. Useful Docker Commands
```bash
# View live logs
docker compose logs -f backend

# Run tests inside backend container (includes tests/ and pytest.ini)
docker compose exec backend pytest -v

# Run standalone MCP server (SSE mode) — publish port 8001 so host clients can connect
docker compose run --rm -p 8001:8001 backend python -m mcp_server.server --transport sse --host 0.0.0.0 --port 8001

# Stop all services
docker compose down
```

---

## Authentication & Role-Based Access Control (RBAC)

CargoMind uses real **bcrypt-hashed password authentication** stored in PostgreSQL (`auth_credentials`) with JWT bearer tokens and defense-in-depth RBAC across **REST APIs**, **Agents**, **RAG prompt filtering**, and the **UI**.

### Default Admin Account
- **Username:** `admin`
- **Password:** `Admin@1234`
- **Role:** `ADMIN`

Sign in at **`http://localhost:3000/settings`**. Once signed in as **`admin`**, you can create any new user (`ANALYST`, `MANAGER`, `AUDITOR`, or `ADMIN`), set their password, and activate/deactivate accounts.

### Role Permissions Matrix

| Capability / UI Feature | `ADMIN` | `MANAGER` | `ANALYST` | `AUDITOR` |
|---|:---:|:---:|:---:|:---:|
| Operations Dashboard, Shipments & Analytics | ✅ | ✅ | ✅ | ✅ |
| AI Logistics Assistant (SSE + Saved History) | ✅ | ✅ | ✅ | ✅ |
| Create / Update Operational Tasks | ✅ | ✅ | ✅ | ❌ (`403`) |
| Create `PENDING_APPROVAL` Drafts (API & Chat) | ✅ | ✅ | ✅ | ❌ (Blocked) |
| Approve / Reject Notification Drafts (HITL) | ✅ | ✅ | ❌ (`403`) | ❌ (`403`) |
| View Audit Logs & Evaluation Results | ✅ | ✅ | ❌ (`403`) | ✅ |
| Trigger RAG Ingestion & Evaluations | ✅ | ❌ (`403`) | ❌ (`403`) | ❌ (`403`) |
| Create / Manage Users & Roles | ✅ | ❌ (`403`) | ❌ (`403`) | ❌ (`403`) |

---

## Testing & Evaluation

Run tests and the 36-question benchmark directly inside the running `backend` container (all dependencies, `tests/`, and `pytest.ini` are pre-installed):

```bash
# Unit (core + guardrails), agent, and API integration tests
docker compose exec backend pytest -v

# Full 36-question live benchmark + grounding checks + Langfuse traces
docker compose exec backend python -m tests.evaluation.run_evaluation
```

---

## Screenshots

### Operations Dashboard
![CargoMind Operations Dashboard](docs/screenshots/dashboard.png)

### Analytics & SLA Performance
![CargoMind Analytics & SLA Performance](docs/screenshots/analytics.png)

### AI Logistics Assistant (Live Chat, Rendered Markdown, Saved PostgreSQL History)
![CargoMind AI Logistics Assistant Live Chat](docs/screenshots/assistant-chat.png)

### Shipment Detail & SOP-007 Heuristic Risk Breakdown (`SHP-000123`)
![CargoMind Shipment Detail](docs/screenshots/shipment-detail.png)

### Human-in-the-Loop Approvals (`PENDING_APPROVAL` Drafts with Created Date)
![CargoMind Human-in-the-Loop Approvals](docs/screenshots/approvals.png)

### Authentication, ADMIN User Management & RBAC Matrix
![CargoMind Authentication & Role Management](docs/screenshots/settings.png)

*(Optional)* Add a Langfuse v5 nested trace screenshot at `docs/screenshots/langfuse-trace.png` from your Langfuse Cloud dashboard (`supervisor_plan` → `agent:*` → `generation:groq:openai/gpt-oss-120b` → `verifier_grounding`).

---

## Documentation
- [System Architecture](docs/architecture.md)
- [API Design (`/api/v1`)](docs/api_design.md)
- [Agent Workflows](docs/agent_workflows.md)
- [RAG Pipeline Design](docs/rag_design.md)
- [Security & RBAC](docs/security.md)
- [Setup Guide](docs/setup_guide.md)
- [Phase 4 Live AI Evaluation Report](docs/phase4_live_evaluation_report.md)
