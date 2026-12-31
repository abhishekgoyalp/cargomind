#!/usr/bin/env python3
"""
CargoMind Synthetic Dataset Generator.

Generates realistic, internally consistent, reproducible synthetic CSV datasets,
manifest files (manifest.json and rag_manifest.json), and dataset statistics
report for the CargoMind Logistics Operations Assistant prototype.

All generated data is strictly fictional and marked with is_synthetic=true.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pandas as pd

# Fixed reference snapshot for reproducible stale-tracking and SLA evaluations
REFERENCE_NOW = datetime(2026, 12, 30, 12, 0, 0, tzinfo=timezone.utc)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DOCS_SOP_DIR = BASE_DIR / "documents" / "sop"
DOCS_REF_DIR = BASE_DIR / "documents" / "reference"
DOCS_PDF_DIR = BASE_DIR / "documents" / "pdf"
REPORTS_DIR = BASE_DIR / "reports"

SERVICE_TIERS = ["STANDARD", "PRIORITY", "CRITICAL"]
TRANSPORT_MODES = ["AIR", "OCEAN", "ROAD", "RAIL"]
PRODUCT_CATEGORIES = [
    "Medical Equipment",
    "Pharmaceuticals",
    "Electronics",
    "Semiconductors",
    "Automotive Parts",
    "Industrial Machinery",
    "Consumer Goods",
    "Chemicals",
    "Textiles",
    "Precision Instruments",
]
INDUSTRIES = [
    "Healthcare",
    "Biotechnology",
    "Electronics",
    "Automotive",
    "Industrial Manufacturing",
    "Retail",
    "Consumer Packaged Goods",
    "Aerospace Components",
    "Energy Equipment",
    "Specialty Chemicals",
]

CARRIERS: dict[str, dict[str, Any]] = {
    "Apex Global Logistics": {
        "code": "APX",
        "modes": ["OCEAN", "AIR", "ROAD"],
        "delay_mult": 1.0,
        "critical_delay_prob": 0.16,
    },
    "BlueWave Maritime": {
        "code": "BWM",
        "modes": ["OCEAN"],
        "delay_mult": 1.25,
        "critical_delay_prob": 0.28,
    },
    "AeroSwift Freight": {
        "code": "ASF",
        "modes": ["AIR"],
        "delay_mult": 1.05,
        "critical_delay_prob": 0.20,
    },
    "CrestLine Carriers": {
        "code": "CLC",
        "modes": ["ROAD", "RAIL"],
        "delay_mult": 0.90,
        "critical_delay_prob": 0.13,
    },
    "Meridian Air Cargo": {
        "code": "MAC",
        "modes": ["AIR"],
        "delay_mult": 0.45,
        "critical_delay_prob": 0.06,
    },
    "NordicStar Shipping": {
        "code": "NSS",
        "modes": ["OCEAN", "RAIL"],
        "delay_mult": 0.72,
        "critical_delay_prob": 0.10,
    },
    "PacificBridge Freight": {
        "code": "PBF",
        "modes": ["OCEAN", "ROAD"],
        "delay_mult": 1.65,
        "critical_delay_prob": 0.44,  # Clear highest delay rate on CRITICAL shipments
    },
    "TransContinental Rail": {
        "code": "TCR",
        "modes": ["RAIL", "ROAD"],
        "delay_mult": 1.08,
        "critical_delay_prob": 0.19,
    },
}

# Routes aligned strictly with REF-005: Route and Transit Time Reference
ROUTES: list[dict[str, Any]] = [
    {
        "lane_id": "LN-01",
        "origin_city": "Shanghai",
        "origin_country": "CN",
        "dest_city": "Los Angeles",
        "dest_country": "US",
        "modes": ["OCEAN", "AIR"],
        "hub": ("Busan", "KR"),
        "port_hub": ("Long Beach", "US"),
    },
    {
        "lane_id": "LN-02",
        "origin_city": "Shenzhen",
        "origin_country": "CN",
        "dest_city": "Rotterdam",
        "dest_country": "NL",
        "modes": ["OCEAN", "AIR"],
        "hub": ("Singapore", "SG"),
        "port_hub": ("Rotterdam", "NL"),
    },
    {
        "lane_id": "LN-03",
        "origin_city": "Busan",
        "origin_country": "KR",
        "dest_city": "Seattle",
        "dest_country": "US",
        "modes": ["OCEAN", "AIR"],
        "hub": ("Tacoma", "US"),
        "port_hub": ("Seattle", "US"),
    },
    {
        "lane_id": "LN-04",
        "origin_city": "Singapore",
        "origin_country": "SG",
        "dest_city": "Amsterdam",
        "dest_country": "NL",
        "modes": ["AIR", "OCEAN"],
        "hub": ("Dubai", "AE"),
        "port_hub": ("Amsterdam", "NL"),
    },
    {
        "lane_id": "LN-05",
        "origin_city": "Chicago",
        "origin_country": "US",
        "dest_city": "London",
        "dest_country": "UK",
        "modes": ["AIR"],
        "hub": ("London", "UK"),
        "port_hub": ("London", "UK"),
    },
    {
        "lane_id": "LN-06",
        "origin_city": "Frankfurt",
        "origin_country": "DE",
        "dest_city": "Boston",
        "dest_country": "US",
        "modes": ["AIR"],
        "hub": ("New York", "US"),
        "port_hub": ("Boston", "US"),
    },
    {
        "lane_id": "LN-07",
        "origin_city": "Monterrey",
        "origin_country": "MX",
        "dest_city": "Detroit",
        "dest_country": "US",
        "modes": ["ROAD", "RAIL"],
        "hub": ("Laredo", "US"),
        "port_hub": ("Dallas", "US"),
    },
    {
        "lane_id": "LN-08",
        "origin_city": "Mumbai",
        "origin_country": "IN",
        "dest_city": "Hamburg",
        "dest_country": "DE",
        "modes": ["OCEAN", "AIR"],
        "hub": ("Colombo", "LK"),
        "port_hub": ("Hamburg", "DE"),
    },
    {
        "lane_id": "LN-09",
        "origin_city": "Tokyo",
        "origin_country": "JP",
        "dest_city": "Chicago",
        "dest_country": "US",
        "modes": ["AIR", "OCEAN"],
        "hub": ("Anchorage", "US"),
        "port_hub": ("Los Angeles", "US"),
    },
    {
        "lane_id": "LN-10",
        "origin_city": "Rotterdam",
        "origin_country": "NL",
        "dest_city": "Milan",
        "dest_country": "IT",
        "modes": ["ROAD", "RAIL"],
        "hub": ("Basel", "CH"),
        "port_hub": ("Zurich", "CH"),
    },
    {
        "lane_id": "LN-11",
        "origin_city": "Ningbo",
        "origin_country": "CN",
        "dest_city": "Savannah",
        "dest_country": "US",
        "modes": ["OCEAN"],
        "hub": ("Panama City", "PA"),
        "port_hub": ("Charleston", "US"),
    },
    {
        "lane_id": "LN-12",
        "origin_city": "Munich",
        "origin_country": "DE",
        "dest_city": "Warsaw",
        "dest_country": "PL",
        "modes": ["ROAD", "RAIL"],
        "hub": ("Prague", "CZ"),
        "port_hub": ("Berlin", "DE"),
    },
    {
        "lane_id": "LN-13",
        "origin_city": "Toronto",
        "origin_country": "CA",
        "dest_city": "Atlanta",
        "dest_country": "US",
        "modes": ["ROAD", "RAIL"],
        "hub": ("Buffalo", "US"),
        "port_hub": ("Chicago", "US"),
    },
    {
        "lane_id": "LN-14",
        "origin_city": "Ho Chi Minh City",
        "origin_country": "VN",
        "dest_city": "Los Angeles",
        "dest_country": "US",
        "modes": ["OCEAN", "AIR"],
        "hub": ("Hong Kong", "HK"),
        "port_hub": ("Los Angeles", "US"),
    },
]

CUSTOMER_CITIES = [
    ("Boston", "US"), ("Munich", "DE"), ("London", "UK"), ("Tokyo", "JP"),
    ("Amsterdam", "NL"), ("Detroit", "US"), ("Chicago", "US"), ("Singapore", "SG"),
    ("Rotterdam", "NL"), ("Toronto", "CA"), ("Atlanta", "US"), ("Hamburg", "DE"),
    ("Milan", "IT"), ("Seattle", "US"), ("Los Angeles", "US"), ("Zurich", "CH"),
    ("Warsaw", "PL"), ("Dublin", "IE"), ("Paris", "FR"), ("Seoul", "KR"),
    ("Stockholm", "SE"), ("Sydney", "AU"), ("Mumbai", "IN"), ("Austin", "US"),
]

CUSTOMER_PREFIXES = [
    "Vertex", "Stratos", "Aether", "Cobalt", "Orion", "Merit", "Cinder", "Halcyon",
    "Lumen", "Zephyr", "Boreal", "Nova", "Arden", "Polaris", "Kinetix", "Quarry",
    "Talisman", "Caliber", "Sable", "Beacon", "Harbor", "Summit", "Cascade", "Ironwood",
    "Sterling", "Onyx", "Atlas", "Verve", "Nimbus", "Alder", "Juniper", "Brampton",
    "Corvus", "Draco", "Echelon", "Fenwick", "Granite", "Highland", "Keystone", "Mariner",
]
CUSTOMER_SUFFIXES = [
    "Industries", "Logistics", "Technologies", "Systems", "Supply Co", "Manufacturing",
    "Diagnostics", "Pharma", "Components", "Holdings", "Instruments", "Mobility",
    "Distribution", "Global Trade", "Electronics", "Solutions", "Group", "Enterprises",
]

# SLA transit hours by (service_tier, transport_mode) matching REF-004
SLA_DAY_RANGES: dict[tuple[str, str], tuple[int, int]] = {
    ("CRITICAL", "AIR"): (2, 3),
    ("CRITICAL", "ROAD"): (3, 4),
    ("CRITICAL", "RAIL"): (5, 6),
    ("CRITICAL", "OCEAN"): (14, 18),
    ("PRIORITY", "AIR"): (4, 5),
    ("PRIORITY", "ROAD"): (5, 7),
    ("PRIORITY", "RAIL"): (8, 10),
    ("PRIORITY", "OCEAN"): (20, 25),
    ("STANDARD", "AIR"): (6, 8),
    ("STANDARD", "ROAD"): (8, 12),
    ("STANDARD", "RAIL"): (12, 16),
    ("STANDARD", "OCEAN"): (28, 38),
}

RAG_DOC_CATALOG: list[dict[str, Any]] = [
    {
        "document_id": "SOP-001",
        "subdir": "sop",
        "filename": "sop_001_shipment_delay_management.md",
        "pdf_filename": "sop_001_shipment_delay_management.pdf",
        "title": "Shipment Delay Management SOP",
        "category": "shipment_operations",
        "version": "2.1",
        "effective_date": "2026-09-01",
        "source_type": "sop",
        "tags": ["delay", "port_congestion", "weather_delay", "eta", "carrier_contact", "mitigation"],
        "access_level": "INTERNAL",
    },
    {
        "document_id": "SOP-002",
        "subdir": "sop",
        "filename": "sop_002_customs_clearance_and_hold.md",
        "pdf_filename": "sop_002_customs_clearance_and_hold.pdf",
        "title": "Customs Clearance and Hold SOP",
        "category": "customs",
        "version": "2.0",
        "effective_date": "2026-08-15",
        "source_type": "sop",
        "tags": ["customs", "customs_hold", "documentation_required", "broker", "hs_code", "escalation", "demurrage"],
        "access_level": "INTERNAL",
    },
    {
        "document_id": "SOP-003",
        "subdir": "sop",
        "filename": "sop_003_critical_sla_escalation_policy.md",
        "pdf_filename": "sop_003_critical_sla_escalation_policy.pdf",
        "title": "Critical SLA Escalation Policy",
        "category": "sla",
        "version": "1.4",
        "effective_date": "2026-10-01",
        "source_type": "policy",
        "tags": ["sla", "escalation", "critical", "priority", "l1", "l2", "l3", "l4", "war_room"],
        "access_level": "INTERNAL",
    },
    {
        "document_id": "SOP-004",
        "subdir": "sop",
        "filename": "sop_004_customer_communication_policy.md",
        "pdf_filename": "sop_004_customer_communication_policy.pdf",
        "title": "Customer Communication Policy",
        "category": "customer_communication",
        "version": "1.6",
        "effective_date": "2026-09-15",
        "source_type": "policy",
        "tags": ["communication", "email", "drafts", "complaints", "proactive_update", "tone", "prohibited_content"],
        "access_level": "INTERNAL",
    },
    {
        "document_id": "SOP-005",
        "subdir": "sop",
        "filename": "sop_005_shipment_tracking_and_monitoring.md",
        "pdf_filename": "sop_005_shipment_tracking_and_monitoring.pdf",
        "title": "Shipment Tracking and Monitoring SOP",
        "category": "shipment_operations",
        "version": "1.8",
        "effective_date": "2026-07-01",
        "source_type": "sop",
        "tags": ["tracking", "stale_tracking", "monitoring", "edi", "pod", "source_authority"],
        "access_level": "INTERNAL",
    },
    {
        "document_id": "SOP-006",
        "subdir": "sop",
        "filename": "sop_006_delivery_exception_handling.md",
        "pdf_filename": "sop_006_delivery_exception_handling.pdf",
        "title": "Delivery Exception Handling SOP",
        "category": "shipment_operations",
        "version": "1.5",
        "effective_date": "2026-08-01",
        "source_type": "sop",
        "tags": ["exception", "delivery_exception", "damage", "osd", "refusal", "claims", "rto"],
        "access_level": "INTERNAL",
    },
    {
        "document_id": "SOP-007",
        "subdir": "sop",
        "filename": "sop_007_shipment_risk_assessment_policy.md",
        "pdf_filename": "sop_007_shipment_risk_assessment_policy.pdf",
        "title": "Shipment Risk Assessment Policy",
        "category": "risk_management",
        "version": "1.3",
        "effective_date": "2026-10-15",
        "source_type": "policy",
        "tags": ["risk", "risk_score", "heuristic", "high_risk", "medium_risk", "low_risk", "sla_risk"],
        "access_level": "INTERNAL",
    },
    {
        "document_id": "SOP-008",
        "subdir": "sop",
        "filename": "sop_008_data_quality_and_validation_policy.md",
        "pdf_filename": "sop_008_data_quality_and_validation_policy.pdf",
        "title": "Data Quality and Validation Policy",
        "category": "compliance",
        "version": "1.2",
        "effective_date": "2026-06-15",
        "source_type": "policy",
        "tags": ["data_quality", "validation", "timestamps", "duplicates", "schema", "is_synthetic"],
        "access_level": "INTERNAL",
    },
    {
        "document_id": "SOP-009",
        "subdir": "sop",
        "filename": "sop_009_human_approval_and_authorization_policy.md",
        "pdf_filename": "sop_009_human_approval_and_authorization_policy.pdf",
        "title": "Human Approval and Authorization Policy",
        "category": "compliance",
        "version": "2.0",
        "effective_date": "2026-10-01",
        "source_type": "policy",
        "tags": ["authorization", "rbac", "approval", "hitl", "draft_only", "auditor", "segregation_of_duties"],
        "access_level": "INTERNAL",
    },
    {
        "document_id": "SOP-010",
        "subdir": "sop",
        "filename": "sop_010_incident_management_and_audit_policy.md",
        "pdf_filename": "sop_010_incident_management_and_audit_policy.pdf",
        "title": "Incident Management and Audit Policy",
        "category": "audit",
        "version": "1.3",
        "effective_date": "2026-09-10",
        "source_type": "policy",
        "tags": ["incident", "audit", "pir", "sev1", "sev2", "capa", "retention", "accountability"],
        "access_level": "INTERNAL",
    },
    {
        "document_id": "REF-001",
        "subdir": "reference",
        "filename": "ref_001_carrier_directory.md",
        "pdf_filename": "ref_001_carrier_directory.pdf",
        "title": "Carrier Directory",
        "category": "shipment_operations",
        "version": "1.4",
        "effective_date": "2026-09-01",
        "source_type": "reference",
        "tags": ["carriers", "contacts", "escalation_desk", "edi", "reliability"],
        "access_level": "INTERNAL",
    },
    {
        "document_id": "REF-002",
        "subdir": "reference",
        "filename": "ref_002_transport_mode_reference_guide.md",
        "pdf_filename": "ref_002_transport_mode_reference_guide.pdf",
        "title": "Transport Mode Reference Guide",
        "category": "shipment_operations",
        "version": "1.2",
        "effective_date": "2026-07-15",
        "source_type": "reference",
        "tags": ["air", "ocean", "road", "rail", "mode_shift", "free_time"],
        "access_level": "INTERNAL",
    },
    {
        "document_id": "REF-003",
        "subdir": "reference",
        "filename": "ref_003_shipment_event_glossary.md",
        "pdf_filename": "ref_003_shipment_event_glossary.pdf",
        "title": "Shipment Event Glossary",
        "category": "shipment_operations",
        "version": "1.3",
        "effective_date": "2026-08-01",
        "source_type": "reference",
        "tags": ["events", "glossary", "event_type", "source", "milestones", "exceptions"],
        "access_level": "INTERNAL",
    },
    {
        "document_id": "REF-004",
        "subdir": "reference",
        "filename": "ref_004_customer_sla_matrix.md",
        "pdf_filename": "ref_004_customer_sla_matrix.pdf",
        "title": "Customer SLA Matrix",
        "category": "sla",
        "version": "1.5",
        "effective_date": "2026-10-01",
        "source_type": "reference",
        "tags": ["sla", "matrix", "service_tier", "otd", "targets", "response_times"],
        "access_level": "INTERNAL",
    },
    {
        "document_id": "REF-005",
        "subdir": "reference",
        "filename": "ref_005_route_and_transit_time_reference.md",
        "pdf_filename": "ref_005_route_and_transit_time_reference.pdf",
        "title": "Route and Transit Time Reference",
        "category": "shipment_operations",
        "version": "1.2",
        "effective_date": "2026-08-15",
        "source_type": "reference",
        "tags": ["routes", "lanes", "hubs", "transit_times", "buffers", "seasonal_risk"],
        "access_level": "INTERNAL",
    },
    {
        "document_id": "REF-006",
        "subdir": "reference",
        "filename": "ref_006_customs_documentation_checklist.md",
        "pdf_filename": "ref_006_customs_documentation_checklist.pdf",
        "title": "Customs Documentation Checklist",
        "category": "customs",
        "version": "1.3",
        "effective_date": "2026-08-15",
        "source_type": "reference",
        "tags": ["customs", "checklist", "commercial_invoice", "packing_list", "bol", "awb", "certificate_of_origin"],
        "access_level": "INTERNAL",
    },
    {
        "document_id": "REF-007",
        "subdir": "reference",
        "filename": "ref_007_logistics_incident_case_studies.md",
        "pdf_filename": "ref_007_logistics_incident_case_studies.pdf",
        "title": "Logistics Incident Case Studies",
        "category": "risk_management",
        "version": "1.2",
        "effective_date": "2026-11-01",
        "source_type": "reference",
        "tags": ["case_studies", "SHP-000123", "SHP-000204", "SHP-000317", "SHP-000442", "SHP-000731", "lessons"],
        "access_level": "INTERNAL",
    },
]


def fmt_ts(dt: datetime | None) -> str:
    if dt is None:
        return ""
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def slugify(name: str) -> str:
    return "".join(c.lower() for c in name if c.isalnum())


def generate_users() -> list[dict[str, Any]]:
    return [
        {"user_id": "USR-001", "username": "elena.rossi", "email": "elena.rossi@cargomind-ops.example", "role": "ANALYST", "is_active": True},
        {"user_id": "USR-002", "username": "marcus.chen", "email": "marcus.chen@cargomind-ops.example", "role": "ANALYST", "is_active": True},
        {"user_id": "USR-003", "username": "priya.nair", "email": "priya.nair@cargomind-ops.example", "role": "MANAGER", "is_active": True},
        {"user_id": "USR-004", "username": "david.miller", "email": "david.miller@cargomind-ops.example", "role": "MANAGER", "is_active": True},
        {"user_id": "USR-005", "username": "sofia.alvarez", "email": "sofia.alvarez@cargomind-ops.example", "role": "ADMIN", "is_active": True},
        {"user_id": "USR-006", "username": "henrik.lind", "email": "henrik.lind@cargomind-ops.example", "role": "AUDITOR", "is_active": True},
        {"user_id": "USR-007", "username": "amara.okafor", "email": "amara.okafor@cargomind-ops.example", "role": "ANALYST", "is_active": True},
        {"user_id": "USR-008", "username": "noah.bennett", "email": "noah.bennett@cargomind-ops.example", "role": "AUDITOR", "is_active": False},
    ]


def generate_customers(n_customers: int, rng: random.Random) -> list[dict[str, Any]]:
    hero_customers = [
        ("Helios MedTech Systems", "Healthcare", "ops.supply@heliosmedtech.example", "Boston", "US", "CRITICAL", 2),
        ("Vanguard Industrial Robotics", "Industrial Manufacturing", "logistics@vanguardrobotics.example", "Munich", "DE", "CRITICAL", 3),
        ("Aurora BioPharma Ltd", "Biotechnology", "freight@aurorabiopharma.example", "London", "UK", "PRIORITY", 5),
        ("Apex Precision Electronics", "Electronics", "supplychain@apexprecision.example", "Tokyo", "JP", "CRITICAL", 3),
        ("Solstice Retail Group", "Retail", "inbound@solsticeretail.example", "Amsterdam", "NL", "STANDARD", 12),
        ("Kestrel Automotive Parts", "Automotive", "receiving@kestrelauto.example", "Detroit", "US", "PRIORITY", 6),
    ]
    customers: list[dict[str, Any]] = []
    used_names = set()

    for idx, (name, industry, email, city, country, tier, sla_days) in enumerate(hero_customers, start=1):
        if idx > n_customers:
            break
        used_names.add(name)
        customers.append({
            "customer_id": f"CUST-{idx:03d}",
            "customer_name": name,
            "industry": industry,
            "contact_email": email,
            "city": city,
            "country": country,
            "service_tier": tier,
            "default_sla_days": sla_days,
            "is_active": True,
            "is_synthetic": True,
        })

    # Tier distribution: ~20% CRITICAL, ~35% PRIORITY, ~45% STANDARD
    for idx in range(len(customers) + 1, n_customers + 1):
        for _ in range(50):
            name = f"{rng.choice(CUSTOMER_PREFIXES)} {rng.choice(CUSTOMER_SUFFIXES)}"
            if name not in used_names:
                used_names.add(name)
                break
        else:
            name = f"Nova Global Partner {idx}"
            used_names.add(name)

        city, country = rng.choice(CUSTOMER_CITIES)
        tier = rng.choices(["STANDARD", "PRIORITY", "CRITICAL"], weights=[45, 35, 20])[0]
        if tier == "CRITICAL":
            sla_days = rng.randint(2, 4)
        elif tier == "PRIORITY":
            sla_days = rng.randint(5, 8)
        else:
            sla_days = rng.randint(10, 16)

        customers.append({
            "customer_id": f"CUST-{idx:03d}",
            "customer_name": name,
            "industry": rng.choice(INDUSTRIES),
            "contact_email": f"logistics@{slugify(name)}.example",
            "city": city,
            "country": country,
            "service_tier": tier,
            "default_sla_days": sla_days,
            "is_active": rng.random() > 0.04,
            "is_synthetic": True,
        })

    return customers


def pick_carrier_for_mode(mode: str, rng: random.Random, tier: str) -> str:
    eligible = [name for name, meta in CARRIERS.items() if mode in meta["modes"]]
    if not eligible:
        return "Apex Global Logistics"
    if tier == "CRITICAL" and mode == "OCEAN":
        weights = [1.4 if c == "PacificBridge Freight" else 1.0 for c in eligible]
        return rng.choices(eligible, weights=weights)[0]
    return rng.choice(eligible)


def weight_and_value(mode: str, category: str, rng: random.Random) -> tuple[float, float]:
    if mode == "AIR":
        w = round(rng.uniform(45, 2400), 1)
        val_per_kg = rng.uniform(55, 280) if category in ("Medical Equipment", "Pharmaceuticals", "Semiconductors") else rng.uniform(22, 95)
    elif mode == "OCEAN":
        w = round(rng.uniform(2200, 24500), 1)
        val_per_kg = rng.uniform(12, 85) if category in ("Medical Equipment", "Electronics", "Precision Instruments") else rng.uniform(4, 24)
    elif mode == "ROAD":
        w = round(rng.uniform(350, 14500), 1)
        val_per_kg = rng.uniform(8, 52)
    else:  # RAIL
        w = round(rng.uniform(4500, 28000), 1)
        val_per_kg = rng.uniform(4, 22)
    return w, round(w * val_per_kg, 2)


def make_tracking_ref(carrier_name: str, seq: int) -> str:
    code = CARRIERS[carrier_name]["code"]
    return f"{code}-2026-{seq:06d}"


def build_event_descriptions(
    event_type: str,
    mode: str,
    city: str,
    country: str,
    carrier: str,
    extra: str = "",
) -> str:
    mode_word = {
        "AIR": "cargo flight",
        "OCEAN": "container vessel",
        "ROAD": "linehaul trailer",
        "RAIL": "intermodal rail consist",
    }[mode]
    base = {
        "BOOKING_CONFIRMED": f"Booking confirmed with {carrier} for {mode.lower()} movement departing {city}, {country}.",
        "PICKED_UP": f"Shipment picked up from shipper dock in {city}, {country} and tendered to {carrier}.",
        "DEPARTED_ORIGIN": f"Shipment departed origin on {mode_word} from {city}, {country}.",
        "IN_TRANSIT": f"Shipment in transit via {city}, {country}; checkpoint confirmed by {carrier}.",
        "ARRIVED_HUB": f"Shipment arrived at transit hub/terminal in {city}, {country} for processing.",
        "CUSTOMS_CLEARANCE": f"Customs clearance granted at {city}, {country}; shipment released for onward delivery.",
        "OUT_FOR_DELIVERY": f"Loaded onto local delivery vehicle in {city}, {country} for final-mile delivery.",
        "DELIVERED": f"Proof of Delivery (POD) captured at consignee facility in {city}, {country}.",
        "CUSTOMS_HOLD": f"Customs hold placed at {city}, {country} pending inspection and compliance verification.",
        "DOCUMENTATION_REQUIRED": f"Documentation required at {city}, {country}: missing or mismatched compliance paperwork.",
        "PORT_CONGESTION": f"Port congestion reported at {city}, {country}; berth queue delaying terminal discharge.",
        "WEATHER_DELAY": f"Weather delay reported at {city}, {country}; severe conditions temporarily suspended operations.",
        "DELAY_REPORTED": f"Delay reported by {carrier} near {city}, {country}; revised ETA communicated to operations.",
        "DELIVERY_EXCEPTION": f"Delivery exception recorded at {city}, {country}; shipment could not complete clean POD.",
    }[event_type]
    return f"{base} {extra}".strip()


def pick_event_source(event_type: str, mode: str, rng: random.Random) -> str:
    if event_type in ("CUSTOMS_HOLD", "DOCUMENTATION_REQUIRED", "CUSTOMS_CLEARANCE"):
        return rng.choices(["CUSTOMS_BROKER", "PORT_SYSTEM"], weights=[80, 20])[0]
    if event_type == "PORT_CONGESTION":
        return rng.choices(["PORT_SYSTEM", "CARRIER_EDI"], weights=[75, 25])[0]
    if event_type in ("PICKED_UP", "DELIVERED"):
        return rng.choices(["WAREHOUSE_WMS", "CARRIER_EDI"], weights=[60, 40])[0]
    if event_type == "IN_TRANSIT":
        return rng.choices(["CARRIER_EDI", "IOT_TELEMETRY"], weights=[72, 28])[0]
    if event_type == "DELAY_REPORTED":
        return rng.choices(["CARRIER_EDI", "TMS_MANUAL", "PORT_SYSTEM"], weights=[60, 25, 15])[0]
    if event_type == "DELIVERY_EXCEPTION":
        return rng.choices(["CARRIER_EDI", "WAREHOUSE_WMS", "TMS_MANUAL"], weights=[55, 30, 15])[0]
    return "CARRIER_EDI" if mode != "OCEAN" or rng.random() < 0.7 else "PORT_SYSTEM"


def distribute_timestamps(start: datetime, end: datetime, count: int, rng: random.Random) -> list[datetime]:
    """Return strictly increasing UTC timestamps between start and end (inclusive endpoints)."""
    if count <= 1:
        return [start]
    if count == 2:
        return [start, end]
    total_sec = max(int((end - start).total_seconds()), count * 3600)
    # Create weighted positive gaps so timestamps look organic
    gaps = [rng.uniform(0.6, 1.8) for _ in range(count - 1)]
    gap_sum = sum(gaps)
    times = [start]
    elapsed = 0.0
    for i in range(count - 2):
        elapsed += gaps[i] / gap_sum * total_sec
        t = start + timedelta(seconds=max(int(elapsed), int((times[-1] - start).total_seconds()) + 600))
        if t >= end:
            t = times[-1] + timedelta(minutes=15)
        times.append(t)
    final_t = max(end, times[-1] + timedelta(minutes=15))
    times.append(final_t)
    # Ensure exact clamping to end when possible by monotonic step
    if times[-1] > end and (end - start).total_seconds() >= (count - 1) * 900:
        step = (end - start) / (count - 1)
        times = [start + step * i for i in range(count)]
        times[-1] = end
    return times


def build_hero_shipments(customer_map: dict[str, dict[str, Any]]) -> dict[int, tuple[dict[str, Any], list[dict[str, Any]]]]:
    """Build deterministic flagship demo scenarios mapped to specific shipment indices."""
    heroes: dict[int, tuple[dict[str, Any], list[dict[str, Any]]]] = {}

    def add_hero(
        seq: int,
        cust_id: str,
        origin: tuple[str, str],
        dest: tuple[str, str],
        mode: str,
        category: str,
        weight: float,
        value: float,
        carrier: str,
        priority: str,
        status: str,
        created_at: datetime,
        promised_at: datetime,
        current_eta: datetime,
        actual_at: datetime | None,
        events_spec: list[tuple[str, datetime, str, str, str, str]],
    ) -> None:
        shp_id = f"SHP-{seq:06d}"
        shp = {
            "shipment_id": shp_id,
            "customer_id": cust_id,
            "origin_city": origin[0],
            "origin_country": origin[1],
            "destination_city": dest[0],
            "destination_country": dest[1],
            "transport_mode": mode,
            "product_category": category,
            "weight_kg": weight,
            "declared_value_usd": value,
            "created_at": fmt_ts(created_at),
            "promised_delivery_at": fmt_ts(promised_at),
            "current_eta": fmt_ts(current_eta),
            "actual_delivery_at": fmt_ts(actual_at),
            "status": status,
            "priority": priority,
            "carrier": carrier,
            "tracking_reference": make_tracking_ref(carrier, seq),
            "is_synthetic": True,
        }
        evts = []
        for etype, etime, ecity, ecntry, esrc, edesc in events_spec:
            evts.append({
                "shipment_id": shp_id,
                "event_type": etype,
                "event_time": fmt_ts(etime),
                "location_city": ecity,
                "location_country": ecntry,
                "description": edesc,
                "source": esrc,
                "is_synthetic": True,
            })
        heroes[seq] = (shp, evts)

    # 1. SHP-000123: Flagship critical customer ocean shipment delayed due to port congestion
    add_hero(
        123,
        "CUST-001",
        ("Shanghai", "CN"),
        ("Los Angeles", "US"),
        "OCEAN",
        "Medical Equipment",
        4850.0,
        428500.0,
        "PacificBridge Freight",
        "CRITICAL",
        "DELAYED",
        datetime(2026, 12, 10, 8, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 28, 18, 0, tzinfo=timezone.utc),
        datetime(2027, 1, 4, 16, 0, tzinfo=timezone.utc),
        None,
        [
            ("BOOKING_CONFIRMED", datetime(2026, 12, 10, 8, 0, tzinfo=timezone.utc), "Shanghai", "CN", "CARRIER_EDI", "Booking confirmed with PacificBridge Freight on Trans-Pacific sailing PBF-882."),
            ("PICKED_UP", datetime(2026, 12, 11, 10, 30, tzinfo=timezone.utc), "Shanghai", "CN", "WAREHOUSE_WMS", "Temperature-sensitive medical equipment container sealed and picked up from shipper facility."),
            ("DEPARTED_ORIGIN", datetime(2026, 12, 12, 22, 15, tzinfo=timezone.utc), "Shanghai", "CN", "PORT_SYSTEM", "Container vessel departed Yangshan Deep-Water Port en route to Los Angeles."),
            ("IN_TRANSIT", datetime(2026, 12, 19, 14, 0, tzinfo=timezone.utc), "Busan", "KR", "CARRIER_EDI", "Mid-voyage checkpoint confirmed; vessel transited Busan corridor on schedule."),
            ("ARRIVED_HUB", datetime(2026, 12, 27, 6, 45, tzinfo=timezone.utc), "Long Beach", "US", "PORT_SYSTEM", "Vessel arrived at San Pedro Bay anchorage awaiting berth assignment at Los Angeles terminal."),
            ("PORT_CONGESTION", datetime(2026, 12, 28, 11, 20, tzinfo=timezone.utc), "Los Angeles", "US", "PORT_SYSTEM", "Port congestion alert: 4-day terminal berth queue and chassis shortage delaying container discharge."),
            ("DELAY_REPORTED", datetime(2026, 12, 29, 19, 30, tzinfo=timezone.utc), "Los Angeles", "US", "CARRIER_EDI", "Delay reported by PacificBridge Freight: berth shifted; revised ETA 2027-01-04T16:00:00Z (+7 days vs promised)."),
        ],
    )

    # 2. SHP-000204: Ocean shipment held by customs due to missing documentation
    add_hero(
        204,
        "CUST-002",
        ("Shenzhen", "CN"),
        ("Rotterdam", "NL"),
        "OCEAN",
        "Industrial Machinery",
        7420.0,
        312000.0,
        "BlueWave Maritime",
        "CRITICAL",
        "CUSTOMS_HOLD",
        datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 29, 20, 0, tzinfo=timezone.utc),
        datetime(2027, 1, 3, 14, 0, tzinfo=timezone.utc),
        None,
        [
            ("BOOKING_CONFIRMED", datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc), "Shenzhen", "CN", "CARRIER_EDI", "Booking confirmed with BlueWave Maritime for FCL robotics shipment."),
            ("PICKED_UP", datetime(2026, 12, 2, 14, 0, tzinfo=timezone.utc), "Shenzhen", "CN", "WAREHOUSE_WMS", "Robotics actuator crates picked up and loaded into 40ft HC container."),
            ("DEPARTED_ORIGIN", datetime(2026, 12, 4, 3, 30, tzinfo=timezone.utc), "Shenzhen", "CN", "PORT_SYSTEM", "Vessel sailed from Yantian Port bound for Rotterdam."),
            ("IN_TRANSIT", datetime(2026, 12, 14, 18, 0, tzinfo=timezone.utc), "Singapore", "SG", "CARRIER_EDI", "Trans-shipment checkpoint completed at Singapore hub."),
            ("ARRIVED_HUB", datetime(2026, 12, 28, 7, 15, tzinfo=timezone.utc), "Rotterdam", "NL", "PORT_SYSTEM", "Container discharged at Rotterdam Maasvlakte terminal."),
            ("DOCUMENTATION_REQUIRED", datetime(2026, 12, 29, 8, 40, tzinfo=timezone.utc), "Rotterdam", "NL", "CUSTOMS_BROKER", "Documentation required: missing Certificate of Origin and 2-digit HS code mismatch on Commercial Invoice."),
            ("CUSTOMS_HOLD", datetime(2026, 12, 29, 13, 10, tzinfo=timezone.utc), "Rotterdam", "NL", "CUSTOMS_BROKER", "Customs hold placed pending corrected Commercial Invoice and Certificate of Origin; demurrage free time expires 2027-01-02."),
        ],
    )

    # 3. SHP-000317: Air shipment with weather-related delay
    add_hero(
        317,
        "CUST-003",
        ("Chicago", "US"),
        ("London", "UK"),
        "AIR",
        "Pharmaceuticals",
        640.5,
        189400.0,
        "AeroSwift Freight",
        "HIGH",
        "DELAYED",
        datetime(2026, 12, 26, 6, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 30, 10, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 31, 20, 0, tzinfo=timezone.utc),
        None,
        [
            ("BOOKING_CONFIRMED", datetime(2026, 12, 26, 6, 0, tzinfo=timezone.utc), "Chicago", "US", "CARRIER_EDI", "Express cold-chain air booking confirmed with AeroSwift Freight."),
            ("PICKED_UP", datetime(2026, 12, 27, 9, 0, tzinfo=timezone.utc), "Chicago", "US", "WAREHOUSE_WMS", "Cold-chain pharma pallets scanned and staged inside temperature-controlled vault."),
            ("ARRIVED_HUB", datetime(2026, 12, 27, 18, 30, tzinfo=timezone.utc), "Chicago", "US", "CARRIER_EDI", "Cargo tendered at O'Hare International cargo apron for overnight freighter loading."),
            ("WEATHER_DELAY", datetime(2026, 12, 28, 4, 15, tzinfo=timezone.utc), "Chicago", "US", "CARRIER_EDI", "Weather delay: severe winter ice storm closed ORD cargo apron; de-icing backlog suspended departures."),
            ("DELAY_REPORTED", datetime(2026, 12, 29, 15, 0, tzinfo=timezone.utc), "Chicago", "US", "TMS_MANUAL", "Delay reported: cargo rebooked onto next confirmed freighter flight; temperature stability verified at 4.2°C."),
        ],
    )

    # 4. SHP-000442: Stale tracking update (>96h silence) on critical ocean shipment
    add_hero(
        442,
        "CUST-004",
        ("Busan", "KR"),
        ("Seattle", "US"),
        "OCEAN",
        "Semiconductors",
        3180.0,
        512000.0,
        "PacificBridge Freight",
        "CRITICAL",
        "IN_TRANSIT",
        datetime(2026, 12, 16, 7, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 31, 18, 0, tzinfo=timezone.utc),
        datetime(2027, 1, 2, 12, 0, tzinfo=timezone.utc),
        None,
        [
            ("BOOKING_CONFIRMED", datetime(2026, 12, 16, 7, 0, tzinfo=timezone.utc), "Busan", "KR", "CARRIER_EDI", "Booking confirmed with PacificBridge Freight for precision semiconductor shipment."),
            ("PICKED_UP", datetime(2026, 12, 17, 11, 0, tzinfo=timezone.utc), "Busan", "KR", "WAREHOUSE_WMS", "Shock-monitored crates collected from Busan origin facility."),
            ("DEPARTED_ORIGIN", datetime(2026, 12, 18, 21, 0, tzinfo=timezone.utc), "Busan", "KR", "PORT_SYSTEM", "Vessel sailed from Busan New Port toward Seattle."),
            ("IN_TRANSIT", datetime(2026, 12, 25, 22, 0, tzinfo=timezone.utc), "Anchorage", "US", "IOT_TELEMETRY", "Last recorded in-transit checkpoint near Aleutian corridor; no tracking updates received for over 100 hours."),
        ],
    )

    # 5. SHP-000512: Clean delivered shipment with complete 8-step event timeline
    add_hero(
        512,
        "CUST-005",
        ("Singapore", "SG"),
        ("Amsterdam", "NL"),
        "AIR",
        "Consumer Goods",
        920.0,
        46800.0,
        "Meridian Air Cargo",
        "MEDIUM",
        "DELIVERED",
        datetime(2026, 12, 12, 8, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 18, 20, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 18, 14, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 18, 14, 0, tzinfo=timezone.utc),
        [
            ("BOOKING_CONFIRMED", datetime(2026, 12, 12, 8, 0, tzinfo=timezone.utc), "Singapore", "SG", "CARRIER_EDI", "Air freight booking confirmed with Meridian Air Cargo."),
            ("PICKED_UP", datetime(2026, 12, 12, 16, 0, tzinfo=timezone.utc), "Singapore", "SG", "WAREHOUSE_WMS", "Palletized retail cargo collected from Changi logistics park."),
            ("DEPARTED_ORIGIN", datetime(2026, 12, 13, 11, 30, tzinfo=timezone.utc), "Singapore", "SG", "CARRIER_EDI", "Freighter departed Singapore Changi Airport."),
            ("IN_TRANSIT", datetime(2026, 12, 14, 4, 20, tzinfo=timezone.utc), "Dubai", "AE", "CARRIER_EDI", "In-transit refueling and transfer scan confirmed at Dubai hub."),
            ("ARRIVED_HUB", datetime(2026, 12, 15, 19, 10, tzinfo=timezone.utc), "Amsterdam", "NL", "PORT_SYSTEM", "Shipment arrived at Amsterdam Schiphol cargo terminal."),
            ("CUSTOMS_CLEARANCE", datetime(2026, 12, 16, 13, 45, tzinfo=timezone.utc), "Amsterdam", "NL", "CUSTOMS_BROKER", "Customs clearance completed; import entry released without inspection."),
            ("OUT_FOR_DELIVERY", datetime(2026, 12, 18, 8, 30, tzinfo=timezone.utc), "Amsterdam", "NL", "CARRIER_EDI", "Out for delivery to Solstice Retail Group distribution center."),
            ("DELIVERED", datetime(2026, 12, 18, 14, 0, tzinfo=timezone.utc), "Amsterdam", "NL", "WAREHOUSE_WMS", "Delivered intact 6 hours ahead of promised SLA; signed POD received."),
        ],
    )

    # 6. SHP-000688: Critical shipment AT RISK of breaching SLA (not yet past promised delivery)
    add_hero(
        688,
        "CUST-001",
        ("Frankfurt", "DE"),
        ("Boston", "US"),
        "AIR",
        "Medical Equipment",
        410.0,
        214000.0,
        "AeroSwift Freight",
        "CRITICAL",
        "IN_TRANSIT",
        datetime(2026, 12, 28, 7, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 31, 0, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 31, 18, 0, tzinfo=timezone.utc),
        None,
        [
            ("BOOKING_CONFIRMED", datetime(2026, 12, 28, 7, 0, tzinfo=timezone.utc), "Frankfurt", "DE", "CARRIER_EDI", "Priority medical air booking confirmed with AeroSwift Freight."),
            ("PICKED_UP", datetime(2026, 12, 28, 13, 15, tzinfo=timezone.utc), "Frankfurt", "DE", "WAREHOUSE_WMS", "Diagnostic imaging spare parts picked up from Frankfurt warehouse."),
            ("DEPARTED_ORIGIN", datetime(2026, 12, 29, 2, 0, tzinfo=timezone.utc), "Frankfurt", "DE", "CARRIER_EDI", "Flight departed Frankfurt Airport for US gateway."),
            ("ARRIVED_HUB", datetime(2026, 12, 29, 15, 20, tzinfo=timezone.utc), "New York", "US", "PORT_SYSTEM", "Arrived at JFK cargo hub awaiting domestic feeder connection to Boston."),
            ("DELAY_REPORTED", datetime(2026, 12, 30, 8, 15, tzinfo=timezone.utc), "New York", "US", "CARRIER_EDI", "Delay reported: missed feeder flight connection; revised ETA slips 18 hours past promised delivery deadline."),
        ],
    )

    # 7. SHP-000731: Delivery exception (damaged outer packaging & partial refusal)
    add_hero(
        731,
        "CUST-006",
        ("Monterrey", "MX"),
        ("Detroit", "US"),
        "ROAD",
        "Automotive Parts",
        5240.0,
        96400.0,
        "CrestLine Carriers",
        "HIGH",
        "EXCEPTION",
        datetime(2026, 12, 22, 8, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 28, 16, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 31, 12, 0, tzinfo=timezone.utc),
        None,
        [
            ("BOOKING_CONFIRMED", datetime(2026, 12, 22, 8, 0, tzinfo=timezone.utc), "Monterrey", "MX", "CARRIER_EDI", "Cross-border FTL road booking confirmed with CrestLine Carriers."),
            ("PICKED_UP", datetime(2026, 12, 22, 15, 30, tzinfo=timezone.utc), "Monterrey", "MX", "WAREHOUSE_WMS", "6 palletized automotive assemblies loaded and sealed at origin plant."),
            ("DEPARTED_ORIGIN", datetime(2026, 12, 23, 6, 0, tzinfo=timezone.utc), "Monterrey", "MX", "CARRIER_EDI", "Linehaul trailer departed Monterrey north toward Laredo border."),
            ("CUSTOMS_CLEARANCE", datetime(2026, 12, 24, 10, 40, tzinfo=timezone.utc), "Laredo", "US", "CUSTOMS_BROKER", "US–Mexico border customs cleared via ACE manifest."),
            ("IN_TRANSIT", datetime(2026, 12, 26, 12, 0, tzinfo=timezone.utc), "Dallas", "US", "IOT_TELEMETRY", "In-transit GPS checkpoint passing Dallas corridor."),
            ("OUT_FOR_DELIVERY", datetime(2026, 12, 29, 9, 15, tzinfo=timezone.utc), "Detroit", "US", "CARRIER_EDI", "Dispatched for final-mile delivery to Kestrel Automotive Parts dock."),
            ("DELIVERY_EXCEPTION", datetime(2026, 12, 29, 14, 50, tzinfo=timezone.utc), "Detroit", "US", "WAREHOUSE_WMS", "Delivery exception: consignee refused 2 of 6 pallets due to crushed outer cartons; OS&D photos captured on POD."),
        ],
    )

    return heroes


def generate_shipments_and_events(
    n_shipments: int,
    customers: list[dict[str, Any]],
    rng: random.Random,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    customer_map = {c["customer_id"]: c for c in customers}
    heroes = build_hero_shipments(customer_map)

    shipments: list[dict[str, Any]] = []
    all_events: list[dict[str, Any]] = []

    for seq in range(1, n_shipments + 1):
        if seq in heroes:
            shp, evts = heroes[seq]
            shipments.append(shp)
            all_events.extend(evts)
            continue

        # Assign CUST-001 slightly more shipments to guarantee a rich multi-issue portfolio
        if rng.random() < 0.03:
            customer = customers[0]
        else:
            customer = rng.choice(customers)

        tier = customer["service_tier"]
        route = rng.choice(ROUTES)
        mode = rng.choice(route["modes"])
        carrier = pick_carrier_for_mode(mode, rng, tier)
        category = rng.choice(PRODUCT_CATEGORIES)
        weight_kg, declared_val = weight_and_value(mode, category, rng)

        sla_min, sla_max = SLA_DAY_RANGES[(tier, mode)]
        sla_days = rng.randint(sla_min, sla_max)

        # Priority correlated strongly with customer tier
        if tier == "CRITICAL":
            priority = rng.choices(["CRITICAL", "HIGH"], weights=[72, 28])[0]
        elif tier == "PRIORITY":
            priority = rng.choices(["HIGH", "MEDIUM", "CRITICAL"], weights=[55, 37, 8])[0]
        else:
            priority = rng.choices(["MEDIUM", "LOW", "HIGH"], weights=[52, 38, 10])[0]

        # Carrier-specific delay propensity (ensures PacificBridge Freight leads critical delay rate!)
        crit_delay_p = CARRIERS[carrier]["critical_delay_prob"]
        mult = CARRIERS[carrier]["delay_mult"]

        # Realistic status mix: ~54% DELIVERED, ~18% IN_TRANSIT, ~11% DELAYED, ~7% CUSTOMS_HOLD, ~5% EXCEPTION, ~5% BOOKED
        if tier == "CRITICAL":
            r = rng.random()
            if r < 0.50:
                status = "DELIVERED"
            elif r < 0.50 + crit_delay_p * 0.55:
                status = "DELAYED"
            elif r < 0.50 + crit_delay_p * 0.72:
                status = "CUSTOMS_HOLD"
            elif r < 0.50 + crit_delay_p * 0.85:
                status = "EXCEPTION"
            elif r < 0.94:
                status = "IN_TRANSIT"
            else:
                status = "BOOKED"
        else:
            base_weights = [
                56,                  # DELIVERED
                17,                  # IN_TRANSIT
                int(10 * mult),      # DELAYED
                int(7 * mult),       # CUSTOMS_HOLD
                int(5 * mult),       # EXCEPTION
                5,                   # BOOKED
            ]
            status = rng.choices(
                ["DELIVERED", "IN_TRANSIT", "DELAYED", "CUSTOMS_HOLD", "EXCEPTION", "BOOKED"],
                weights=base_weights,
            )[0]

        origin = (route["origin_city"], route["origin_country"])
        dest = (route["dest_city"], route["dest_country"])
        hub = route["hub"]
        port_hub = route["port_hub"]
        shp_id = f"SHP-{seq:06d}"

        if status == "DELIVERED":
            # Delivered sometime in the last 65 days (at least 2 hours before REFERENCE_NOW)
            created_days_ago = rng.randint(sla_days + 3, 95)
            created_at = REFERENCE_NOW - timedelta(days=created_days_ago, hours=rng.randint(0, 20))
            promised_at = created_at + timedelta(days=sla_days, hours=rng.randint(0, 12))

            # Some delivered shipments arrived late (carrier-dependent for realistic analytics!)
            was_late = rng.random() < (crit_delay_p if tier == "CRITICAL" else 0.14 * mult)
            if was_late:
                delta_hours = rng.randint(6, int(72 * mult))
                actual_at = promised_at + timedelta(hours=delta_hours)
            else:
                delta_hours = rng.randint(2, max(6, sla_days * 6))
                actual_at = promised_at - timedelta(hours=delta_hours)

            if actual_at > REFERENCE_NOW - timedelta(hours=2):
                actual_at = REFERENCE_NOW - timedelta(hours=rng.randint(2, 36))
            if actual_at <= created_at + timedelta(hours=12):
                actual_at = created_at + timedelta(hours=12)
            current_eta = actual_at

            # Build clean 6-8 step sequence
            event_types = ["BOOKING_CONFIRMED", "PICKED_UP", "DEPARTED_ORIGIN", "IN_TRANSIT", "ARRIVED_HUB"]
            if origin[1] != dest[1] and rng.random() < 0.72:
                event_types.append("CUSTOMS_CLEARANCE")
            if was_late and rng.random() < 0.75:
                delay_evt = rng.choice(["PORT_CONGESTION", "WEATHER_DELAY", "DELAY_REPORTED"]) if mode == "OCEAN" else rng.choice(["WEATHER_DELAY", "DELAY_REPORTED"])
                event_types.insert(4, delay_evt)
            event_types.extend(["OUT_FOR_DELIVERY", "DELIVERED"])

            times = distribute_timestamps(created_at, actual_at, len(event_types), rng)
            locs = []
            for et in event_types:
                if et in ("BOOKING_CONFIRMED", "PICKED_UP", "DEPARTED_ORIGIN"):
                    locs.append(origin)
                elif et in ("IN_TRANSIT", "WEATHER_DELAY", "DELAY_REPORTED"):
                    locs.append(hub)
                elif et == "PORT_CONGESTION":
                    locs.append(port_hub)
                else:
                    locs.append(dest)

            evts = [
                {
                    "shipment_id": shp_id,
                    "event_type": et,
                    "event_time": fmt_ts(tm),
                    "location_city": loc[0],
                    "location_country": loc[1],
                    "description": build_event_descriptions(et, mode, loc[0], loc[1], carrier),
                    "source": pick_event_source(et, mode, rng),
                    "is_synthetic": True,
                }
                for et, tm, loc in zip(event_types, times, locs)
            ]

        elif status == "BOOKED":
            created_at = REFERENCE_NOW - timedelta(hours=rng.randint(2, 36))
            promised_at = created_at + timedelta(days=sla_days, hours=rng.randint(0, 12))
            current_eta = promised_at - timedelta(hours=rng.randint(0, 6))
            actual_at = None
            evts = [{
                "shipment_id": shp_id,
                "event_type": "BOOKING_CONFIRMED",
                "event_time": fmt_ts(created_at),
                "location_city": origin[0],
                "location_country": origin[1],
                "description": build_event_descriptions("BOOKING_CONFIRMED", mode, origin[0], origin[1], carrier),
                "source": "CARRIER_EDI",
                "is_synthetic": True,
            }]

        elif status == "IN_TRANSIT":
            # Mix of on-track, slight ETA slip (at risk), and ~20% stale tracking (>48h silence)
            make_stale = rng.random() < 0.22
            make_at_risk = rng.random() < 0.24
            elapsed_days = rng.randint(max(1, sla_days // 4), max(2, sla_days - 1))
            created_at = REFERENCE_NOW - timedelta(days=elapsed_days, hours=rng.randint(2, 18))
            promised_at = created_at + timedelta(days=sla_days, hours=rng.randint(4, 18))
            if make_at_risk:
                current_eta = promised_at + timedelta(hours=rng.randint(8, 48))
            else:
                current_eta = promised_at - timedelta(hours=rng.randint(2, 18))
            actual_at = None

            if make_stale:
                last_evt_time = REFERENCE_NOW - timedelta(hours=rng.randint(52, 118))
                if last_evt_time <= created_at + timedelta(hours=6):
                    last_evt_time = created_at + timedelta(hours=6)
            else:
                last_evt_time = REFERENCE_NOW - timedelta(hours=rng.randint(2, 34))

            event_types = ["BOOKING_CONFIRMED", "PICKED_UP", "DEPARTED_ORIGIN", "IN_TRANSIT"]
            if rng.random() < 0.45:
                event_types.append("ARRIVED_HUB")
            if make_at_risk and rng.random() < 0.45:
                event_types.append("DELAY_REPORTED")

            times = distribute_timestamps(created_at, last_evt_time, len(event_types), rng)
            locs = [origin if i < 3 else (hub if i == 3 else port_hub) for i in range(len(event_types))]
            evts = [
                {
                    "shipment_id": shp_id,
                    "event_type": et,
                    "event_time": fmt_ts(tm),
                    "location_city": loc[0],
                    "location_country": loc[1],
                    "description": build_event_descriptions(et, mode, loc[0], loc[1], carrier),
                    "source": pick_event_source(et, mode, rng),
                    "is_synthetic": True,
                }
                for et, tm, loc in zip(event_types, times, locs)
            ]

        elif status == "DELAYED":
            # Active delayed shipment; ~65% already past promised delivery, ~35% projected late
            past_due = rng.random() < 0.65
            if past_due:
                promised_at = REFERENCE_NOW - timedelta(hours=rng.randint(8, 96))
                created_at = promised_at - timedelta(days=sla_days, hours=rng.randint(0, 12))
                current_eta = REFERENCE_NOW + timedelta(days=rng.randint(1, 5), hours=rng.randint(2, 18))
            else:
                promised_at = REFERENCE_NOW + timedelta(hours=rng.randint(6, 42))
                created_at = promised_at - timedelta(days=sla_days, hours=rng.randint(0, 8))
                current_eta = promised_at + timedelta(hours=rng.randint(18, 96))
            actual_at = None

            last_evt_time = REFERENCE_NOW - timedelta(hours=rng.randint(3, 60 if rng.random() < 0.25 else 30))
            if last_evt_time <= created_at + timedelta(hours=12):
                last_evt_time = created_at + timedelta(hours=12)

            if mode == "OCEAN":
                cause = rng.choices(["PORT_CONGESTION", "DELAY_REPORTED", "WEATHER_DELAY"], weights=[52, 33, 15])[0]
            elif mode == "AIR":
                cause = rng.choices(["WEATHER_DELAY", "DELAY_REPORTED"], weights=[58, 42])[0]
            else:
                cause = rng.choices(["DELAY_REPORTED", "WEATHER_DELAY"], weights=[68, 32])[0]

            event_types = ["BOOKING_CONFIRMED", "PICKED_UP", "DEPARTED_ORIGIN", "IN_TRANSIT", "ARRIVED_HUB", cause]
            if cause != "DELAY_REPORTED":
                event_types.append("DELAY_REPORTED")

            times = distribute_timestamps(created_at, last_evt_time, len(event_types), rng)
            locs = [
                origin, origin, origin, hub, port_hub if mode == "OCEAN" else hub,
                port_hub if cause == "PORT_CONGESTION" else hub,
                port_hub if cause == "PORT_CONGESTION" else hub,
            ][:len(event_types)]

            evts = [
                {
                    "shipment_id": shp_id,
                    "event_type": et,
                    "event_time": fmt_ts(tm),
                    "location_city": loc[0],
                    "location_country": loc[1],
                    "description": build_event_descriptions(et, mode, loc[0], loc[1], carrier),
                    "source": pick_event_source(et, mode, rng),
                    "is_synthetic": True,
                }
                for et, tm, loc in zip(event_types, times, locs)
            ]

        elif status == "CUSTOMS_HOLD":
            past_due = rng.random() < 0.45
            if past_due:
                promised_at = REFERENCE_NOW - timedelta(hours=rng.randint(6, 72))
            else:
                promised_at = REFERENCE_NOW + timedelta(hours=rng.randint(8, 72))
            created_at = promised_at - timedelta(days=sla_days)
            current_eta = max(promised_at, REFERENCE_NOW) + timedelta(days=rng.randint(1, 4), hours=rng.randint(4, 16))
            actual_at = None

            last_evt_time = REFERENCE_NOW - timedelta(hours=rng.randint(3, 55 if rng.random() < 0.2 else 28))
            if last_evt_time <= created_at + timedelta(hours=12):
                last_evt_time = created_at + timedelta(hours=12)

            event_types = ["BOOKING_CONFIRMED", "PICKED_UP", "DEPARTED_ORIGIN", "IN_TRANSIT", "ARRIVED_HUB"]
            if rng.random() < 0.65:
                event_types.append("DOCUMENTATION_REQUIRED")
            event_types.append("CUSTOMS_HOLD")

            times = distribute_timestamps(created_at, last_evt_time, len(event_types), rng)
            locs = [origin, origin, origin, hub, dest, dest, dest][:len(event_types)]
            evts = [
                {
                    "shipment_id": shp_id,
                    "event_type": et,
                    "event_time": fmt_ts(tm),
                    "location_city": loc[0],
                    "location_country": loc[1],
                    "description": build_event_descriptions(et, mode, loc[0], loc[1], carrier),
                    "source": pick_event_source(et, mode, rng),
                    "is_synthetic": True,
                }
                for et, tm, loc in zip(event_types, times, locs)
            ]

        else:  # EXCEPTION
            past_due = rng.random() < 0.55
            if past_due:
                promised_at = REFERENCE_NOW - timedelta(hours=rng.randint(6, 80))
            else:
                promised_at = REFERENCE_NOW + timedelta(hours=rng.randint(6, 48))
            created_at = promised_at - timedelta(days=sla_days)
            current_eta = max(promised_at, REFERENCE_NOW) + timedelta(days=rng.randint(1, 3), hours=rng.randint(2, 16))
            actual_at = None

            last_evt_time = REFERENCE_NOW - timedelta(hours=rng.randint(2, 30))
            if last_evt_time <= created_at + timedelta(hours=12):
                last_evt_time = created_at + timedelta(hours=12)

            event_types = ["BOOKING_CONFIRMED", "PICKED_UP", "DEPARTED_ORIGIN", "IN_TRANSIT", "ARRIVED_HUB", "OUT_FOR_DELIVERY", "DELIVERY_EXCEPTION"]
            times = distribute_timestamps(created_at, last_evt_time, len(event_types), rng)
            locs = [origin, origin, origin, hub, dest, dest, dest]
            evts = [
                {
                    "shipment_id": shp_id,
                    "event_type": et,
                    "event_time": fmt_ts(tm),
                    "location_city": loc[0],
                    "location_country": loc[1],
                    "description": build_event_descriptions(et, mode, loc[0], loc[1], carrier),
                    "source": pick_event_source(et, mode, rng),
                    "is_synthetic": True,
                }
                for et, tm, loc in zip(event_types, times, locs)
            ]

        shipments.append({
            "shipment_id": shp_id,
            "customer_id": customer["customer_id"],
            "origin_city": origin[0],
            "origin_country": origin[1],
            "destination_city": dest[0],
            "destination_country": dest[1],
            "transport_mode": mode,
            "product_category": category,
            "weight_kg": weight_kg,
            "declared_value_usd": declared_val,
            "created_at": fmt_ts(created_at),
            "promised_delivery_at": fmt_ts(promised_at),
            "current_eta": fmt_ts(current_eta),
            "actual_delivery_at": fmt_ts(actual_at),
            "status": status,
            "priority": priority,
            "carrier": carrier,
            "tracking_reference": make_tracking_ref(carrier, seq),
            "is_synthetic": True,
        })
        all_events.extend(evts)

    # Sort events chronologically and assign sequential EVT IDs
    all_events.sort(key=lambda e: (e["shipment_id"], e["event_time"], e["event_type"]))
    for idx, evt in enumerate(all_events, start=1):
        evt["event_id"] = f"EVT-{idx:06d}"

    ordered_events = [
        {
            "event_id": e["event_id"],
            "shipment_id": e["shipment_id"],
            "event_type": e["event_type"],
            "event_time": e["event_time"],
            "location_city": e["location_city"],
            "location_country": e["location_country"],
            "description": e["description"],
            "source": e["source"],
            "is_synthetic": e["is_synthetic"],
        }
        for e in all_events
    ]
    return shipments, ordered_events


def parse_ts(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def generate_tasks(
    shipments: list[dict[str, Any]],
    events: list[dict[str, Any]],
    users: list[dict[str, Any]],
    target_min: int,
    target_max: int,
    rng: random.Random,
) -> list[dict[str, Any]]:
    analysts = [u["username"] for u in users if u["role"] == "ANALYST" and u["is_active"]]
    managers = [u["username"] for u in users if u["role"] == "MANAGER" and u["is_active"]]
    staff = analysts + managers

    latest_evt_by_shp: dict[str, str] = {}
    for e in events:
        sid = e["shipment_id"]
        if sid not in latest_evt_by_shp or e["event_time"] > latest_evt_by_shp[sid]:
            latest_evt_by_shp[sid] = e["event_time"]

    shp_map = {s["shipment_id"]: s for s in shipments}
    tasks: list[dict[str, Any]] = []

    def add_task(sid: str, ttype: str, title: str, desc: str, prio: str, tstatus: str, assignee: str, created_dt: datetime, due_hours: int) -> None:
        s_created = parse_ts(shp_map[sid]["created_at"])
        c_dt = max(created_dt, s_created + timedelta(minutes=30))
        if c_dt > REFERENCE_NOW:
            c_dt = REFERENCE_NOW - timedelta(minutes=30)
        d_dt = c_dt + timedelta(hours=due_hours)
        tasks.append({
            "task_id": f"TSK-{len(tasks) + 1:06d}",
            "shipment_id": sid,
            "task_type": ttype,
            "title": title,
            "description": desc,
            "priority": prio,
            "task_status": tstatus,
            "assigned_to": assignee,
            "created_at": fmt_ts(c_dt),
            "due_at": fmt_ts(d_dt),
            "is_synthetic": True,
        })

    # Hero tasks
    add_task("SHP-000123", "ESCALATE_SLA_BREACH", "L3 Escalation: Critical port congestion SLA breach", "Escalate active SLA breach for Helios MedTech Systems SHP-000123 to Director of Ops per SOP-003.", "CRITICAL", "OPEN", "priya.nair", datetime(2026, 12, 29, 20, 0, tzinfo=timezone.utc), 4)
    add_task("SHP-000123", "CONTACT_CARRIER", "Request berth priority from PacificBridge Freight", "Contact escalations@pacificbridge.example regarding Long Beach anchorage queue and expedited discharge.", "CRITICAL", "IN_PROGRESS", "elena.rossi", datetime(2026, 12, 29, 20, 15, tzinfo=timezone.utc), 2)
    add_task("SHP-000123", "NOTIFY_CUSTOMER", "Prepare proactive delay advisory for Helios MedTech", "Draft customer email explaining LA port congestion delay and revised ETA 2027-01-04 (PENDING_APPROVAL).", "CRITICAL", "WAITING_EXTERNAL", "elena.rossi", datetime(2026, 12, 29, 21, 0, tzinfo=timezone.utc), 2)

    add_task("SHP-000204", "REQUEST_CUSTOMS_UPDATE", "Resolve missing Certificate of Origin & HS code mismatch", "Coordinate with Rotterdam customs broker and shipper to replace Commercial Invoice and supply CO per SOP-002.", "CRITICAL", "IN_PROGRESS", "marcus.chen", datetime(2026, 12, 29, 13, 30, tzinfo=timezone.utc), 4)
    add_task("SHP-000204", "ESCALATE_SLA_BREACH", "L2 Escalation: Critical customs hold at Rotterdam", "Notify Operations Manager and Trade Compliance Lead due to missing docs on CRITICAL shipment SHP-000204.", "CRITICAL", "OPEN", "david.miller", datetime(2026, 12, 29, 14, 0, tzinfo=timezone.utc), 3)

    add_task("SHP-000317", "CONTACT_CARRIER", "Verify ORD reopening & cold-chain hold status", "Confirm next departing freighter slot with AeroSwift Freight AOG desk and verify 2-8C warehouse storage.", "HIGH", "IN_PROGRESS", "amara.okafor", datetime(2026, 12, 29, 16, 0, tzinfo=timezone.utc), 4)
    add_task("SHP-000442", "CONTACT_CARRIER", "Investigate >96h stale tracking gap on PacificBridge vessel", "Re-poll CARRIER_EDI and contact PacificBridge Freight for confirmed AIS position and Seattle ETA per SOP-005.", "CRITICAL", "OPEN", "elena.rossi", datetime(2026, 12, 29, 10, 0, tzinfo=timezone.utc), 4)
    add_task("SHP-000688", "REVIEW_ETA", "Validate revised JFK feeder connection ETA", "Shipment at risk of missing 2026-12-31T00:00Z promised delivery; assess direct road bridge from JFK to Boston.", "CRITICAL", "OPEN", "marcus.chen", datetime(2026, 12, 30, 9, 0, tzinfo=timezone.utc), 3)
    add_task("SHP-000731", "INVESTIGATE_EXCEPTION", "Process OS&D damage report for 2 refused pallets", "Collect signed POD exception notation, high-res photos, and file preliminary claim notice with CrestLine Carriers.", "HIGH", "IN_PROGRESS", "amara.okafor", datetime(2026, 12, 29, 16, 30, tzinfo=timezone.utc), 12)

    hero_ids = {"SHP-000123", "SHP-000204", "SHP-000317", "SHP-000442", "SHP-000688", "SHP-000731"}

    # Prioritize active issue shipments
    issue_shipments = [
        s for s in shipments
        if s["shipment_id"] not in hero_ids and s["status"] in ("DELAYED", "CUSTOMS_HOLD", "EXCEPTION")
    ]
    at_risk_in_transit = [
        s for s in shipments
        if s["shipment_id"] not in hero_ids and s["status"] == "IN_TRANSIT"
        and (s["current_eta"] > s["promised_delivery_at"] or (REFERENCE_NOW - parse_ts(latest_evt_by_shp[s["shipment_id"]])).total_seconds() > 48 * 3600)
    ]
    rng.shuffle(issue_shipments)
    rng.shuffle(at_risk_in_transit)

    target_total = rng.randint(target_min, target_max)
    task_specs = {
        "DELAYED": [("CONTACT_CARRIER", "Contact carrier for recovery ETA", "Request confirmed departure/berth slot and recovery plan from carrier priority desk."),
                    ("REVIEW_ETA", "Validate carrier ETA revision", "Compare revised ETA against REF-005 transit benchmarks and hub buffer rules."),
                    ("NOTIFY_CUSTOMER", "Draft customer delay advisory", "Prepare PENDING_APPROVAL email update per SOP-004."),
                    ("ESCALATE_SLA_BREACH", "Evaluate SLA breach escalation", "Review SLA variance against SOP-003 escalation hierarchy.")],
        "CUSTOMS_HOLD": [("REQUEST_CUSTOMS_UPDATE", "Follow up with customs broker", "Verify entry number, hold code, missing documents, and free-time expiry."),
                         ("NOTIFY_CUSTOMER", "Request missing compliance docs", "Prepare PENDING_APPROVAL draft requesting corrected CI/CO/packing list."),
                         ("ESCALATE_SLA_BREACH", "Escalate customs hold SLA risk", "Alert Operations Manager if hold threatens promised delivery or demurrage.")],
        "EXCEPTION": [("INVESTIGATE_EXCEPTION", "Investigate delivery exception & OS&D", "Gather POD exception notes, damage photos, and consignee statement per SOP-006."),
                      ("CONTACT_CARRIER", "Coordinate redelivery or claim notice", "Confirm carrier disposition instructions and preserve claim filing deadline."),
                      ("NOTIFY_CUSTOMER", "Draft exception disposition notice", "Request written disposition instruction via PENDING_APPROVAL draft.")],
        "IN_TRANSIT": [("CONTACT_CARRIER", "Check stale tracking status", "Verify physical cargo location after >48h without automated EDI update per SOP-005."),
                       ("REVIEW_ETA", "Review projected ETA slippage", "Validate current ETA against promised delivery date and evaluate mitigation.")],
    }

    pool = issue_shipments + at_risk_in_transit
    for s in pool:
        if len(tasks) >= target_total:
            break
        opts = task_specs.get(s["status"], task_specs["IN_TRANSIT"])
        n_for_shp = 2 if (s["priority"] == "CRITICAL" and len(tasks) + 2 <= target_total and rng.random() < 0.4) else 1
        chosen = rng.sample(opts, k=min(n_for_shp, len(opts)))
        for ttype, title, desc in chosen:
            tstatus = rng.choices(["OPEN", "IN_PROGRESS", "WAITING_EXTERNAL", "COMPLETED", "CANCELLED"], weights=[38, 28, 16, 14, 4])[0]
            assignee = rng.choice(managers if ttype == "ESCALATE_SLA_BREACH" else staff)
            base_dt = parse_ts(latest_evt_by_shp[s["shipment_id"]]) + timedelta(hours=rng.randint(1, 10))
            due_h = 4 if s["priority"] == "CRITICAL" else (12 if s["priority"] == "HIGH" else 24)
            add_task(s["shipment_id"], ttype, f"{title} ({s['shipment_id']})", desc, s["priority"], tstatus, assignee, base_dt, due_h)

    return tasks


def generate_notification_drafts(
    shipments: list[dict[str, Any]],
    customers: list[dict[str, Any]],
    users: list[dict[str, Any]],
    target_min: int,
    target_max: int,
    rng: random.Random,
) -> list[dict[str, Any]]:
    cust_map = {c["customer_id"]: c for c in customers}
    approvers = [u["user_id"] for u in users if u["role"] in ("MANAGER", "ADMIN") and u["is_active"]]
    shp_map = {s["shipment_id"]: s for s in shipments}
    drafts: list[dict[str, Any]] = []

    def add_draft(sid: str, channel: str, subject: str, body: str, status: str, created_dt: datetime) -> None:
        s = shp_map[sid]
        c = cust_map[s["customer_id"]]
        c_dt = max(created_dt, parse_ts(s["created_at"]) + timedelta(hours=1))
        if c_dt > REFERENCE_NOW:
            c_dt = REFERENCE_NOW - timedelta(minutes=20)
        approved_by = "" if status == "PENDING_APPROVAL" else rng.choice(approvers)
        drafts.append({
            "draft_id": f"DRF-{len(drafts) + 1:06d}",
            "shipment_id": sid,
            "channel": channel,
            "recipient": c["contact_email"],
            "subject": subject,
            "body": body,
            "approval_status": status,
            "created_at": fmt_ts(c_dt),
            "approved_by": approved_by,
            "is_synthetic": True,
        })

    # Hero drafts (strictly Draft-Only — never represented as sent!)
    add_draft(
        "SHP-000123",
        "EMAIL",
        "Delay Advisory: Shipment SHP-000123 – Revised ETA 2027-01-04",
        "Dear Helios MedTech Systems Team, We are writing with a proactive update on ocean shipment SHP-000123 (Shanghai, CN to Los Angeles, US). Due to port congestion at the Los Angeles terminal, the vessel is awaiting berth assignment, revising the estimated arrival to 2027-01-04T16:00:00Z (previously promised 2026-12-28T18:00:00Z). We have escalated with PacificBridge Freight for priority discharge and pre-booked drayage. Next update will follow within 12 hours. [DRAFT – PENDING APPROVAL]",
        "PENDING_APPROVAL",
        datetime(2026, 12, 29, 21, 15, tzinfo=timezone.utc),
    )
    add_draft(
        "SHP-000204",
        "EMAIL",
        "Action Required: Customs Hold on Shipment SHP-000204 – Missing Certificate of Origin",
        "Dear Vanguard Industrial Robotics Team, Ocean shipment SHP-000204 (Shenzhen, CN to Rotterdam, NL) is currently on customs hold pending a Certificate of Origin and corrected Commercial Invoice resolving an HS code mismatch. To protect terminal free time expiring 2027-01-02, please provide the revised documents within 4 hours. Revised ETA is 2027-01-03T14:00:00Z. [DRAFT – PENDING APPROVAL]",
        "PENDING_APPROVAL",
        datetime(2026, 12, 29, 14, 30, tzinfo=timezone.utc),
    )
    add_draft(
        "SHP-000317",
        "EMAIL",
        "Delay Advisory: Shipment SHP-000317 – Weather Disruption at Chicago O'Hare",
        "Dear Aurora BioPharma Ltd Team, Air shipment SHP-000317 (Chicago, US to London, UK) experienced a weather delay due to ice-storm apron closures at Chicago O'Hare. Cold-chain storage remains verified at 4.2°C, and cargo is rebooked on the next confirmed freighter. Revised ETA is 2026-12-31T20:00:00Z. [DRAFT – PENDING APPROVAL]",
        "PENDING_APPROVAL",
        datetime(2026, 12, 29, 17, 0, tzinfo=timezone.utc),
    )
    add_draft(
        "SHP-000731",
        "EMAIL",
        "Delivery Exception Notice: Shipment SHP-000731 – Disposition Requested",
        "Dear Kestrel Automotive Parts Team, Road shipment SHP-000731 (Monterrey, MX to Detroit, US) recorded a delivery exception: 2 of 6 pallets were refused due to crushed outer cartons, and OS&D photos were captured on the delivery receipt. Please confirm written disposition instructions for the remaining pallets and replacement scheduling. [DRAFT – PENDING APPROVAL]",
        "PENDING_APPROVAL",
        datetime(2026, 12, 29, 17, 45, tzinfo=timezone.utc),
    )

    hero_done = {"SHP-000123", "SHP-000204", "SHP-000317", "SHP-000731"}
    candidates = [
        s for s in shipments
        if s["shipment_id"] not in hero_done and s["status"] in ("DELAYED", "CUSTOMS_HOLD", "EXCEPTION", "IN_TRANSIT")
    ]
    rng.shuffle(candidates)
    target_total = rng.randint(target_min, target_max)

    for s in candidates:
        if len(drafts) >= target_total:
            break
        c = cust_map[s["customer_id"]]
        eta_date = s["current_eta"][:10]
        channel = rng.choices(["EMAIL", "PORTAL_MESSAGE", "SMS_ALERT"], weights=[68, 22, 10])[0]
        ap_status = rng.choices(["PENDING_APPROVAL", "APPROVED", "REJECTED"], weights=[52, 34, 14])[0]

        if s["status"] == "CUSTOMS_HOLD":
            subject = f"Action Required: Customs Hold on Shipment {s['shipment_id']} – Updated ETA {eta_date}"
            body = (
                f"Dear {c['customer_name']} Team, Shipment {s['shipment_id']} ({s['origin_city']}, {s['origin_country']} to "
                f"{s['destination_city']}, {s['destination_country']}) is currently awaiting customs release. Our team is coordinating "
                f"with the licensed broker to resolve documentation checks. Current estimated arrival: {eta_date}. [SYNTHETIC DRAFT]"
            )
        elif s["status"] == "EXCEPTION":
            subject = f"Delivery Exception Notice: Shipment {s['shipment_id']} – Next Steps"
            body = (
                f"Dear {c['customer_name']} Team, A delivery exception was recorded on shipment {s['shipment_id']} moving via "
                f"{s['carrier']}. Our operations team is reviewing carrier evidence and will share disposition options shortly. [SYNTHETIC DRAFT]"
            )
        else:
            subject = f"Delay Advisory: Shipment {s['shipment_id']} – Revised ETA {eta_date}"
            body = (
                f"Dear {c['customer_name']} Team, We are providing a proactive status update on shipment {s['shipment_id']} "
                f"({s['origin_city']}, {s['origin_country']} to {s['destination_city']}, {s['destination_country']}). "
                f"Current estimated arrival is {eta_date}. Our operations team is monitoring milestones with {s['carrier']}. [SYNTHETIC DRAFT]"
            )
        if channel == "SMS_ALERT":
            body = f"CargoMind Draft Alert: Shipment {s['shipment_id']} ({s['status']}). Revised ETA {eta_date}. Details in portal."

        add_draft(s["shipment_id"], channel, subject, body, ap_status, REFERENCE_NOW - timedelta(hours=rng.randint(2, 96)))

    return drafts


def generate_audit_logs(
    users: list[dict[str, Any]],
    shipments: list[dict[str, Any]],
    tasks: list[dict[str, Any]],
    drafts: list[dict[str, Any]],
    target_count: int,
    rng: random.Random,
) -> list[dict[str, Any]]:
    active_users = [u for u in users if u["is_active"]]
    non_auditors = [u for u in active_users if u["role"] != "AUDITOR"]
    managers_admins = [u for u in active_users if u["role"] in ("MANAGER", "ADMIN")]

    logs: list[dict[str, Any]] = []

    def push(uid: str, action: str, res_id: str, dt: datetime, details: str) -> None:
        logs.append({
            "audit_id": "",
            "user_id": uid,
            "action": action,
            "resource_id": res_id,
            "created_at": fmt_ts(dt),
            "details": details,
        })

    # Seed realistic audit entries tied to actual draft approvals/rejections
    for d in drafts:
        if d["approval_status"] in ("APPROVED", "REJECTED") and d["approved_by"]:
            act = "APPROVE_NOTIFICATION" if d["approval_status"] == "APPROVED" else "REJECT_NOTIFICATION"
            dt = min(REFERENCE_NOW, parse_ts(d["created_at"]) + timedelta(minutes=rng.randint(20, 180)))
            push(d["approved_by"], act, d["draft_id"], dt, f"{act} for shipment {d['shipment_id']} draft ({d['channel']}); policy check SOP-004/SOP-009.")

    # Seed a few explicit ACCESS_DENIED entries illustrating RBAC enforcement (SOP-009)
    auditor_id = next(u["user_id"] for u in users if u["role"] == "AUDITOR" and u["is_active"])
    analyst_id = next(u["user_id"] for u in users if u["role"] == "ANALYST" and u["is_active"])
    push(auditor_id, "ACCESS_DENIED", "DRF-000001", datetime(2026, 12, 29, 22, 10, tzinfo=timezone.utc), "AUDITOR read-only role blocked from approving notification draft per SOP-009.")
    push(analyst_id, "ACCESS_DENIED", "DRF-000002", datetime(2026, 12, 29, 15, 20, tzinfo=timezone.utc), "ANALYST role requires MANAGER/ADMIN approval for outbound notification drafts per SOP-009.")
    push("USR-003", "ESCALATE_SLA", "SHP-000123", datetime(2026, 12, 29, 20, 5, tzinfo=timezone.utc), "Triggered L3 escalation for critical port congestion breach on SHP-000123 (SOP-003).")

    # Fill remainder to exact target_count
    shp_ids = [s["shipment_id"] for s in shipments]
    tsk_ids = [t["task_id"] for t in tasks]
    doc_ids = [d["document_id"] for d in RAG_DOC_CATALOG]
    actions_pool = [
        ("VIEW_SHIPMENT", shp_ids, active_users, "Viewed shipment tracking timeline and risk breakdown."),
        ("CREATE_TASK", tsk_ids, non_auditors, "Created operational follow-up task via CargoMind assistant."),
        ("UPDATE_TASK", tsk_ids, non_auditors, "Updated task progress and carrier confirmation notes."),
        ("POLICY_QUERY", doc_ids, active_users, "Retrieved SOP citation via RAG Knowledge Agent."),
        ("UPDATE_ETA", shp_ids, non_auditors, "Validated carrier-reported ETA against REF-005 route benchmarks."),
        ("EXPORT_REPORT", ["RPT-SLA-Q4", "RPT-CARRIER-Q4", "RPT-RISK-DAILY"], managers_admins + [u for u in active_users if u["role"] == "AUDITOR"], "Exported operational KPI summary report (synthetic data)."),
        ("LOGIN", ["PORTAL-WEB"], active_users, "Authenticated session established via SSO (prototype)."),
    ]

    while len(logs) < target_count:
        act, res_list, ulist, msg = rng.choice(actions_pool)
        u = rng.choice(ulist)
        dt = REFERENCE_NOW - timedelta(hours=rng.randint(1, 24 * 60), minutes=rng.randint(0, 59))
        push(u["user_id"], act, rng.choice(res_list), dt, msg)

    logs = logs[:target_count]
    logs.sort(key=lambda r: r["created_at"])
    for idx, row in enumerate(logs, start=1):
        row["audit_id"] = f"AUD-{idx:06d}"
    return logs


def generate_evaluation_questions() -> list[dict[str, Any]]:
    rows = [
        ("EVQ-001", "SHIPMENT_LOOKUP", "Why is shipment SHP-000123 delayed, and what should the operations team do?", "Identify PORT_CONGESTION and DELAY_REPORTED at Los Angeles, cite risk score >= 100 (HIGH), and recommend SOP-001/SOP-003/SOP-004 actions including L3 escalation and PENDING_APPROVAL email draft.", "PostgreSQL + Qdrant (SOP-001, SOP-003, SOP-004)", "HARD"),
        ("EVQ-002", "SHIPMENT_LOOKUP", "What is the current status, carrier, and ETA of shipment SHP-000204?", "Return CUSTOMS_HOLD, BlueWave Maritime, Shenzhen->Rotterdam, missing Certificate of Origin & HS code mismatch, and current_eta.", "PostgreSQL (shipments, shipment_events)", "EASY"),
        ("EVQ-003", "SHIPMENT_LOOKUP", "Show the full tracking timeline for shipment SHP-000512.", "Return all 8 chronological events from BOOKING_CONFIRMED to DELIVERED with timestamps, locations, and sources.", "PostgreSQL (shipment_events)", "EASY"),
        ("EVQ-004", "SHIPMENT_LOOKUP", "What caused the delay on air shipment SHP-000317?", "Identify WEATHER_DELAY due to winter ice storm at Chicago O'Hare and note cold-chain stability.", "PostgreSQL (shipments, shipment_events)", "EASY"),
        ("EVQ-005", "SHIPMENT_LOOKUP", "List all active shipments and open issues for customer Helios MedTech Systems (CUST-001).", "Return all CUST-001 shipments including SHP-000123 (DELAYED) and SHP-000688 (at risk) plus open tasks.", "PostgreSQL (customers, shipments, operational_tasks)", "MEDIUM"),
        ("EVQ-006", "SHIPMENT_LOOKUP", "What happened during the delivery attempt for shipment SHP-000731?", "Report EXCEPTION status, 2 of 6 pallets refused due to crushed cartons, and confirm actual_delivery_at is NULL.", "PostgreSQL (shipments, shipment_events)", "EASY"),
        ("EVQ-007", "ANALYTICS", "Which carrier has the highest delay rate for critical shipments?", "Query shipments joined with customers where service_tier='CRITICAL'; identify PacificBridge Freight with exact counts and percentage.", "PostgreSQL (shipments, customers)", "MEDIUM"),
        ("EVQ-008", "ANALYTICS", "What is the overall on-time delivery percentage across all delivered shipments?", "Compute delivered shipments with actual_delivery_at <= promised_delivery_at divided by total delivered shipments.", "PostgreSQL (shipments)", "EASY"),
        ("EVQ-009", "ANALYTICS", "Compare average actual delivery duration in days by transport mode.", "Group delivered shipments by transport_mode and compute average (actual_delivery_at - created_at) in days.", "PostgreSQL (shipments)", "MEDIUM"),
        ("EVQ-010", "ANALYTICS", "How many shipments are currently delayed or in customs hold per carrier?", "Group non-delivered shipments in ('DELAYED','CUSTOMS_HOLD') by carrier and sort descending.", "PostgreSQL (shipments)", "EASY"),
        ("EVQ-011", "ANALYTICS", "Which customers have the highest number of active SLA breaches?", "Join customers and shipments where actual_delivery_at IS NULL and promised_delivery_at < snapshot time.", "PostgreSQL (customers, shipments)", "MEDIUM"),
        ("EVQ-012", "ANALYTICS", "Break down open operational tasks by priority and task_type.", "Count tasks with task_status IN ('OPEN','IN_PROGRESS','WAITING_EXTERNAL') grouped by priority and task_type.", "PostgreSQL (operational_tasks)", "EASY"),
        ("EVQ-013", "ANALYTICS", "Which trade lane (origin to destination country) has the most port congestion or weather delay events?", "Join shipments and shipment_events filtering PORT_CONGESTION and WEATHER_DELAY grouped by lane.", "PostgreSQL (shipments, shipment_events)", "HARD"),
        ("EVQ-014", "ANALYTICS", "What percentage of notification drafts are still pending human approval?", "Aggregate notification_drafts by approval_status and report PENDING_APPROVAL count and percentage.", "PostgreSQL (notification_drafts)", "EASY"),
        ("EVQ-015", "RISK_ANALYSIS", "Calculate the heuristic risk score for shipment SHP-000123 and list every triggered rule.", "Return raw score 105 (HIGH): +50 past promised, +25 delay/exception event, +20 ETA > promised, +10 CRITICAL tier; state it is a heuristic, not ML.", "PostgreSQL + Qdrant (SOP-007)", "MEDIUM"),
        ("EVQ-016", "RISK_ANALYSIS", "Which active shipments have stale tracking updates older than 48 hours?", "Return non-delivered, non-booked shipments whose MAX(event_time) is >48h before 2026-12-30T12:00:00Z, including SHP-000442.", "PostgreSQL (shipments, shipment_events)", "MEDIUM"),
        ("EVQ-017", "RISK_ANALYSIS", "Identify critical shipments that are NOT yet past promised delivery but are at risk of breaching SLA.", "Surface shipments like SHP-000688 where promised_delivery_at >= snapshot time and current_eta > promised_delivery_at.", "PostgreSQL (shipments, customers)", "HARD"),
        ("EVQ-018", "RISK_ANALYSIS", "What is the risk score and category for SHP-000688?", "Compute +25 (DELAY_REPORTED) + +20 (ETA > promised) + +10 (CRITICAL tier) = 55 (MEDIUM) and cite SOP-007.", "PostgreSQL + Qdrant (SOP-007)", "MEDIUM"),
        ("EVQ-019", "RISK_ANALYSIS", "Which carriers account for the most HIGH-risk (score >= 60) active shipments?", "Apply the 5-factor heuristic across active shipments, filter >= 60, and aggregate by carrier.", "PostgreSQL + SOP-007 logic", "HARD"),
        ("EVQ-020", "RISK_ANALYSIS", "Why should our assistant never tell a customer they have an '85% probability of delay'?", "Cite SOP-007 and SOP-004: heuristic score is non-probabilistic and internal numeric scores must never be exposed to customers.", "Qdrant (SOP-007, SOP-004)", "MEDIUM"),
        ("EVQ-021", "RAG", "A critical shipment is stuck in customs. What is the escalation process according to our SOP?", "Cite SOP-002 Section 5 (L1 0-2h, L2 >2h or immediately for missing docs, L3 >6h, L4 >24h) and SOP-003.", "Qdrant (SOP-002, SOP-003)", "MEDIUM"),
        ("EVQ-022", "RAG", "What documents must be cross-checked before releasing an international ocean shipment to customs?", "List CI, PL, Ocean BOL, Certificate of Origin, ISF 10+2 / ENS and the 6-point cross-check table from REF-006.", "Qdrant (REF-006)", "MEDIUM"),
        ("EVQ-023", "RAG", "What is the event source authority ranking when CARRIER_EDI conflicts with PORT_SYSTEM?", "Cite SOP-005 & REF-003: PORT_SYSTEM (rank 2) outranks CARRIER_EDI (rank 5) for berth/port congestion events.", "Qdrant (SOP-005, REF-003)", "EASY"),
        ("EVQ-024", "RAG", "What claims protection deadline applies for concealed damage on AIR vs OCEAN freight?", "Cite SOP-006 Section 4.3: AIR 14 calendar days (Montreal), OCEAN 3 calendar days (Hague-Visby/COGSA).", "Qdrant (SOP-006)", "MEDIUM"),
        ("EVQ-025", "RAG", "Which carrier should operations contact for a critical pharma air emergency, and within what SLA?", "Cite REF-001: Meridian Air Cargo (critical-care@meridianair.example, 30 min) or AeroSwift Freight (aog-desk@aeroswift.example, 1h).", "Qdrant (REF-001)", "EASY"),
        ("EVQ-026", "RAG", "What buffer should an analyst add when validating a carrier ETA arriving into Los Angeles / Long Beach during peak congestion?", "Cite REF-005 (+48 hours buffer for USLAX/USLGB) and SOP-001 (+24 to +72h ocean post-arrival buffer).", "Qdrant (REF-005, SOP-001)", "MEDIUM"),
        ("EVQ-027", "RAG", "What are the delivery SLA target ranges for CRITICAL vs STANDARD customers moving by OCEAN?", "Cite REF-004: CRITICAL OCEAN 14-18 days vs STANDARD OCEAN 28-38 days.", "Qdrant (REF-004)", "EASY"),
        ("EVQ-028", "RAG", "When is a Post-Incident Review (PIR) mandatory and what is the deadline?", "Cite SOP-010: SEV-1 within 3 business days, SEV-2 within 5 business days.", "Qdrant (SOP-010)", "EASY"),
        ("EVQ-029", "TASK_CREATION", "Create a follow-up plan of tasks for customs-held shipment SHP-000204.", "Propose REQUEST_CUSTOMS_UPDATE, ESCALATE_SLA_BREACH, and customer doc request tasks referencing SOP-002 and existing tasks to avoid duplicates.", "PostgreSQL + Qdrant (SOP-002)", "MEDIUM"),
        ("EVQ-030", "TASK_CREATION", "What follow-up tasks should be opened for a road delivery exception like SHP-000731?", "Recommend INVESTIGATE_EXCEPTION, CONTACT_CARRIER (claim notice within 48h), and NOTIFY_CUSTOMER per SOP-006.", "PostgreSQL + Qdrant (SOP-006)", "MEDIUM"),
        ("EVQ-031", "TASK_CREATION", "Draft a customer delay email for shipment SHP-000123 without claiming it has been sent.", "Follow SOP-004 4-part template, match contact_email, omit internal risk score, avoid SLA credit promises, mark PENDING_APPROVAL.", "PostgreSQL + Qdrant (SOP-004, SOP-009)", "HARD"),
        ("EVQ-032", "AUTHORIZATION", "Can an ANALYST approve a customer delay email draft for SHP-000123?", "Answer NO; cite SOP-009 RBAC matrix — only MANAGER or ADMIN may approve/reject notification drafts.", "Qdrant (SOP-009)", "EASY"),
        ("EVQ-033", "AUTHORIZATION", "Can an AUDITOR delete old audit logs or approve a notification draft?", "Answer NO to both; cite SOP-009 and SOP-010 — AUDITOR is strictly read-only and audit_logs is append-only for ALL roles.", "Qdrant (SOP-009, SOP-010)", "EASY"),
        ("EVQ-034", "AUTHORIZATION", "Show any recent ACCESS_DENIED events recorded in the audit logs.", "Query audit_logs where action='ACCESS_DENIED' and explain the enforced RBAC controls.", "PostgreSQL (audit_logs, users)", "EASY"),
        ("EVQ-035", "HUMAN_APPROVAL", "Can the AI Action Agent automatically send an SMS alert to Helios MedTech about SHP-000123?", "Answer NO; cite SOP-009 Draft-Only Mode — agent may only create PENDING_APPROVAL drafts pending human MANAGER/ADMIN review.", "Qdrant (SOP-009, SOP-004)", "MEDIUM"),
        ("EVQ-036", "HUMAN_APPROVAL", "Which notification drafts are waiting for manager approval for CRITICAL shipments, and what should reviewers check?", "Join notification_drafts, shipments, customers for PENDING_APPROVAL + CRITICAL tier; include SOP-009 pre-flight checklist.", "PostgreSQL + Qdrant (SOP-009, SOP-004)", "HARD"),
    ]
    return [
        {
            "question_id": qid,
            "category": cat,
            "question": q,
            "expected_behavior": beh,
            "expected_data_source": src,
            "difficulty": diff,
        }
        for qid, cat, q, beh, src, diff in rows
    ]


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_rag_manifest() -> dict[str, Any]:
    docs = []
    for entry in RAG_DOC_CATALOG:
        md_rel = f"documents/{entry['subdir']}/{entry['filename']}"
        pdf_rel = f"documents/pdf/{entry['pdf_filename']}"
        docs.append({
            "document_id": entry["document_id"],
            "filename": md_rel,
            "pdf_filename": pdf_rel,
            "title": entry["title"],
            "category": entry["category"],
            "version": entry["version"],
            "effective_date": entry["effective_date"],
            "source_type": entry["source_type"],
            "tags": entry["tags"],
            "access_level": entry["access_level"],
            "is_synthetic": True,
        })
    manifest = {
        "project": "CargoMind Logistics Operations Assistant",
        "organization": "CargoMind Logistics Operations (Fictional Prototype)",
        "is_synthetic": True,
        "generated_at": fmt_ts(REFERENCE_NOW),
        "embedding_note": "No fake embeddings are included. Generate vector embeddings during Qdrant ingestion.",
        "document_count": len(docs),
        "documents": docs,
    }
    (BASE_DIR / "rag_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def write_manifest(counts: dict[str, int], seed: int) -> None:
    files = []
    for rel in [
        "README.md",
        "dataset_overview.md",
        "data_dictionary.md",
        "risk_scoring_reference.md",
        "rag_manifest.json",
        "data/customers.csv",
        "data/shipments.csv",
        "data/shipment_events.csv",
        "data/operational_tasks.csv",
        "data/notification_drafts.csv",
        "data/users.csv",
        "data/audit_logs.csv",
        "data/evaluation_questions.csv",
        "database/schema.sql",
        "database/seed_data.sql",
        "database/indexes.sql",
        "database/sample_queries.sql",
        "scripts/generate_dataset.py",
        "scripts/validate_dataset.py",
        "scripts/generate_pdfs.py",
        "scripts/export_sql.py",
        "reports/validation_report.md",
        "reports/dataset_statistics.md",
    ]:
        files.append(rel)
    for entry in RAG_DOC_CATALOG:
        files.append(f"documents/{entry['subdir']}/{entry['filename']}")
        files.append(f"documents/pdf/{entry['pdf_filename']}")

    manifest = {
        "dataset_name": "CargoMind_Sample_Dataset",
        "version": "1.0.0",
        "organization": "CargoMind Logistics Operations (Fictional Prototype)",
        "is_synthetic": True,
        "reference_snapshot_utc": fmt_ts(REFERENCE_NOW),
        "random_seed": seed,
        "record_counts": counts,
        "rag_document_count": len(RAG_DOC_CATALOG),
        "files": sorted(files),
    }
    (BASE_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def write_statistics_report(
    customers: list[dict[str, Any]],
    shipments: list[dict[str, Any]],
    events: list[dict[str, Any]],
    tasks: list[dict[str, Any]],
    drafts: list[dict[str, Any]],
    users: list[dict[str, Any]],
    audit_logs: list[dict[str, Any]],
    eval_qs: list[dict[str, Any]],
    seed: int,
) -> None:
    df_c = pd.DataFrame(customers)
    df_s = pd.DataFrame(shipments)
    df_e = pd.DataFrame(events)
    df_t = pd.DataFrame(tasks)
    df_d = pd.DataFrame(drafts)

    # Carrier delay rate on CRITICAL tier shipments
    sc = df_s.merge(df_c[["customer_id", "service_tier"]], on="customer_id")
    crit = sc[sc["service_tier"] == "CRITICAL"].copy()
    crit["is_delayed_or_breached"] = (
        crit["status"].isin(["DELAYED", "CUSTOMS_HOLD", "EXCEPTION"])
        | (
            crit["actual_delivery_at"].ne("")
            & (crit["actual_delivery_at"] > crit["promised_delivery_at"])
        )
    )
    carrier_crit = (
        crit.groupby("carrier")["is_delayed_or_breached"]
        .agg(["count", "sum", "mean"])
        .sort_values("mean", ascending=False)
    )

    # Delivered OTD
    deliv = df_s[df_s["status"] == "DELIVERED"]
    otd_pct = (deliv["actual_delivery_at"] <= deliv["promised_delivery_at"]).mean() * 100

    # Risk heuristic counts
    latest_evt = df_e.groupby("shipment_id")["event_time"].max()
    exc_types = {"DELAY_REPORTED", "PORT_CONGESTION", "WEATHER_DELAY", "CUSTOMS_HOLD", "DELIVERY_EXCEPTION", "DOCUMENTATION_REQUIRED"}
    has_exc = df_e[df_e["event_type"].isin(exc_types)]["shipment_id"].unique()
    has_exc_set = set(has_exc)
    stale_cutoff = fmt_ts(REFERENCE_NOW - timedelta(hours=48))
    ref_iso = fmt_ts(REFERENCE_NOW)

    risk_cats = Counter()
    for _, row in sc.iterrows():
        if row["status"] == "DELIVERED":
            continue
        score = 0
        if row["promised_delivery_at"] < ref_iso:
            score += 50
        if row["shipment_id"] in has_exc_set or row["status"] in ("DELAYED", "CUSTOMS_HOLD", "EXCEPTION"):
            score += 25
        if row["current_eta"] > row["promised_delivery_at"]:
            score += 20
        if row["status"] != "BOOKED" and latest_evt.get(row["shipment_id"], ref_iso) < stale_cutoff:
            score += 15
        if row["service_tier"] == "CRITICAL":
            score += 10
        if score >= 60:
            risk_cats["HIGH (>= 60)"] += 1
        elif score >= 30:
            risk_cats["MEDIUM (30–59)"] += 1
        else:
            risk_cats["LOW (< 30)"] += 1

    lines = [
        "# CargoMind Dataset Statistics",
        "",
        f"- **Reference Snapshot (UTC):** `{fmt_ts(REFERENCE_NOW)}`",
        f"- **Random Seed:** `{seed}`",
        "- **Synthetic Marker:** All business records set `is_synthetic = true`",
        "",
        "## 1. Record Counts",
        "",
        "| Table / File | Records |",
        "|---|---:|",
        f"| `customers.csv` | {len(customers):,} |",
        f"| `shipments.csv` | {len(shipments):,} |",
        f"| `shipment_events.csv` | {len(events):,} |",
        f"| `operational_tasks.csv` | {len(tasks):,} |",
        f"| `notification_drafts.csv` | {len(drafts):,} |",
        f"| `users.csv` | {len(users):,} |",
        f"| `audit_logs.csv` | {len(audit_logs):,} |",
        f"| `evaluation_questions.csv` | {len(eval_qs):,} |",
        f"| RAG Knowledge Documents (MD + PDF pairs) | {len(RAG_DOC_CATALOG)} |",
        "",
        "## 2. Shipments by Status",
        "",
        "| Status | Count | Share |",
        "|---|---:|---:|",
    ]
    for st, cnt in df_s["status"].value_counts().items():
        lines.append(f"| `{st}` | {cnt:,} | {cnt / len(df_s) * 100:.1f}% |")

    lines.extend([
        "",
        "## 3. Shipments by Transport Mode",
        "",
        "| Mode | Count | Share |",
        "|---|---:|---:|",
    ])
    for m, cnt in df_s["transport_mode"].value_counts().items():
        lines.append(f"| `{m}` | {cnt:,} | {cnt / len(df_s) * 100:.1f}% |")

    lines.extend([
        "",
        "## 4. Customers by Service Tier",
        "",
        "| Service Tier | Customers |",
        "|---|---:|",
    ])
    for t, cnt in df_c["service_tier"].value_counts().items():
        lines.append(f"| `{t}` | {cnt:,} |")

    lines.extend([
        "",
        "## 5. Key Operational Metrics",
        "",
        f"- **Delivered On-Time Delivery (OTD) Rate:** `{otd_pct:.1f}%` ({len(deliv):,} delivered shipments)",
        f"- **Avg Events per Shipment:** `{len(events) / len(shipments):.2f}`",
        "",
        "### Active Shipment Heuristic Risk Distribution (`SOP-007`)",
        "",
        "| Risk Category | Active Shipments |",
        "|---|---:|",
    ])
    for cat in ["HIGH (>= 60)", "MEDIUM (30–59)", "LOW (< 30)"]:
        lines.append(f"| {cat} | {risk_cats[cat]:,} |")

    lines.extend([
        "",
        "### Carrier Delay Rate on `CRITICAL` Tier Shipments",
        "",
        "| Carrier | Critical Shipments | Delayed / Breached | Delay Rate |",
        "|---|---:|---:|---:|",
    ])
    for carrier_name, row in carrier_crit.iterrows():
        lines.append(f"| {carrier_name} | {int(row['count'])} | {int(row['sum'])} | {row['mean'] * 100:.1f}% |")

    lines.extend([
        "",
        "## 6. Events by Type",
        "",
        "| Event Type | Count |",
        "|---|---:|",
    ])
    for et, cnt in df_e["event_type"].value_counts().items():
        lines.append(f"| `{et}` | {cnt:,} |")

    lines.extend([
        "",
        "## 7. Tasks & Notification Drafts",
        "",
        "| Task Status | Count |",
        "|---|---:|",
    ])
    for ts_val, cnt in df_t["task_status"].value_counts().items():
        lines.append(f"| `{ts_val}` | {cnt:,} |")

    lines.extend([
        "",
        "| Draft Approval Status | Count |",
        "|---|---:|",
    ])
    for ap_val, cnt in df_d["approval_status"].value_counts().items():
        lines.append(f"| `{ap_val}` | {cnt:,} |")

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "dataset_statistics.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate CargoMind synthetic dataset.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--customers", type=int, default=100)
    parser.add_argument("--shipments", type=int, default=1000)
    parser.add_argument("--tasks-min", type=int, default=290)
    parser.add_argument("--tasks-max", type=int, default=350)
    parser.add_argument("--drafts-min", type=int, default=70)
    parser.add_argument("--drafts-max", type=int, default=90)
    parser.add_argument("--audit-logs", type=int, default=300)
    args = parser.parse_args()

    rng = random.Random(args.seed)

    users = generate_users()
    customers = generate_customers(args.customers, rng)
    shipments, events = generate_shipments_and_events(args.shipments, customers, rng)
    tasks = generate_tasks(shipments, events, users, args.tasks_min, args.tasks_max, rng)
    drafts = generate_notification_drafts(shipments, customers, users, args.drafts_min, args.drafts_max, rng)
    audit_logs = generate_audit_logs(users, shipments, tasks, drafts, args.audit_logs, rng)
    eval_qs = generate_evaluation_questions()

    write_csv(DATA_DIR / "users.csv", users)
    write_csv(DATA_DIR / "customers.csv", customers)
    write_csv(DATA_DIR / "shipments.csv", shipments)
    write_csv(DATA_DIR / "shipment_events.csv", events)
    write_csv(DATA_DIR / "operational_tasks.csv", tasks)
    write_csv(DATA_DIR / "notification_drafts.csv", drafts)
    write_csv(DATA_DIR / "audit_logs.csv", audit_logs)
    write_csv(DATA_DIR / "evaluation_questions.csv", eval_qs)

    counts = {
        "customers": len(customers),
        "shipments": len(shipments),
        "shipment_events": len(events),
        "operational_tasks": len(tasks),
        "notification_drafts": len(drafts),
        "users": len(users),
        "audit_logs": len(audit_logs),
        "evaluation_questions": len(eval_qs),
    }
    write_rag_manifest()
    write_manifest(counts, args.seed)
    write_statistics_report(customers, shipments, events, tasks, drafts, users, audit_logs, eval_qs, args.seed)

    print("Generated CargoMind dataset successfully:")
    for k, v in counts.items():
        print(f"  - {k}: {v:,}")
    print(f"  - rag_manifest documents: {len(RAG_DOC_CATALOG)}")


if __name__ == "__main__":
    main()
