# CargoMind Data Dictionary

Complete schema reference for all 8 structured tables in `data/*.csv` and `database/schema.sql`.

> **Synthetic Prototype Notice:** Every business record generated in this database sets `is_synthetic = true`. All names, emails, tracking references, and operational timelines are fictional.

---

## Entity-Relationship Overview

```mermaid
erDiagram
    customers ||--o{ shipments : places
    shipments ||--o{ shipment_events : tracks
    shipments ||--o{ operational_tasks : triggers
    shipments ||--o{ notification_drafts : generates
    users ||--o{ operational_tasks : assigned_to
    users ||--o{ notification_drafts : approved_by
    users ||--o{ audit_logs : performs
```

---

## 1. `customers` (`data/customers.csv`)

Customer accounts, industries, service tiers, and SLA commitments.

| Column | Type | Nullable | Key | Description / Allowed Values |
|---|---|---|---|---|
| `customer_id` | `VARCHAR(20)` | No | **PK** | Unique ID (`CUST-001` .. `CUST-100`). |
| `customer_name` | `VARCHAR(255)` | No | — | Fictional enterprise customer name. |
| `industry` | `VARCHAR(100)` | No | — | Industry vertical (e.g., `Healthcare`, `Electronics`, `Automotive`). |
| `contact_email` | `VARCHAR(255)` | No | — | Authorized fictional contact email (`@*.example`). |
| `city` | `VARCHAR(100)` | No | — | Headquarters / primary receiving city. |
| `country` | `CHAR(2)` | No | — | ISO-3166-1 alpha-2 country code. |
| `service_tier` | `VARCHAR(20)` | No | — | `STANDARD`, `PRIORITY`, or `CRITICAL`. |
| `default_sla_days` | `INTEGER` | No | — | Baseline SLA days (`CRITICAL`: 2–4, `PRIORITY`: 5–8, `STANDARD`: 10–16). |
| `is_active` | `BOOLEAN` | No | — | Whether account is active. |
| `is_synthetic` | `BOOLEAN` | No | — | Always `true`. |

---

## 2. `shipments` (`data/shipments.csv`)

Core operational shipment records linking customers, lanes, carriers, schedules, and statuses.

| Column | Type | Nullable | Key | Description / Allowed Values |
|---|---|---|---|---|
| `shipment_id` | `VARCHAR(20)` | No | **PK** | Unique ID (`SHP-000001` .. `SHP-001000`). |
| `customer_id` | `VARCHAR(20)` | No | **FK** | References `customers.customer_id`. |
| `origin_city` | `VARCHAR(100)` | No | — | Origin city. |
| `origin_country` | `CHAR(2)` | No | — | Origin country code. |
| `destination_city` | `VARCHAR(100)` | No | — | Destination city. |
| `destination_country` | `CHAR(2)` | No | — | Destination country code. |
| `transport_mode` | `VARCHAR(10)` | No | — | `AIR`, `OCEAN`, `ROAD`, `RAIL`. |
| `product_category` | `VARCHAR(100)` | No | — | Cargo classification (e.g., `Medical Equipment`, `Semiconductors`). |
| `weight_kg` | `NUMERIC(12,2)` | No | — | Gross weight in kilograms (`> 0`). |
| `declared_value_usd` | `NUMERIC(14,2)` | No | — | Declared commercial value in USD (`>= 0`). |
| `created_at` | `TIMESTAMPTZ` | No | — | Booking/shipment creation time (UTC ISO-8601). |
| `promised_delivery_at` | `TIMESTAMPTZ` | No | — | Contractual SLA delivery deadline (`> created_at`). |
| `current_eta` | `TIMESTAMPTZ` | No | — | Latest forecasted arrival timestamp (`>= created_at`). |
| `actual_delivery_at` | `TIMESTAMPTZ` | **Yes** | — | Populated **if and only if** `status = 'DELIVERED'`. |
| `status` | `VARCHAR(20)` | No | — | `BOOKED`, `IN_TRANSIT`, `DELIVERED`, `CUSTOMS_HOLD`, `DELAYED`, `EXCEPTION`. |
| `priority` | `VARCHAR(20)` | No | — | `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`. |
| `carrier` | `VARCHAR(120)` | No | — | Carrier name matching `REF-001`. |
| `tracking_reference` | `VARCHAR(64)` | No | **UQ** | Synthetic carrier tracking reference (e.g., `PBF-2026-000123`). |
| `is_synthetic` | `BOOLEAN` | No | — | Always `true`. |

