-- ============================================================================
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
