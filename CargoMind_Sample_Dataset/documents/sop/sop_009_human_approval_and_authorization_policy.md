# Human Approval and Authorization Policy

| Field | Value |
|---|---|
| **Document ID** | `SOP-009` |
| **Title** | Human Approval and Authorization Policy |
| **Version** | `2.0` |
| **Effective Date** | `2026-10-01` |
| **Review Cycle** | Semi-Annual (Next Review: `2027-04-01`) |
| **Owner** | Security, Risk & AI Governance |
| **Category** | `compliance` |
| **Access Level** | `INTERNAL` |
| **Organization** | CargoMind Logistics Operations (Fictional Prototype) |

> **Synthetic Prototype Notice:** Fictional AI governance and RBAC policy created for the CargoMind prototype. Illustrates enterprise human-in-the-loop (HITL) controls for agentic workflows.

---

## 1. Purpose

This policy defines Role-Based Access Control (RBAC), human-in-the-loop approval workflows, outbound communication restrictions, and audit requirements for CargoMind Logistics Operations — ensuring AI agents **assist** human operators without autonomously executing sensitive external actions.

## 2. Scope

Applies to all CargoMind platform users (`ANALYST`, `MANAGER`, `ADMIN`, `AUDITOR`), LangGraph AI agents (including the **Action Agent**), REST API endpoints, and approval queues governing customer notifications, SLA escalations, carrier expenditure, and data modifications.

## 3. Definitions

| Term | Definition |
|---|---|
| **RBAC** | Role-Based Access Control restricting actions to authorized user roles defined in `users.csv`. |
| **Human-in-the-Loop (HITL)** | Mandatory checkpoint requiring an authorized human user to review and explicitly approve/reject sensitive actions drafted by an AI agent or analyst. |
| **Draft-Only Mode** | Operating constraint guaranteeing AI agents create `notification_drafts` in `PENDING_APPROVAL` state only and never transmit external emails or SMS messages directly. |
| **Segregation of Duties (SoD)** | Control preventing a single user (especially `AUDITOR` or draft creator where feasible) from both initiating high-risk actions and auditing/self-approving them. |

## 4. Role Permissions Matrix

| Capability / Action | `ANALYST` | `MANAGER` | `ADMIN` | `AUDITOR` |
|---|---|---|---|---|
| Read shipments, events, KPIs, and SOPs | Yes | Yes | Yes | Yes |
| Run SQL analytics (read-only) | Yes | Yes | Yes | Yes |
| Create `operational_tasks` (routine) | Yes | Yes | Yes | No |
| Create `notification_drafts` (`PENDING_APPROVAL`) | Yes | Yes | Yes | No |
| **Approve / Reject `notification_drafts`** | **No** | **Yes** | **Yes** | **No** |
| Authorize expedited mode shift / cost <= \$5,000 | No | Yes | Yes | No |
| Authorize expedited mode shift / cost > \$5,000 | No | Escalate | Yes (with L3 sign-off) | No |
| Modify carrier status manually (`TMS_MANUAL`) | Yes (logged) | Yes (logged) | Yes (logged) | No |
| Manage user roles, API keys, & SOP ingestion | No | No | Yes | No |
| Delete / purge `audit_logs` | **No** | **No** | **No** | **No** |
| Export audit logs & compliance reports | No | Read own team | Yes | Yes (full read) |

> **Read-Only Auditor Mandate:** `AUDITOR` accounts have strict read-only access to operational tables and audit trails. Any attempt by an `AUDITOR` to approve a draft, create a task, or mutate a shipment must be denied (`403 Forbidden`) and logged.

## 5. Human-in-the-Loop Approval Workflows

### 5.1 AI Agent Action Boundaries

