# Delivery Exception Handling SOP

| Field | Value |
|---|---|
| **Document ID** | `SOP-006` |
| **Title** | Delivery Exception Handling SOP |
| **Version** | `1.5` |
| **Effective Date** | `2026-08-01` |
| **Review Cycle** | Annual (Next Review: `2027-08-01`) |
| **Owner** | Final-Mile & Claims Operations |
| **Category** | `shipment_operations` |
| **Access Level** | `INTERNAL` |
| **Organization** | CargoMind Logistics Operations (Fictional Prototype) |

> **Synthetic Prototype Notice:** Fictional procedure created for the CargoMind demonstration dataset. It does not represent Damco or any live carrier claims process.

---

## 1. Purpose

This SOP establishes standardized response procedures for delivery exceptions (`status = EXCEPTION` and `DELIVERY_EXCEPTION` events), including failed delivery attempts, visible cargo damage, short/over-counts, missing delivery documentation, and consignee-refused shipments.

## 2. Scope

Applies to all `AIR`, `OCEAN`, `ROAD`, and `RAIL` shipments entering final-mile delivery or terminal pickup across CargoMind Logistics Operations. Covers Analysts, Managers, Claims Coordinators, and Auditors.

## 3. Definitions

| Term | Definition |
|---|---|
| **Delivery Exception (`DELIVERY_EXCEPTION`)** | An event preventing clean Proof of Delivery (POD), such as refused freight, damaged packaging, missing pallet, or inaccessible facility. |
| **OS&D** | Over, Short, and Damaged — standard industry classification for freight count or condition discrepancies at delivery. |
| **Notation on POD** | Written exception statement signed by both driver and consignee on the delivery receipt before cargo is released. |
| **Return to Origin (RTO)** | Reverse-logistics movement returning undeliverable freight back to the shipper. |

## 4. Detailed Procedures

### 4.1 Exception Categories and Initial Actions

| Category | Immediate Operational Action | Mandatory Evidence | Target Resolution |
|---|---|---|---|
| **Failed Delivery Attempt** (closed dock / no appointment) | Contact consignee within 2 hours; verify receiving hours; re-schedule delivery slot | Driver arrival log, gate photo if available | 24 hours |
| **Visible Cargo Damage** | Halt uninspected breakdown; instruct consignee to note damage on POD **without** unconditional sign-off | High-resolution photos of outer/inner packaging, lot labels, trailer interior | 48 hours (claim opened in 24h) |
| **Shortage / Missing Pieces** | Verify piece count against Packing List & BOL; request dock check at last hub (`ARRIVED_HUB`) | Tally sheet, BOL, hub scan logs | 24–72 hours |
| **Consignee Refusal** | Obtain written refusal reason; halt reverse shipment until shipper approves re-delivery, salvage, or RTO | Signed refusal receipt, shipper written instruction | 24 hours |
| **Missing Delivery Docs** | Obtain replacement Packing List, COA, or temperature log from shipper; email destination dock | Corrected PDF documentation | 4–12 hours |
| **Temperature / Shock Excursion** (`CRITICAL` / Pharma) | Quarantine cargo at destination cold room; pull `IOT_TELEMETRY` excursion log; alert QA | Calibrated logger CSV, QA quarantine receipt | Immediate (<= 2 hours) |

### 4.2 Step-by-Step Exception Workflow

1. **Log Exception Task:** Open an `INVESTIGATE_EXCEPTION` task linked to the `shipment_id` within **1 hour** (`CRITICAL`/`PRIORITY`) or **4 hours** (`STANDARD`).
2. **Freeze Premature Closure:** Do **not** set `status = DELIVERED` or populate `actual_delivery_at` until the exception is resolved and clean or formally accepted POD is obtained.
3. **Collect Evidence Package:** Store carrier incident number, OS&D report, piece count confirmation, and photographic evidence reference inside the task description.
4. **Coordinate Disposition:** Obtain written disposition from the shipper/customer before authorizing:
   - Re-delivery attempt (confirm who covers re-delivery accessorial charges).
   - Partial delivery acceptance (document accepted vs. rejected units).
   - Temporary hub storage (monitor free-time limit, typically 3 business days).
   - Return to Origin (`RTO`) or authorized disposal.
5. **Draft Customer Notification:** Create a `notification_drafts` record (`PENDING_APPROVAL`, see `SOP-004` & `SOP-009`) explaining verified facts, next steps, and requested disposition — without admitting legal liability.
6. **File Preliminary Carrier Notice of Claim:** For damage/loss, submit written notice to the carrier within **48 hours** (to preserve statutory liability rights under CMR, Montreal Convention, Hague-Visby, or Carmack frameworks).

### 4.3 Claims Protection Timelines (Reference)

| Mode | Apparent Damage Notice | Concealed Damage Notice | Formal Claim Window |
|---|---|---|---|
| `AIR` (Montreal Convention) | At delivery on AWB | 14 calendar days | 21 days (delay) / 2 years (suit) |
| `OCEAN` (Hague-Visby / COGSA) | At delivery on BOL | 3 calendar days | 1 year |
| `ROAD` (EU CMR / US Carmack) | At delivery on CMR/BOL | 7 days (CMR) / 15 days (standard practice) | 9 months (US) / 1 year (CMR) |
| `RAIL` | At delivery on waybill | 3–7 business days | 9 months |

*(Verify exact contract terms for each shipment; synthetic reference only.)*

## 5. Responsibilities

- **Operations Analyst (`ANALYST`):** Detect `DELIVERY_EXCEPTION`, create `INVESTIGATE_EXCEPTION` task, gather OS&D evidence, coordinate re-delivery slots.
- **Operations Manager (`MANAGER`):** Approve disposition instructions, authorize re-delivery/RTO charges, approve customer emails, trigger L3 escalation for high-value damage.
- **Auditor (`AUDITOR`):** Audit closed exceptions for signed POD notations and timely notice of claim.

## 6. Escalation Rules

| Condition | Escalation Level | Target Owner | SLA |
|---|---|---|---|
| Declared value > \$50,000 damaged or missing | L2 | Operations Manager + Claims Lead | 2 hours |
| Declared value > \$250,000 or total loss / theft suspected | L3 | Director of Ops + Legal + Insurer | 1 hour |
| Temperature excursion on medical/pharma cargo (`CRITICAL`) | L3 | Director of Ops + Customer QA | 30 minutes |
| Unresolved consignee refusal > 48 hours (accruing storage) | L2 | Operations Manager + Account Lead | 4 hours |

## 7. Exceptions

- **Authorized Salvage / Destruction:** Perishable or hazardous cargo damaged beyond safe handling may be disposed of locally only with written customer AND insurer/carrier release (unless mandated immediately by public safety authorities).

## 8. Compliance and Operational Controls

- Never alter or discard original BOL/POD documents or photographic evidence.
- Every disposition decision, partial acceptance, and claim notice must be recorded in `audit_logs`.
- All customer communications regarding damage must avoid unauthorized settlement promises (`SOP-004`).

## 9. Revision History

| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| `1.0` | `2025-11-10` | Final-Mile Team | Initial delivery exception SOP. |
| `1.5` | `2026-08-01` | CargoMind Documentation Team | Added OS&D evidence matrix, claims protection timelines, and pharma excursion escalation. |
