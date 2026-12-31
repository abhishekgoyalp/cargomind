# Incident Management and Audit Policy

| Field | Value |
|---|---|
| **Document ID** | `SOP-010` |
| **Title** | Incident Management and Audit Policy |
| **Version** | `1.3` |
| **Effective Date** | `2026-09-10` |
| **Review Cycle** | Annual (Next Review: `2027-09-10`) |
| **Owner** | Quality Assurance & Internal Audit |
| **Category** | `audit` |
| **Access Level** | `INTERNAL` |
| **Organization** | CargoMind Logistics Operations (Fictional Prototype) |

> **Synthetic Prototype Notice:** Fictional incident and audit policy authored for the CargoMind demonstration dataset. Audit logs in `audit_logs.csv` are synthetic records.

---

## 1. Purpose

This policy establishes consistent procedures for declaring, investigating, documenting, closing, and auditing operational incidents across CargoMind Logistics Operations — ensuring full accountability, continuous improvement, and defensible audit trails.

## 2. Scope

Applies to all operational incidents impacting shipment delivery, regulatory compliance, cargo integrity, security/access controls, or AI assistant behavior, as well as every user activity logged in `audit_logs`.

## 3. Definitions

| Term | Definition |
|---|---|
| **Operational Incident** | Any unplanned event causing (or threatening) an SLA breach, customs detention, cargo damage, multi-shipment outage, or policy violation. |
| **Audit Trail (`audit_logs`)** | Chronological, immutable record linking `user_id`, `action`, `resource_id`, `created_at`, and structured `details`. |
| **Severity (SEV-1 to SEV-4)** | Classification measuring customer impact, financial exposure, and regulatory sensitivity. |
| **Post-Incident Review (PIR)** | Blameless root-cause analysis (5-Whys) documenting timeline, corrective actions (CAPA), and preventive controls. |

## 4. Incident Severity Classification

| Severity | Definition | Examples | PIR Required? | Response SLA |
|---|---|---|---|---|
| **SEV-1 (Critical)** | Widespread outage, safety/pharma loss, unauthorized data access, or >= 5 `CRITICAL` shipments impacted | Major port strike, EDI outage > 4h, temperature excursion on life-safety cargo, PII exposure | **Yes (within 3 business days)** | 15 minutes |
| **SEV-2 (High)** | Active `CRITICAL` SLA breach, high-value cargo damage (> \$250k), `CUSTOMS_HOLD` > 24h on `CRITICAL` | `SHP-000123` port congestion breach, missing medical-device permit | **Yes (within 5 business days)** | 30 minutes |
| **SEV-3 (Medium)** | Single `PRIORITY` delay > 24h, stale tracking > 72h, repeated carrier SLA slip | Weather diversion on `AIR` load, documentation correction | Optional (monthly review) | 2 hours |
| **SEV-4 (Low)** | Minor `STANDARD` delay < 24h, routine failed delivery rescheduled, cosmetic data warning | Dock closed on first attempt | No | 8 hours |

## 5. Incident Lifecycle

1. **Detect & Log:** Capture triggering event (`shipment_events`, alert, or user report) and open task(s) in `operational_tasks`.
2. **Classify Severity:** Assign `SEV-1`–`SEV-4` using Section 4; initiate corresponding escalation tier (`SOP-003`).
3. **Contain & Mitigate:** Execute mode-specific recovery playbook (`SOP-001`, `SOP-002`, or `SOP-006`) and draft customer advisory (`SOP-004`).
4. **Investigate Root Cause:** Collect objective timestamps, event sources, broker notices, and carrier statements. Avoid premature speculation.
5. **Close & Verify:** Confirm resolution (`DELIVERED` POD, restored EDI feed, or closed CAPA item) and log closure in `audit_logs`.
6. **Post-Incident Review (PIR):** For `SEV-1`/`SEV-2`, complete written PIR covering:
   - Executive summary & customer impact.
   - Minute-by-minute/hour-by-hour UTC timeline.
   - Root cause + contributing factors (process, carrier, docs, tooling).
   - Corrective and Preventive Actions (CAPA) with named owners and due dates.
   - Lessons linked back to SOP updates (and indexed in `REF-007`).

## 6. Audit Logging Standards

### 6.1 Mandatory Audited Actions

All occurrences of the following actions must generate a row in `audit_logs` referencing a valid `user_id`:
- `VIEW_SHIPMENT` / `EXPORT_REPORT` (sensitive or bulk access)
- `CREATE_TASK` / `UPDATE_TASK` / `CLOSE_TASK`
- `CREATE_DRAFT` / `APPROVE_NOTIFICATION` / `REJECT_NOTIFICATION`
- `ESCALATE_SLA` / `UPDATE_ETA` / `MANUAL_EVENT_OVERRIDE`
- `POLICY_QUERY` / `ACCESS_DENIED` (security & AI governance checks)
- `LOGIN` / `UPDATE_USER_ROLE`

### 6.2 Retention & Immutability

- **Retention Period:** Operational `audit_logs`: **7 years**; customs documents: **5–7 years**; notification drafts (including rejected): **2 years**.
- **Immutability:** Append-only log design. No application role may update or delete audit entries.
- **Timezone:** All `audit_logs.created_at` timestamps stored in UTC (`Z`).

## 7. Responsibilities

- **Analyst (`ANALYST`):** Detect incidents, preserve factual evidence, complete operational tasks.
- **Manager (`MANAGER`):** Declare `SEV-2`/`SEV-3` incidents, lead containment, author PIRs, track CAPA deadlines.
- **Admin (`ADMIN`):** Preserve audit log infrastructure, enforce immutability, investigate `ACCESS_DENIED` alerts.
- **Auditor (`AUDITOR`):** Conduct quarterly audit sampling (minimum 10% of `SEV-1`/`SEV-2` closures and 5% of `APPROVE_NOTIFICATION` events).

## 8. Escalation Rules

- Any **suspected tampering with audit logs**, unauthorized role escalation, or active `SEV-1` event escalates immediately to **VP of Operations + InfoSec + Legal**.
- Overdue CAPA items (> 15 days past due) escalate automatically to Director of Operations.

## 9. Exceptions

- Synthetic training drills must be tagged inside `audit_logs.details` with `[DRILL]` or `is_synthetic = true` so auditors can distinguish exercise records from real operational events.

## 10. Compliance and Operational Controls

- Quarterly audit scorecard tracks:
  - % of `SEV-1`/`SEV-2` incidents with timely PIRs (target: 100%).
  - % of customer drafts approved prior to dispatch (target: 100%).
  - % of `audit_logs` referencing valid active/historical `user_id`s (target: 100%).
- Findings and corrective actions are tracked until formally verified closed by `AUDITOR`.

## 11. Revision History

| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| `1.0` | `2025-11-25` | Quality & Audit Team | Initial incident management and audit policy. |
| `1.3` | `2026-09-10` | CargoMind Documentation Team | Added AI-era `ACCESS_DENIED`/`POLICY_QUERY` audit actions and standardized SEV-1..SEV-4 PIR SLAs. |
