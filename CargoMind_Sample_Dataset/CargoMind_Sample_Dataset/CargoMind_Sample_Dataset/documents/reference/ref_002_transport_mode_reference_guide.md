# Transport Mode Reference Guide

| Field | Value |
|---|---|
| **Document ID** | `REF-002` |
| **Title** | Transport Mode Reference Guide |
| **Version** | `1.2` |
| **Effective Date** | `2026-07-15` |
| **Review Cycle** | Annual |
| **Owner** | Global Network Planning |
| **Category** | `shipment_operations` |
| **Access Level** | `INTERNAL` |
| **Organization** | CargoMind Logistics Operations (Fictional Prototype) |

> **Synthetic Prototype Notice:** Operational reference guide created for the CargoMind prototype dataset. All transit benchmarks and cost multipliers are illustrative synthetic estimates.

---

## 1. Purpose

This guide defines the four transport modes supported by CargoMind (`AIR`, `OCEAN`, `ROAD`, and `RAIL`), outlining operational characteristics, typical transit times, primary disruption risks, tracking cadences, documentation needs, and mode-shift recommendations.

## 2. Scope

Applies to Operations Analysts, Planners, Managers, and CargoMind AI agents evaluating ETA validity, delay mitigation options, or mode-shift trade-offs.

## 3. Mode Comparison Matrix

| Dimension | `AIR` | `OCEAN` | `ROAD` | `RAIL` |
|---|---|---|---|---|
| **Typical Speed / Transit** | 1 – 6 days (global) | 14 – 38 days (intercontinental) | 1 – 8 days (regional/cross-border) | 5 – 18 days (continental/intermodal) |
| **Relative Freight Cost** | Very High (4×–8× ocean) | Low (baseline 1×) | Moderate (2×–3× ocean) | Low–Moderate (1.3×–1.8× ocean) |
| **Weight / Volume Sweet Spot** | High-value, light, urgent (< 2,500 kg typical) | Heavy, bulky, palletized/FCL (> 2,000 kg) | Flexible palletized FTL/LTL door-to-door | Heavy dry bulk & container intermodal |
| **Typical Product Categories** | Pharma, Medical Devices, Semiconductors, Urgent Spares | Retail, Industrial Machinery, Chemicals, Automotive Parts | Consumer Goods, Auto Parts, Regional Distribution | Industrial Steel/Equipment, Consumer Bulk, Auto |
| **Primary Delay Drivers** | Severe weather, hub congestion, flight cancellations | Port congestion, rolled sailings, customs exams, canal/route disruptions | Traffic, weather, border waits, driver shortages, closed docks | Ramp congestion, track maintenance, border gauge transfers |
| **Customs Free Time** | 24 – 48 hours (strict) | 3 – 5 business days (terminal) | N/A (live border crossing) | 48 – 72 hours (rail ramp) |
| **Primary Transport Doc** | Air Waybill (`AWB` / `MAWB` / `HAWB`) | Ocean Bill of Lading (`BOL` / `MBL` / `HBL`) | CMR (EU) / Road BOL (NA) | Rail Consignment Note (`CIM` / `SMGS`) |
| **Monitoring Cadence (`CRITICAL`)** | Every 4 hours | Every 12 hours | Every 4 hours | Every 12 hours |

## 4. Operational Characteristics & Mitigation Notes

### 4.1 `AIR` Freight
- **Best for:** Life-safety medical devices, cold-chain pharmaceuticals, factory line-down spares, and high-value electronics (`declared_value_usd` often high relative to weight).
- **Operational tip:** Because airport storage free time is only 24–48 hours, **never delay customs document verification** — pre-clear at least 12 hours before flight departure (`SOP-002`).
- **Typical disruption response:** Rebook on next belly/freighter flight or truck-air bridge via alternate uncongested airport.

### 4.2 `OCEAN` Freight
- **Best for:** High-weight, lower-urgency international replenishment and large industrial machinery.
- **Operational tip:** Always monitor vessel AIS/port queue status 5–7 days prior to arrival. Container discharge + customs release + drayage commonly adds 24–72 hours after vessel berthing.
- **Typical disruption response:** Priority discharge request, alternate gateway port diversion, or partial `AIR` split for urgent SKUs (`MANAGER`/`ADMIN` approval required above \$2,500).

### 4.3 `ROAD` Freight
- **Best for:** Regional door-to-door moves, cross-border North America/EU corridors, and final-mile drayage from air/ocean hubs.
- **Operational tip:** Confirm consignee dock appointment windows and receiving hours 24 hours ahead to avoid `DELIVERY_EXCEPTION` events (`SOP-006`).
- **Typical disruption response:** Team drivers (double-manned cab for continuous transit) or dedicated hot-shot sprinter van.

### 4.4 `RAIL` Freight
- **Best for:** Long continental corridors (e.g., Asia–Europe Eurasian corridor, US West Coast to Midwest intermodal) offering lower emissions and lower cost than road.
- **Operational tip:** Rail transit depends heavily on origin/destination ramp lift-on/lift-off schedules; verify container grounding before dispatching drayage trucks.
- **Typical disruption response:** Divert final segment to `ROAD` drayage from intermediate ramp when severe rail backlog occurs.

## 5. Sustainability & Mode-Shift Reference

Illustrative relative CO₂e intensity per ton-kilometer (industry-style educational benchmark, synthetic):
- `OCEAN`: ~1× (lowest carbon intensity)
- `RAIL`: ~2×–3× ocean
- `ROAD`: ~6×–10× ocean
- `AIR`: ~35×–50× ocean (highest carbon intensity; reserve expedited air shifts for genuine `CRITICAL` operational necessity)

## 6. Revision History

| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| `1.0` | `2025-10-05` | Network Planning | Initial transport mode comparison guide. |
| `1.2` | `2026-07-15` | CargoMind Documentation Team | Added customs free-time windows, monitoring cadences, and CO₂e benchmark note. |
