# Customer SLA Matrix

| Field | Value |
|---|---|
| **Document ID** | `REF-004` |
| **Title** | Customer SLA Matrix |
| **Version** | `1.5` |
| **Effective Date** | `2026-10-01` |
| **Review Cycle** | Semi-Annual |
| **Owner** | Service Delivery & Account Management |
| **Category** | `sla` |
| **Access Level** | `INTERNAL` |
| **Organization** | CargoMind Logistics Operations (Fictional Prototype) |

> **Synthetic Prototype Notice:** All SLA targets, credit examples, and response windows in this matrix are fictional demonstration benchmarks created for CargoMind.

---

## 1. Purpose

This matrix defines CargoMind's delivery commitment ranges, operational response SLAs, tracking cadence, and proactive notification commitments segmented by customer `service_tier` (`CRITICAL`, `PRIORITY`, `STANDARD`) and `transport_mode`.

## 2. Scope

Applies to all customer profiles in `customers.csv` and shipment delivery promises (`promised_delivery_at`) in `shipments.csv`.

## 3. Target Delivery SLA Windows (Calendar Days, Origin Pickup to POD)

| Customer `service_tier` | Baseline `default_sla_days` Range (Customer Profile) | `AIR` Target | `ROAD` Target | `RAIL` Target | `OCEAN` Target |
|---|---|---|---|---|---|
| **`CRITICAL`** | 2 – 5 days | **2 – 3 days** | **3 – 4 days** | **5 – 6 days** | **14 – 18 days** |
| **`PRIORITY`** | 5 – 9 days | **4 – 5 days** | **5 – 7 days** | **8 – 10 days** | **20 – 25 days** |
| **`STANDARD`** | 10 – 16 days | **6 – 8 days** | **8 – 12 days** | **12 – 16 days** | **28 – 38 days** |

> **Relationship Note:** `customers.default_sla_days` represents the customer's baseline priority/air-equivalent SLA commitment, while individual shipment `promised_delivery_at` values reflect both the customer's `service_tier` **and** the shipment's `transport_mode` (as well as route distance from `REF-005`).

## 4. Operational Response & Monitoring Commitments

| Service Metric | `CRITICAL` | `PRIORITY` | `STANDARD` |
|---|---|---|---|
| **On-Time Delivery (OTD) Target** | **>= 98.0%** | **>= 95.0%** | **>= 90.0%** |
| **Risk Score Bonus (`SOP-007`)** | **`+10` points** | `0` points | `0` points |
| **Delay Acknowledgment SLA** | **15 minutes** | **60 minutes** | **4 hours** |
| **Carrier Escalation SLA** | **1 hour** (phone) / **2h** (written) | **4 hours** | **12 hours** |
| **Proactive Customer Update Draft** | **60 minutes** | **4 hours** | **12 hours** |
| **Ongoing Update Cadence During Delay** | Every **4 – 12 hours** | Every **12 hours** | Every **24 hours** |
| **Tracking Sweep (`AIR`/`ROAD`)** | Every **4 hours** | Every **6 – 8 hours** | Every **12 – 24 hours** |
| **Tracking Sweep (`OCEAN`/`RAIL`)** | Every **12 hours** | Every **24 hours** | Every **24 – 48 hours** |
| **Post-Incident Review (PIR) Trigger** | Every SLA breach | Breach > 48h or damage > \$50k | Systemic repeat issues only |

## 5. Escalation Triggers by Tier

- **`CRITICAL`:** Any variance `current_eta > promised_delivery_at` triggers immediate **L2 (`MANAGER`)** escalation; active past-due breach or `CUSTOMS_HOLD > 6h` triggers **L3 (Director)** (`SOP-002`, `SOP-003`).
- **`PRIORITY`:** Projected delay > 24 hours or `CUSTOMS_HOLD > 24h` triggers **L2 (`MANAGER`)** escalation.
- **`STANDARD`:** Active delay > 24 hours triggers **L1** senior analyst review; delay > 72 hours triggers **L2**.

## 6. Illustrative SLA Breach Credit Policy (Reference Only)

*(For training/context only — AI agents must NEVER offer or promise financial credits in outbound drafts per `SOP-004`.)*
- `CRITICAL`: Freight charge review eligible if breach > 24 hours and non-force-majeure (requires Account Director + Finance approval).
- `PRIORITY`: Service credit review eligible if breach > 48 hours.
- `STANDARD`: Standard tariff terms; no automatic SLA credits.

## 7. Revision History

| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| `1.0` | `2025-09-15` | Account Management | Initial customer SLA matrix. |
| `1.5` | `2026-10-01` | CargoMind Documentation Team | Synchronized target days with synthetic dataset generator and `SOP-003` escalation triggers. |
