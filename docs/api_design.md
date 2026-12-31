# CargoMind API Design (`/api/v1`)

Interactive OpenAPI docs are served at `GET /api/v1/docs`.

| Group | Method | Path | Permission | Description |
|---|---|---|---|---|
| Health | GET | `/api/v1/health` | Public | Liveness, snapshot UTC, observability status |
| Health | GET | `/api/v1/health/ready` | Public | Database connectivity readiness probe |
| Auth | POST | `/api/v1/auth/login` | Public | Issue JWT using `DEMO_AUTH_PASSWORD` |
| Auth | GET | `/api/v1/auth/me` | Authenticated | Current user summary |
| Auth | GET | `/api/v1/auth/demo-users` | Public | Synthetic user metadata (zero secrets) |
| Assistant | POST | `/api/v1/assistant/chat` | `assistant:chat` | Run LangGraph multi-agent workflow |
| Assistant | GET | `/api/v1/assistant/conversations/{id}` | `assistant:chat` | Retrieve conversation history |
| Shipments | GET | `/api/v1/shipments` | `shipments:read` | Paginated search & filter |
| Shipments | GET | `/api/v1/shipments/{id}` | `shipments:read` | Detail + customer + SOP-007 risk |
| Shipments | GET | `/api/v1/shipments/{id}/events` | `shipments:read` | Chronological tracking events |
| Shipments | GET | `/api/v1/shipments/{id}/risk` | `shipments:read` | Exact SOP-007 risk assessment |
| Analytics | GET | `/api/v1/analytics/overview` | `analytics:read` | Dashboard KPIs & risk distribution |
| Analytics | GET | `/api/v1/analytics/carriers` | `analytics:read` | Carrier disruption & critical delay rates |
| Analytics | GET | `/api/v1/analytics/delivery-performance` | `analytics:read` | Tier OTD, mode durations, SLA breaches |
| Tasks | GET | `/api/v1/tasks` | `tasks:read` | Filtered task list |
| Tasks | POST | `/api/v1/tasks` | `tasks:create` | Create operational task (audited) |
| Tasks | PATCH | `/api/v1/tasks/{task_id}` | `tasks:update` | Update status/priority/owner (audited) |
| Notifications | GET | `/api/v1/notifications` | `notifications:read` | List draft-only notifications |
| Notifications | POST | `/api/v1/notifications/drafts` | `notifications:draft` | Create `PENDING_APPROVAL` draft |
| Notifications | POST | `/api/v1/notifications/{id}/approve` | `notifications:approve` | `MANAGER`/`ADMIN` approval (audited) |
| Notifications | POST | `/api/v1/notifications/{id}/reject` | `notifications:reject` | `MANAGER`/`ADMIN` rejection (audited) |
| Knowledge | GET | `/api/v1/knowledge/documents` | `knowledge:read` | List 17 manifest documents |
| Knowledge | POST | `/api/v1/knowledge/search` | `knowledge:read` | Semantic Qdrant (or lexical fallback) search |
| Knowledge | POST | `/api/v1/knowledge/ingest` | `knowledge:ingest` | Trigger idempotent Qdrant ingestion |
| Evaluation | POST | `/api/v1/evaluation/run` | `evaluation:run` | Run `evaluation_questions.csv` suite |
| Evaluation | GET | `/api/v1/evaluation/results` | `evaluation:read` | Latest evaluation summary |
| Evaluation | GET | `/api/v1/evaluation/audit-logs` | `audit:read` | Read append-only audit trail |
