# CargoMind Agent Workflows (LangGraph)

```mermaid
stateDiagram-v2
    [*] --> supervisor
    supervisor --> shipment_agent
    supervisor --> risk_agent
    supervisor --> analytics_agent
    supervisor --> rag_agent
    supervisor --> action_agent
    shipment_agent --> route_next
    risk_agent --> route_next
    analytics_agent --> route_next
    rag_agent --> route_next
    action_agent --> route_next
    route_next --> synthesizer
    synthesizer --> [*]
```

## Example Multi-Agent Flow
Prompt: *"Why is SHP-000123 delayed and what should operations do? Draft an email."*
1. `supervisor` extracts `SHP-000123`, plans `[shipment_agent, risk_agent, rag_agent, action_agent]`.
2. `shipment_agent` queries PostgreSQL for shipment details, chronological events, and open tasks.
3. `risk_agent` computes the exact SOP-007 heuristic score (`105`, `HIGH`) and labels it non-probabilistic.
4. `rag_agent` retrieves delay handling (`SOP-001`), SLA escalation (`SOP-003`), and communication (`SOP-004`) citations.
5. `action_agent` generates task proposals and a `PENDING_APPROVAL` draft email (zero auto-send).
6. `synthesizer` merges structured evidence, citations, and follow-ups with `max_steps=8` loop protection.
