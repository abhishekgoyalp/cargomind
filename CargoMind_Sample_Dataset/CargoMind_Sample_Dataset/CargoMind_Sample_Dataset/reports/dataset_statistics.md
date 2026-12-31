# CargoMind Dataset Statistics

- **Reference Snapshot (UTC):** `2026-12-30T12:00:00Z`
- **Random Seed:** `42`
- **Synthetic Marker:** All business records set `is_synthetic = true`

## 1. Record Counts

| Table / File | Records |
|---|---:|
| `customers.csv` | 100 |
| `shipments.csv` | 1,000 |
| `shipment_events.csv` | 6,546 |
| `operational_tasks.csv` | 314 |
| `notification_drafts.csv` | 75 |
| `users.csv` | 8 |
| `audit_logs.csv` | 300 |
| `evaluation_questions.csv` | 36 |
| RAG Knowledge Documents (MD + PDF pairs) | 17 |

## 2. Shipments by Status

| Status | Count | Share |
|---|---:|---:|
| `DELIVERED` | 538 | 53.8% |
| `IN_TRANSIT` | 193 | 19.3% |
| `DELAYED` | 117 | 11.7% |
| `BOOKED` | 59 | 5.9% |
| `CUSTOMS_HOLD` | 56 | 5.6% |
| `EXCEPTION` | 37 | 3.7% |

## 3. Shipments by Transport Mode

| Mode | Count | Share |
|---|---:|---:|
| `AIR` | 392 | 39.2% |
| `OCEAN` | 308 | 30.8% |
| `ROAD` | 156 | 15.6% |
| `RAIL` | 144 | 14.4% |

## 4. Customers by Service Tier

| Service Tier | Customers |
|---|---:|
| `STANDARD` | 47 |
| `PRIORITY` | 32 |
| `CRITICAL` | 21 |

## 5. Key Operational Metrics

- **Delivered On-Time Delivery (OTD) Rate:** `87.4%` (538 delivered shipments)
- **Avg Events per Shipment:** `6.55`

### Active Shipment Heuristic Risk Distribution (`SOP-007`)

| Risk Category | Active Shipments |
|---|---:|
| HIGH (>= 60) | 123 |
| MEDIUM (30–59) | 124 |
| LOW (< 30) | 215 |

### Carrier Delay Rate on `CRITICAL` Tier Shipments

| Carrier | Critical Shipments | Delayed / Breached | Delay Rate |
|---|---:|---:|---:|
| PacificBridge Freight | 28 | 20 | 71.4% |
| BlueWave Maritime | 14 | 6 | 42.9% |
| AeroSwift Freight | 35 | 13 | 37.1% |
| Apex Global Logistics | 55 | 15 | 27.3% |
| Meridian Air Cargo | 32 | 4 | 12.5% |
| TransContinental Rail | 9 | 1 | 11.1% |
| CrestLine Carriers | 26 | 2 | 7.7% |
| NordicStar Shipping | 19 | 0 | 0.0% |

## 6. Events by Type

| Event Type | Count |
|---|---:|
| `BOOKING_CONFIRMED` | 1,000 |
| `PICKED_UP` | 941 |
| `DEPARTED_ORIGIN` | 940 |
| `IN_TRANSIT` | 939 |
| `ARRIVED_HUB` | 841 |
| `OUT_FOR_DELIVERY` | 575 |
| `DELIVERED` | 538 |
| `CUSTOMS_CLEARANCE` | 377 |
| `DELAY_REPORTED` | 163 |
| `WEATHER_DELAY` | 68 |
| `CUSTOMS_HOLD` | 56 |
| `DOCUMENTATION_REQUIRED` | 41 |
| `DELIVERY_EXCEPTION` | 37 |
| `PORT_CONGESTION` | 30 |

## 7. Tasks & Notification Drafts

| Task Status | Count |
|---|---:|
| `OPEN` | 124 |
| `IN_PROGRESS` | 90 |
| `WAITING_EXTERNAL` | 52 |
| `COMPLETED` | 37 |
| `CANCELLED` | 11 |

| Draft Approval Status | Count |
|---|---:|
| `PENDING_APPROVAL` | 45 |
| `APPROVED` | 22 |
| `REJECTED` | 8 |
