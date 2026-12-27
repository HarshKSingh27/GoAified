"""LangGraph node implementations for guardrails, MCP, RAG, and synthesis."""

import logging
from typing import Any, Dict, List
from app.agent.router import classify_route, infer_policy_category
from app.agent.state import AgentState
from app.api.schemas import ResponseCategory
from app.guardrails.input_guard import evaluate_input_guardrails
from app.guardrails.output_guard import validate_output
from app.guardrails.pii import redact_pii
from app.mcp_server.client import MCPHelpdeskClient, MCPUnavailableError
from app.rag.retriever import INSUFFICIENT_INFO_MESSAGE, RAGService

logger = logging.getLogger("helpdesk.agent")


class AgentDependencies:
    """Container for injectable RAG and MCP services."""

    def __init__(
        self,
        rag_service: RAGService | None = None,
        mcp_client: MCPHelpdeskClient | None = None,
    ) -> None:
        self.rag_service = rag_service or RAGService()
        self.mcp_client = mcp_client or MCPHelpdeskClient()


def make_nodes(deps: AgentDependencies) -> Dict[str, Any]:
    """Create LangGraph node callables bound to injected dependencies."""

    async def input_guardrails_node(state: AgentState) -> AgentState:
        raw_query = state["query"]
        sanitized, was_redacted = redact_pii(raw_query)
        emp_id = state.get("authenticated_employee_id")

        guard = evaluate_input_guardrails(sanitized, emp_id)
        if not guard.allowed:
            cat = (
                ResponseCategory.OUT_OF_DOMAIN
                if guard.refusal_type == "out_of_domain"
                else ResponseCategory.SECURITY_REFUSAL
            )
            return {
                "sanitized_query": sanitized,
                "pii_redacted": was_redacted,
                "route": guard.refusal_type or "security_refusal",
                "category": cat,
                "answer": guard.reason or "Request blocked by security guardrails.",
                "blocked": True,
                "citations": [],
                "retrieved_chunks": [],
                "mcp_tools_used": [],
            }

        return {
            "sanitized_query": sanitized,
            "pii_redacted": was_redacted,
            "blocked": False,
        }

    async def route_intent_node(state: AgentState) -> AgentState:
        if state.get("blocked"):
            return {}

        query = state["sanitized_query"]
        emp_id = state.get("authenticated_employee_id")
        route = classify_route(query, emp_id)

        if route == "auth_required":
            return {
                "route": "auth_required",
                "category": ResponseCategory.AUTH_REQUIRED,
                "answer": (
                    "Authentication is required to access personal employee records. "
                    "Please sign in or select an authenticated employee identity."
                ),
                "citations": [],
                "retrieved_chunks": [],
                "mcp_tools_used": [],
            }

        return {"route": route}

    async def fetch_mcp_data_node(state: AgentState) -> AgentState:
        emp_id = state.get("authenticated_employee_id")
        if not emp_id:
            return {
                "mcp_error": "Missing authenticated employee identity.",
                "mcp_data": {},
                "mcp_tools_used": [],
            }

        lowered = state["sanitized_query"].lower()
        tools_to_call: List[str] = []
        if "history" in lowered or "past leave" in lowered or "taken" in lowered:
            tools_to_call.append("get_leave_history")
        if "profile" in lowered or "department" in lowered or "designation" in lowered or "joining" in lowered or "details" in lowered:
            tools_to_call.append("get_employee_details")
        if "leave" in lowered or "balance" in lowered or "casual" in lowered or "sick" in lowered or "earned" in lowered or not tools_to_call:
            if "get_leave_balance" not in tools_to_call and "history" not in lowered:
                tools_to_call.append("get_leave_balance")
            elif "balance" in lowered and "get_leave_balance" not in tools_to_call:
                tools_to_call.append("get_leave_balance")

        mcp_data: Dict[str, Any] = {}
        tools_used: List[str] = []

        try:
            for tool_name in tools_to_call:
                res = await deps.mcp_client.call_tool(
                    tool_name=tool_name,
                    authenticated_employee_id=emp_id,
                )
                tools_used.append(tool_name)
                if "error" in res:
                    return {
                        "mcp_data": mcp_data,
                        "mcp_tools_used": tools_used,
                        "mcp_error": res.get("message", "Unable to retrieve employee records."),
                    }
                mcp_data[tool_name] = res
        except MCPUnavailableError:
            logger.exception("MCP server unavailable during fetch_mcp_data_node")
            return {
                "mcp_data": {},
                "mcp_tools_used": tools_used,
                "mcp_error": "Employee data service (MCP) is temporarily unavailable. Please try again later.",
            }

        return {
            "mcp_data": mcp_data,
            "mcp_tools_used": tools_used,
            "mcp_error": None,
        }

    async def fetch_rag_policy_node(state: AgentState) -> AgentState:
        query = state["sanitized_query"]
        category_hint = infer_policy_category(query)
        try:
            rag_result = deps.rag_service.answer_question(query=query, category=category_hint)
            return {
                "rag_answer": rag_result.answer,
                "rag_insufficient": rag_result.insufficient_info,
                "retrieved_chunks": rag_result.retrieved_chunks,
                "citations": rag_result.citations,
            }
        except Exception:
            logger.exception("RAG retrieval/generation error")
            return {
                "rag_answer": INSUFFICIENT_INFO_MESSAGE,
                "rag_insufficient": True,
                "retrieved_chunks": [],
                "citations": [],
            }

    async def synthesize_response_node(state: AgentState) -> AgentState:
        route = state.get("route", "rag")
        mcp_parts: List[str] = []
        mcp_data = state.get("mcp_data") or {}
        mcp_error = state.get("mcp_error")

        if route in {"mcp", "mixed"}:
            if mcp_error:
                mcp_parts.append(mcp_error)
            else:
                if "get_employee_details" in mcp_data:
                    emp = mcp_data["get_employee_details"].get("employee", {})
                    mcp_parts.append(
                        f"Employee Profile ({emp.get('employee_id')}): "
                        f"{emp.get('full_name')}, {emp.get('designation')} in {emp.get('department')} "
                        f"(Joined: {emp.get('joining_date')})."
                    )
                if "get_leave_balance" in mcp_data:
                    bal = mcp_data["get_leave_balance"].get("leave_balance", {})
                    mcp_parts.append(
                        f"Your current leave balance ({bal.get('employee_id')}): "
                        f"Casual Leave: {bal.get('casual_leave_balance')} days, "
                        f"Sick Leave: {bal.get('sick_leave_balance')} days, "
                        f"Earned Leave: {bal.get('earned_leave_balance')} days."
                    )
                if "get_leave_history" in mcp_data:
                    hist = mcp_data["get_leave_history"].get("leave_history", [])
                    if not hist:
                        mcp_parts.append("You have no recorded leave history.")
                    else:
                        lines = [
                            f"- {h['leave_type']}: {h['start_date']} to {h['end_date']} "
                            f"({h['days_taken']} days, {h['status']})"
                            for h in hist
                        ]
                        mcp_parts.append("Your leave history:\n" + "\n".join(lines))

        if route == "mcp":
            if mcp_error:
                return {
                    "answer": mcp_error,
                    "category": ResponseCategory.ERROR,
                    "citations": [],
                    "retrieved_chunks": [],
                }
            return {
                "answer": "\n\n".join(mcp_parts),
                "category": ResponseCategory.EMPLOYEE_DB,
                "citations": [],
                "retrieved_chunks": [],
            }

        rag_answer = state.get("rag_answer") or INSUFFICIENT_INFO_MESSAGE
        rag_insufficient = state.get("rag_insufficient", False)

        if route == "rag":
            cat = (
                ResponseCategory.INSUFFICIENT_INFO
                if rag_insufficient
                else ResponseCategory.POLICY_RAG
            )
            return {"answer": rag_answer, "category": cat}

        # route == "mixed"
        combined = "\n\n".join([*mcp_parts, f"Policy Guidance:\n{rag_answer}"])
        return {"answer": combined, "category": ResponseCategory.MIXED}

    async def output_guardrails_node(state: AgentState) -> AgentState:
        validated = validate_output(
            answer=state.get("answer", ""),
            citations=state.get("citations") or [],
            retrieved_chunks=state.get("retrieved_chunks") or [],
            category=state.get("category", ResponseCategory.POLICY_RAG),
            pii_already_redacted=state.get("pii_redacted", False),
        )
        return {
            "answer": validated.answer,
            "citations": validated.citations,
            "pii_redacted": validated.pii_redacted,
            "category": validated.category,
        }

    return {
        "input_guardrails": input_guardrails_node,
        "route_intent": route_intent_node,
        "fetch_mcp_data": fetch_mcp_data_node,
        "fetch_rag_policy": fetch_rag_policy_node,
        "synthesize_response": synthesize_response_node,
        "output_guardrails": output_guardrails_node,
    }
