# CargoMind Dataset Validation Report

- **Overall Status:** **PASS**
- **Checks Passed:** 58
- **Critical Failures:** 0
- **Warnings:** 0
- **Validated Against Snapshot (UTC):** `2026-12-30T12:00:00Z`

## Validation Results

| Severity | Check | Result | Details |
|---|---|---|---|
| `CRITICAL` | Required CSV files present | **PASS** | All 8 CSVs found. |
| `CRITICAL` | Customers count == 100 | **PASS** | Found 100 rows. |
| `CRITICAL` | Shipments count == 1,000 | **PASS** | Found 1000 rows. |
| `CRITICAL` | Shipment events in 5,000-7,000 | **PASS** | Found 6546 rows. |
| `CRITICAL` | Operational tasks in 250-400 | **PASS** | Found 314 rows. |
| `CRITICAL` | Notification drafts in 50-100 | **PASS** | Found 75 rows. |
| `CRITICAL` | Users count in 5-10 | **PASS** | Found 8 rows. |
| `CRITICAL` | Audit logs count == 300 | **PASS** | Found 300 rows. |
| `CRITICAL` | Evaluation questions >= 30 | **PASS** | Found 36 rows. |
| `CRITICAL` | Unique PK/key: customers.customer_id | **PASS** | 0 duplicate(s) found. |
| `CRITICAL` | Unique PK/key: shipments.shipment_id | **PASS** | 0 duplicate(s) found. |
| `CRITICAL` | Unique PK/key: shipments.tracking_reference | **PASS** | 0 duplicate(s) found. |
| `CRITICAL` | Unique PK/key: shipment_events.event_id | **PASS** | 0 duplicate(s) found. |
| `CRITICAL` | Unique PK/key: operational_tasks.task_id | **PASS** | 0 duplicate(s) found. |
| `CRITICAL` | Unique PK/key: notification_drafts.draft_id | **PASS** | 0 duplicate(s) found. |
| `CRITICAL` | Unique PK/key: users.user_id | **PASS** | 0 duplicate(s) found. |
| `CRITICAL` | Unique PK/key: users.username | **PASS** | 0 duplicate(s) found. |
| `CRITICAL` | Unique PK/key: audit_logs.audit_id | **PASS** | 0 duplicate(s) found. |
| `CRITICAL` | Unique PK/key: evaluation_questions.question_id | **PASS** | 0 duplicate(s) found. |
| `CRITICAL` | Required fields non-empty | **PASS** | No unexpected empty values. |
| `CRITICAL` | is_synthetic=true on all business records | **PASS** | All business rows flagged true. |
| `CRITICAL` | Valid customer service_tier | **PASS** | Found: ['CRITICAL', 'PRIORITY', 'STANDARD'] |
| `CRITICAL` | Valid shipment transport_mode | **PASS** | Found: ['AIR', 'OCEAN', 'RAIL', 'ROAD'] |
| `CRITICAL` | Valid shipment status | **PASS** | Found: ['BOOKED', 'CUSTOMS_HOLD', 'DELAYED', 'DELIVERED', 'EXCEPTION', 'IN_TRANSIT'] |
| `CRITICAL` | Valid shipment priority | **PASS** | Found: ['CRITICAL', 'HIGH', 'LOW', 'MEDIUM'] |
| `CRITICAL` | Valid event_type values | **PASS** | Unexpected: set() |
| `CRITICAL` | Valid event source values | **PASS** | Unexpected: set() |
| `CRITICAL` | Valid task_type values | **PASS** | Unexpected: set() |
| `CRITICAL` | Valid task_status values | **PASS** | Unexpected: set() |
| `CRITICAL` | Valid draft channel & approval_status | **PASS** | All enum values valid. |
| `CRITICAL` | Valid user roles | **PASS** | Found: ['ADMIN', 'ANALYST', 'AUDITOR', 'MANAGER'] |
| `CRITICAL` | FK shipments.customer_id -> customers | **PASS** | 0 orphan customer references. |
| `CRITICAL` | FK shipment_events.shipment_id -> shipments | **PASS** | 0 orphan event references. |
| `CRITICAL` | FK operational_tasks.shipment_id -> shipments | **PASS** | 0 orphan task references. |
| `CRITICAL` | FK operational_tasks.assigned_to -> users.username | **PASS** | 0 orphan assignee references. |
| `CRITICAL` | FK notification_drafts.shipment_id -> shipments | **PASS** | 0 orphan draft shipment references. |
| `CRITICAL` | FK notification_drafts.approved_by -> users.user_id | **PASS** | All populated approvers exist. |
| `CRITICAL` | FK audit_logs.user_id -> users.user_id | **PASS** | 0 orphan audit log user references. |
| `CRITICAL` | Draft recipients match customer contact_email | **PASS** | 0 mismatches. |
| `CRITICAL` | Draft approved_by matches approval_status | **PASS** | bad_pending=0, bad_decided=0. |
| `CRITICAL` | promised_delivery_at > created_at | **PASS** | All shipments satisfy promised > created. |
| `CRITICAL` | current_eta >= created_at | **PASS** | All shipments satisfy eta >= created. |
| `CRITICAL` | actual_delivery_at populated iff DELIVERED | **PASS** | deliv_missing=0, non_deliv_populated=0. |
| `CRITICAL` | Every shipment has >= 1 event | **PASS** | Shipments with events: 1000/1000. |
| `CRITICAL` | Event timestamps >= shipment created_at | **PASS** | 0 violations. |
| `CRITICAL` | Delivered shipments end with DELIVERED at actual_delivery_at | **PASS** | bad_type=0, bad_ts=0. |
| `CRITICAL` | Non-delivered shipments have no DELIVERED event | **PASS** | 0 contradictions. |
| `CRITICAL` | No duplicate (shipment_id, event_type, event_time) | **PASS** | 0 duplicates. |
| `CRITICAL` | Task due_at >= created_at | **PASS** | All tasks satisfy due_at >= created_at. |
| `CRITICAL` | SLA days ordered CRITICAL < PRIORITY < STANDARD | **PASS** | Means: CRITICAL=2.8, PRIORITY=6.3, STANDARD=12.9. |
| `CRITICAL` | All 7 hero demo scenarios verified | **PASS** | SHP-000123, 204, 317, 442, 512, 688, 731 OK. |
| `WARNING` | Critical delay rate has clear leader | **PASS** | Leader: PacificBridge Freight (71.4%). |
| `CRITICAL` | Event descriptions match event types | **PASS** | 0 mismatches. |
| `CRITICAL` | rag_manifest.json exists | **PASS** | rag_manifest.json |
| `CRITICAL` | RAG manifest has >= 17 documents | **PASS** | Found 17 documents. |
| `CRITICAL` | All RAG Markdown files exist | **PASS** | All 17 MD files present. |
| `CRITICAL` | All RAG PDF files exist | **PASS** | All 17 PDF files present. |
| `CRITICAL` | All 4 PostgreSQL scripts exist | **PASS** | schema, seed_data, indexes, sample_queries present. |
