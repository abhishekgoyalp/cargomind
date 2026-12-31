# Critical SLA Escalation Policy

| Field | Value |
|---|---|
| **Document ID** | `SOP-003` |
| **Title** | Critical SLA Escalation Policy |
| **Version** | `1.4` |
| **Effective Date** | `2026-10-01` |
| **Review Cycle** | Semi-Annual (Next Review: `2027-04-01`) |
| **Owner** | Executive Operations & Service Delivery |
| **Category** | `sla` |
| **Access Level** | `INTERNAL` |
| **Organization** | CargoMind Logistics Operations (Fictional Prototype) |

> **Synthetic Prototype Notice:** This policy is a fictional document created for the CargoMind prototype dataset. All escalation roles, timelines, and commitments are synthetic examples.

---

## 1. Purpose

This policy defines priority levels, Service Level Agreement (SLA) breach conditions, mandatory response timelines, and the formal escalation hierarchy at CargoMind Logistics Operations. It ensures high-impact shipments — especially those belonging to `CRITICAL` tier customers — receive prompt executive visibility and decisive recovery action.

## 2. Scope

Applies to all customer shipments across `STANDARD`, `PRIORITY`, and `CRITICAL` service tiers, all operational incidents affecting promised delivery timestamps (`promised_delivery_at`), and all CargoMind personnel involved in incident triage and escalation.

## 3. Definitions

| Term | Definition |
|---|---|
| **SLA At-Risk** | An active (non-delivered) shipment where `current_eta > promised_delivery_at`, or a `CUSTOMS_HOLD`/`EXCEPTION` event exists within 48 hours of `promised_delivery_at`. |
| **SLA Breach** | A shipment where `actual_delivery_at > promised_delivery_at` (historical breach) OR current UTC time `> promised_delivery_at` while `actual_delivery_at IS NULL` (active breach). |
| **Escalation Level (L1–L4)** | Progressive tiers of operational authority with decreasing response windows and increasing expenditure limits. |
| **War Room** | Dedicated cross-functional bridge (Ops Manager, Carrier Relations, Broker, Account Lead) convened for unresolved L3/L4 escalations. |

## 4. Priority Levels and SLA Breach Definitions

| Shipment Priority | Typical Customer Tier | Typical Cargo Profile | Max Time to Acknowledge Risk | Max Time to Customer Update Draft |
|---|---|---|---|---|
| `CRITICAL` | `CRITICAL` | Life-safety medical devices, cold-chain pharma, factory line-down spares | **15 minutes** | **60 minutes** |
| `HIGH` | `PRIORITY` / `CRITICAL` | High-value electronics, urgent retail launches, regulated industrial parts | **60 minutes** | **4 hours** |
| `MEDIUM` | `PRIORITY` / `STANDARD` | Standard replenishment, industrial components | **4 hours** | **12 hours** |
| `LOW` | `STANDARD` | Non-urgent stock transfers, bulk palletized goods | **8 hours** | **24 hours** |

Cross-reference target transit windows in `REF-004: Customer SLA Matrix`.

## 5. Escalation Hierarchy and Response Timelines

### 5.1 Four-Tier Escalation Matrix

| Level | Title / Role | Trigger Conditions | Acknowledgment SLA | Update Cadence | Authority Limit |
|---|---|---|---|---|---|
| **L1** | Operations Analyst (`ANALYST`) | Risk score 30–59 (`MEDIUM`), single `STANDARD` shipment delayed < 24h, stale tracking 48–72h | 4 hours | Every 12 hours | Standard carrier inquiry; routine scheduling up to \$500 |
| **L2** | Operations Manager (`MANAGER`) | Risk score >= 60 (`HIGH`), any `PRIORITY` breach, any `CRITICAL` shipment projected to miss SLA, `CUSTOMS_HOLD` > 2h on `CRITICAL` | 1 hour (`CRITICAL`) / 2 hours (`PRIORITY`) | Every 4 hours | Approve customer emails (`SOP-009`); expedited local transport up to \$5,000 |
| **L3** | Director of Operations & Account Lead | Active breach on `CRITICAL` shipment, `CUSTOMS_HOLD` > 6h on `CRITICAL`, unresolved L2 > 8h, declared value > \$250,000 at risk | 30 minutes | Every 2 hours | Expedited air-lift / charter options up to \$25,000; carrier penalty escalation |
| **L4** | VP of Operations & Executive Sponsor | Multi-shipment outage (>= 5 `CRITICAL`/`PRIORITY` loads), regulatory/safety incident, unresolved L3 > 24h, potential contract termination | 15 minutes | Hourly war room | Unlimited emergency recovery authorization; executive-to-executive outreach |

### 5.2 Escalation Execution Checklist

When triggering an escalation to L2 or above:
1. Create an `ESCALATE_SLA_BREACH` task in `operational_tasks` assigned to the target escalation owner with `priority = CRITICAL` (for L2+ critical incidents).
2. Include a structured handoff summary:
   - `shipment_id`, `customer_id`, `customer_name`, `service_tier`, and `declared_value_usd`.
   - `carrier`, `transport_mode`, origin/destination lane, and `tracking_reference`.
   - `promised_delivery_at`, validated `current_eta`, and projected SLA variance (hours).
   - Latest verified event from `shipment_events` (type, time, location, source).
   - Heuristic risk score and active risk factors (`SOP-007`).
   - Proposed mitigation options with estimated cost and ETA improvement.
   - Link to pending customer draft in `notification_drafts`.
3. Log the escalation event in `audit_logs`.

## 6. De-escalation Criteria

An incident may step down one escalation level only when **all** of the following hold:
- Root cause is verified and resolved (e.g., `CUSTOMS_CLEARANCE` received or cargo departed on confirmed recovery sailing/flight).
- Validated `current_eta` is confirmed and communicated to the customer.
- No further carrier/customs holds or stale tracking gaps (> 24h for `CRITICAL`) remain.
- Approving Manager documents de-escalation justification in the `ESCALATE_SLA_BREACH` task notes.

Full incident closure requires either confirmed `DELIVERED` event with Proof of Delivery (POD) or formal customer acceptance of resolution.

## 7. Exceptions

- **Planned Holiday / Facility Closure:** Consignee holiday closures confirmed in advance pause delivery-attempt SLA timers once cargo is confirmed available at the destination hub.
- **Force Majeure:** External SLA credit penalties may be waived under contract force majeure clauses, **however internal escalation visibility (L2–L4) remains mandatory** to protect customer continuity.

## 8. Compliance and Operational Controls

- Every `CRITICAL` SLA breach triggers a mandatory **Post-Incident Review (PIR)** within **5 business days** of delivery (see `SOP-010`).
- Escalation logs and timestamps are audited monthly by `AUDITOR` roles to measure Mean Time to Escalate (MTTE) and Mean Time to Resolve (MTTR).
- Target KPI: >= 95% of `CRITICAL` at-risk shipments escalated within 60 minutes of risk detection.

## 9. Revision History

| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| `1.0` | `2025-09-01` | Service Delivery Team | Initial SLA escalation matrix. |
| `1.3` | `2026-05-15` | Executive Operations | Lowered L2/L3 acknowledgment windows for `CRITICAL` healthcare/pharma loads. |
| `1.4` | `2026-10-01` | CargoMind Documentation Team | Added structured handoff checklist and aligned with `SOP-002` customs hold thresholds. |
