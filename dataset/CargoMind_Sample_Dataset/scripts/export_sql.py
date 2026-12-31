#!/usr/bin/env python3
"""
Export PostgreSQL DDL, seed INSERT statements, indexes, and analytical queries
from CargoMind synthetic CSV datasets.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_DIR = BASE_DIR / "database"

TABLE_ORDER = [
    "users",
    "customers",
    "shipments",
    "shipment_events",
    "operational_tasks",
    "notification_drafts",
    "audit_logs",
    "evaluation_questions",
]

BOOL_COLS = {"is_active", "is_synthetic"}
NUM_COLS = {"default_sla_days", "weight_kg", "declared_value_usd"}
NULLABLE_COLS = {"actual_delivery_at", "approved_by"}

SCHEMA_SQL = """-- ============================================================================
-- CargoMind Logistics Operations Assistant - PostgreSQL Schema
-- Synthetic Prototype Database (Independent Demo - Not a Damco System)
-- ============================================================================

DROP TABLE IF EXISTS audit_logs CASCADE;
DROP TABLE IF EXISTS notification_drafts CASCADE;
DROP TABLE IF EXISTS operational_tasks CASCADE;
DROP TABLE IF EXISTS shipment_events CASCADE;
DROP TABLE IF EXISTS shipments CASCADE;
DROP TABLE IF EXISTS customers CASCADE;
DROP TABLE IF EXISTS users CASCADE;
DROP TABLE IF EXISTS evaluation_questions CASCADE;

