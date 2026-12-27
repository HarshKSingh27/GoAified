"""Compiled LangGraph workflow for the HR/IT Helpdesk Agent."""

from langgraph.graph import END, START, StateGraph

from app.agent.nodes import AgentDependencies, make_nodes
from app.agent.state import AgentState


def build_helpdesk_graph(deps: AgentDependencies | None = None):
    """Build and compile the LangGraph StateGraph for the Helpdesk Agent."""
    nodes = make_nodes(deps or AgentDependencies())
    graph = StateGraph(AgentState)

    for name, fn in nodes.items():
        graph.add_node(name, fn)

    graph.add_edge(START, "input_guardrails")
    graph.add_edge("input_guardrails", "route_intent")

    def _branch_after_route(state: AgentState) -> str:
        route = state.get("route", "rag")
        if route in {"security_refusal", "out_of_domain", "auth_required"}:
            return "output_guardrails"
        if route == "mcp":
            return "fetch_mcp_data"
        if route == "mixed":
            return "fetch_mcp_data"
        return "fetch_rag_policy"

    def _branch_after_mcp(state: AgentState) -> str:
        if state.get("route") == "mixed":
            return "fetch_rag_policy"
        return "synthesize_response"

    graph.add_conditional_edges(
        "route_intent",
        _branch_after_route,
        {
            "output_guardrails": "output_guardrails",
            "fetch_mcp_data": "fetch_mcp_data",
            "fetch_rag_policy": "fetch_rag_policy",
        },
    )
    graph.add_conditional_edges(
        "fetch_mcp_data",
        _branch_after_mcp,
        {
            "fetch_rag_policy": "fetch_rag_policy",
            "synthesize_response": "synthesize_response",
        },
    )
    graph.add_edge("fetch_rag_policy", "synthesize_response")
    graph.add_edge("synthesize_response", "output_guardrails")
    graph.add_edge("output_guardrails", END)

    return graph.compile()
