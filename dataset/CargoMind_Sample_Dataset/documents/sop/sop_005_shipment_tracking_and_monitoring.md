# Shipment Tracking and Monitoring SOP

| Field | Value |
|---|---|
| **Document ID** | `SOP-005` |
| **Title** | Shipment Tracking and Monitoring SOP |
| **Version** | `1.8` |
| **Effective Date** | `2026-07-01` |
| **Review Cycle** | Annual (Next Review: `2027-07-01`) |
| **Owner** | Tracking Visibility & Carrier Integration |
| **Category** | `shipment_operations` |
| **Access Level** | `INTERNAL` |
| **Organization** | CargoMind Logistics Operations (Fictional Prototype) |

> **Synthetic Prototype Notice:** This document is a fictional operational procedure created for CargoMind's synthetic dataset. Tracking events in the dataset are simulated and not live carrier EDI observations.

---

## 1. Purpose

This SOP establishes standards for monitoring active shipments across all modes, interpreting tracking event feeds, detecting stale tracking gaps, verifying carrier statuses, and escalating unmonitored visibility blind spots before they become SLA breaches.

## 2. Scope

Applies to every shipment in CargoMind from `BOOKED` until `DELIVERED`, covering automated feeds (`CARRIER_EDI`, `PORT_SYSTEM`, `CUSTOMS_BROKER`, `IOT_TELEMETRY`, `WAREHOUSE_WMS`) and manual updates (`TMS_MANUAL`).

## 3. Definitions

| Term | Definition |
|---|---|
| **Milestone Event** | Standard progression event (`BOOKING_CONFIRMED`, `PICKED_UP`, `DEPARTED_ORIGIN`, `IN_TRANSIT`, `ARRIVED_HUB`, `CUSTOMS_CLEARANCE`, `OUT_FOR_DELIVERY`, `DELIVERED`). See `REF-003`. |
| **Exception Event** | Disruption event (`CUSTOMS_HOLD`, `DELAY_REPORTED`, `PORT_CONGESTION`, `WEATHER_DELAY`, `DELIVERY_EXCEPTION`, `DOCUMENTATION_REQUIRED`). |
| **Stale Tracking** | An active (non-delivered, non-booked) shipment with no new tracking event within the mode-specific threshold (48 hours global heuristic; 24 hours for `CRITICAL` `AIR`). |
| **Event Source** | Origin system reporting a tracking event, ranked by authority in Section 4.3. |

## 4. Detailed Procedures

### 4.1 Monitoring Frequency by Mode and Service Tier

| Transport Mode | `CRITICAL` Tier | `PRIORITY` Tier | `STANDARD` Tier | Stale Tracking Threshold (Global Risk Heuristic) |
|---|---|---|---|---|
| `AIR` | Every 4 hours | Every 6 hours | Every 12 hours | **48 hours** (24h operational alert for `CRITICAL`) |
| `ROAD` | Every 4 hours | Every 8 hours | Every 24 hours | **48 hours** |
| `RAIL` | Every 12 hours | Every 24 hours | Every 24 hours | **48 hours** |
| `OCEAN` | Every 12 hours | Every 24 hours | Every 48 hours | **48 hours** *(mid-ocean sailing noted)* |

> **Operational Note:** For the transparent CargoMind heuristic risk model (`SOP-007`), any active shipment whose latest `event_time` is more than **48 hours** before the reference snapshot timestamp receives `+15` stale-tracking risk points.

### 4.2 Stale Tracking Investigation Workflow

When a shipment exceeds its stale tracking threshold:
1. **Verify Last Known Milestone:** Inspect the latest `shipment_events` row (`event_type`, `event_time`, `location_city`, `source`).
2. **Distinguish Benign vs. Risky Gaps:**
   - Mid-ocean vessel transit between ports without active AIS relay may legitimately show fewer updates, **unless** ETA is approaching within 72 hours or `current_eta > promised_delivery_at`.
   - `AIR`, `ROAD`, or terminal-stage shipments with > 48 hours silence always require active investigation.
