# Carrier Directory

| Field | Value |
|---|---|
| **Document ID** | `REF-001` |
| **Title** | Carrier Directory |
| **Version** | `1.4` |
| **Effective Date** | `2026-09-01` |
| **Review Cycle** | Quarterly |
| **Owner** | Carrier Relations & Procurement |
| **Category** | `shipment_operations` |
| **Access Level** | `INTERNAL` |
| **Organization** | CargoMind Logistics Operations (Fictional Prototype) |

> **Synthetic Prototype Notice:** All carrier names, SCAC/IATA codes, contact addresses, SLA tiers, and reliability profiles in this directory are fictional and created exclusively for the CargoMind demonstration dataset.

---

## 1. Purpose

This reference directory catalogs all approved fictional logistics carriers operating within the CargoMind synthetic network, including supported transport modes, primary geographic lanes, tracking capabilities, escalation contacts, and service characteristics.

## 2. Scope

Applies to Operations Analysts, Operations Managers, and CargoMind AI agents executing `CONTACT_CARRIER` workflows (`SOP-001`) or analyzing carrier delay performance.

## 3. Approved Carrier Master List

| Carrier Name | Code | Modes Supported | Primary Regions / Lanes | EDI / Tracking Feed | Priority Desk Email | Escalation SLA (Critical) | Reliability Profile |
|---|---|---|---|---|---|---|---|
| **Apex Global Logistics** | `APX` | `OCEAN`, `AIR`, `ROAD` | Global multimodal (Asia–US, Asia–EU, Transatlantic) | `CARRIER_EDI`, `PORT_SYSTEM` | `priority-desk@apexglobal.example` | 2 hours | Balanced flagship; moderate port exposure |
| **BlueWave Maritime** | `BWM` | `OCEAN` | Trans-Pacific & Asia–Europe deep-sea container lanes | `CARRIER_EDI`, `PORT_SYSTEM` | `ops-escalation@bluewavemaritime.example` | 4 hours | High-volume ocean; elevated port-congestion risk |
| **AeroSwift Freight** | `ASF` | `AIR` | Transatlantic, Asia–EU, North America express hubs | `CARRIER_EDI`, `IOT_TELEMETRY` | `aog-desk@aeroswift.example` | 1 hour | Fast express air; seasonal winter weather exposure |
| **CrestLine Carriers** | `CLC` | `ROAD`, `RAIL` | North America & Continental Europe FTL/LTL/intermodal | `CARRIER_EDI`, `IOT_TELEMETRY` | `dispatch-lead@crestlinecarriers.example` | 2 hours | Strong regional ground; occasional border waits |
| **Meridian Air Cargo** | `MAC` | `AIR` | Global pharma, medical devices & precision electronics | `CARRIER_EDI`, `IOT_TELEMETRY` | `critical-care@meridianair.example` | 30 minutes | Premium cold-chain & critical air; lowest delay rate |
| **NordicStar Shipping** | `NSS` | `OCEAN`, `RAIL` | Northern Europe, Nordic ports, Baltic intermodal | `CARRIER_EDI`, `PORT_SYSTEM` | `desk@nordicstar.example` | 3 hours | Dependable schedule adherence; weather-resilient hubs |
| **PacificBridge Freight** | `PBF` | `OCEAN`, `ROAD` | Trans-Pacific West Coast ports (LA/Seattle) & inland dray | `CARRIER_EDI`, `PORT_SYSTEM` | `escalations@pacificbridge.example` | 2 hours | Competitive rate; highest historical delay rate on critical lanes |
| **TransContinental Rail** | `TCR` | `RAIL`, `ROAD` | Trans-Eurasian rail corridor & North America Class I intermodal | `CARRIER_EDI`, `WAREHOUSE_WMS` | `control-tower@tcrail.example` | 4 hours | Cost-efficient bulk intermodal; longer dwell recovery |

## 4. Escalation Contact Protocol

### 4.1 Required Information When Contacting a Carrier
Include the following in every escalation email or portal ticket (`CONTACT_CARRIER` task):
1. CargoMind `shipment_id` (e.g., `SHP-000123`) and carrier `tracking_reference`.
2. Origin/destination lane and `promised_delivery_at` (UTC).
3. Latest verified event (`event_type`, `event_time`, location).
4. Specific request: root cause code, confirmed berth/flight/departure slot, recovery ETA, and expedited options.
5. Customer service tier (`CRITICAL`, `PRIORITY`, `STANDARD`) — do **not** disclose customer internal contract rates or confidential commercial terms.

### 4.2 Escalation Contacts by Carrier Type
- **`AIR` Express / Pharma (`MAC`, `ASF`):** Escalate to AOG / Critical-Care Desk if flight departure slips > 4 hours or customs hold exceeds 2 hours.
- **`OCEAN` (`BWM`, `PBF`, `NSS`, `APX`):** Request terminal berth queue number, vessel IMO/voyage reference, free-time expiration date, and priority discharge feasibility.
- **`ROAD` / `RAIL` (`CLC`, `TCR`):** Confirm driver/equipment assignment, trailer/container seal number, border manifest status, and terminal grounding timestamp.

## 5. Carrier Governance Notes

- **Dual-Sourcing Guidance:** For `CRITICAL` medical or line-down shipments, Operations Managers should evaluate shifting ocean freight away from congested West Coast gateways or pre-staging air backup capacity with `Meridian Air Cargo` (`MAC`).
- **Performance Reviews:** Quarterly Carrier Business Reviews (QBRs) compare On-Time Delivery (OTD %), average SLA variance, stale-tracking frequency, and claims ratio across all 8 carriers.

## 6. Revision History

| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| `1.0` | `2025-10-01` | Carrier Relations | Initial synthetic carrier master directory. |
| `1.4` | `2026-09-01` | CargoMind Documentation Team | Added escalation SLAs, EDI feed mappings, and reliability profile notes. |
