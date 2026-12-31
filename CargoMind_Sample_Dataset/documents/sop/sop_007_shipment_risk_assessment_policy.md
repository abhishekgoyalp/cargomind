# Shipment Risk Assessment Policy

| Field | Value |
|---|---|
| **Document ID** | `SOP-007` |
| **Title** | Shipment Risk Assessment Policy |
| **Version** | `1.3` |
| **Effective Date** | `2026-10-15` |
| **Review Cycle** | Semi-Annual (Next Review: `2027-04-15`) |
| **Owner** | Operational Risk & AI Analytics |
| **Category** | `risk_management` |
| **Access Level** | `INTERNAL` |
| **Organization** | CargoMind Logistics Operations (Fictional Prototype) |

> **Synthetic Prototype Notice & Model Disclaimer:** The risk scoring logic described in this policy is a **transparent heuristic demonstration score**, NOT a trained machine-learning predictive model, NOT a statistically calibrated delay probability, and NOT an official Damco methodology.

---

## 1. Purpose

This policy defines CargoMind's transparent, rule-based operational risk scoring framework, risk indicator definitions, risk category thresholds, and mandatory operational recommendations per risk level.

## 2. Scope

Applies to all active (non-delivered) shipments evaluated by the **CargoMind Risk Analysis Agent**, operations dashboards, and triage analysts. Delivered shipments (`status = DELIVERED` with `actual_delivery_at` populated) receive an informational risk score of `0` (`LOW` / Closed).

## 3. Definitions

| Term | Definition |
|---|---|
| **Heuristic Risk Score** | Deterministic additive score computed from five observable operational signals relative to the evaluation timestamp (dataset reference snapshot: `2026-12-30T12:00:00Z`). |
| **Raw Score vs. Display Score** | Raw sum ranges from `0` to `120` (all five factors active). Optional UI display may cap at `100` while retaining raw factor breakdown for transparency. |
| **Risk Factor** | One of the five binary boolean rules contributing points to a shipment's risk score. |
| **Stale Tracking Event** | Latest `shipment_events.event_time` is older than 48 hours relative to the evaluation timestamp on an active shipment. |

## 4. Heuristic Risk Scoring Logic

### 4.1 Five Additive Rules

| # | Risk Indicator | Condition (Evaluated on Non-Delivered Shipments) | Points | Data Source |
|---|---|---|---|---|
| 1 | **Past Promised Delivery Date** | `actual_delivery_at IS NULL` AND `evaluation_time > promised_delivery_at` | **`+50`** | `shipments` |
| 2 | **Delay or Exception Event** | Shipment has any event in `(` `DELAY_REPORTED`, `PORT_CONGESTION`, `WEATHER_DELAY`, `CUSTOMS_HOLD`, `DELIVERY_EXCEPTION`, `DOCUMENTATION_REQUIRED` `)` OR `status IN ('DELAYED', 'CUSTOMS_HOLD', 'EXCEPTION')` | **`+25`** | `shipment_events` / `shipments` |
| 3 | **ETA Later Than Promised Delivery** | `current_eta > promised_delivery_at` | **`+20`** | `shipments` |
| 4 | **Stale Tracking Event** | Active shipment (`status != 'BOOKED'` and `actual_delivery_at IS NULL`) with no event in `> 48 hours` before `evaluation_time` | **`+15`** | `shipment_events` |
| 5 | **Critical Customer Tier** | Associated customer has `service_tier = 'CRITICAL'` | **`+10`** | `customers` |

Maximum possible raw score: `50 + 25 + 20 + 15 + 10 = 120`.

### 4.2 Risk Categories and Mandatory Actions

