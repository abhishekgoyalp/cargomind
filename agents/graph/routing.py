"""Conditional routing helpers with strict max-step loop protection."""

from agents.graph.state import CargoMindState


def route_next_agent(state: CargoMindState) -> str:
    """Return the next specialist node to execute, or 'synthesizer' when complete."""
    step_count = state.get("step_count", 0)
    max_steps = state.get("max_steps", 8)
    if step_count >= max_steps:
        return "synthesizer"

    planned = state.get("planned_agents", [])
    completed = set(state.get("completed_agents", []))
    for agent_name in planned:
        if agent_name not in completed:
            return agent_name
    return "synthesizer"
