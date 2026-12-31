# Logistics Incident Case Studies

| Field | Value |
|---|---|
| **Document ID** | `REF-007` |
| **Title** | Logistics Incident Case Studies |
| **Version** | `1.2` |
| **Effective Date** | `2026-11-01` |
| **Review Cycle** | Semi-Annual |
| **Owner** | Operations Excellence & Training |
| **Category** | `risk_management` |
| **Access Level** | `INTERNAL` |
| **Organization** | CargoMind Logistics Operations (Fictional Prototype) |

> **Synthetic Prototype Notice:** All case studies below are fictional educational scenarios modeled after the CargoMind synthetic dataset. Names, IDs, timelines, and outcomes are simulated for demonstration and RAG retrieval.

---

## 1. Purpose

This reference compiles realistic fictional incident case studies showing how CargoMind Logistics Operations applies its SOPs (`SOP-001` through `SOP-010`), heuristic risk scoring, carrier escalation, and human-in-the-loop approvals to resolve complex logistics disruptions.

## 2. Scope

Used for analyst onboarding, Post-Incident Review benchmarking, and contextual RAG guidance for the CargoMind assistant.

---

## Case Study 1: Critical Ocean Port Congestion (`SHP-000123`)

- **Profile:** `Helios MedTech Systems` (`CUST-001`, `CRITICAL` tier) · `OCEAN` · `Shanghai, CN` → `Los Angeles, US` · Carrier: `PacificBridge Freight` · Product: `Medical Equipment` (\$428,500 declared value).
- **What Happened:** After an otherwise normal Pacific voyage, the vessel entered Long Beach anchorage and posted `PORT_CONGESTION` due to a 4-day terminal berth queue and chassis shortage. `DELAY_REPORTED` followed, pushing `current_eta` 5+ days past `promised_delivery_at`.
- **Heuristic Risk Score (`SOP-007`):**
  - Past promised delivery (`+50`) + Delay/exception event (`+25`) + ETA > promised (`+20`) + `CRITICAL` tier (`+10`) = **`105` (`HIGH`)**.
- **SOPs Applied:** `SOP-001` (Delay Management), `SOP-003` (Critical SLA Escalation — **L3** active breach), `SOP-004` (Customer Communication), `SOP-009` (HITL Draft Approval).
- **Response & Lessons Learned:**
  1. Opened `ESCALATE_SLA_BREACH`, `CONTACT_CARRIER`, and `NOTIFY_CUSTOMER` tasks within 15 minutes.
  2. Requested priority berth discharge slot and evaluated partial air-freight split for urgent hospital components.
  3. Drafted transparent customer email (`PENDING_APPROVAL`) with verified berth queue facts and 12-hour update cadence.
  4. **Takeaway:** On `CRITICAL` Trans-Pacific ocean lanes during Q4 peak, pre-book drayage and evaluate dual-mode safety stock before vessel arrives within 5 days of port.

---

## Case Study 2: Ocean Customs Hold — Missing Certificate of Origin (`SHP-000204`)

- **Profile:** `Vanguard Industrial Robotics` (`CUST-002`, `CRITICAL` tier) · `OCEAN` · `Shenzhen, CN` → `Rotterdam, NL` · Carrier: `BlueWave Maritime`.
- **What Happened:** Prior to terminal release, the customs broker posted `DOCUMENTATION_REQUIRED` followed by `CUSTOMS_HOLD`. Review revealed a missing Certificate of Origin and a 2-digit HS code discrepancy between the Commercial Invoice and supplier spec sheet.
- **SOPs Applied:** `SOP-002` (Customs Clearance & Hold), `REF-006` (Customs Documentation Checklist), `SOP-003` (L2/L3 acceleration for `CRITICAL` holds > 2h / > 6h).
- **Response & Lessons Learned:**
  1. Escalated directly to L2 (`MANAGER` + Trade Compliance Lead) rather than waiting for the 2-hour clock, because missing documentation accompanied a `CRITICAL` shipment.
  2. Sent shipper a `PENDING_APPROVAL` email listing exact mismatched fields with a 4-hour turnaround target.
  3. Tracked the Rotterdam terminal demurrage free-time clock (3–5 business days) continuously until corrected PDFs cleared review.
  4. **Takeaway:** Enforce the 72-hour pre-arrival `OCEAN` filing check (`SOP-002` Section 4.1) and the 6-point cross-check table (`REF-006`) prior to departure.

---

## Case Study 3: Air Cargo Winter Weather Disruption (`SHP-000317`)