---

## 3. `shipment_events` (`data/shipment_events.csv`)

Chronological tracking event timeline for every shipment (see `REF-003`).

| Column | Type | Nullable | Key | Description / Allowed Values |
|---|---|---|---|---|
| `event_id` | `VARCHAR(20)` | No | **PK** | Unique ID (`EVT-000001` ..). |
| `shipment_id` | `VARCHAR(20)` | No | **FK** | References `shipments.shipment_id`. |
| `event_type` | `VARCHAR(40)` | No | — | Standard milestones (`BOOKING_CONFIRMED`, `PICKED_UP`, `DEPARTED_ORIGIN`, `IN_TRANSIT`, `ARRIVED_HUB`, `CUSTOMS_CLEARANCE`, `OUT_FOR_DELIVERY`, `DELIVERED`) or exceptions (`CUSTOMS_HOLD`, `DELAY_REPORTED`, `PORT_CONGESTION`, `WEATHER_DELAY`, `DELIVERY_EXCEPTION`, `DOCUMENTATION_REQUIRED`). |
| `event_time` | `TIMESTAMPTZ` | No | — | Event timestamp (UTC). |
| `location_city` | `VARCHAR(100)` | No | — | Event city. |
| `location_country` | `CHAR(2)` | No | — | Event country code. |
| `description` | `TEXT` | No | — | Human-readable operational message aligned to `event_type`. |
| `source` | `VARCHAR(30)` | No | — | `CARRIER_EDI`, `PORT_SYSTEM`, `CUSTOMS_BROKER`, `TMS_MANUAL`, `IOT_TELEMETRY`, `WAREHOUSE_WMS`. |
| `is_synthetic` | `BOOLEAN` | No | — | Always `true`. |

---

## 4. `operational_tasks` (`data/operational_tasks.csv`)

Follow-up operational work items generated for delayed, held, stale, or exception shipments.

| Column | Type | Nullable | Key | Description / Allowed Values |
|---|---|---|---|---|
| `task_id` | `VARCHAR(20)` | No | **PK** | Unique ID (`TSK-000001` ..). |
| `shipment_id` | `VARCHAR(20)` | No | **FK** | References `shipments.shipment_id`. |
| `task_type` | `VARCHAR(40)` | No | — | `CONTACT_CARRIER`, `REQUEST_CUSTOMS_UPDATE`, `NOTIFY_CUSTOMER`, `REVIEW_ETA`, `INVESTIGATE_EXCEPTION`, `ESCALATE_SLA_BREACH`. |
| `title` | `VARCHAR(255)` | No | — | Short action title. |
| `description` | `TEXT` | No | — | Detailed task instruction. |
| `priority` | `VARCHAR(20)` | No | — | `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`. |
| `task_status` | `VARCHAR(25)` | No | — | `OPEN`, `IN_PROGRESS`, `WAITING_EXTERNAL`, `COMPLETED`, `CANCELLED`. |
| `assigned_to` | `VARCHAR(64)` | No | **FK** | References `users.username`. |
| `created_at` | `TIMESTAMPTZ` | No | — | Creation timestamp (UTC). |
| `due_at` | `TIMESTAMPTZ` | No | — | SLA due timestamp (`>= created_at`). |
| `is_synthetic` | `BOOLEAN` | No | — | Always `true`. |

---

## 5. `notification_drafts` (`data/notification_drafts.csv`)

Draft-only customer communication records demonstrating HITL approval gating (`SOP-004`, `SOP-009`). **Never represented as sent.**

