# Shipment Delay Management SOP

| Field | Value |
|---|---|
| **Document ID** | `SOP-001` |
| **Title** | Shipment Delay Management SOP |
| **Version** | `2.1` |
| **Effective Date** | `2026-09-01` |
| **Review Cycle** | Annual (Next Review: `2027-09-01`) |
| **Owner** | Global Freight Operations |
| **Category** | `shipment_operations` |
| **Access Level** | `INTERNAL` |
| **Organization** | CargoMind Logistics Operations (Fictional Prototype) |

> **Synthetic Prototype Notice:** This document is a fictional operational policy authored exclusively for the CargoMind independent prototype and synthetic dataset demonstration. It does not represent any real logistics company, carrier agreement, or Damco policy.

---

## 1. Purpose

This Standard Operating Procedure (SOP) establishes a consistent, auditable workflow for identifying, investigating, validating, escalating, and mitigating delayed shipments across all transport modes (`AIR`, `OCEAN`, `ROAD`, and `RAIL`). It ensures operations teams respond rapidly to emerging schedule slips, validate carrier-reported Estimated Time of Arrival (ETA) updates, maintain SLA compliance, and coordinate timely customer communications.

## 2. Scope

This SOP applies to:
- All **CargoMind Logistics Operations** personnel, including Operations Analysts (`ANALYST`), Operations Managers (`MANAGER`), System Administrators (`ADMIN`), and Compliance Auditors (`AUDITOR`).
- All active shipments with status `IN_TRANSIT`, `DELAYED`, or `CUSTOMS_HOLD` managed within the CargoMind platform.
- Delay events including `DELAY_REPORTED`, `PORT_CONGESTION`, and `WEATHER_DELAY`, as well as shipments whose `current_eta` exceeds `promised_delivery_at` or whose `promised_delivery_at` has passed without a `DELIVERED` event.

Out of scope:
- Freight claim settlements for physical cargo damage (covered by `SOP-006: Delivery Exception Handling SOP`).
- Formal customs broker protests and tariff disputes (covered by `SOP-002: Customs Clearance and Hold SOP`).

## 3. Definitions

| Term | Definition |
|---|---|
| **Promised Delivery Date (`promised_delivery_at`)** | The contractual delivery timestamp committed to the customer based on service tier and transport mode (see `REF-004`). |
| **Current ETA (`current_eta`)** | The most recent validated arrival forecast from the carrier EDI feed, port system, or operations analyst review. |
| **Active Delay** | A shipment whose status is `DELAYED`, or whose `current_eta > promised_delivery_at`, or where current UTC time exceeds `promised_delivery_at` and `actual_delivery_at` is null. |
| **Port Congestion (`PORT_CONGESTION`)** | Berth queue, terminal yard dwell, crane shortage, or rail-ramp backlog delaying vessel discharge or container gate-out. |
| **Weather Delay (`WEATHER_DELAY`)** | Meteorological disruption (ice storm, typhoon, fog, flooding) suspending air, ocean, rail, or highway movement. |
| **Stale Tracking** | Absence of a new tracking event for more than 48 hours on an active shipment (24 hours for `CRITICAL` `AIR` shipments). See `SOP-005`. |
| **SLA Variance** | `current_eta - promised_delivery_at`, expressed in hours (positive value indicates projected breach). |

## 4. Detailed Procedures

### 4.1 Delay Detection and Triage

1. **Automated Detection:** Operations dashboards and the CargoMind Risk Analysis Agent evaluate active shipments continuously against four delay indicators:
   - Status equal to `DELAYED` or recent `DELAY_REPORTED`, `PORT_CONGESTION`, or `WEATHER_DELAY` event.
   - `current_eta` exceeds `promised_delivery_at`.
   - Current timestamp exceeds `promised_delivery_at` with `actual_delivery_at IS NULL`.
   - Stale tracking gap exceeds mode thresholds.
2. **Risk Tiering:** Cross-reference the heuristic risk score (`SOP-007`):
   - `HIGH` (score >= 60): Immediate triage within **1 hour** for `CRITICAL` tier, **2 hours** for `PRIORITY`, **4 hours** for `STANDARD`.
   - `MEDIUM` (score 30–59): Triage within **4 hours** (`CRITICAL`/`PRIORITY`) or **8 hours** (`STANDARD`).
   - `LOW` (score < 30): Monitor in next scheduled sweep.