| Risk Category | Raw Score Range | Operational Priority | Recommended Operational Actions |
|---|---|---|---|
| **`HIGH`** | **`>= 60`** | Immediate Intervention | Open `ESCALATE_SLA_BREACH` (if `CRITICAL`/`PRIORITY`) + `CONTACT_CARRIER` / `REQUEST_CUSTOMS_UPDATE`; validate ETA (`SOP-001`); prepare proactive customer email draft (`PENDING_APPROVAL`, `SOP-004`); notify `MANAGER` within 1 hour (`CRITICAL`) or 2 hours (`PRIORITY`). |
| **`MEDIUM`** | **`30 – 59`** | Active Monitoring & Preventive Triage | Open `REVIEW_ETA` or `INVESTIGATE_EXCEPTION`; verify latest event source (`SOP-005`); prepare standby mitigation options; review at next shift handoff (within 4–8 hours). |
| **`LOW`** | **`< 30`** | Standard Monitoring | Continue automated EDI/port tracking per `SOP-005` cadence; no escalation required unless a new exception event posts. |

### 4.3 Worked Scoring Examples

| Shipment Scenario | Rule 1 (+50) | Rule 2 (+25) | Rule 3 (+20) | Rule 4 (+15) | Rule 5 (+10) | Raw Score | Category |
|---|---|---|---|---|---|---|---|
| **`SHP-000123`** — Critical ocean shipment, past promised, `PORT_CONGESTION` + `DELAY_REPORTED`, ETA > promised, fresh update | +50 | +25 | +20 | 0 | +10 | **105** | `HIGH` |
| **`SHP-000442`** — Critical ocean shipment, stale 96h, ETA > promised, not yet past promised | 0 | 0 | +20 | +15 | +10 | **45** *(or +25 if delay event -> 70)* | `MEDIUM` / `HIGH` |
| **`SHP-000688`** — Critical air shipment, not yet past promised, `DELAY_REPORTED`, ETA > promised | 0 | +25 | +20 | 0 | +10 | **55** | `MEDIUM` |
| **`SHP-000512`** — Delivered on time | 0 | 0 | 0 | 0 | 0 | **0** | `LOW` (Closed) |

## 5. Interpreting Limitations & Communicating Risk

When presenting risk scores in the CargoMind assistant UI or reports:
1. Always show the **exact contributing factors** alongside the numeric score (explainability requirement).
2. State explicitly that the score is a **rule-based operational heuristic**, not a probability (e.g., never say *"there is an 85% probability of delay"*).
3. Never expose raw internal numeric risk scores in outbound customer emails (`SOP-004`).

## 6. Responsibilities

- **Risk Analysis Agent (AI) & Analyst (`ANALYST`):** Compute scores transparently, explain each triggered factor, and surface recommended SOP-aligned actions.
- **Operations Manager (`MANAGER`):** Review `HIGH` risk queue each shift, authorize escalations, and approve customer notifications.
- **Admin (`ADMIN`):** Maintain reference timestamps, threshold configuration, and version control of scoring rules.
- **Auditor (`AUDITOR`):** Validate score reproducibility against underlying database records.

## 7. Escalation Rules

- Any `HIGH` risk shipment (`>= 60`) with `service_tier = 'CRITICAL'` must escalate to **L2 (`MANAGER`) immediately**, and **L3 (Director)** if `past_promised_delivery` is true (`SOP-003`).
- Any `HIGH` risk cluster of >= 5 shipments sharing the same carrier or hub triggers a **Carrier / Hub Risk Advisory**.

## 8. Exceptions

- **Recently Booked Shipments (`status = BOOKED`):** Do not accrue stale-tracking points (`+15`) prior to scheduled pickup window.
- **Data Anomalies:** If a missing/corrupt timestamp causes an artificial score jump, verify via `SOP-008: Data Quality and Validation Policy` before escalating externally.

## 9. Compliance and Operational Controls

- Policy changes altering rule weights require sign-off from Operations Leadership and a version bump recorded in Revision History.
- Keep `risk_scoring_reference.md` synchronized with this SOP at all times.

## 10. Revision History

| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| `1.0` | `2026-02-01` | Operational Risk Team | Initial 5-factor transparent heuristic framework. |
| `1.3` | `2026-10-15` | CargoMind Documentation Team | Added raw vs. display score guidance, worked examples, and non-probabilistic disclosure rule. |