| Agent Action | Allowed Autonomously? | Required State / Gate |
|---|---|---|
| Query shipments, events, SQL analytics | Yes (read-only) | Scoped to requesting user's authorized view |
| Compute heuristic risk scores (`SOP-007`) | Yes | Must cite contributing factors & non-ML disclaimer |
| Retrieve SOP / policy passages from Qdrant | Yes | Must cite `document_id`, section, and version |
| Draft follow-up task (`operational_tasks`) | Allowed with logging | Standard `OPEN` status; attributed to triggering user |
| Draft customer notification (`notification_drafts`) | **Draft only** | Must set `approval_status = 'PENDING_APPROVAL'`, `approved_by = NULL` |
| **Send email / SMS to customer** | **PROHIBITED** | Requires `MANAGER` or `ADMIN` approval |
| **Commit carrier spend / re-routing** | **PROHIBITED** | Requires human `MANAGER` / `ADMIN` execution |
| **Modify customs declarations / HS codes** | **PROHIBITED** | Requires licensed broker & compliance human sign-off |
| **Delete shipments or audit logs** | **PROHIBITED** | Strictly disallowed across all roles |

### 5.2 Notification Draft Approval Workflow

1. **Creation:** Analyst or Action Agent creates draft with `approval_status = 'PENDING_APPROVAL'`, `approved_by = NULL`.
2. **Pre-Flight Check:** Reviewer (`MANAGER` or `ADMIN`) verifies:
   - `recipient` matches the customer's verified `contact_email`.
   - Event facts, root cause, and `current_eta` match live database records.
   - Zero prohibited statements (`SOP-004`: no guarantees, no internal scores, no unauthorized credits).
   - Tone matches service tier and severity.
3. **Decision Recording:**
   - **`APPROVED`:** Set `approval_status = 'APPROVED'`, populate `approved_by` with reviewer's `user_id` (e.g., `USR-003`), write `APPROVE_NOTIFICATION` entry to `audit_logs`.
   - **`REJECTED`:** Set `approval_status = 'REJECTED'`, populate `approved_by`, document rejection reason in `audit_logs`, and return to Analyst for revision.
4. **External Dispatch (Out of Scope for Prototype):** In CargoMind's synthetic dataset, **no drafts are represented as sent**. Approval indicates readiness for dispatch only.

## 6. Responsibilities

- **Analyst (`ANALYST`):** Draft accurate tasks and notifications; escalate approvals promptly; never attempt unauthorized bypass.
- **Manager (`MANAGER`):** Review `PENDING_APPROVAL` queue within SLA (`<= 1h` for `CRITICAL`, `<= 4h` for `PRIORITY`/`STANDARD`); enforce `SOP-004`.
- **Admin (`ADMIN`):** Provision/deactivate users (`is_active`), maintain RBAC policies, verify workflow guardrails.
- **Auditor (`AUDITOR`):** Audit approvals, verify segregation of duties, investigate denied-access attempts.

## 7. Escalation Rules

- Any **unauthorized attempt** to approve a notification, bypass HITL gating, or mutate audit logs triggers an immediate **Security Incident (`SOP-010`)** escalated to `ADMIN` + Compliance within **1 hour**.
- Pending `CRITICAL` customer drafts older than **60 minutes** without manager review escalate to L3 (Director of Operations).

## 8. Exceptions

- Emergency life-safety advisories (e.g., dangerous goods spill, cold-chain medical failure threatening patient safety) may be communicated verbally by the VP/Director of Operations immediately, with written draft review & retroactive `audit_logs` entry completed within **2 hours**.

## 9. Compliance and Operational Controls

- `audit_logs` is **append-only**; no role (including `ADMIN`) may modify or delete historical audit rows via application APIs.
- All approval endpoints require authenticated user identity, timestamp, and `resource_id`.
- Annual RBAC access recertification checks that deactivated accounts (`is_active = false`) have zero active API sessions.

## 10. Revision History

| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| `1.0` | `2025-12-01` | AI Governance Team | Initial RBAC and HITL approval policy. |
| `2.0` | `2026-10-01` | CargoMind Documentation Team | Added explicit LangGraph agent action boundaries, read-only `AUDITOR` rule, and draft-only constraint. |
