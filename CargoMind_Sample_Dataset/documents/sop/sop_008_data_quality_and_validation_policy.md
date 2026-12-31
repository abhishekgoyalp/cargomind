# Data Quality and Validation Policy

| Field | Value |
|---|---|
| **Document ID** | `SOP-008` |
| **Title** | Data Quality and Validation Policy |
| **Version** | `1.2` |
| **Effective Date** | `2026-06-15` |
| **Review Cycle** | Annual (Next Review: `2027-06-15`) |
| **Owner** | Data Engineering & Operations Governance |
| **Category** | `compliance` |
| **Access Level** | `INTERNAL` |
| **Organization** | CargoMind Logistics Operations (Fictional Prototype) |

> **Synthetic Prototype Notice:** Fictional governance policy created for the CargoMind demonstration dataset. Enforces data integrity across CSV, PostgreSQL, and Qdrant artifacts.

---

## 1. Purpose

This policy establishes mandatory data quality standards, schema validation rules, timestamp consistency checks, deduplication controls, and error-correction workflows for all operational records ingested into CargoMind. Accurate data is essential to reliable SQL analytics, trustworthy RAG citations, and safe AI agent recommendations.

## 2. Scope

Applies to all structured tables (`customers`, `shipments`, `shipment_events`, `operational_tasks`, `notification_drafts`, `users`, `audit_logs`, `evaluation_questions`), automated ETL pipelines, manual corrections, and RAG document manifests (`rag_manifest.json`).

## 3. Definitions

| Term | Definition |
|---|---|
| **Critical Validation Failure** | Any integrity defect that breaks relational joins, corrupts timestamps, contradicts shipment status, or violates primary-key uniqueness. Blocks dataset release (non-zero exit code). |
| **Warning** | Non-blocking anomaly (e.g., unusually high shipment weight or long ocean transit) requiring review. |
| **Referential Integrity** | Guarantee that every foreign key (`customer_id`, `shipment_id`, `user_id`) resolves to an existing parent primary key. |
| **Synthetic Marker (`is_synthetic`)** | Boolean flag set to `true` on every generated business record to clearly separate prototype data from production feeds. |

## 4. Mandatory Data Quality Rules

### 4.1 Required Fields & Primary Keys

| Table | Primary Key | Required Non-Null Fields | Key Enum / Value Constraints |
|---|---|---|---|
| `customers` | `customer_id` | All columns | `service_tier IN ('STANDARD','PRIORITY','CRITICAL')`; `default_sla_days > 0`; `is_synthetic = true` |
| `shipments` | `shipment_id` | All except `actual_delivery_at` | `transport_mode IN ('AIR','OCEAN','ROAD','RAIL')`; `weight_kg > 0`; `declared_value_usd >= 0`; `is_synthetic = true` |
| `shipment_events` | `event_id` | All columns | Valid `event_type` & `source`; `is_synthetic = true` |
| `operational_tasks` | `task_id` | All columns | Valid `task_type`, `priority`, `task_status`; `due_at >= created_at`; `is_synthetic = true` |
| `notification_drafts` | `draft_id` | All except `approved_by` | `approval_status IN ('PENDING_APPROVAL','APPROVED','REJECTED')`; `recipient` matches customer email; `is_synthetic = true` |
| `users` | `user_id` | All columns | `role IN ('ANALYST','MANAGER','ADMIN','AUDITOR')`; unique `username` & `email` |
| `audit_logs` | `audit_id` | All columns | `user_id` references `users.user_id`; valid ISO-8601 UTC timestamp |

### 4.2 Timestamp Consistency Rules

1. **UTC Standardization:** All timestamps must use ISO-8601 UTC format (`YYYY-MM-DDTHH:MM:SSZ`).
2. **Lifecycle Ordering:**
   - `promised_delivery_at > created_at`
   - `current_eta >= created_at`
   - If `actual_delivery_at` is populated: `actual_delivery_at >= created_at`
   - Every event for a shipment must satisfy `event_time >= shipment.created_at` (with optional booking-confirmation exact equality).
   - For `DELIVERED` shipments: latest event timestamp must equal `actual_delivery_at`, and no event may occur after `actual_delivery_at`.
