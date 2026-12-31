# CargoMind Dataset Overview

> **Independent Synthetic Prototype:** This dataset is created exclusively for the **CargoMind – Logistics Operations Assistant** demonstration. All customers, carriers, tracking references, users, policies, and audit trails are fictional, and every business record carries `is_synthetic = true`. It is **not** connected to Damco or any real enterprise system.

## 1. Dataset Structure

CargoMind combines **structured operational datasets** (PostgreSQL-ready CSVs and SQL scripts) with **unstructured logistics knowledge documents** (10 SOPs/policies + 7 reference guides in both Markdown and formatted PDF formats) so the application can demonstrate SQL Analytics, Multi-Agent Orchestration, RAG with citations, heuristic Risk Analysis, RBAC, and Human-in-the-Loop approvals together.

- **Reference Snapshot Timestamp (UTC):** `2026-12-30T12:00:00Z`
- **Generation Random Seed:** `42` (fully reproducible via `scripts/generate_dataset.py`)
- **Validation Result:** `58 PASS, 0 FAIL, 0 WARN` (see [validation_report.md](reports/validation_report.md))

## 2. Record Counts

| Dataset | File | Records | Purpose |
|---|---|---:|---|
| Customers | `data/customers.csv` | 100 | Profiles, industry, tier (`STANDARD`/`PRIORITY`/`CRITICAL`), SLA |
| Shipments | `data/shipments.csv` | 1,000 | Lanes, modes, carriers, value, ETA, promised delivery, status |
| Shipment Events | `data/shipment_events.csv` | 6,546 | Chronological tracking timelines & exception events |
| Operational Tasks | `data/operational_tasks.csv` | 314 | Follow-up work items linked to disrupted/at-risk shipments |
| Notification Drafts | `data/notification_drafts.csv` | 75 | Draft-only customer communications (`PENDING_APPROVAL`/`APPROVED`/`REJECTED`) |
| Users | `data/users.csv` | 8 | Demo users covering `ANALYST`, `MANAGER`, `ADMIN`, `AUDITOR` |
| Audit Logs | `data/audit_logs.csv` | 300 | User actions, approvals, policy queries, `ACCESS_DENIED` events |
| Evaluation Questions | `data/evaluation_questions.csv` | 36 | Multi-category benchmark suite for testing agents |
| RAG Knowledge Docs | `documents/sop/`, `documents/reference/`, `documents/pdf/` | 17 pairs | 10 SOPs/Policies + 7 Reference Guides (MD + PDF) |

## 3. Flagship Business Scenarios Covered

| Scenario | Entity ID | Key Signals | Demo Question |
|---|---|---|---|
| **Critical ocean delay (port congestion)** | `SHP-000123` (`CUST-001`) | `PORT_CONGESTION`, `DELAY_REPORTED`, past promised, `CRITICAL` tier, risk score **105 (`HIGH`)** | *"Why is shipment SHP-000123 delayed, and what should the operations team do?"* |
| **Ocean customs hold (missing docs)** | `SHP-000204` (`CUST-002`) | `DOCUMENTATION_REQUIRED`, `CUSTOMS_HOLD`, missing Certificate of Origin & HS mismatch | *"A critical shipment is stuck in customs. What is the escalation process according to our SOP?"* |
| **Air weather-related delay** | `SHP-000317` (`CUST-003`) | `WEATHER_DELAY` at Chicago O'Hare, cold-chain preserved at 4.2°C | *"What caused the delay on air shipment SHP-000317?"* |
| **Stale tracking updates (>96h)** | `SHP-000442` (`CUST-004`) | Last event >100h prior to snapshot on Trans-Pacific lane | *"Which active shipments have stale tracking updates older than 48 hours?"* |
| **Clean delivered timeline** | `SHP-000512` (`CUST-005`) | Complete 8-step lifecycle ending in `DELIVERED` 6h early | *"Show the full tracking timeline for shipment SHP-000512."* |
| **At-risk critical SLA (not breached yet)** | `SHP-000688` (`CUST-001`) | `current_eta > promised_delivery_at`, missed feeder flight, risk score **55 (`MEDIUM`)** | *"Identify critical shipments not yet past promised delivery that are at risk."* |
| **Delivery exception (partial refusal)** | `SHP-000731` (`CUST-006`) | `DELIVERY_EXCEPTION`, 2/6 pallets refused, `actual_delivery_at` NULL | *"What happened during the delivery attempt for shipment SHP-000731?"* |
| **Multi-issue critical customer portfolio** | `CUST-001` (`Helios MedTech Systems`) | Multiple active shipments, delays, tasks, and pending draft | *"List all active shipments and open issues for Helios MedTech Systems."* |
| **Clear critical-tier carrier delay leader** | `PacificBridge Freight` | **71.4%** delay/breach rate across 28 critical shipments | *"Which carrier has the highest delay rate for critical shipments?"* |

## 4. Synthetic Data Assumptions

- All timestamps are standardized in **UTC ISO-8601** (`YYYY-MM-DDTHH:MM:SSZ`) anchored to `2026-12-30T12:00:00Z`.
- Delivery SLA commitments vary logically by both `service_tier` and `transport_mode` (see `REF-004`).
- `notification_drafts` are strictly **draft-only** records — none represent real sent emails or SMS messages.
- No fake vector embeddings are stored in `rag_manifest.json`; embeddings should be generated during Qdrant ingestion.
- The heuristic risk score (`risk_scoring_reference.md`, `SOP-007`) is a deterministic rule-based demonstration score, **not** a machine-learning probability.

## 5. Known Limitations

- Carrier routes, port berth delays, and seasonal disruptions are simulated over 14 representative global trade lanes (`REF-005`).
- Financial figures (`declared_value_usd`) and freight weights (`weight_kg`) are plausible synthetic ranges, not live tariff quotes.
- Stale-tracking queries rely on the dataset's fixed snapshot timestamp (`2026-12-30T12:00:00Z`) so analytics remain deterministic over time.
- User accounts (`users.csv`) contain metadata/roles only — no password hashes or live SSO tokens are included.

## 6. How to Use the Dataset

1. **PostgreSQL:** Load `database/schema.sql`, `database/seed_data.sql`, and `database/indexes.sql`; test queries from `database/sample_queries.sql`.
2. **Qdrant / RAG:** Read `rag_manifest.json`, chunk the 17 Markdown or PDF documents, generate embeddings with your chosen model, and upsert with the manifest metadata fields (`document_id`, `category`, `version`, `tags`, `access_level`).
3. **Evaluation:** Run your LangGraph Supervisor agent against all 36 prompts in `data/evaluation_questions.csv`.
4. **Regeneration:** Modify flags on `scripts/generate_dataset.py` (e.g., `--seed`, `--shipments`), then re-run `export_sql.py`, `generate_pdfs.py`, and `validate_dataset.py`.
