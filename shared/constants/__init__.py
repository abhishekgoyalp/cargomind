"""Authoritative constants derived from the CargoMind dataset and SOP-007/SOP-009."""

from datetime import datetime, timezone

SYNTHETIC_DISCLAIMER = (
    "Independent Synthetic Prototype: All shipments, customers, carriers, policies, "
    "notifications, and audit records are fictional demonstration data (is_synthetic = true). "
    "This prototype is not connected to Damco or any live enterprise system."
)

RISK_DISCLAIMER = (
    "Heuristic Demonstration Score: Calculated deterministically using the 5-factor "
    "SOP-007 rule set. This is NOT a trained machine-learning predictive model and NOT "
    "a calibrated probability of delay."
)

# Dataset reference snapshot timestamp (UTC)
SNAPSHOT_TIMESTAMP_STR = "2026-12-30T12:00:00Z"
SNAPSHOT_TIMESTAMP = datetime(2026, 12, 30, 12, 0, 0, tzinfo=timezone.utc)

# Exact SOP-007 / risk_scoring_reference.md additive scoring weights
RISK_POINTS_PAST_PROMISED = 50
RISK_POINTS_DELAY_OR_EXCEPTION = 25
RISK_POINTS_STALE_TRACKING = 15
RISK_POINTS_ETA_LATER_THAN_PROMISED = 20
RISK_POINTS_CRITICAL_TIER = 10
RISK_STALE_HOURS_THRESHOLD = 48
RISK_HIGH_THRESHOLD = 60
RISK_MEDIUM_THRESHOLD = 30
RISK_MAX_RAW_SCORE = 120

DISRUPTION_EVENT_TYPES = frozenset({
    "DELAY_REPORTED",
    "PORT_CONGESTION",
    "WEATHER_DELAY",
    "CUSTOMS_HOLD",
    "DELIVERY_EXCEPTION",
    "DOCUMENTATION_REQUIRED",
})

DISRUPTED_SHIPMENT_STATUSES = frozenset({
    "DELAYED",
    "CUSTOMS_HOLD",
    "EXCEPTION",
})

OPEN_TASK_STATUSES = frozenset({
    "OPEN",
    "IN_PROGRESS",
    "WAITING_EXTERNAL",
})

# Event source authority ranking (SOP-005 / REF-003): lower number = higher authority
EVENT_SOURCE_AUTHORITY = {
    "CUSTOMS_BROKER": 1,
    "PORT_SYSTEM": 2,
    "IOT_TELEMETRY": 3,
    "WAREHOUSE_WMS": 4,
    "CARRIER_EDI": 5,
    "TMS_MANUAL": 6,
}

# Expected record counts from validation_report.md
EXPECTED_TABLE_COUNTS = {
    "users": 8,
    "customers": 100,
    "shipments": 1000,
    "shipment_events": 6546,
    "operational_tasks": 314,
    "notification_drafts": 75,
    "audit_logs": 300,
    "evaluation_questions": 36,
}

# Role-based access control permissions matrix (SOP-009)
ROLE_PERMISSIONS = {
    "ANALYST": frozenset({
        "shipments:read",
        "analytics:read",
        "tasks:read",
        "tasks:create",
        "tasks:update",
        "notifications:read",
        "notifications:draft",
        "knowledge:read",
        "assistant:chat",
    }),
    "MANAGER": frozenset({
        "shipments:read",
        "analytics:read",
        "tasks:read",
        "tasks:create",
        "tasks:update",
        "notifications:read",
        "notifications:draft",
        "notifications:approve",
        "notifications:reject",
        "knowledge:read",
        "assistant:chat",
        "audit:read",
        "evaluation:read",
    }),
    "ADMIN": frozenset({
        "shipments:read",
        "analytics:read",
        "tasks:read",
        "tasks:create",
        "tasks:update",
        "notifications:read",
        "notifications:draft",
        "notifications:approve",
        "notifications:reject",
        "knowledge:read",
        "knowledge:ingest",
        "assistant:chat",
        "audit:read",
        "evaluation:read",
        "evaluation:run",
        "settings:manage",
        "users:manage",
    }),
    "AUDITOR": frozenset({
        "shipments:read",
        "analytics:read",
        "tasks:read",
        "notifications:read",
        "knowledge:read",
        "audit:read",
        "evaluation:read",
        "assistant:chat",
    }),
}

# SQL mutation keywords strictly blocked in read-only Analytics queries
SQL_BLOCKED_KEYWORDS = frozenset({
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "ALTER",
    "TRUNCATE",
    "CREATE",
    "GRANT",
    "REVOKE",
    "REPLACE",
    "MERGE",
    "EXEC",
    "EXECUTE",
    "CALL",
    "COPY",
    "VACUUM",
    "ANALYZE",
    "ATTACH",
    "DETACH",
    "PRAGMA",
    "SET",
})