| Column | Type | Nullable | Key | Description / Allowed Values |
|---|---|---|---|---|
| `draft_id` | `VARCHAR(20)` | No | **PK** | Unique ID (`DRF-000001` ..). |
| `shipment_id` | `VARCHAR(20)` | No | **FK** | References `shipments.shipment_id`. |
| `channel` | `VARCHAR(30)` | No | — | `EMAIL`, `PORTAL_MESSAGE`, `SMS_ALERT`. |
| `recipient` | `VARCHAR(255)` | No | — | Matches parent customer's `contact_email`. |
| `subject` | `VARCHAR(255)` | No | — | Message subject line. |
| `body` | `TEXT` | No | — | Draft message body. |
| `approval_status` | `VARCHAR(25)` | No | — | `PENDING_APPROVAL`, `APPROVED`, `REJECTED`. |
| `created_at` | `TIMESTAMPTZ` | No | — | Draft creation time (UTC). |
| `approved_by` | `VARCHAR(20)` | **Yes** | **FK** | References `users.user_id`. NULL iff `PENDING_APPROVAL`; populated for `APPROVED`/`REJECTED`. |
| `is_synthetic` | `BOOLEAN` | No | — | Always `true`. |

---

## 6. `users` (`data/users.csv`)

Synthetic platform users demonstrating RBAC roles (`SOP-009`).

| Column | Type | Nullable | Key | Description / Allowed Values |
|---|---|---|---|---|
| `user_id` | `VARCHAR(20)` | No | **PK** | Unique ID (`USR-001` .. `USR-008`). |
| `username` | `VARCHAR(64)` | No | **UQ** | Unique login handle. |
| `email` | `VARCHAR(255)` | No | **UQ** | Fictional internal email (`@cargomind-ops.example`). |
| `role` | `VARCHAR(20)` | No | — | `ANALYST`, `MANAGER`, `ADMIN`, `AUDITOR`. |
| `is_active` | `BOOLEAN` | No | — | Active status (`USR-008` is inactive to test access controls). |

---

## 7. `audit_logs` (`data/audit_logs.csv`)

Append-only synthetic audit trail of operational, approval, query, and access-denied events (`SOP-010`).

| Column | Type | Nullable | Key | Description / Allowed Values |
|---|---|---|---|---|
| `audit_id` | `VARCHAR(20)` | No | **PK** | Unique ID (`AUD-000001` .. `AUD-000300`). |
| `user_id` | `VARCHAR(20)` | No | **FK** | References `users.user_id`. |
| `action` | `VARCHAR(50)` | No | — | E.g., `VIEW_SHIPMENT`, `CREATE_TASK`, `APPROVE_NOTIFICATION`, `REJECT_NOTIFICATION`, `ESCALATE_SLA`, `ACCESS_DENIED`, `POLICY_QUERY`. |
| `resource_id` | `VARCHAR(64)` | No | — | Referenced entity ID (shipment, task, draft, doc, report). |
| `created_at` | `TIMESTAMPTZ` | No | — | Event timestamp (UTC). |
| `details` | `TEXT` | No | — | Structured activity description. |

---

## 8. `evaluation_questions` (`data/evaluation_questions.csv`)

Benchmark evaluation suite (36 questions) covering SQL, RAG, risk scoring, task generation, authorization, and human approval.

| Column | Type | Nullable | Key | Description / Allowed Values |
|---|---|---|---|---|
| `question_id` | `VARCHAR(20)` | No | **PK** | Unique ID (`EVQ-001` .. `EVQ-036`). |
| `category` | `VARCHAR(40)` | No | — | `SHIPMENT_LOOKUP`, `ANALYTICS`, `RISK_ANALYSIS`, `RAG`, `TASK_CREATION`, `AUTHORIZATION`, `HUMAN_APPROVAL`. |
| `question` | `TEXT` | No | — | Natural language user query. |
| `expected_behavior` | `TEXT` | No | — | Target factual answer and agent reasoning criteria. |
| `expected_data_source` | `VARCHAR(120)` | No | — | Required tool/source (`PostgreSQL`, `Qdrant`, or both). |
| `difficulty` | `VARCHAR(15)` | No | — | `EASY`, `MEDIUM`, `HARD`. |