3. **Task Deadlines:** `operational_tasks.due_at >= operational_tasks.created_at`, and `task.created_at >= shipment.created_at`.
4. **Draft Approval Consistency:** `approved_by` must be **null/empty** when `approval_status = 'PENDING_APPROVAL'` and **populated** (referencing a valid `user_id` or `username` authorized per `SOP-009`) when `APPROVED` or `REJECTED`.

### 4.3 Status Consistency Rules

- `status = 'DELIVERED'` **if and only if** `actual_delivery_at IS NOT NULL` AND final event is `DELIVERED`.
- `status IN ('BOOKED','IN_TRANSIT','CUSTOMS_HOLD','DELAYED','EXCEPTION')` **must** have `actual_delivery_at IS NULL` and **must not** have a `DELIVERED` event.
- `status = 'CUSTOMS_HOLD'` must contain a `CUSTOMS_HOLD` event (not superseded by a final delivery).
- `status = 'EXCEPTION'` must contain a `DELIVERY_EXCEPTION` or `DOCUMENTATION_REQUIRED` event.
- `status = 'BOOKED'` must contain only `BOOKING_CONFIRMED` (no departure or delivery events).

### 4.4 Duplicate Event Prevention

- No duplicate primary keys (`event_id`, `shipment_id`, etc.) across any table.
- No identical `(shipment_id, event_type, event_time)` tuples unless explicitly verified as distinct multi-container scans.
- Event descriptions must match their `event_type` (e.g., `CUSTOMS_HOLD` events must describe customs detention, not delivery completion).

## 5. Data Correction Workflow

1. Identify defect via automated validation (`scripts/validate_dataset.py`) or analyst ticket.
2. **Never silently overwrite** production audit rows or historical events — append corrective events or execute controlled change scripts reviewed by `ADMIN`.
3. Log correction details (`old_value`, `new_value`, `reason`, `approver`) in `audit_logs`.
4. Re-run full automated validation suite; require **zero critical failures** before promoting data to PostgreSQL or Qdrant.

## 6. Responsibilities

- **Data Engineer / Admin (`ADMIN`):** Operate automated validation scripts, manage schemas/indexes, approve batch reloads.
- **Operations Analyst (`ANALYST`):** Report carrier feed anomalies and missing documentation records.
- **Operations Manager (`MANAGER`):** Resolve business-rule conflicts (e.g., disputed ETA vs. POD timestamp).
- **Auditor (`AUDITOR`):** Review validation reports (`reports/validation_report.md`) and audit data corrections.

## 7. Escalation Rules

- Any validation failure affecting > 1% of shipment records or breaking foreign keys halts ETL ingestion immediately and alerts **Admin + Operations Manager** (L2, 1 hour).
- Any exposure of real customer PII inside a synthetic environment triggers immediate **L3 Compliance Escalation** and quarantine.

## 8. Exceptions

- Legacy archived test fixtures stored outside `data/` are excluded from production dashboards but must remain clearly labeled as deprecated.

## 9. Compliance and Operational Controls

- Automated validation runs before every PostgreSQL seed and Qdrant ingestion batch.
- Every document listed in `rag_manifest.json` must resolve to an existing file on disk with complete metadata (`document_id`, `title`, `category`, `version`, `effective_date`, `access_level`).
- Retain validation reports (`reports/validation_report.md`) alongside each dataset release.

## 10. Revision History

| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| `1.0` | `2026-01-10` | Data Governance Team | Initial data validation standard. |
| `1.2` | `2026-06-15` | CargoMind Documentation Team | Added `rag_manifest.json` verification, `is_synthetic` mandate, and strict status/timestamp invariants. |