- **Profile:** `Aurora BioPharma Ltd` (`CUST-003`, `PRIORITY` tier) · `AIR` · `Chicago, US` → `London, UK` · Carrier: `AeroSwift Freight`.
- **What Happened:** Severe winter ice forced Chicago O'Hare cargo apron closures, triggering `WEATHER_DELAY` and rolling the load off its overnight freighter flight.
- **SOPs Applied:** `SOP-001` (Weather mitigation), `SOP-005` (4–6h air monitoring cadence), `REF-005` (seasonal ORD winter buffer).
- **Response & Lessons Learned:**
  1. Confirmed apron reopening bulletin and protected shipment on the earliest next-day flight rather than speculating on ETA.
  2. Verified cold-chain storage stability at carrier origin warehouse (zero temperature excursion).
  3. Updated `current_eta` with a +12h winter breakdown buffer before preparing the customer advisory.
  4. **Takeaway:** Force majeure weather events may waive carrier delay penalties, **but internal escalation and proactive customer updates remain mandatory**.

---

## Case Study 4: Stale Tracking Blind Spot on Trans-Pacific Lane (`SHP-000442`)

- **Profile:** `Apex Precision Electronics` (`CUST-004`, `CRITICAL` tier) · `OCEAN` · `Busan, KR` → `Seattle, US` · Carrier: `PacificBridge Freight`.
- **What Happened:** No tracking event posted for ~96 hours during approach to Tacoma/Seattle, pushing `current_eta` slightly past `promised_delivery_at`.
- **Heuristic Risk Factors (`SOP-007`):** Stale tracking (`+15`) + ETA > promised (`+20`) + `CRITICAL` tier (`+10`) (+ `+25` if delay event follows).
- **SOPs Applied:** `SOP-005` (Stale Tracking Investigation), `SOP-008` (never fabricate intermediate events).
- **Response & Lessons Learned:**
  1. Checked `CARRIER_EDI` re-poll and `PORT_SYSTEM` vessel AIS before assuming cargo delay.
  2. Logged `CONTACT_CARRIER` task and posted verified `TMS_MANUAL` update with carrier desk confirmation number.
  3. **Takeaway:** Distinguish benign mid-ocean radio silence from late-voyage blind spots occurring within 72 hours of ETA.

---

## Case Study 5: Delivery Exception — Damaged Outer Packaging (`SHP-000731`)

- **Profile:** `Kestrel Automotive Parts` (`CUST-006`, `PRIORITY` tier) · `ROAD` · `Monterrey, MX` → `Detroit, US` · Carrier: `CrestLine Carriers`.
- **What Happened:** Consignee refused 2 of 6 pallets at Detroit dock due to crushed outer cartons and logged `DELIVERY_EXCEPTION`.
- **SOPs Applied:** `SOP-006` (Delivery Exception & OS&D), `SOP-004` (liability-safe customer notice).
- **Response & Lessons Learned:**
  1. Kept `status = EXCEPTION` and left `actual_delivery_at = NULL` (preventing premature closure per `SOP-008`).
  2. Captured signed POD exception notation and high-res photos within 2 hours; filed preliminary carrier notice of claim within 48 hours.
  3. Coordinated partial acceptance for the 4 intact pallets and replacement dispatch for the 2 damaged pallets after written shipper disposition.

---

## 3. Summary Cross-Reference

| Case Study | Shipment ID | Primary Issue | Key SOPs |
|---|---|---|---|
| Port Congestion Breach | `SHP-000123` | `PORT_CONGESTION`, `DELAY_REPORTED` | `SOP-001`, `SOP-003`, `SOP-004`, `SOP-007` |
| Missing Customs Docs | `SHP-000204` | `DOCUMENTATION_REQUIRED`, `CUSTOMS_HOLD` | `SOP-002`, `REF-006`, `SOP-003` |
| Air Winter Ice Storm | `SHP-000317` | `WEATHER_DELAY` | `SOP-001`, `SOP-005`, `REF-005` |
| Stale Tracking Gap | `SHP-000442` | No event > 48h | `SOP-005`, `SOP-007`, `SOP-008` |
| Damaged Partial Receipt | `SHP-000731` | `DELIVERY_EXCEPTION` | `SOP-006`, `SOP-004`, `SOP-008` |

## 4. Revision History

| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| `1.0` | `2026-03-01` | Operations Excellence | Initial fictional incident library. |
| `1.2` | `2026-11-01` | CargoMind Documentation Team | Added 5 hero case studies mapped directly to CargoMind sample dataset IDs. |
