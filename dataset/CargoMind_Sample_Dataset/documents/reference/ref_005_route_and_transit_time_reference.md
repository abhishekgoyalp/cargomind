# Route and Transit Time Reference

| Field | Value |
|---|---|
| **Document ID** | `REF-005` |
| **Title** | Route and Transit Time Reference |
| **Version** | `1.2` |
| **Effective Date** | `2026-08-15` |
| **Review Cycle** | Semi-Annual |
| **Owner** | Global Network Planning |
| **Category** | `shipment_operations` |
| **Access Level** | `INTERNAL` |
| **Organization** | CargoMind Logistics Operations (Fictional Prototype) |

> **Synthetic Prototype Notice:** Route transit ranges, hub mappings, and seasonal risk notes are fictional reference data created for the CargoMind demonstration dataset.

---

## 1. Purpose

This document catalogs CargoMind's primary trade lanes, intermediate transit hubs, expected end-to-end transit ranges, and recurring operational bottlenecks to support ETA validation (`SOP-001`) and delay root-cause checks.

## 2. Scope

Applies to Operations Analysts validating carrier ETAs and CargoMind AI agents answering route, hub, or transit-duration questions.

## 3. Core Trade Lanes and Transit Ranges

| Lane ID | Origin | Destination | Mode(s) | Typical Transit Hub(s) | Standard Range | Known Bottleneck / Risk Note |
|---|---|---|---|---|---|---|
| `LN-01` | Shanghai, CN | Los Angeles, US | `OCEAN`, `AIR` | Busan, KR / Long Beach Anchorage | Ocean: 15–22d / Air: 2–5d | Peak-season berth congestion at LA/LB; ISF filing strict |
| `LN-02` | Shenzhen, CN | Rotterdam, NL | `OCEAN`, `AIR` | Singapore, SG / Suez or Cape | Ocean: 24–34d / Air: 3–6d | High-frequency EU customs HS-code/CO checks |
| `LN-03` | Busan, KR | Seattle, US | `OCEAN`, `AIR` | Tacoma, US / Anchorage, US | Ocean: 14–20d / Air: 2–4d | Winter North Pacific swell; occasional EDI gaps mid-voyage |
| `LN-04` | Singapore, SG | Amsterdam, NL | `AIR`, `OCEAN` | Dubai, AE / Frankfurt, DE | Air: 2–5d / Ocean: 24–32d | Strong pharma cold-chain capacity on `MAC` |
| `LN-05` | Chicago, US | London, UK | `AIR` | Heathrow (LHR) Cargo Hub | Air: 2–5d | Winter ice/de-icing delays at ORD apron (Dec–Feb) |
| `LN-06` | Frankfurt, DE | Boston, US | `AIR` | JFK / BOS Logan Cargo | Air: 2–4d | Tight feeder flight connections for `CRITICAL` medical cargo |
| `LN-07` | Monterrey, MX | Detroit, US | `ROAD`, `RAIL` | Laredo, US / Dallas, US | Road: 3–6d / Rail: 6–10d | Border customs wait times & trailer interchange checks |
| `LN-08` | Mumbai, IN | Hamburg, DE | `OCEAN`, `AIR` | Colombo, LK / Rotterdam, NL | Ocean: 22–30d / Air: 3–6d | Monsoon origin weather & EU port feeder delays |
| `LN-09` | Tokyo, JP | Chicago, US | `AIR`, `OCEAN` | Anchorage, US / Los Angeles, US | Air: 2–5d / Ocean: 18–26d | Rail ramp transfer variability from US West Coast |
| `LN-10` | Rotterdam, NL | Milan, IT | `ROAD`, `RAIL` | Basel, CH / Zurich, CH | Road: 2–4d / Rail: 4–7d | Alpine weather/tunnel closures & Swiss transit docs |
| `LN-11` | Ningbo, CN | Savannah, US | `OCEAN` | Panama Canal / Charleston, US | Ocean: 26–35d | Canal draft constraints & East Coast fog delays |
| `LN-12` | Munich, DE | Warsaw, PL | `ROAD`, `RAIL` | Prague, CZ / Berlin, DE | Road: 2–4d / Rail: 4–6d | Fast EU single-market corridor; no customs border |
| `LN-13` | Toronto, CA | Atlanta, US | `ROAD`, `RAIL` | Buffalo, US / Chicago, US | Road: 3–5d / Rail: 6–9d | US–CA border pre-arrival PARS/PAPS manifest strict |
| `LN-14` | Ho Chi Minh City, VN | Los Angeles, US | `OCEAN`, `AIR` | Singapore, SG / Hong Kong, HK | Ocean: 20–28d / Air: 3–6d | Trans-shipment dwell in Southeast Asia hubs |

## 4. Major Transit Hub Buffer Guidelines

When validating carrier ETAs (`SOP-001` Section 4.3), add the following operational buffers if not already reflected in `current_eta`:
- **Los Angeles / Long Beach (`USLAX` / `USLGB`):** +48 hours during peak congestion alerts.
- **Rotterdam (`NLRTM`) & Hamburg (`DEHAM`):** +24–36 hours for customs examination/feeder transfer.
- **Chicago O'Hare (`ORD`) & Frankfurt (`FRA`):** +12 hours during winter ice/fog advisories.
- **Laredo (`USLRD`):** +8–24 hours for cross-border commercial clearance.

## 5. Seasonal Risk Calendar (Illustrative)

| Period | Region / Mode | Risk Driver | Recommended Mitigation |
|---|---|---|---|
| **Jan – Feb** | Asia Origins (`OCEAN`/`AIR`) | Lunar New Year factory surges & blank sailings | Pre-book space 3 weeks ahead |
| **Nov – Feb** | North America & EU (`AIR`/`ROAD`) | Snow, ice storms, de-icing, holiday dock closures | Confirm receiving hours & allow +24h buffer |
| **Jun – Sep** | South/Southeast Asia (`OCEAN`) | Monsoon / typhoon diversions | Monitor port advisories daily |
| **Aug – Nov** | Global Retail (`OCEAN`/`AIR`) | Peak Q4 inventory push & port berth congestion | Dual-source critical SKUs with air backup |

## 6. Revision History

| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| `1.0` | `2025-11-01` | Network Planning | Initial route and hub transit reference. |
| `1.2` | `2026-08-15` | CargoMind Documentation Team | Added 14 core lanes aligned to synthetic dataset and seasonal risk calendar. |