3. **Check Carrier Portal / Backup Feed:** Query `CARRIER_EDI` re-poll and check `PORT_SYSTEM` or `IOT_TELEMETRY` if equipped.
4. **Contact Carrier:** If no automated update exists, open a `CONTACT_CARRIER` task referencing `tracking_reference` and request manual GPS/milestone confirmation.
5. **Post Verified Manual Update:** Record confirmed findings in `shipment_events` with `source = TMS_MANUAL` and include contact reference in `description`. Never fabricate intermediate milestones.

### 4.3 Event Source Authority Ranking

When two sources report conflicting status for the same shipment, apply this precedence order:
1. `CUSTOMS_BROKER` (authoritative for `CUSTOMS_HOLD`, `CUSTOMS_CLEARANCE`, `DOCUMENTATION_REQUIRED`).
2. `PORT_SYSTEM` (authoritative for berth arrival, discharge, and `PORT_CONGESTION`).
3. `WAREHOUSE_WMS` (authoritative for `PICKED_UP` dock scans and `DELIVERED` POD scans).
4. `IOT_TELEMETRY` (authoritative for physical GPS location and temperature excursions).
5. `CARRIER_EDI` (standard authoritative carrier progression feed).
6. `TMS_MANUAL` (used only after documented human verification; requires user attribution in `audit_logs`).

### 4.4 Proof of Delivery (POD) Verification

A shipment may transition to `status = DELIVERED` **only** when:
- A `DELIVERED` event exists in `shipment_events` from `WAREHOUSE_WMS`, `CARRIER_EDI`, or verified `TMS_MANUAL`.
- `actual_delivery_at` is populated and equals or follows the final transit milestone.
- Non-delivered shipments must **never** populate `actual_delivery_at` (see `SOP-008`).

## 5. Responsibilities

- **Operations Analyst (`ANALYST`):** Execute daily stale-tracking sweeps, verify carrier portals, open `CONTACT_CARRIER` tasks, and log verified manual events.
- **Operations Manager (`MANAGER`):** Review unresolved stale-tracking gaps > 72 hours and escalate systemic EDI outages.
- **Admin (`ADMIN`):** Monitor automated EDI/API connector uptime and configure feed retry policies.
- **Auditor (`AUDITOR`):** Audit manual event overrides (`TMS_MANUAL`) quarterly.

## 6. Escalation Rules

| Condition | Escalation | Target | SLA |
|---|---|---|---|
| `CRITICAL` shipment stale > 24h (`AIR`/`ROAD`) or > 48h (`OCEAN`/`RAIL`) | L2 | Operations Manager | 2 hours |
| Any active shipment stale > 72h with no carrier response | L2 | Carrier Desk Lead | 4 hours |
| Carrier EDI feed completely down > 4 hours across >= 10 shipments | L3 | IT Integrations & Director of Ops | 1 hour |

## 7. Exceptions

- **Planned Trans-Oceanic Radio Silence:** Container vessels sailing outside coastal AIS range may skip daily updates for up to 5 days mid-voyage. Document the vessel name and expected arrival hub in task notes so risk analysts recognize the gap.
- **Weekend / Holiday Hub Hold:** Hubs closed on public holidays may not scan until next business morning; retain alert status until departure scan confirms movement.

## 8. Compliance and Operational Controls

- Reject out-of-order or duplicate events per `SOP-008: Data Quality and Validation Policy`.
- Retain raw event timestamps in ISO-8601 UTC (`Z`) format.
- Never overwrite historical `shipment_events` rows; append corrective events with explanatory descriptions.

## 9. Revision History

| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| `1.0` | `2025-08-20` | Visibility Team | Initial shipment monitoring standards. |
| `1.8` | `2026-07-01` | CargoMind Documentation Team | Aligned stale tracking threshold with `SOP-007` heuristic and added source authority ranking. |
