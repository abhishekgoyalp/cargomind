# Customer Communication Policy

| Field | Value |
|---|---|
| **Document ID** | `SOP-004` |
| **Title** | Customer Communication Policy |
| **Version** | `1.6` |
| **Effective Date** | `2026-09-15` |
| **Review Cycle** | Annual (Next Review: `2027-09-15`) |
| **Owner** | Customer Experience & Operations |
| **Category** | `customer_communication` |
| **Access Level** | `INTERNAL` |
| **Organization** | CargoMind Logistics Operations (Fictional Prototype) |

> **Synthetic Prototype Notice:** This policy is fictional and created strictly for the CargoMind demonstration dataset. All generated communications in `notification_drafts.csv` remain drafts and do not represent real sent messages.

---

## 1. Purpose

This policy governs how CargoMind Logistics Operations drafts, reviews, approves, and structures proactive and reactive customer communications across `EMAIL`, `PORTAL_MESSAGE`, and `SMS_ALERT` channels. It protects customer trust, prevents inaccurate promises, and enforces human-in-the-loop approval before any external message is dispatched.

## 2. Scope

Applies to all outbound shipment status updates, delay advisories, customs documentation requests, delivery exception notices, SLA breach alerts, and complaint responses referencing customer records in CargoMind.

## 3. Definitions

| Term | Definition |
|---|---|
| **Notification Draft (`notification_drafts`)** | A proposed customer message stored with `approval_status` of `PENDING_APPROVAL`, `APPROVED`, or `REJECTED`. Drafts are **not** transmitted communications. |
| **Proactive Advisory** | Customer notice initiated by CargoMind upon detecting a delay, customs hold, or SLA risk — before the customer asks. |
| **Reactive Response** | Reply to an inbound customer inquiry or complaint. |
| **Human-in-the-Loop Gate** | Mandatory human review (`MANAGER` or `ADMIN`) prior to sending any AI-generated or analyst-prepared delay/exception message (see `SOP-009`). |

## 4. Detailed Procedures

### 4.1 Core Communication Principles

1. **Fact-First Accuracy:** Cite only verified shipment milestones from `shipment_events` and validated `current_eta`. Never speculate on blame or share internal carrier dispute notes.
2. **Clear Structure:** Every message must follow the **4-Part Template**:
   - **Status Headline:** Shipment ID, lane, and current status in the subject and opening sentence.
   - **Verified Facts:** Root cause (e.g., port congestion, weather delay, missing Certificate of Origin) and latest event timestamp/location.
   - **Action & Revised ETA:** Concrete mitigation steps underway, updated ETA, and any action needed from the customer.
   - **Next Checkpoint:** Exact date/time of the next promised update.
3. **Empathetic, Professional Tone:** Direct, calm, accountable, and jargon-free. Avoid acronyms (`ISF`, `NII`, `EDI`, `B/L`) without plain-language explanation for non-specialist recipients.
4. **Recipient Verification:** Always confirm `recipient` matches the authorized `contact_email` on the associated `customers` record (or authorized consignee contact documented in the shipment file).

### 4.2 Prohibited Content Rules

Outbound drafts **must NEVER** contain:
- Unverified AI-predicted delivery guarantees (say *"current estimated arrival"* instead of *"guaranteed delivery"*).
- Internal risk scores (e.g., do not write *"your risk score is 105"*), internal escalation politics, or staff blame.
- Unapproved financial compensation, refunds, demurrage waivers, or SLA penalty credits.
- Confidential information belonging to another customer or carrier rate sheets.
- Claims that a message has already been approved or sent when `approval_status` is `PENDING_APPROVAL`.

### 4.3 Channel Selection Guidelines

| Channel | Best Used For | Length / Formatting | Approval Tier |
|---|---|---|---|
| `EMAIL` | Delay advisories, customs doc requests, SLA breaches, exception summaries | Structured paragraphs, 100–300 words, formal subject line | `MANAGER` (`CRITICAL`/`PRIORITY`/exception) or designated lead |
| `PORTAL_MESSAGE` | Routine ETA updates, milestone confirmations, non-urgent follow-ups | Concise 50–150 words | `ANALYST` (routine) / `MANAGER` (exceptions) |
| `SMS_ALERT` | Urgent short alerts (e.g., confirmed arrival slot shift, weather diversion notice) | Max 160 characters; link to portal/email for detail | `MANAGER` |

