# Shipment Event Glossary

| Field | Value |
|---|---|
| **Document ID** | `REF-003` |
| **Title** | Shipment Event Glossary |
| **Version** | `1.3` |
| **Effective Date** | `2026-08-01` |
| **Review Cycle** | Annual |
| **Owner** | Tracking Visibility & Data Governance |
| **Category** | `shipment_operations` |
| **Access Level** | `INTERNAL` |
| **Organization** | CargoMind Logistics Operations (Fictional Prototype) |

> **Synthetic Prototype Notice:** Standardized event taxonomy for CargoMind's synthetic `shipment_events.csv` table. Events represent simulated operational milestones, not live carrier observations.

---

## 1. Purpose

This glossary defines every valid `event_type` and `source` code stored in CargoMind's `shipment_events` table, clarifying operational meaning, expected sequence position, risk-scoring impact, and recommended analyst actions.

## 2. Scope

Applies to Operations Analysts, Data Engineers, Backend API developers, and CargoMind AI agents interpreting shipment timelines or computing risk scores.

## 3. Standard Lifecycle Milestone Events

| `event_type` | Category | Operational Meaning | Typical `source` | Expected Next Event(s) | Triggers Risk Score? |
|---|---|---|---|---|---|
| `BOOKING_CONFIRMED` | Booking | Carrier confirmed booking, equipment/space allocation, and initial promised delivery schedule. | `CARRIER_EDI`, `TMS_MANUAL` | `PICKED_UP` | No |
| `PICKED_UP` | Origin | Cargo collected from shipper facility or tender dock; custody transferred to carrier. | `WAREHOUSE_WMS`, `CARRIER_EDI` | `DEPARTED_ORIGIN` | No |
| `DEPARTED_ORIGIN` | Origin | Vessel sailed, flight departed, train left origin ramp, or linehaul truck departed origin terminal. | `CARRIER_EDI`, `PORT_SYSTEM` | `IN_TRANSIT`, `ARRIVED_HUB`, exception | No |
| `IN_TRANSIT` | Transit | Cargo actively moving along planned corridor; may post multiple checkpoints (mid-voyage, border, scan). | `CARRIER_EDI`, `IOT_TELEMETRY` | `ARRIVED_HUB`, `CUSTOMS_HOLD`, `WEATHER_DELAY`, `PORT_CONGESTION`, `DELAY_REPORTED` | No (unless stale > 48h) |
| `ARRIVED_HUB` | Hub / Port | Shipment arrived at intermediate trans-shipment hub, destination port, airport, or rail ramp. | `PORT_SYSTEM`, `CARRIER_EDI` | `CUSTOMS_CLEARANCE`, `CUSTOMS_HOLD`, `PORT_CONGESTION`, `OUT_FOR_DELIVERY` | No |
| `CUSTOMS_CLEARANCE` | Customs | Destination/transit customs authority formally released cargo for entry or onward movement. | `CUSTOMS_BROKER`, `PORT_SYSTEM` | `OUT_FOR_DELIVERY`, `IN_TRANSIT` | No (clears active hold) |
| `OUT_FOR_DELIVERY` | Final Mile | Freight loaded onto local delivery vehicle / drayage truck en route to consignee dock. | `CARRIER_EDI`, `WAREHOUSE_WMS` | `DELIVERED`, `DELIVERY_EXCEPTION` | No |
| `DELIVERED` | Closure | Final Proof of Delivery (POD) recorded; shipment complete. Must match `shipments.actual_delivery_at`. | `WAREHOUSE_WMS`, `CARRIER_EDI`, `TMS_MANUAL` | *(Terminal event)* | Resets risk to `0` |

## 4. Delay & Exception Events

