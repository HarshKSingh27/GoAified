"""LangGraph state definition for the HR/IT Helpdesk Agent."""

from typing import Any, Dict, List, Optional, TypedDict
from app.api.schemas import ResponseCategory, SourceCitation
from app.rag.vector_store import RetrievedChunk


class AgentState(TypedDict, total=False):
    """Shared state passed across LangGraph nodes."""

    query: str
    sanitized_query: str
    authenticated_employee_id: Optional[str]
    route: str
    category: ResponseCategory
    mcp_data: Dict[str, Any]
    mcp_tools_used: List[str]
    mcp_error: Optional[str]
    rag_answer: Optional[str]
    rag_insufficient: bool
    retrieved_chunks: List[RetrievedChunk]
    citations: List[SourceCitation]
    answer: str
    pii_redacted: bool
    blocked: bool
