"""Pydantic request and response schemas for the Helpdesk API."""

from datetime import date, datetime
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class ResponseCategory(str, Enum):
    """Visual & semantic classification of assistant responses."""

    POLICY_RAG = "policy_rag"
    EMPLOYEE_DB = "employee_db"
    MIXED = "mixed"
    SECURITY_REFUSAL = "security_refusal"
    INSUFFICIENT_INFO = "insufficient_info"
    AUTH_REQUIRED = "auth_required"
    OUT_OF_DOMAIN = "out_of_domain"
    ERROR = "error"


class SourceCitation(BaseModel):
    """Verified policy source citation."""

    document: str
    section: Optional[str] = None
    page: Optional[int] = None
    category: Optional[str] = None
    relevance_score: Optional[float] = None


class ChatRequest(BaseModel):
    """Incoming chat message payload."""

    message: str = Field(..., min_length=1, max_length=2000)
    session_id: Optional[str] = Field(default=None, max_length=128)


class ChatResponse(BaseModel):
    """Structured chat response returned to the client."""

    answer: str
    category: ResponseCategory
    route_used: str
    citations: List[SourceCitation] = Field(default_factory=list)
    mcp_tools_used: List[str] = Field(default_factory=list)
    pii_redacted: bool = False
    blocked: bool = False


class HealthResponse(BaseModel):
    """Service health status response."""

    status: str
    app_name: str
    environment: str
    timestamp: datetime


class VoiceTranscribeResponse(BaseModel):
    """Result of voice transcription + agent processing."""

    transcript: str
    chat_response: ChatResponse


class VoiceSynthesizeRequest(BaseModel):
    """Request payload for text-to-speech synthesis."""

    text: str = Field(..., min_length=1, max_length=4000)


class PolicyDocumentInfo(BaseModel):
    """Metadata for an available policy document."""

    filename: str
    category: str
    title: str
    path: str


class EmployeeProfileResponse(BaseModel):
    """Sanitized employee profile response (no internal DB model leaked)."""

    employee_id: str
    full_name: str
    department: str
    designation: str
    joining_date: date


class LeaveBalanceResponse(BaseModel):
    """Employee leave balance response."""

    employee_id: str
    casual_leave_balance: float
    sick_leave_balance: float
    earned_leave_balance: float
    updated_at: datetime


class LeaveHistoryItem(BaseModel):
    """Single leave history entry."""

    leave_type: str
    start_date: date
    end_date: date
    status: str
    days_taken: float