| `event_type` | Category | Operational Meaning | Typical `source` | Risk Rule Trigger (`SOP-007`) | Linked SOP |
|---|---|---|---|---|---|
| `CUSTOMS_HOLD` | Customs Exception | Customs authority detained shipment pending inspection, duty payment, or missing compliance records. | `CUSTOMS_BROKER`, `PORT_SYSTEM` | **`+25`** (delay/exception event) | `SOP-002` |
| `DOCUMENTATION_REQUIRED` | Compliance Exception | Missing, incomplete, or inconsistent document (e.g., Commercial Invoice, Certificate of Origin, HS code) blocks release. | `CUSTOMS_BROKER`, `TMS_MANUAL` | **`+25`** (delay/exception event) | `SOP-002`, `REF-006` |
| `PORT_CONGESTION` | Transit Delay | Berth queue, terminal yard dwell, crane backlog, or rail-ramp congestion delaying discharge/gate-out. | `PORT_SYSTEM`, `CARRIER_EDI` | **`+25`** (delay/exception event) | `SOP-001` |
| `WEATHER_DELAY` | Transit Delay | Storm, ice, fog, typhoon, or flooding delaying departure, arrival, or flight/vessel routing. | `CARRIER_EDI`, `PORT_SYSTEM` | **`+25`** (delay/exception event) | `SOP-001` |
| `DELAY_REPORTED` | General Delay | Carrier or analyst confirmed schedule slip (mechanical, rolled booking, missed connection, driver shortage) revising ETA. | `CARRIER_EDI`, `TMS_MANUAL` | **`+25`** (delay/exception event) | `SOP-001` |
| `DELIVERY_EXCEPTION` | Final-Mile Exception | Failed delivery attempt, visible damage, shortage, refused receipt, or closed consignee facility. | `CARRIER_EDI`, `WAREHOUSE_WMS` | **`+25`** (delay/exception event) | `SOP-006` |

## 5. Event Source Codes

| `source` | Description | Authority Rank (1 = Highest) |
|---|---|---|
| `CUSTOMS_BROKER` | Licensed customs broker filing and release feed | 1 (customs events) |
| `PORT_SYSTEM` | Port / terminal operating system (berth, discharge, gate) | 2 (port/terminal events) |
| `WAREHOUSE_WMS` | Shipper/consignee warehouse management scan feed | 3 (pickup/POD) |
| `IOT_TELEMETRY` | GPS, shock, or temperature sensor telemetry stream | 4 (physical location/condition) |
| `CARRIER_EDI` | Automated carrier EDI 214 / 315 / FSU milestone messages | 5 (standard transit) |
| `TMS_MANUAL` | Human analyst entry verified via phone/email with carrier | 6 (requires audit log) |

## 6. Typical Event Sequence Examples

- **Clean Delivered Sequence:** `BOOKING_CONFIRMED` → `PICKED_UP` → `DEPARTED_ORIGIN` → `IN_TRANSIT` → `ARRIVED_HUB` → `CUSTOMS_CLEARANCE` → `OUT_FOR_DELIVERY` → `DELIVERED`.
- **Port Congestion Delay (e.g., `SHP-000123`):** `BOOKING_CONFIRMED` → `PICKED_UP` → `DEPARTED_ORIGIN` → `IN_TRANSIT` → `ARRIVED_HUB` → `PORT_CONGESTION` → `DELAY_REPORTED`.
- **Customs Hold Sequence (e.g., `SHP-000204`):** `BOOKING_CONFIRMED` → `PICKED_UP` → `DEPARTED_ORIGIN` → `IN_TRANSIT` → `ARRIVED_HUB` → `DOCUMENTATION_REQUIRED` → `CUSTOMS_HOLD`.
- **Delivery Exception Sequence (e.g., `SHP-000731`):** `BOOKING_CONFIRMED` → `PICKED_UP` → `DEPARTED_ORIGIN` → `IN_TRANSIT` → `ARRIVED_HUB` → `OUT_FOR_DELIVERY` → `DELIVERY_EXCEPTION`.

## 7. Revision History

| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| `1.0` | `2025-10-12` | Visibility Team | Initial event glossary. |
| `1.3` | `2026-08-01` | CargoMind Documentation Team | Added source authority ranking and risk-rule mapping (`SOP-007`). |
