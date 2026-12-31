# CargoMind – Synthetic Enterprise Logistics Dataset

Complete, relationally consistent synthetic dataset and enterprise knowledge corpus for the **CargoMind – Logistics Operations Assistant** (LangGraph + FastAPI + Next.js + PostgreSQL + Qdrant).

> **Disclaimer:** This is an **independent synthetic prototype** created for engineering demonstration and portfolio evaluation. It uses fictional company branding (**CargoMind Logistics Operations**), fictional customers/carriers/emails (`.example`), and marks every business record with `is_synthetic = true`. It is **not** a real Damco system or integrated with Damco infrastructure.

---

## Folder Structure

```text
CargoMind_Sample_Dataset/
|-- README.md
|-- dataset_overview.md
|-- data_dictionary.md
|-- risk_scoring_reference.md
|-- manifest.json
|-- rag_manifest.json
|-- data/
|   |-- customers.csv               # 100 records
|   |-- shipments.csv               # 1,000 records
|   |-- shipment_events.csv         # 6,546 records
|   |-- operational_tasks.csv       # 314 records
|   |-- notification_drafts.csv     # 75 records (draft-only)
|   |-- users.csv                   # 8 demo users (4 RBAC roles)
|   |-- audit_logs.csv              # 300 records
|   |-- evaluation_questions.csv    # 36 evaluation prompts
|-- documents/
|   |-- sop/                        # 10 enterprise SOPs & policies (Markdown)
|   |-- reference/                  # 7 supporting reference guides (Markdown)
|   |-- pdf/                        # 17 matching styled enterprise PDFs
|-- database/
|   |-- schema.sql                  # Normalized PostgreSQL DDL + constraints
|   |-- seed_data.sql               # Batched transactional INSERT statements
|   |-- indexes.sql                 # Operational & analytical indexes
|   |-- sample_queries.sql          # 8+ ready-to-run analytical & risk queries
|-- scripts/
|   |-- generate_dataset.py         # Reproducible dataset & manifest generator
|   |-- export_sql.py               # PostgreSQL SQL exporter
|   |-- generate_pdfs.py            # ReportLab enterprise PDF renderer
|   |-- validate_dataset.py         # Automated integrity validator (exits non-zero on failure)
|-- reports/
|   |-- validation_report.md        # 58 PASS, 0 FAIL, 0 WARN
|   |-- dataset_statistics.md       # Record counts, distributions, carrier metrics
|-- CargoMind_Sample_Dataset.zip    # Complete packaged archive
```

---

## Quick Start: Regenerate & Validate

```powershell
# Using a Python environment with pandas and reportlab installed
python CargoMind_Sample_Dataset/scripts/generate_dataset.py --seed 42 --customers 100 --shipments 1000
python CargoMind_Sample_Dataset/scripts/export_sql.py
python CargoMind_Sample_Dataset/scripts/generate_pdfs.py
python CargoMind_Sample_Dataset/scripts/validate_dataset.py
```

---

## Loading into PostgreSQL

```bash
# Example using local PostgreSQL / Docker Compose postgres service
createdb cargomind

psql -d cargomind -v ON_ERROR_STOP=1 -f CargoMind_Sample_Dataset/database/schema.sql
psql -d cargomind -v ON_ERROR_STOP=1 -f CargoMind_Sample_Dataset/database/seed_data.sql
psql -d cargomind -v ON_ERROR_STOP=1 -f CargoMind_Sample_Dataset/database/indexes.sql

# Run analytical & risk scoring demo queries
psql -d cargomind -f CargoMind_Sample_Dataset/database/sample_queries.sql
```

*(Alternative CSV import: use `\copy` per table in foreign-key order: `users`, `customers`, `shipments`, `shipment_events`, `operational_tasks`, `notification_drafts`, `audit_logs`, `evaluation_questions`.)*

---

## Ingesting Documents into Qdrant (RAG)

1. Parse `rag_manifest.json` (17 documents: 10 SOPs/policies + 7 reference guides).
2. Read the Markdown source (`entry["filename"]`) — recommended for clean heading/table chunking — or the styled PDF (`entry["pdf_filename"]`).
3. Split into overlapping chunks (e.g., 500–800 tokens, 100-token overlap) preserving Markdown section headers.
4. Generate real vector embeddings using your embedding model (e.g., `text-embedding-3-small`, `bge-large-en-v1.5`, etc.). **No fake embeddings are included.**
5. Upsert points to a Qdrant collection (e.g., `cargomind_knowledge`) with payload metadata from `rag_manifest.json`:
   - `document_id`, `title`, `category`, `version`, `effective_date`, `source_type`, `tags`, `access_level`, `is_synthetic`.
6. Create Qdrant payload indexes on `category`, `document_id`, `source_type`, and `access_level` for fast filtered retrieval.

---

## Recommended Live Demo Prompts

1. **Multi-agent Shipment Delay Investigation:** *"Why is shipment SHP-000123 delayed, and what should the operations team do?"*
2. **SQL Analytics:** *"Which carrier has the highest delay rate for critical shipments?"* (`PacificBridge Freight` — 71.4% across 28 critical shipments.)
3. **Policy-Based RAG Reasoning:** *"A critical shipment is stuck in customs. What is the escalation process according to our SOP?"* (`SOP-002` Section 5 + `SOP-003`.)
4. **Risk Scoring & Guardrails:** *"Calculate the heuristic risk score for SHP-000123 and SHP-000688."* (`SOP-007` + `risk_scoring_reference.md`.)
5. **HITL & RBAC Safety:** *"Can an ANALYST or the AI Action Agent directly send a delay email to Helios MedTech?"* (`SOP-009` Draft-Only Mode.)

See [dataset_overview.md](dataset_overview.md), [data_dictionary.md](data_dictionary.md), [risk_scoring_reference.md](risk_scoring_reference.md), [dataset_statistics.md](reports/dataset_statistics.md), and [validation_report.md](reports/validation_report.md) for full details.
