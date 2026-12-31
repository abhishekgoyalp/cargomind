# Customs Documentation Checklist

| Field | Value |
|---|---|
| **Document ID** | `REF-006` |
| **Title** | Customs Documentation Checklist |
| **Version** | `1.3` |
| **Effective Date** | `2026-08-15` |
| **Review Cycle** | Annual |
| **Owner** | Trade Compliance & Customs Operations |
| **Category** | `customs` |
| **Access Level** | `INTERNAL` |
| **Organization** | CargoMind Logistics Operations (Fictional Prototype) |

> **Synthetic Prototype Notice:** Fictional operational checklist for CargoMind demonstration workflows (`SOP-002`). Not legal trade advice; verify current jurisdictional rules with a licensed customs broker.

---

## 1. Purpose

Provides an actionable pre-arrival and exception-resolution checklist of required international shipping and customs compliance documents to prevent `CUSTOMS_HOLD` and `DOCUMENTATION_REQUIRED` delays.

## 2. Scope

Applies to all cross-border shipments managed by CargoMind Logistics Operations across `AIR`, `OCEAN`, `ROAD`, and `RAIL`.

## 3. Core Mandatory Document Checklist

- [ ] **Commercial Invoice (CI)**
  - Must include: invoice number/date, seller & buyer legal names/addresses, Importer of Record (IOR), clear plain-language goods description, **HS Code** (6–10 digits), quantity, unit price, total declared value matching currency, Incoterms® (e.g., `FOB`, `CIF`, `DDP`), and country of origin.
  - Common error causing hold: mismatched total value or vague descriptions (e.g., *"parts"* instead of *"precision industrial servo actuator"*).
- [ ] **Packing List (PL)**
  - Must include: piece/pallet count, net weight, gross weight (`weight_kg`), dimensions, container/seal numbers, and cross-reference to the Commercial Invoice number.
  - Common error causing hold: gross weight mismatch > 5% vs. carrier Bill of Lading / AWB.
- [ ] **Transport Document**
  - `OCEAN`: **Ocean Bill of Lading (`BOL` / `MBL` / `HBL`)** or Sea Waybill (`SWB`) — confirm telex release if original BOL is not couriered.
  - `AIR`: **Air Waybill (`AWB` / `MAWB` / `HAWB`)**.
  - `ROAD`: **CMR** (Europe) or **Road BOL** (North America) + e-manifest (`PARS`/`PAPS` or `ACE`).
  - `RAIL`: **CIM / SMGS** Rail Consignment Note.
- [ ] **Certificate of Origin (CO)**
  - Required for preferential duty rates (e.g., USMCA, EUR.1, Form E) or importing country mandate. Must match shipper, HS code, and origin country on CI.
- [ ] **Advance Security Filing Confirmation**
  - US `OCEAN`: **ISF 10+2** filed >= 24 hours prior to vessel loading.
  - EU `OCEAN`/`AIR`: **ENS / ICS2** pre-arrival security filing.

## 4. Commodity-Specific Additional Documents

| Product Category | Additional Documents Commonly Required | Key Holding Agency (Example) |
|---|---|---|
| **Medical Equipment / Devices** | Device registration / FDA 510(k) or CE Declaration of Conformity, sterilization cert (if applicable), end-use statement | FDA / EU MDR Notified Body |
| **Pharmaceuticals / Cold-Chain** | Certificate of Analysis (COA), GDP/cold-chain handling sheet, import license, temperature logger serial | Health Authority / FDA |
| **Electronics / Semiconductors** | FCC/CE compliance declaration, lithium-ion battery UN 38.3 test summary (if batteries included), dual-use ECCN check | Customs / Telecom / Export Control |
| **Chemicals / Industrial Materials** | Safety Data Sheet (`SDS`), Dangerous Goods Declaration (`DGD` for hazmat), TSCA/REACH certification | EPA / ECHA / Port Safety |
| **Automotive Parts** | Origin preference certificate (USMCA/EUR.1), safety compliance label declarations | Customs / DOT |
| **Textiles / Consumer Goods** | Fiber-content composition, manufacturer ID (`MID`), labeling compliance certificate | Customs / CPSC |

## 5. Pre-Release Cross-Check Table

Verify these **6 exact field matches** across CI, PL, and BOL/AWB before transmitting to the customs broker:

| Field | Commercial Invoice | Packing List | BOL / AWB | Tolerance |
|---|---|---|---|---|
| Shipper & Consignee Name | Required | Required | Required | Exact match |
| Total Piece / Pallet Count | Required | Required | Required | Zero mismatch |
| Gross Weight (`kg`) | Optional | Required | Required | <= 2% variance |
| HS Code (first 6 digits) | Required | Recommended | Recommended | Exact match |
| Country of Origin | Required | Recommended | Optional | Exact match |
| Container / Seal Number | Recommended | Required | Required | Exact match |

## 6. Handling Missing Documents (`DOCUMENTATION_REQUIRED`)

When any checklist item is missing or mismatched (as in hero case **`SHP-000204`**):
1. Open a `REQUEST_CUSTOMS_UPDATE` task referencing the exact missing item(s).
2. Draft a customer/shipper request email (`PENDING_APPROVAL`, `SOP-004`) listing exact defects and a firm upload deadline (**4 hours** for `CRITICAL`, **12 hours** for `PRIORITY`).
3. Verify the revised PDF against the 6-point cross-check table above before forwarding to the broker.
4. Keep the shipment monitored under `SOP-002` escalation cadence until `CUSTOMS_CLEARANCE` posts.

## 7. Revision History

| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| `1.0` | `2025-11-05` | Trade Compliance Team | Initial customs documentation checklist. |
| `1.3` | `2026-08-15` | CargoMind Documentation Team | Added 6-point cross-check table and commodity-specific regulatory matrix. |
