#!/usr/bin/env python3
"""
CargoMind Dataset & Manifest Validator.

Checks primary key uniqueness, foreign key integrity, missing values,
timestamp consistency, status consistency, synthetic markers, email matching,
hero demo scenarios, and document manifest integrity.

Writes reports/validation_report.md and exits with code 1 if any critical check fails.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
REFERENCE_NOW = datetime(2026, 12, 30, 12, 0, 0, tzinfo=timezone.utc)

VALID_TIERS = {"STANDARD", "PRIORITY", "CRITICAL"}
VALID_MODES = {"AIR", "OCEAN", "ROAD", "RAIL"}
VALID_STATUSES = {"BOOKED", "IN_TRANSIT", "DELIVERED", "CUSTOMS_HOLD", "DELAYED", "EXCEPTION"}
VALID_PRIORITIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
VALID_EVENTS = {
    "BOOKING_CONFIRMED", "PICKED_UP", "DEPARTED_ORIGIN", "IN_TRANSIT",
    "ARRIVED_HUB", "CUSTOMS_CLEARANCE", "OUT_FOR_DELIVERY", "DELIVERED",
    "CUSTOMS_HOLD", "DELAY_REPORTED", "PORT_CONGESTION", "WEATHER_DELAY",
    "DELIVERY_EXCEPTION", "DOCUMENTATION_REQUIRED",
}
VALID_SOURCES = {"CARRIER_EDI", "PORT_SYSTEM", "CUSTOMS_BROKER", "TMS_MANUAL", "IOT_TELEMETRY", "WAREHOUSE_WMS"}
VALID_TASK_TYPES = {"CONTACT_CARRIER", "REQUEST_CUSTOMS_UPDATE", "NOTIFY_CUSTOMER", "REVIEW_ETA", "INVESTIGATE_EXCEPTION", "ESCALATE_SLA_BREACH"}
VALID_TASK_STATUSES = {"OPEN", "IN_PROGRESS", "WAITING_EXTERNAL", "COMPLETED", "CANCELLED"}
VALID_CHANNELS = {"EMAIL", "PORTAL_MESSAGE", "SMS_ALERT"}
VALID_APPROVALS = {"PENDING_APPROVAL", "APPROVED", "REJECTED"}
VALID_ROLES = {"ANALYST", "MANAGER", "ADMIN", "AUDITOR"}


class Validator:
    def __init__(self) -> None:
        self.results: list[tuple[str, str, str, str]] = []  # (severity, check, status, detail)

    def check(self, name: str, ok: bool, detail: str, critical: bool = True) -> None:
        status = "PASS" if ok else ("FAIL" if critical else "WARN")
        sev = "CRITICAL" if critical else "WARNING"
        self.results.append((sev, name, status, detail))

    @property
    def critical_failures(self) -> list[tuple[str, str, str, str]]:
        return [r for r in self.results if r[0] == "CRITICAL" and r[2] == "FAIL"]

    def render_markdown(self) -> str:
        passed = sum(1 for r in self.results if r[2] == "PASS")
        failed = len(self.critical_failures)
        warned = sum(1 for r in self.results if r[2] == "WARN")
        overall = "PASS" if failed == 0 else "FAIL"

        lines = [
            "# CargoMind Dataset Validation Report",
            "",
            f"- **Overall Status:** **{overall}**",
            f"- **Checks Passed:** {passed}",
            f"- **Critical Failures:** {failed}",
            f"- **Warnings:** {warned}",
            f"- **Validated Against Snapshot (UTC):** `{REFERENCE_NOW.strftime('%Y-%m-%dT%H:%M:%SZ')}`",
            "",
            "## Validation Results",
            "",
            "| Severity | Check | Result | Details |",
            "|---|---|---|---|",
        ]
        for sev, name, status, detail in self.results:
            safe_detail = detail.replace("|", "\\|")
            lines.append(f"| `{sev}` | {name} | **{status}** | {safe_detail} |")
        return "\n".join(lines) + "\n"


def to_dt(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, utc=True, errors="coerce")


def main() -> None:
    v = Validator()

    # 1. Load CSVs
    required_csvs = [
        "customers.csv",
        "shipments.csv",
        "shipment_events.csv",
        "operational_tasks.csv",
        "notification_drafts.csv",
        "users.csv",
        "audit_logs.csv",
        "evaluation_questions.csv",
    ]
    missing_csvs = [f for f in required_csvs if not (DATA_DIR / f).exists()]
    v.check("Required CSV files present", not missing_csvs, f"Missing: {missing_csvs}" if missing_csvs else f"All {len(required_csvs)} CSVs found.")
    if missing_csvs:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        (REPORTS_DIR / "validation_report.md").write_text(v.render_markdown(), encoding="utf-8")
        print("CRITICAL: Missing CSV files:", missing_csvs)
        sys.exit(1)

    customers = pd.read_csv(DATA_DIR / "customers.csv", keep_default_na=False)
    shipments = pd.read_csv(DATA_DIR / "shipments.csv", keep_default_na=False)
    events = pd.read_csv(DATA_DIR / "shipment_events.csv", keep_default_na=False)
    tasks = pd.read_csv(DATA_DIR / "operational_tasks.csv", keep_default_na=False)
    drafts = pd.read_csv(DATA_DIR / "notification_drafts.csv", keep_default_na=False)
    users = pd.read_csv(DATA_DIR / "users.csv", keep_default_na=False)
    audits = pd.read_csv(DATA_DIR / "audit_logs.csv", keep_default_na=False)
    eval_qs = pd.read_csv(DATA_DIR / "evaluation_questions.csv", keep_default_na=False)

    # 2. Target record count checks
    v.check("Customers count == 100", len(customers) == 100, f"Found {len(customers)} rows.")
    v.check("Shipments count == 1,000", len(shipments) == 1000, f"Found {len(shipments)} rows.")
    v.check("Shipment events in 5,000-7,000", 5000 <= len(events) <= 7000, f"Found {len(events)} rows.")
    v.check("Operational tasks in 250-400", 250 <= len(tasks) <= 400, f"Found {len(tasks)} rows.")
    v.check("Notification drafts in 50-100", 50 <= len(drafts) <= 100, f"Found {len(drafts)} rows.")
    v.check("Users count in 5-10", 5 <= len(users) <= 10, f"Found {len(users)} rows.")
    v.check("Audit logs count == 300", len(audits) == 300, f"Found {len(audits)} rows.")
    v.check("Evaluation questions >= 30", len(eval_qs) >= 30, f"Found {len(eval_qs)} rows.")

    # 3. Primary key uniqueness
    pk_checks = [
        ("customers.customer_id", customers["customer_id"]),
        ("shipments.shipment_id", shipments["shipment_id"]),
        ("shipments.tracking_reference", shipments["tracking_reference"]),
        ("shipment_events.event_id", events["event_id"]),
        ("operational_tasks.task_id", tasks["task_id"]),
        ("notification_drafts.draft_id", drafts["draft_id"]),
        ("users.user_id", users["user_id"]),
        ("users.username", users["username"]),
        ("audit_logs.audit_id", audits["audit_id"]),
        ("evaluation_questions.question_id", eval_qs["question_id"]),
    ]
    for label, col in pk_checks:
        dups = int(col.duplicated().sum())
        v.check(f"Unique PK/key: {label}", dups == 0, f"{dups} duplicate(s) found.")

    # 4. Required non-empty values
    nullable_allowed = {
        "shipments": {"actual_delivery_at"},
        "notification_drafts": {"approved_by"},
    }
    tables = {
        "customers": customers,
        "shipments": shipments,
        "shipment_events": events,
        "operational_tasks": tasks,
        "notification_drafts": drafts,
        "users": users,
        "audit_logs": audits,
        "evaluation_questions": eval_qs,
    }
    empty_issues = []
    for tname, df in tables.items():
        allowed = nullable_allowed.get(tname, set())
        for c in df.columns:
            if c in allowed:
                continue
            n_empty = int((df[c].astype(str).str.strip() == "").sum())
            if n_empty > 0:
                empty_issues.append(f"{tname}.{c}={n_empty}")
    v.check("Required fields non-empty", not empty_issues, f"Empty counts: {empty_issues}" if empty_issues else "No unexpected empty values.")

    # 5. is_synthetic == true on every business record
    synth_issues = []
    for tname, df in [("customers", customers), ("shipments", shipments), ("shipment_events", events), ("operational_tasks", tasks), ("notification_drafts", drafts)]:
        bad = int((df["is_synthetic"].astype(str).str.lower() != "true").sum())
        if bad > 0:
            synth_issues.append(f"{tname}={bad}")
    v.check("is_synthetic=true on all business records", not synth_issues, f"Violations: {synth_issues}" if synth_issues else "All business rows flagged true.")

    # 6. Enum checks
    v.check("Valid customer service_tier", set(customers["service_tier"]).issubset(VALID_TIERS), f"Found: {sorted(set(customers['service_tier']))}")
    v.check("Valid shipment transport_mode", set(shipments["transport_mode"]).issubset(VALID_MODES), f"Found: {sorted(set(shipments['transport_mode']))}")
    v.check("Valid shipment status", set(shipments["status"]).issubset(VALID_STATUSES), f"Found: {sorted(set(shipments['status']))}")
    v.check("Valid shipment priority", set(shipments["priority"]).issubset(VALID_PRIORITIES), f"Found: {sorted(set(shipments['priority']))}")
    v.check("Valid event_type values", set(events["event_type"]).issubset(VALID_EVENTS), f"Unexpected: {set(events['event_type']) - VALID_EVENTS}")
    v.check("Valid event source values", set(events["source"]).issubset(VALID_SOURCES), f"Unexpected: {set(events['source']) - VALID_SOURCES}")
    v.check("Valid task_type values", set(tasks["task_type"]).issubset(VALID_TASK_TYPES), f"Unexpected: {set(tasks['task_type']) - VALID_TASK_TYPES}")
    v.check("Valid task_status values", set(tasks["task_status"]).issubset(VALID_TASK_STATUSES), f"Unexpected: {set(tasks['task_status']) - VALID_TASK_STATUSES}")
    v.check("Valid draft channel & approval_status", set(drafts["channel"]).issubset(VALID_CHANNELS) and set(drafts["approval_status"]).issubset(VALID_APPROVALS), "All enum values valid.")
    v.check("Valid user roles", set(users["role"]).issubset(VALID_ROLES), f"Found: {sorted(set(users['role']))}")

    # 7. Foreign key integrity
    cust_ids = set(customers["customer_id"])
    shp_ids = set(shipments["shipment_id"])
    usr_ids = set(users["user_id"])
    usernames = set(users["username"])

    v.check("FK shipments.customer_id -> customers", shipments["customer_id"].isin(cust_ids).all(), "0 orphan customer references.")
    v.check("FK shipment_events.shipment_id -> shipments", events["shipment_id"].isin(shp_ids).all(), "0 orphan event references.")
    v.check("FK operational_tasks.shipment_id -> shipments", tasks["shipment_id"].isin(shp_ids).all(), "0 orphan task references.")
    v.check("FK operational_tasks.assigned_to -> users.username", tasks["assigned_to"].isin(usernames).all(), "0 orphan assignee references.")
    v.check("FK notification_drafts.shipment_id -> shipments", drafts["shipment_id"].isin(shp_ids).all(), "0 orphan draft shipment references.")
    non_empty_approvers = drafts.loc[drafts["approved_by"].astype(str).str.strip() != "", "approved_by"]
    v.check("FK notification_drafts.approved_by -> users.user_id", non_empty_approvers.isin(usr_ids).all(), "All populated approvers exist.")
    v.check("FK audit_logs.user_id -> users.user_id", audits["user_id"].isin(usr_ids).all(), "0 orphan audit log user references.")

    # 8. Notification recipient matches associated customer email + approval consistency
    sc_email = shipments[["shipment_id", "customer_id"]].merge(customers[["customer_id", "contact_email"]], on="customer_id")
    d_chk = drafts.merge(sc_email, on="shipment_id", how="left")
    email_mismatches = int((d_chk["recipient"] != d_chk["contact_email"]).sum())
    v.check("Draft recipients match customer contact_email", email_mismatches == 0, f"{email_mismatches} mismatches.")

    bad_pending = int(((drafts["approval_status"] == "PENDING_APPROVAL") & (drafts["approved_by"].astype(str).str.strip() != "")).sum())
    bad_decided = int(((drafts["approval_status"].isin(["APPROVED", "REJECTED"])) & (drafts["approved_by"].astype(str).str.strip() == "")).sum())
    v.check("Draft approved_by matches approval_status", bad_pending == 0 and bad_decided == 0, f"bad_pending={bad_pending}, bad_decided={bad_decided}.")

    # 9. Timestamp & status consistency
    s_created = to_dt(shipments["created_at"])
    s_promised = to_dt(shipments["promised_delivery_at"])
    s_eta = to_dt(shipments["current_eta"])
    s_actual = to_dt(shipments["actual_delivery_at"].replace("", pd.NA))

    v.check("promised_delivery_at > created_at", bool((s_promised > s_created).all()), "All shipments satisfy promised > created.")
    v.check("current_eta >= created_at", bool((s_eta >= s_created).all()), "All shipments satisfy eta >= created.")

    deliv_mask = shipments["status"] == "DELIVERED"
    deliv_missing_ts = int((deliv_mask & s_actual.isna()).sum())
    non_deliv_has_ts = int((~deliv_mask & s_actual.notna()).sum())
    v.check("actual_delivery_at populated iff DELIVERED", deliv_missing_ts == 0 and non_deliv_has_ts == 0, f"deliv_missing={deliv_missing_ts}, non_deliv_populated={non_deliv_has_ts}.")

    # Event timeline checks
    ev = events.copy()
    ev["dt"] = to_dt(ev["event_time"])
    ev_sorted = ev.sort_values(["shipment_id", "dt", "event_id"])
    last_ev = ev_sorted.groupby("shipment_id").tail(1).set_index("shipment_id")
    first_ev = ev_sorted.groupby("shipment_id").head(1).set_index("shipment_id")

    s_idx = shipments.set_index("shipment_id")
    s_idx["created_dt"] = to_dt(s_idx["created_at"])
    s_idx["actual_dt"] = to_dt(s_idx["actual_delivery_at"].replace("", pd.NA))

    every_shp_has_evt = set(shp_ids) == set(last_ev.index)
    v.check("Every shipment has >= 1 event", every_shp_has_evt, f"Shipments with events: {len(last_ev)}/{len(shipments)}.")

    first_before_created = int((first_ev["dt"] < s_idx.loc[first_ev.index, "created_dt"]).sum())
    v.check("Event timestamps >= shipment created_at", first_before_created == 0, f"{first_before_created} violations.")

    deliv_ids = s_idx.index[s_idx["status"] == "DELIVERED"]
    bad_deliv_last_type = int((last_ev.loc[deliv_ids, "event_type"] != "DELIVERED").sum())
    bad_deliv_last_ts = int((last_ev.loc[deliv_ids, "dt"] != s_idx.loc[deliv_ids, "actual_dt"]).sum())
    v.check("Delivered shipments end with DELIVERED at actual_delivery_at", bad_deliv_last_type == 0 and bad_deliv_last_ts == 0, f"bad_type={bad_deliv_last_type}, bad_ts={bad_deliv_last_ts}.")

    non_deliv_ids = s_idx.index[s_idx["status"] != "DELIVERED"]
    has_deliv_evt_non_deliv = int(ev[ev["shipment_id"].isin(non_deliv_ids) & (ev["event_type"] == "DELIVERED")].shape[0])
    v.check("Non-delivered shipments have no DELIVERED event", has_deliv_evt_non_deliv == 0, f"{has_deliv_evt_non_deliv} contradictions.")

    dup_evt_tuples = int(ev.duplicated(subset=["shipment_id", "event_type", "event_time"]).sum())
    v.check("No duplicate (shipment_id, event_type, event_time)", dup_evt_tuples == 0, f"{dup_evt_tuples} duplicates.")

    # Task timestamp checks
    t_created = to_dt(tasks["created_at"])
    t_due = to_dt(tasks["due_at"])
    v.check("Task due_at >= created_at", bool((t_due >= t_created).all()), "All tasks satisfy due_at >= created_at.")

    # 10. SLA tier monotonicity
    sla_by_tier = customers.groupby("service_tier")["default_sla_days"].mean()
    sla_ok = sla_by_tier["CRITICAL"] < sla_by_tier["PRIORITY"] < sla_by_tier["STANDARD"]
    v.check("SLA days ordered CRITICAL < PRIORITY < STANDARD", bool(sla_ok), f"Means: CRITICAL={sla_by_tier['CRITICAL']:.1f}, PRIORITY={sla_by_tier['PRIORITY']:.1f}, STANDARD={sla_by_tier['STANDARD']:.1f}.")

    # 11. Hero scenario presence & integrity
    hero_expected = {
        "SHP-000123": "DELAYED",
        "SHP-000204": "CUSTOMS_HOLD",
        "SHP-000317": "DELAYED",
        "SHP-000442": "IN_TRANSIT",
        "SHP-000512": "DELIVERED",
        "SHP-000688": "IN_TRANSIT",
        "SHP-000731": "EXCEPTION",
    }
    hero_bad = [sid for sid, st in hero_expected.items() if sid not in s_idx.index or s_idx.loc[sid, "status"] != st]
    v.check("All 7 hero demo scenarios verified", not hero_bad, f"Mismatches: {hero_bad}" if hero_bad else "SHP-000123, 204, 317, 442, 512, 688, 731 OK.")

    # 12. Carrier critical delay rate hero check
    sc = shipments.merge(customers[["customer_id", "service_tier"]], on="customer_id")
    crit = sc[sc["service_tier"] == "CRITICAL"].copy()
    crit["delayed"] = crit["status"].isin(["DELAYED", "CUSTOMS_HOLD", "EXCEPTION"]) | ((crit["actual_delivery_at"] != "") & (crit["actual_delivery_at"] > crit["promised_delivery_at"]))
    top_carrier = crit.groupby("carrier")["delayed"].mean().sort_values(ascending=False)
    v.check("Critical delay rate has clear leader", top_carrier.index[0] == "PacificBridge Freight", f"Leader: {top_carrier.index[0]} ({top_carrier.iloc[0]*100:.1f}%).", critical=False)

    # 13. Event descriptions sanity check
    desc_mismatch = int((
        ((events["event_type"] == "CUSTOMS_HOLD") & (~events["description"].str.lower().str.contains("customs")))
        | ((events["event_type"] == "PORT_CONGESTION") & (~events["description"].str.lower().str.contains("port congestion")))
        | ((events["event_type"] == "WEATHER_DELAY") & (~events["description"].str.lower().str.contains("weather")))
        | ((events["event_type"] == "DELIVERED") & (~events["description"].str.lower().str.contains("deliver|pod")))
    ).sum())
    v.check("Event descriptions match event types", desc_mismatch == 0, f"{desc_mismatch} mismatches.")

    # 14. Manifest & RAG document verification
    rag_path = BASE_DIR / "rag_manifest.json"
    v.check("rag_manifest.json exists", rag_path.exists(), str(rag_path.name))
    if rag_path.exists():
        rag = json.loads(rag_path.read_text(encoding="utf-8"))
        docs = rag.get("documents", [])
        v.check("RAG manifest has >= 17 documents", len(docs) >= 17, f"Found {len(docs)} documents.")
        missing_md = [d["filename"] for d in docs if not (BASE_DIR / d["filename"]).exists()]
        missing_pdf = [d["pdf_filename"] for d in docs if not (BASE_DIR / d["pdf_filename"]).exists()]
        v.check("All RAG Markdown files exist", not missing_md, f"Missing: {missing_md}" if missing_md else f"All {len(docs)} MD files present.")
        v.check("All RAG PDF files exist", not missing_pdf, f"Missing: {missing_pdf}" if missing_pdf else f"All {len(docs)} PDF files present.")

    # 15. SQL deliverables presence
    sql_files = ["schema.sql", "seed_data.sql", "indexes.sql", "sample_queries.sql"]
    missing_sql = [f for f in sql_files if not (BASE_DIR / "database" / f).exists()]
    v.check("All 4 PostgreSQL scripts exist", not missing_sql, f"Missing: {missing_sql}" if missing_sql else "schema, seed_data, indexes, sample_queries present.")

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report_md = v.render_markdown()
    (REPORTS_DIR / "validation_report.md").write_text(report_md, encoding="utf-8")

    # Console summary
    print(f"Validation complete: {sum(1 for r in v.results if r[2] == 'PASS')} PASS, {len(v.critical_failures)} FAIL, {sum(1 for r in v.results if r[2] == 'WARN')} WARN")
    if v.critical_failures:
        print("CRITICAL FAILURES:")
        for sev, name, status, detail in v.critical_failures:
            print(f"  - [{name}] {detail}")
        sys.exit(1)


if __name__ == "__main__":
    main()