3. **Create Operational Task:** Open a corresponding task in `operational_tasks` (`INVESTIGATE_EXCEPTION`, `CONTACT_CARRIER`, or `REVIEW_ETA`) linked to the `shipment_id`.

### 4.2 Timeline Investigation and Root-Cause Verification

Before contacting the customer, the assigned Analyst must reconstruct the factual event timeline:
1. Review all events in `shipment_events` ordered chronologically by `event_time`.
2. Verify event `source` credibility (`CARRIER_EDI`, `PORT_SYSTEM`, `CUSTOMS_BROKER`, `IOT_TELEMETRY`, `WAREHOUSE_WMS`, or `TMS_MANUAL`).
3. Classify the primary delay driver:
   - **Port Congestion:** Confirm anchorage wait time, vessel berth schedule, and expected container discharge window via `PORT_SYSTEM` or carrier portal.
   - **Weather Delay:** Confirm airport/port closure bulletin, diversion status, and next viable departure slot.
   - **Carrier Capacity / Rolled Booking:** Identify whether cargo was bumped from a flight or vessel sailing.
   - **Inland / Intermodal Hand-off:** Check terminal transfer times, chassis/driver availability, and rail cutoff misses.
4. Check for secondary risks such as looming customs holds (`SOP-002`) or incomplete documentation (`REF-006`).

### 4.3 ETA Validation Procedure

Never accept an outdated or auto-shifted carrier ETA at face value.
1. Compare the carrier-reported `current_eta` against standard route transit ranges in `REF-005: Route and Transit Time Reference`.
2. Add realistic buffer time for post-arrival milestones:
   - `OCEAN`: +24 to +72 hours for discharge, customs release, and drayage.
   - `AIR`: +6 to +18 hours for cargo breakdown, customs clearance, and final-mile dispatch.
   - `ROAD`: +2 to +8 hours for hub sortation and appointment scheduling.
   - `RAIL`: +12 to +36 hours for ramp grounding and final-mile drayage.
3. Document the validated ETA revision reason inside the `REVIEW_ETA` task and flag any discrepancy greater than **12 hours** (`AIR`/`ROAD`) or **48 hours** (`OCEAN`/`RAIL`).

### 4.4 Carrier Contact Protocol

1. Retrieve the carrier's escalation contact from `REF-001: Carrier Directory`.
2. Log a `CONTACT_CARRIER` task referencing the `tracking_reference`, booking number, last event timestamp, and requested recovery plan.
3. Standard inquiry checklist:
   - Exact physical location of cargo / vessel / flight / trailer.
   - Root cause code and whether force majeure applies.
   - Earliest confirmed recovery departure or berth slot.
   - Feasibility of expedited options (e.g., trans-shipment, hot-shot trucking, partial air-lift split).
4. Carrier response SLA expectations:
   - `CRITICAL` shipments: Written update within **2 hours**; phone escalation if no response in **1 hour**.
   - `PRIORITY` shipments: Written update within **4 hours**.
   - `STANDARD` shipments: Written update within **12 hours**.

### 4.5 Delay Mitigation Options

| Driver | Primary Mitigation | Secondary / Expedited Mitigation | Approval Required |
|---|---|---|---|
| **Port Congestion** | Request priority discharge slot & pre-book drayage appointment | Re-route via alternate gateway port or split urgent SKUs to `AIR` | `MANAGER` (cost delta > \$2,500) |
| **Weather Delay** | Hold on next confirmed departure; pre-alert destination hub | Divert to nearby unaffected airport/rail hub + team-driver road bridge | `MANAGER` |
| **Rolled Ocean Booking** | Protect cargo on next weekly sailing & waive demurrage | Upgrade subset of pallets to air charter / express air | `MANAGER` / `ADMIN` |
| **Missed Final-Mile Slot** | Re-schedule priority morning appointment with consignee | Dispatch dedicated direct sprinter van / team drivers | `ANALYST` (<= \$500) / `MANAGER` |

