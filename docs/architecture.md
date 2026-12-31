# CargoMind – System Architecture

> **Independent Synthetic Prototype Notice:** CargoMind is a demonstration prototype powered exclusively by synthetic logistics data (`is_synthetic = true`). It is not connected to Damco or any live enterprise carrier, customs, or ERP system.

## 1. High-Level Architecture

```mermaid
flowchart TB
    UI["Next.js Frontend (TypeScript + Tailwind + Recharts)"]
    API["FastAPI Backend (/api/v1)"]
    AUTH["Auth & RBAC Middleware (JWT + Roles)"]
    OBS["Observability (Langfuse + OpenTelemetry + JSON Logs)"]

    subgraph AGENTS["LangGraph Multi-Agent Orchestrator"]
        SUP["Supervisor Agent (Intent + Routing + Synthesis)"]
        SHP["Shipment Intelligence Agent"]
        RSK["Risk Analysis Agent (SOP-007 Heuristic)"]
        ANA["Analytics Agent (Safe Templates + Read-Only SQL)"]
        RAG["RAG Knowledge Agent (Qdrant + Citations)"]
        ACT["Action Agent (HITL Drafts & Task Proposals)"]
    end

    PG[("PostgreSQL 16 (8 Tables)")]
    QD[("Qdrant Vector DB (17 SOP/REF Docs)")]

    UI -->|REST / JSON + JWT| API
    API --> AUTH
    API --> OBS
    API --> SUP
    SUP --> SHP
    SUP --> RSK
    SUP --> ANA
    SUP --> RAG
    SUP --> ACT
    SHP --> PG
    RSK --> PG
    ANA --> PG
    ACT --> PG
    RAG --> QD
```

## 2. Source of Truth: Existing Dataset

All database schemas, operational rows, policy documents, and evaluation questions originate directly from `dataset/CargoMind_Sample_Dataset/`:

- **Snapshot Timestamp (UTC):** `2026-12-30T12:00:00Z`
- **8 Structured Tables:** `users`, `customers`, `shipments`, `shipment_events`, `operational_tasks`, `notification_drafts`, `audit_logs`, `evaluation_questions`
- **Knowledge Corpus:** 10 SOPs/Policies (`SOP-001`..`SOP-010`) + 7 Reference Guides (`REF-001`..`REF-007`) in Markdown (preferred for ingestion) and PDF, indexed by `rag_manifest.json`
- **Evaluation Suite:** `data/evaluation_questions.csv` (36 prompts across 7 categories)
- **Risk Reference:** `risk_scoring_reference.md` (5-factor additive heuristic, max raw score 120, `HIGH >= 60`, `MEDIUM 30-59`, `LOW < 30`)

## 3. Monorepo Separation of Concerns

| Layer | Path | Responsibility |
|---|---|---|
| Shared | `shared/` | Enums, constants, risk weights, RBAC matrix, DTOs, UTC & path utilities |
| Database | `database/` | SQLAlchemy 2.x connection pooling, exact ORM models, repositories, parameterized analytical queries, DB initializer |
| RAG | `rag/` | Manifest loading, path validation, Markdown heading chunker, real embedding provider, Qdrant upsert/search, citations |
| Agents | `agents/` | Typed LangGraph state, supervisor, conditional routing, 5 specialist agents, externalized prompt templates, memory |
| Backend | `backend/app/` | Thin FastAPI routes, Pydantic schemas, auth/RBAC, services, middleware, observability |
| Frontend | `frontend/` | Next.js App Router enterprise operations dashboard & conversational AI assistant |
| Tests | `tests/` | Unit, integration, agent, and benchmark evaluation runner |

## 4. Key Architectural Principles

1. **No fake data or fake citations:** Every fact is grounded in PostgreSQL or Qdrant chunks derived from `rag_manifest.json`.
2. **Deterministic risk scoring:** Exact `SOP-007` additive heuristic, always labeled non-probabilistic.
3. **Human-in-the-Loop (HITL) enforcement:** Notification drafts are strictly `PENDING_APPROVAL` until a `MANAGER` or `ADMIN` explicitly approves/rejects on the backend.
4. **Defense-in-depth SQL safety:** Predefined parameterized query templates first; AST/token-level mutation blocking, single-statement check, `LIMIT`, and timeout on any read-only dynamic SQL.
5. **Graceful degradation:** Runs cleanly without Langfuse/OTEL keys; explicitly flags deterministic fallback mode when `OPENAI_API_KEY` is absent.