CREATE TABLE users (
    user_id VARCHAR(20) PRIMARY KEY,
    username VARCHAR(64) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    role VARCHAR(20) NOT NULL CHECK (role IN ('ANALYST', 'MANAGER', 'ADMIN', 'AUDITOR')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE customers (
    customer_id VARCHAR(20) PRIMARY KEY,
    customer_name VARCHAR(255) NOT NULL,
    industry VARCHAR(100) NOT NULL,
    contact_email VARCHAR(255) NOT NULL,
    city VARCHAR(100) NOT NULL,
    country CHAR(2) NOT NULL,
    service_tier VARCHAR(20) NOT NULL CHECK (service_tier IN ('STANDARD', 'PRIORITY', 'CRITICAL')),
    default_sla_days INTEGER NOT NULL CHECK (default_sla_days > 0),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE shipments (
    shipment_id VARCHAR(20) PRIMARY KEY,
    customer_id VARCHAR(20) NOT NULL REFERENCES customers(customer_id),
    origin_city VARCHAR(100) NOT NULL,
    origin_country CHAR(2) NOT NULL,
    destination_city VARCHAR(100) NOT NULL,
    destination_country CHAR(2) NOT NULL,
    transport_mode VARCHAR(10) NOT NULL CHECK (transport_mode IN ('AIR', 'OCEAN', 'ROAD', 'RAIL')),
    product_category VARCHAR(100) NOT NULL,
    weight_kg NUMERIC(12, 2) NOT NULL CHECK (weight_kg > 0),
    declared_value_usd NUMERIC(14, 2) NOT NULL CHECK (declared_value_usd >= 0),
    created_at TIMESTAMPTZ NOT NULL,
    promised_delivery_at TIMESTAMPTZ NOT NULL,
    current_eta TIMESTAMPTZ NOT NULL,
    actual_delivery_at TIMESTAMPTZ NULL,
    status VARCHAR(20) NOT NULL CHECK (status IN ('BOOKED', 'IN_TRANSIT', 'DELIVERED', 'CUSTOMS_HOLD', 'DELAYED', 'EXCEPTION')),
    priority VARCHAR(20) NOT NULL CHECK (priority IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    carrier VARCHAR(120) NOT NULL,
    tracking_reference VARCHAR(64) NOT NULL UNIQUE,
    is_synthetic BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT chk_delivery_ts_consistency CHECK (
        (status = 'DELIVERED' AND actual_delivery_at IS NOT NULL)
        OR (status <> 'DELIVERED' AND actual_delivery_at IS NULL)
    )
);

CREATE TABLE shipment_events (
    event_id VARCHAR(20) PRIMARY KEY,
    shipment_id VARCHAR(20) NOT NULL REFERENCES shipments(shipment_id) ON DELETE CASCADE,
    event_type VARCHAR(40) NOT NULL CHECK (event_type IN (
        'BOOKING_CONFIRMED', 'PICKED_UP', 'DEPARTED_ORIGIN', 'IN_TRANSIT',
        'ARRIVED_HUB', 'CUSTOMS_CLEARANCE', 'OUT_FOR_DELIVERY', 'DELIVERED',
        'CUSTOMS_HOLD', 'DELAY_REPORTED', 'PORT_CONGESTION', 'WEATHER_DELAY',
        'DELIVERY_EXCEPTION', 'DOCUMENTATION_REQUIRED'
    )),
    event_time TIMESTAMPTZ NOT NULL,
    location_city VARCHAR(100) NOT NULL,
    location_country CHAR(2) NOT NULL,
    description TEXT NOT NULL,
    source VARCHAR(30) NOT NULL CHECK (source IN (
        'CARRIER_EDI', 'PORT_SYSTEM', 'CUSTOMS_BROKER',
        'TMS_MANUAL', 'IOT_TELEMETRY', 'WAREHOUSE_WMS'
    )),
    is_synthetic BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE operational_tasks (
    task_id VARCHAR(20) PRIMARY KEY,
    shipment_id VARCHAR(20) NOT NULL REFERENCES shipments(shipment_id) ON DELETE CASCADE,
    task_type VARCHAR(40) NOT NULL CHECK (task_type IN (
        'CONTACT_CARRIER', 'REQUEST_CUSTOMS_UPDATE', 'NOTIFY_CUSTOMER',
        'REVIEW_ETA', 'INVESTIGATE_EXCEPTION', 'ESCALATE_SLA_BREACH'
    )),
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    priority VARCHAR(20) NOT NULL CHECK (priority IN ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    task_status VARCHAR(25) NOT NULL CHECK (task_status IN ('OPEN', 'IN_PROGRESS', 'WAITING_EXTERNAL', 'COMPLETED', 'CANCELLED')),
    assigned_to VARCHAR(64) NOT NULL REFERENCES users(username),
    created_at TIMESTAMPTZ NOT NULL,
    due_at TIMESTAMPTZ NOT NULL,
    is_synthetic BOOLEAN NOT NULL DEFAULT TRUE,
    CHECK (due_at >= created_at)
);

CREATE TABLE notification_drafts (
    draft_id VARCHAR(20) PRIMARY KEY,
    shipment_id VARCHAR(20) NOT NULL REFERENCES shipments(shipment_id) ON DELETE CASCADE,
    channel VARCHAR(30) NOT NULL CHECK (channel IN ('EMAIL', 'PORTAL_MESSAGE', 'SMS_ALERT')),
    recipient VARCHAR(255) NOT NULL,
    subject VARCHAR(255) NOT NULL,
    body TEXT NOT NULL,
    approval_status VARCHAR(25) NOT NULL CHECK (approval_status IN ('PENDING_APPROVAL', 'APPROVED', 'REJECTED')),
    created_at TIMESTAMPTZ NOT NULL,
    approved_by VARCHAR(20) NULL REFERENCES users(user_id),
    is_synthetic BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT chk_approval_actor CHECK (
        (approval_status = 'PENDING_APPROVAL' AND approved_by IS NULL)
        OR (approval_status IN ('APPROVED', 'REJECTED') AND approved_by IS NOT NULL)
    )
);

CREATE TABLE audit_logs (
    audit_id VARCHAR(20) PRIMARY KEY,
    user_id VARCHAR(20) NOT NULL REFERENCES users(user_id),
    action VARCHAR(50) NOT NULL,
    resource_id VARCHAR(64) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    details TEXT NOT NULL
);

CREATE TABLE evaluation_questions (
    question_id VARCHAR(20) PRIMARY KEY,
    category VARCHAR(40) NOT NULL,
    question TEXT NOT NULL,
    expected_behavior TEXT NOT NULL,
    expected_data_source VARCHAR(120) NOT NULL,
    difficulty VARCHAR(15) NOT NULL CHECK (difficulty IN ('EASY', 'MEDIUM', 'HARD'))
);
"""

INDEXES_SQL = """-- ============================================================================
-- CargoMind Logistics Operations Assistant - Performance Indexes
-- ============================================================================

-- Required core operational indexes
CREATE INDEX IF NOT EXISTS idx_shipments_shipment_id ON shipments (shipment_id);
CREATE INDEX IF NOT EXISTS idx_shipments_customer_id ON shipments (customer_id);
CREATE INDEX IF NOT EXISTS idx_shipments_status ON shipments (status);
CREATE INDEX IF NOT EXISTS idx_shipments_carrier ON shipments (carrier);
CREATE INDEX IF NOT EXISTS idx_shipments_promised_delivery_at ON shipments (promised_delivery_at);
CREATE INDEX IF NOT EXISTS idx_shipments_current_eta ON shipments (current_eta);

CREATE INDEX IF NOT EXISTS idx_shipment_events_shipment_id ON shipment_events (shipment_id);
CREATE INDEX IF NOT EXISTS idx_shipment_events_event_time ON shipment_events (event_time DESC);
CREATE INDEX IF NOT EXISTS idx_shipment_events_event_type ON shipment_events (event_type);

CREATE INDEX IF NOT EXISTS idx_operational_tasks_shipment_id ON operational_tasks (shipment_id);
CREATE INDEX IF NOT EXISTS idx_operational_tasks_task_status ON operational_tasks (task_status);
CREATE INDEX IF NOT EXISTS idx_operational_tasks_priority ON operational_tasks (priority);

CREATE INDEX IF NOT EXISTS idx_notification_drafts_shipment_id ON notification_drafts (shipment_id);
CREATE INDEX IF NOT EXISTS idx_notification_drafts_approval_status ON notification_drafts (approval_status);

CREATE INDEX IF NOT EXISTS idx_customers_service_tier ON customers (service_tier);
CREATE INDEX IF NOT EXISTS idx_audit_logs_user_id ON audit_logs (user_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at ON audit_logs (created_at DESC);

-- Composite indexes for analytical queries & risk scoring
CREATE INDEX IF NOT EXISTS idx_shipments_active_sla ON shipments (status, promised_delivery_at, current_eta)
    WHERE actual_delivery_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_events_shipment_time_desc ON shipment_events (shipment_id, event_time DESC);
"""

SAMPLE_QUERIES_SQL = """-- ============================================================================
-- CargoMind Logistics Operations Assistant - Analytical Sample Queries
-- Reference snapshot timestamp: '2026-12-30T12:00:00Z'::timestamptz
-- ============================================================================

-- 1. Delayed shipments by carrier (including active customs hold & exception)
SELECT
    carrier,
    COUNT(*) AS total_shipments,
    COUNT(*) FILTER (WHERE status = 'DELAYED') AS delayed_count,
    COUNT(*) FILTER (WHERE status = 'CUSTOMS_HOLD') AS customs_hold_count,
    COUNT(*) FILTER (WHERE status = 'EXCEPTION') AS exception_count,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE status IN ('DELAYED', 'CUSTOMS_HOLD', 'EXCEPTION')) / NULLIF(COUNT(*), 0),
        2
    ) AS disruption_rate_pct
FROM shipments
GROUP BY carrier
ORDER BY disruption_rate_pct DESC, delayed_count DESC;

-- 1b. Demo Prompt: Which carrier has the highest delay rate for CRITICAL shipments?
SELECT
    s.carrier,
    COUNT(*) AS critical_shipments,
    COUNT(*) FILTER (
        WHERE s.status IN ('DELAYED', 'CUSTOMS_HOLD', 'EXCEPTION')
           OR (s.actual_delivery_at IS NOT NULL AND s.actual_delivery_at > s.promised_delivery_at)
    ) AS delayed_or_breached,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE s.status IN ('DELAYED', 'CUSTOMS_HOLD', 'EXCEPTION')
               OR (s.actual_delivery_at IS NOT NULL AND s.actual_delivery_at > s.promised_delivery_at)
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS critical_delay_rate_pct
FROM shipments s
JOIN customers c ON c.customer_id = s.customer_id
WHERE c.service_tier = 'CRITICAL'
GROUP BY s.carrier
ORDER BY critical_delay_rate_pct DESC, delayed_or_breached DESC;

-- 2. On-time delivery (OTD) percentage overall and by service tier
SELECT
    c.service_tier,
    COUNT(*) AS delivered_shipments,
    COUNT(*) FILTER (WHERE s.actual_delivery_at <= s.promised_delivery_at) AS on_time_shipments,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE s.actual_delivery_at <= s.promised_delivery_at) / NULLIF(COUNT(*), 0),
        2
    ) AS on_time_delivery_pct
FROM shipments s
JOIN customers c ON c.customer_id = s.customer_id
WHERE s.status = 'DELIVERED'
GROUP BY c.service_tier
ORDER BY on_time_delivery_pct DESC;

-- 3. Shipment count by customer (top 15 with active issues)
SELECT
    c.customer_id,
    c.customer_name,
    c.service_tier,
    COUNT(s.shipment_id) AS total_shipments,
    COUNT(s.shipment_id) FILTER (WHERE s.status IN ('DELAYED', 'CUSTOMS_HOLD', 'EXCEPTION')) AS active_issue_shipments
FROM customers c
LEFT JOIN shipments s ON s.customer_id = c.customer_id
GROUP BY c.customer_id, c.customer_name, c.service_tier
ORDER BY active_issue_shipments DESC, total_shipments DESC
LIMIT 15;

-- 4. Average delivery time (days) by transport mode
SELECT
    transport_mode,
    COUNT(*) AS delivered_count,
    ROUND(AVG(EXTRACT(EPOCH FROM (actual_delivery_at - created_at)) / 86400.0)::numeric, 2) AS avg_delivery_days,
    ROUND(MIN(EXTRACT(EPOCH FROM (actual_delivery_at - created_at)) / 86400.0)::numeric, 2) AS min_days,
    ROUND(MAX(EXTRACT(EPOCH FROM (actual_delivery_at - created_at)) / 86400.0)::numeric, 2) AS max_days
FROM shipments
WHERE status = 'DELIVERED'
GROUP BY transport_mode
ORDER BY avg_delivery_days ASC;

-- 5. Critical shipments at risk (transparent SOP-007 heuristic scoring)
WITH params AS (
    SELECT '2026-12-30T12:00:00Z'::timestamptz AS snapshot_ts
),
latest_events AS (
    SELECT shipment_id, MAX(event_time) AS last_event_time
    FROM shipment_events
    GROUP BY shipment_id
),
exception_flags AS (
    SELECT DISTINCT shipment_id
    FROM shipment_events
    WHERE event_type IN (
        'DELAY_REPORTED', 'PORT_CONGESTION', 'WEATHER_DELAY',
        'CUSTOMS_HOLD', 'DELIVERY_EXCEPTION', 'DOCUMENTATION_REQUIRED'
    )
),
scored AS (
    SELECT
        s.shipment_id,
        c.customer_name,
        c.service_tier,
        s.carrier,
        s.status,
        s.promised_delivery_at,
        s.current_eta,
        (CASE WHEN s.actual_delivery_at IS NULL AND p.snapshot_ts > s.promised_delivery_at THEN 50 ELSE 0 END)
        + (CASE WHEN ef.shipment_id IS NOT NULL OR s.status IN ('DELAYED', 'CUSTOMS_HOLD', 'EXCEPTION') THEN 25 ELSE 0 END)
        + (CASE WHEN s.status <> 'BOOKED' AND le.last_event_time < p.snapshot_ts - INTERVAL '48 hours' THEN 15 ELSE 0 END)
        + (CASE WHEN s.current_eta > s.promised_delivery_at THEN 20 ELSE 0 END)
        + (CASE WHEN c.service_tier = 'CRITICAL' THEN 10 ELSE 0 END) AS heuristic_risk_score
    FROM shipments s
    JOIN customers c ON c.customer_id = s.customer_id
    CROSS JOIN params p
    LEFT JOIN latest_events le ON le.shipment_id = s.shipment_id
    LEFT JOIN exception_flags ef ON ef.shipment_id = s.shipment_id
    WHERE s.actual_delivery_at IS NULL
)
SELECT
    *,
    CASE
        WHEN heuristic_risk_score >= 60 THEN 'HIGH'
        WHEN heuristic_risk_score >= 30 THEN 'MEDIUM'
        ELSE 'LOW'
    END AS risk_category
FROM scored
WHERE service_tier = 'CRITICAL' AND heuristic_risk_score >= 30
ORDER BY heuristic_risk_score DESC, promised_delivery_at ASC;

-- 6. Shipments with stale tracking (> 48 hours since last event)
WITH params AS (
    SELECT '2026-12-30T12:00:00Z'::timestamptz AS snapshot_ts
),
latest_events AS (
    SELECT shipment_id, MAX(event_time) AS last_event_time
    FROM shipment_events
    GROUP BY shipment_id
)
SELECT
    s.shipment_id,
    c.customer_name,
    c.service_tier,
    s.carrier,
    s.transport_mode,
    s.status,
    le.last_event_time,
    ROUND(EXTRACT(EPOCH FROM (p.snapshot_ts - le.last_event_time)) / 3600.0, 1) AS hours_since_last_event
FROM shipments s
JOIN customers c ON c.customer_id = s.customer_id
JOIN latest_events le ON le.shipment_id = s.shipment_id
CROSS JOIN params p
WHERE s.actual_delivery_at IS NULL
  AND s.status <> 'BOOKED'
  AND le.last_event_time < p.snapshot_ts - INTERVAL '48 hours'
ORDER BY hours_since_last_event DESC;

-- 7. Open operational tasks by priority and task_type
SELECT
    priority,
    task_type,
    COUNT(*) AS open_task_count
FROM operational_tasks
WHERE task_status IN ('OPEN', 'IN_PROGRESS', 'WAITING_EXTERNAL')
GROUP BY priority, task_type
ORDER BY
    CASE priority WHEN 'CRITICAL' THEN 1 WHEN 'HIGH' THEN 2 WHEN 'MEDIUM' THEN 3 ELSE 4 END,
    open_task_count DESC;

-- 8. Customer SLA breach analysis (active + historical breaches)
WITH params AS (
    SELECT '2026-12-30T12:00:00Z'::timestamptz AS snapshot_ts
)
SELECT
    c.customer_id,
    c.customer_name,
    c.service_tier,
    COUNT(*) AS total_shipments,
    COUNT(*) FILTER (WHERE s.actual_delivery_at IS NOT NULL AND s.actual_delivery_at > s.promised_delivery_at) AS historical_breaches,
    COUNT(*) FILTER (WHERE s.actual_delivery_at IS NULL AND p.snapshot_ts > s.promised_delivery_at) AS active_breaches,
    COUNT(*) FILTER (WHERE s.actual_delivery_at IS NULL AND p.snapshot_ts <= s.promised_delivery_at AND s.current_eta > s.promised_delivery_at) AS at_risk_shipments
FROM customers c
JOIN shipments s ON s.customer_id = c.customer_id
CROSS JOIN params p
GROUP BY c.customer_id, c.customer_name, c.service_tier
HAVING COUNT(*) FILTER (
    WHERE (s.actual_delivery_at IS NOT NULL AND s.actual_delivery_at > s.promised_delivery_at)
       OR (s.actual_delivery_at IS NULL AND p.snapshot_ts > s.promised_delivery_at)
) > 0
ORDER BY active_breaches DESC, historical_breaches DESC
LIMIT 20;
"""


def sql_literal(col: str, val: Any) -> str:
    s = "" if val is None else str(val)
    if s == "" and col in NULLABLE_COLS:
        return "NULL"
    if col in BOOL_COLS:
        return "TRUE" if s.lower() in ("true", "1", "yes") else "FALSE"
    if col in NUM_COLS:
        return s
    escaped = s.replace("'", "''")
    return f"'{escaped}'"


def write_seed_sql(out_path: Path) -> None:
    lines = [
        "-- ============================================================================",
        "-- CargoMind Logistics Operations Assistant - Synthetic Seed Data",
        "-- All business records carry is_synthetic = TRUE",
        "-- ============================================================================",
        "",
        "BEGIN;",
        "",
    ]

    for table in TABLE_ORDER:
        csv_path = DATA_DIR / f"{table}.csv"
        with csv_path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            cols = reader.fieldnames or []
            rows = list(reader)

        lines.append(f"-- Table: {table} ({len(rows)} rows)")
        col_list = ", ".join(cols)
        batch_size = 100
        for i in range(0, len(rows), batch_size):
            batch = rows[i : i + batch_size]
            lines.append(f"INSERT INTO {table} ({col_list}) VALUES")
            vals_lines = []
            for r in batch:
                vals = ", ".join(sql_literal(c, r[c]) for c in cols)
                vals_lines.append(f"    ({vals})")
            lines.append(",\n".join(vals_lines) + ";")
        lines.append("")

    lines.append("COMMIT;")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    DB_DIR.mkdir(parents=True, exist_ok=True)
    (DB_DIR / "schema.sql").write_text(SCHEMA_SQL.strip() + "\n", encoding="utf-8")
    (DB_DIR / "indexes.sql").write_text(INDEXES_SQL.strip() + "\n", encoding="utf-8")
    (DB_DIR / "sample_queries.sql").write_text(SAMPLE_QUERIES_SQL.strip() + "\n", encoding="utf-8")
    write_seed_sql(DB_DIR / "seed_data.sql")
    print("Exported PostgreSQL deliverables to database/: schema.sql, seed_data.sql, indexes.sql, sample_queries.sql")


if __name__ == "__main__":
    main()
