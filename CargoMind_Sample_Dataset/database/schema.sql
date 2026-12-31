-- ============================================================================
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
