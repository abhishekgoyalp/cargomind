# Customs Clearance and Hold SOP

| Field | Value |
|---|---|
| **Document ID** | `SOP-002` |
| **Title** | Customs Clearance and Hold SOP |
| **Version** | `2.0` |
| **Effective Date** | `2026-08-15` |
| **Review Cycle** | Annual (Next Review: `2027-08-15`) |
| **Owner** | Trade Compliance & Customs Operations |
| **Category** | `customs` |
| **Access Level** | `INTERNAL` |
| **Organization** | CargoMind Logistics Operations (Fictional Prototype) |

> **Synthetic Prototype Notice:** This document is a fictional operational policy created for the CargoMind demonstration dataset. It does not constitute legal trade advice or an official policy of Damco or any customs authority.

---

## 1. Purpose

This SOP defines the mandatory procedures for managing cross-border customs clearance, resolving `CUSTOMS_HOLD` and `DOCUMENTATION_REQUIRED` events, coordinating with licensed customs brokers, preventing demurrage/detention charges, and escalating critical shipments stuck in customs.

## 2. Scope

This SOP applies to all international shipments (`AIR`, `OCEAN`, `ROAD`, and `RAIL`) crossing customs jurisdictions handled by CargoMind Logistics Operations, including import, export, and bonded transit entries. It applies to Analysts, Operations Managers, Compliance Auditors, and external broker coordinators.

## 3. Definitions

| Term | Definition |
|---|---|
| **Customs Hold (`CUSTOMS_HOLD`)** | Administrative or physical detention of cargo by a customs authority pending document verification, inspection, duty payment, or regulatory approval. |
| **Documentation Required (`DOCUMENTATION_REQUIRED`)** | Exception indicating a missing, expired, illegible, or inconsistent shipping/compliance document required for release. |
| **Commercial Invoice (CI)** | Legal valuation document detailing seller, buyer, HS codes, unit prices, currency, Incoterms, and country of origin. |
| **HS Code** | Harmonized System tariff classification code (minimum 6 digits globally; 8–10 digits for destination import filing). |
| **Demurrage / Detention** | Port/terminal storage fees (demurrage) or equipment usage fees (detention) incurred once carrier free time expires. |
| **Free Time** | Number of calendar or business days a container/shipment may sit at a terminal without storage penalties (typically 3–5 days for `OCEAN`, 24–48 hours for `AIR`). |

## 4. Detailed Procedures

### 4.1 Pre-Arrival Filing Verification

To minimize holds, verify pre-arrival documentation prior to destination arrival:
- **`OCEAN`:** Complete document pack verified at least **72 hours** before vessel ETA (including ISF/ENS advance security filings where applicable).
- **`AIR`:** Complete document pack verified at least **12 hours** prior to flight departure.
- **`ROAD` / `RAIL`:** Electronic manifest and border entry submitted at least **6 hours** before frontier arrival.

Mandatory document checklist references `REF-006: Customs Documentation Checklist`.

### 4.2 Hold Categories and Resolution Playbooks

| Hold Category | Typical Trigger | Primary Owner | Resolution Steps | Target Turnaround |
|---|---|---|---|---|
| **Missing / Mismatched Docs** | Missing Certificate of Origin, invoice/packing-list weight mismatch, missing signature | Analyst + Shipper | Request corrected PDF from shipper/consignee; validate fields; transmit to broker within 2 hours | 4–12 hours |
| **HS Code / Valuation Query** | Ambiguous product description, under-valuation alert | Trade Compliance / Broker | Obtain technical spec sheet & purchase order; confirm tariff classification; submit formal response | 12–24 hours |
| **Duty / Tax Payment Pending** | Unpaid import duties, VAT, or missing importer bond | Finance / Consignee | Confirm IOR (Importer of Record) payment status; obtain wire receipt / bond endorsement; notify broker | 4–8 hours |
| **X-Ray / Non-Intrusive Inspection (NII)** | Random or risk-scored scan hold | Carrier / Terminal | Confirm scan appointment window; monitor port system every 4 hours; track free-time clock | 24–48 hours |
| **Physical / Intensive Exam** | Discrepancy found on scan or regulated commodity (medical, food, hazmat) | Broker + Authority | Coordinate devanning exam station appointment; retain exam report; monitor cargo condition | 2–5 business days |
| **Partner Agency Hold** | FDA, CE, agricultural, or dual-use export licensing hold | Compliance Specialist | Provide agency registration/certificates (e.g., medical device clearance, phytosanitary cert) | 24–72 hours |

### 4.3 Step-by-Step Customs Hold Response

