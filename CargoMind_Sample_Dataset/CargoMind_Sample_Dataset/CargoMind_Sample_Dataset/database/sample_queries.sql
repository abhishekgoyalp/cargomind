-- ============================================================================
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
