# CargoMind Security & RBAC

- **Authentication:** JWT bearer tokens issued by `POST /api/v1/auth/login` using a separate `DEMO_AUTH_PASSWORD` env setting. CSV user records contain metadata/roles only.
- **Role Permissions Matrix (SOP-009):**
  - `ANALYST`: read shipments/analytics/tasks/drafts/knowledge, chat, create tasks & `PENDING_APPROVAL` drafts.
  - `MANAGER`: all ANALYST rights + `notifications:approve`, `notifications:reject`, `audit:read`, `evaluation:read`.
  - `ADMIN`: full access including `knowledge:ingest` and `evaluation:run`.
  - `AUDITOR`: read-only access including `audit:read` and `evaluation:read`.
- **Audit Logging:** Every permission denial logs an `ACCESS_DENIED` entry in `audit_logs`. Approvals, rejections, task updates, and assistant queries are audited.
- **SQL Safety:** Read-only validator (`shared.utilities.validate_readonly_sql`) enforces single `SELECT`/`WITH` statements, rejects comments and all mutation keywords, and enforces `LIMIT`.
- **Draft-Only Communications:** No email, SMS, or portal alert is ever sent automatically.
