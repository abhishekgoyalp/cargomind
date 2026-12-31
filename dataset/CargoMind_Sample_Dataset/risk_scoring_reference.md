# CargoMind Heuristic Risk Scoring Reference

> **Important Disclaimer:** The risk score defined below is a **transparent heuristic demonstration score** built for the CargoMind prototype. It is **not** a trained machine-learning predictive model, **not** a calibrated delay probability, and **not** an official Damco scoring methodology.

## 1. Purpose

Provides an explainable, deterministic scoring rule that CargoMind's **Risk Analysis Agent**, SQL analytics queries, and Operations Analysts can apply identically across all active (non-delivered) shipments.

- **Evaluation Reference Snapshot (UTC):** `2026-12-30T12:00:00Z`
- **Aligned Policy:** `SOP-007: Shipment Risk Assessment Policy`

## 2. Additive Scoring Rules

| Rule # | Risk Indicator | Condition (Evaluated When `actual_delivery_at IS NULL`) | Points |
|---|---|---|---:|
| 1 | Past promised delivery date and not delivered | `evaluation_time > promised_delivery_at` AND `actual_delivery_at IS NULL` | **`+50`** |
| 2 | Delay or exception event | Any event in `DELAY_REPORTED`, `PORT_CONGESTION`, `WEATHER_DELAY`, `CUSTOMS_HOLD`, `DELIVERY_EXCEPTION`, `DOCUMENTATION_REQUIRED` (or `status IN ('DELAYED', 'CUSTOMS_HOLD', 'EXCEPTION')`) | **`+25`** |
| 3 | Stale tracking event | Active shipment (`status != 'BOOKED'`) whose latest `shipment_events.event_time` is `> 48 hours` before `evaluation_time` | **`+15`** |
| 4 | ETA later than promised delivery | `current_eta > promised_delivery_at` | **`+20`** |
| 5 | Critical customer tier | Associated `customers.service_tier = 'CRITICAL'` | **`+10`** |

- **Raw Score Range:** `0` – `120` (delivered shipments receive `0` / closed).
- **UI Display Note:** Dashboards may optionally cap displayed scores at `100` while showing the full raw factor breakdown.

## 3. Risk Categories & Action Matrix

| Category | Raw Score | Operational Response |
|---|---|---|
| **`HIGH`** | **`>= 60`** | Immediate intervention: open `ESCALATE_SLA_BREACH` (for `CRITICAL`/`PRIORITY`) and carrier/customs follow-up task; validate ETA (`SOP-001`); draft proactive customer email (`PENDING_APPROVAL`, `SOP-004`). |
| **`MEDIUM`** | **`30 – 59`** | Preventive triage: open `REVIEW_ETA` or `INVESTIGATE_EXCEPTION`, verify latest tracking source (`SOP-005`), review within 4–8 hours. |
| **`LOW`** | **`< 30`** | Standard monitoring via automated EDI/port tracking cadence. |

## 4. Hero Shipment Examples

| Shipment ID | Status | Past Promised (+50) | Delay/Exc (+25) | Stale >48h (+15) | ETA > Promised (+20) | Critical Tier (+10) | Raw Score | Category |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `SHP-000123` | `DELAYED` | +50 | +25 | 0 | +20 | +10 | **105** | **`HIGH`** |
| `SHP-000204` | `CUSTOMS_HOLD` | +50 | +25 | 0 | +20 | +10 | **105** | **`HIGH`** |
| `SHP-000317` | `DELAYED` | +50 | +25 | 0 | +20 | 0 | **95** | **`HIGH`** |
| `SHP-000442` | `IN_TRANSIT` | 0 | 0 | +15 | +20 | +10 | **45** | **`MEDIUM`** |
| `SHP-000688` | `IN_TRANSIT` | 0 | +25 | 0 | +20 | +10 | **55** | **`MEDIUM`** |
| `SHP-000512` | `DELIVERED` | 0 | 0 | 0 | 0 | 0 | **0** | **`LOW`** (Closed) |

## 5. Communication Guardrails

1. Always accompany the numeric score with the exact triggered factor names.
2. Never present the score as a percentage probability of delay.
3. Never include internal numeric risk scores in customer-facing emails (`SOP-004`).