### 4.4 Draft Subject Line Standards

- **Delay Advisory:** `Delay Advisory: Shipment [SHP-XXXXXX] – Revised ETA [YYYY-MM-DD]`
- **Customs Hold:** `Action Required: Customs Hold on Shipment [SHP-XXXXXX] – [Missing Document/Hold Type]`
- **SLA Breach Escalation:** `Priority Update: Shipment [SHP-XXXXXX] – Escalated Recovery Plan`
- **Delivery Exception:** `Delivery Exception Notice: Shipment [SHP-XXXXXX] – Next Steps`

### 4.5 Handling Customer Complaints

1. Acknowledge receipt within **1 hour** (`CRITICAL`) or **4 hours** (`PRIORITY`/`STANDARD`).
2. Validate the shipment record, event timeline, and open tasks before responding.
3. Own the service experience without admitting legal liability or offering unauthorized credits.
4. Route any formal claim or repeated complaint (>= 2 incidents in 30 days) to the Operations Manager and Account Director.

## 5. Sample Approved Template (Delay Advisory)

> **Subject:** Delay Advisory: Shipment SHP-000123 – Revised ETA 2027-01-04
>
> Dear Helios MedTech Systems Team,
>
> We are writing to provide a proactive status update on ocean shipment **SHP-000123** (Shanghai, CN to Los Angeles, US).
>
> Due to ongoing **port congestion** at the Los Angeles terminal, the vessel is currently awaiting berth assignment, which has delayed container discharge. Our operations team has verified this update with the carrier and confirmed that your cargo remains intact and accounted for.
>
> **Updated ETA:** `2027-01-04` (revised from the original promised date of `2026-12-28`).
>
> **Actions Underway:** We have escalated this shipment with PacificBridge Freight's priority desk to request expedited berth discharge and pre-book final-mile drayage immediately upon customs release.
>
> We will send your next update by **09:00 UTC tomorrow** or immediately if the berth window changes. Thank you for your patience.
>
> Sincerely,  
> **CargoMind Logistics Operations** *(Draft – Pending Manager Approval)*

## 6. Responsibilities

- **Operations Analyst (`ANALYST`):** Draft accurate messages in `notification_drafts` (`PENDING_APPROVAL`) with verified facts and matching `recipient`.
- **Operations Manager (`MANAGER`):** Review, edit if required, and record `APPROVED` or `REJECTED` decision with rationale.
- **Admin (`ADMIN`):** Manage notification templates, channel integrations, and approval workflow controls.
- **Auditor (`AUDITOR`):** Spot-check drafts for policy adherence, PII protection, and recipient accuracy.

## 7. Escalation Rules

- Any draft mentioning **legal claim, cargo loss, regulatory investigation, or financial credit** must be escalated to **L3 (Director + Legal)** before approval.
- Media or public social-media inquiries regarding shipment failures must be directed immediately to Executive Communications and never answered by Operations staff.

## 8. Exceptions

- Automated purely informational portal milestones (`PICKED_UP`, `DELIVERED`) with no delay or exception may bypass manual approval if pre-configured templates are approved by `ADMIN`. All AI-generated or exception-related messages require explicit human approval (`SOP-009`).

## 9. Compliance and Operational Controls

- Maintain complete auditability: every draft retains `created_at`, `approval_status`, and `approved_by` (populated only when `APPROVED` or `REJECTED`).
- Reject any draft where `recipient` does not match an authorized customer contact email.
- Retain rejected drafts for **2 years** for quality assurance and model-safety review.

## 10. Revision History

| Version | Date | Author | Summary of Changes |
|---|---|---|---|
| `1.0` | `2025-10-01` | Customer Experience Team | Initial customer communication standards. |
| `1.6` | `2026-09-15` | CargoMind Documentation Team | Added AI-draft prohibited-content rules, subject standards, and human-approval gating (`SOP-009`). |