1. **Confirm Hold Code & Authority:** Inspect the `shipment_events` entry (source `CUSTOMS_BROKER` or `PORT_SYSTEM`) and record the entry number, holding agency, and exact deficiency code.
2. **Create Operational Task:** Immediately create a `REQUEST_CUSTOMS_UPDATE` task linked to the `shipment_id`. For `CRITICAL` shipments, also create `ESCALATE_SLA_BREACH` if free time or promised delivery is threatened.
3. **Notify Importer/Shipper for Docs:** If caused by missing documents, prepare a `notification_drafts` email requesting the specific missing item(s) with a firm submission deadline (within **4 hours** for `CRITICAL` tier). Submit for approval per `SOP-009`.
4. **Track Demurrage Free-Time Clock:** Calculate remaining free days/hours. Flag the shipment for Manager review if fewer than **24 hours** of free time remain.
5. **Broker Escalation Cadence:**
   - `CRITICAL`: Follow up every **2 hours** during business hours (and verify after-hours duty broker coverage).
   - `PRIORITY`: Follow up every **6 hours**.
   - `STANDARD`: Follow up once per business day (**24 hours**).
6. **Confirm Release & Hand-off:** Once `CUSTOMS_CLEARANCE` event posts, immediately verify carrier release (`freight release` + `customs release`), confirm drayage/delivery booking, and recalculate `current_eta`.

## 5. Escalation Rules for Critical Shipments Stuck in Customs

When a **`CRITICAL` customer shipment** enters `CUSTOMS_HOLD`, apply the following accelerated escalation sequence:

| Elapsed Hold Duration | Escalation Level | Escalated To | Mandatory Action |
|---|---|---|---|
| **0 – 2 hours** | L1 | Senior Ops Analyst + Customs Broker Desk | Open `REQUEST_CUSTOMS_UPDATE`, verify entry number & exact hold reason, validate complete doc pack (`REF-006`). |
| **> 2 hours (or missing critical doc)** | L2 | Operations Manager + Trade Compliance Lead | Escalate directly to broker branch supervisor; verify after-hours clearance options; draft proactive customer update (`PENDING_APPROVAL`, `SOP-004`). |
| **> 6 hours (active SLA breach risk)** | L3 | Director of Operations + Account Executive | Request formal customs expedite memo (if medical/humanitarian/line-down); approve standby expedited final-mile transport; trigger `SOP-003` executive briefing. |
| **> 24 hours** | L4 | VP of Operations + Legal / Trade Counsel | Conduct daily war-room call with broker VP, carrier, and customer; evaluate bonded release or partial re-export alternatives; log formal incident report (`SOP-010`). |

> **Key Rule:** For `CRITICAL` medical or line-down shipments, **do not wait** for the 2-hour mark to notify the Operations Manager if the hold is accompanied by `DOCUMENTATION_REQUIRED` or if `promised_delivery_at` is within 24 hours — escalate to **L2 immediately**.

## 6. Responsibilities

- **Operations Analyst (`ANALYST`):** Monitor pre-arrival filings, open `REQUEST_CUSTOMS_UPDATE` tasks, gather missing shipper documents, and track release events.
- **Operations Manager (`MANAGER`):** Own L2 escalations, authorize demurrage mitigation / expedited drayage, and approve customer notifications.
- **Trade Compliance Specialist / Broker:** Advise on HS codes, valuation, partner agency permits, and submit legal filings to customs authorities.
- **Compliance Auditor (`AUDITOR`):** Perform quarterly audits of customs hold resolution times and document completeness.

## 7. Exceptions

- **Government-Mandated Physical Exam:** Cargo cannot be moved or expedited by CargoMind or the carrier while under sovereign agency seal. Document official hold notices in the task log.
- **Sanctions / Denied Party Hit:** Immediately freeze all movement, cease external communication, and escalate to Legal/Trade Counsel. Never instruct a broker to bypass screening.

## 8. Compliance and Operational Controls

- Retain customs entry packets, commercial invoices, certificates of origin, and release confirmations for a minimum of **5 years** (or longer where required by local law).
- Never alter declared values, HS codes, or country of origin solely to accelerate clearance or reduce duties.
- Ensure all draft communications disclosing customs exam details undergo approval (`SOP-009`) before external release.

## 9. Revision History

| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| `1.0` | `2025-11-01` | Trade Compliance Team | Initial global customs clearance SOP. |
| `2.0` | `2026-08-15` | CargoMind Documentation Team | Added accelerated 4-tier escalation table for `CRITICAL` shipments stuck in customs and free-time tracking rules. |