### 4.6 Customer Communication Drafts

1. Once root cause and validated ETA are confirmed, prepare a notification draft in `notification_drafts` with `approval_status = PENDING_APPROVAL`.
2. Follow tone, transparency, and prohibited-claims rules in `SOP-004: Customer Communication Policy`.
3. **Never** mark a draft as sent without explicit human approval per `SOP-009: Human Approval and Authorization Policy`.

## 5. Worked Example: Ocean Port Congestion (`SHP-000123`)

- **Scenario:** Critical medical-equipment ocean shipment `SHP-000123` (`Helios MedTech Systems`, `Shanghai, CN` -> `Los Angeles, US`, carrier `PacificBridge Freight`) experiences `PORT_CONGESTION` at anchorage followed by `DELAY_REPORTED`. `current_eta` slips past `promised_delivery_at`.
- **Required Actions:**
  1. Assign risk tier `HIGH` (past promised + delay event + ETA > promised + `CRITICAL` tier).
  2. Open `ESCALATE_SLA_BREACH`, `CONTACT_CARRIER`, and `NOTIFY_CUSTOMER` tasks.
  3. Contact `PacificBridge Freight` Priority Desk for confirmed berth window and evaluate air-freight split for mission-critical SKUs.
  4. Draft proactive customer update email (`PENDING_APPROVAL`) citing verified terminal congestion, validated ETA, and next update checkpoint (every 12 hours until berth discharge).

## 6. Responsibilities (RACI)

| Activity | `ANALYST` | `MANAGER` | `ADMIN` | `AUDITOR` |
|---|---|---|---|---|
| Detect delay & reconstruct timeline | R | A | I | I |
| Contact carrier & validate ETA | R | C | I | I |
| Create `notification_drafts` record | R | A | I | I |
| Approve customer communication & SLA escalation | I | R/A | C | I |
| Authorize expedited mode shift (> \$2,500) | C | R | A | I |
| Review closed delay audit logs | I | C | I | R/A |

*(R = Responsible, A = Accountable, C = Consulted, I = Informed)*

## 7. Escalation Rules

| Condition | Escalation Level | Target Owner | Response SLA |
|---|---|---|---|
| `STANDARD` shipment delayed > 24 hours past `promised_delivery_at` | L1 | Shift Lead / Senior Analyst | 8 hours |
| `PRIORITY` shipment projected > 24 hours late | L2 | Operations Manager | 4 hours |
| `CRITICAL` shipment projected to miss SLA (any variance > 0h) | L2 | Operations Manager | 2 hours |
| `CRITICAL` shipment already past `promised_delivery_at` (active breach) | L3 | VP of Operations & Account Director | 1 hour |
| Multi-shipment carrier outage affecting >= 5 active loads | L3 | Head of Carrier Relations | 2 hours |

See `SOP-003: Critical SLA Escalation Policy` for full escalation chain details.

## 8. Exceptions

- **Force Majeure / Geopolitical Closure:** When a port, canal, or airspace closes under government directive, document the official notice reference in the task record. SLA breach escalation continues internally for customer protection, even if financial penalty clauses are waived.
- **Customer-Requested Hold:** If a consignee asks to defer delivery, record written confirmation, update task notes, and do not classify as a carrier delay.

## 9. Compliance and Operational Controls

- Every ETA modification, escalation decision, and task closure must generate a traceable entry in `audit_logs` referencing the `user_id` and `shipment_id`.
- Unvalidated or AI-generated ETA estimates must never be transmitted to external customers without human review.
- Synthetic demo rule: all records generated in the CargoMind demonstration dataset carry `is_synthetic = true`.

## 10. Revision History

| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| `1.0` | `2025-10-15` | Global Freight Operations | Initial release of multi-mode delay management SOP. |
| `2.0` | `2026-04-01` | Operations Excellence Team | Added heuristic risk tier alignment (`SOP-007`) and approval gating (`SOP-009`). |
| `2.1` | `2026-09-01` | CargoMind Documentation Team | Added worked example for `PORT_CONGESTION` and standardized carrier response SLAs. |
