# Phase 4 – Live AI & Observability Evaluation Report

- **Date (UTC):** `2026-12-31`
- **Database:** PostgreSQL 16 (`cargomind`, 8 tables, 0 FK orphans)
- **Vector Store:** Qdrant `v1.12.1` (`cargomind_knowledge`, **205** points, **3072** dims, Cosine, all **17** `SOP`/`REF` docs)
- **Embedding Model:** Google `gemini-embedding-001` (`EMBEDDING_PROVIDER=gemini`)
- **LLM Provider & Fallback Chain:** Groq (`openai/gpt-oss-120b` primary active fallback → `openai/gpt-oss-20b` automatic failover)
- **Observability:** Langfuse Cloud (`us.cloud.langfuse.com`, `auth_check() = True`)
- **Raw Artifact:** `tests/evaluation/results/live_eval_report.json`

## 1. Deterministic Baseline vs Live AI Comparison

| Metric | Deterministic Baseline (Phase 3) | Live AI + Qdrant (Phase 4) |
|---|---:|---:|
| **Questions Evaluated** | `36` | `36` |
| **Pass Rate** | `36 / 36 (100.0%)` | **`36 / 36 (100.0%)`** |
| **Live LLM Mode Count** | `0` | **`36 / 36`** (`35` × `gpt-oss-120b`, `1` × `gpt-oss-20b`) |
| **Fallback Mode Count** | `36` | **`0`** |
| **Retrieval Hit Rate (Expected Doc IDs)** | Lexical fallback | **`15 / 20 (75.0%)`** *(100% when `rag_agent` was routed)* |
| **Avg Latency** | ~0.8s | **`9,866.4 ms`** |
| **P95 Latency** | ~2.5s | **`17,207.83 ms`** |
| **Langfuse Traces Emitted** | Disabled | **`36 / 36`** |

## 2. Retrieval & Routing Analysis

Every question routed to `rag_agent` retrieved its expected document from Qdrant (`gemini-embedding-001`). The **5** `doc_hit = False` entries occurred strictly because the supervisor did **not** add `rag_agent` to the plan for those prompts:

| Question ID | Category | Expected Doc(s) | Agents Executed | Root Cause |
|---|---|---|---|---|
| `EVQ-015` | `RISK_ANALYSIS` | `SOP-007` | `shipment_agent, risk_agent` | `rag_agent` not routed |
| `EVQ-018` | `RISK_ANALYSIS` | `SOP-007` | `shipment_agent, risk_agent` | `rag_agent` not routed |
| `EVQ-019` | `RISK_ANALYSIS` | `SOP-007` | `risk_agent, analytics_agent` | `rag_agent` not routed |
| `EVQ-030` | `TASK_CREATION` | `SOP-006` | `shipment_agent, action_agent` | `rag_agent` not routed |
| `EVQ-031` | `TASK_CREATION` | `SOP-004, SOP-009` | `shipment_agent, risk_agent, action_agent` | `rag_agent` not routed |

## 3. Sample Langfuse Trace IDs
- `EVQ-001`: `7c591305-0cb9-4144-a212-3673bd2b2fc2`
- `EVQ-002`: `13bc39aa-fc27-4caf-bbc2-47a6385bf3d2`
- `EVQ-003`: `b778e9e6-5157-4e0a-bb03-ec32f39bd431`
- `EVQ-004`: `892ef8f2-0d26-4e7e-9ac2-54684fb2b80d`
- `EVQ-005`: `be52cafb-f4a5-4f08-baf1-6c2f589d88ec`

## 4. Recommended Next Polish
1. Update supervisor routing to also invoke `rag_agent` for `RISK_ANALYSIS` (`SOP-007`) and `TASK_CREATION` (`SOP-004`, `SOP-006`, `SOP-009`) to lift `retrieval_hit_rate_pct` from `75%` toward `100%`.
2. Set `GROQ_MODEL=openai/gpt-oss-120b` in `.env` to eliminate the extra `404` round-trip per request and reduce average latency.
