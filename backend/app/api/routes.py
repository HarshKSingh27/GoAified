"""FastAPI router endpoints for chat, voice, policies, and employee data."""

from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.agent.graph import build_helpdesk_graph
from app.api.schemas import (
    ChatRequest,
    ChatResponse,
    EmployeeProfileResponse,
    HealthResponse,
    LeaveBalanceResponse,
    LeaveHistoryItem,
    PolicyDocumentInfo,
    ResponseCategory,
    VoiceSynthesizeRequest,
    VoiceTranscribeResponse,
)
from app.core.auth import get_optional_employee_id, require_employee_id
from app.core.config import get_settings
from app.database.repository import (
    get_employee_details_by_id,
    get_leave_balance_by_id,
    get_leave_history_by_id,
)
from app.database.session import get_db
from app.guardrails.pii import redact_pii
from app.voice.service import InvalidAudioError, VoiceService, get_voice_service as resolve_voice_service, validate_audio_bytes

router = APIRouter(prefix="/api", tags=["helpdesk"])

DOCUMENTS_ROOT = Path(__file__).resolve().parents[3] / "documents"


@lru_cache
def get_agent_graph():
    """Return compiled LangGraph agent singleton (overridable in tests)."""
    return build_helpdesk_graph()


def get_voice_service() -> VoiceService:
    """Return configured voice service instance (local Faster-Whisper + Piper by default)."""
    return resolve_voice_service()


async def _run_agent_pipeline(
    message: str,
    employee_id: Optional[str],
    graph,
) -> ChatResponse:
    """Execute the single central LangGraph pipeline for both text and voice."""
    if not message or not message.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message cannot be empty.",
        )

    final_state = await graph.ainvoke(
        {
            "query": message.strip(),
            "authenticated_employee_id": employee_id,
        }
    )
    return ChatResponse(
        answer=final_state.get("answer", ""),
        category=final_state.get("category", ResponseCategory.POLICY_RAG),
        route_used=final_state.get("route", "rag"),
        citations=final_state.get("citations") or [],
        mcp_tools_used=final_state.get("mcp_tools_used") or [],
        pii_redacted=bool(final_state.get("pii_redacted", False)),
        blocked=bool(final_state.get("blocked", False)),
    )


@router.get("/health", response_model=HealthResponse, summary="Health check")
async def health_check() -> HealthResponse:
    """Return service health and environment metadata."""
    settings = get_settings()
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        environment=settings.app_env,
        timestamp=datetime.now(timezone.utc),
    )


@router.post("/chat", response_model=ChatResponse, summary="Send a text query to the agent")
async def chat_endpoint(
    payload: ChatRequest,
    employee_id: Optional[str] = Depends(get_optional_employee_id),
    graph=Depends(get_agent_graph),
) -> ChatResponse:
    """Process a text query through guardrails, LangGraph router, RAG, and MCP."""
    return await _run_agent_pipeline(payload.message, employee_id, graph)


@router.post(
    "/voice/transcribe",
    response_model=VoiceTranscribeResponse,
    summary="Transcribe voice audio and run through the central agent pipeline",
)
async def voice_transcribe_endpoint(
    file: UploadFile = File(...),
    employee_id: Optional[str] = Depends(get_optional_employee_id),
    graph=Depends(get_agent_graph),
    voice_service: VoiceService = Depends(get_voice_service),
) -> VoiceTranscribeResponse:
    """Transcribe uploaded audio and route the untrusted transcript through the same secure agent."""
    audio_bytes = await file.read()
    filename = file.filename or "recording.webm"
    try:
        validate_audio_bytes(audio_bytes, filename)
        transcript = voice_service.transcribe(audio_bytes, filename)
    except InvalidAudioError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    safe_transcript, _ = redact_pii(transcript)
    chat_response = await _run_agent_pipeline(transcript, employee_id, graph)
    return VoiceTranscribeResponse(
        transcript=safe_transcript,
        chat_response=chat_response,
    )


@router.post(
    "/voice/synthesize",
    summary="Synthesize assistant text response to MP3 audio",
)
async def voice_synthesize_endpoint(
    payload: VoiceSynthesizeRequest,
    voice_service: VoiceService = Depends(get_voice_service),
) -> Response:
    """Convert assistant text into MP3 audio using OpenAI TTS."""
    try:
        audio_bytes = voice_service.synthesize(payload.text)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc

    media_type = getattr(voice_service, "media_type", "audio/mpeg")
    return Response(content=audio_bytes, media_type=media_type)


@router.get(
    "/policies",
    response_model=List[PolicyDocumentInfo],
    summary="List available HR and IT policy documents",
)
async def list_policies() -> List[PolicyDocumentInfo]:
    """Return metadata for all available policy documents."""
    if not DOCUMENTS_ROOT.exists():
        return []

    policies: List[PolicyDocumentInfo] = []
    for path in sorted(DOCUMENTS_ROOT.rglob("*.pdf")):
        category = path.parent.name.upper()
        title = path.stem.replace("_", " ").title()
        policies.append(
            PolicyDocumentInfo(
                filename=path.name,
                category=category,
                title=title,
                path=f"{path.parent.name}/{path.name}",
            )
        )
    return policies


@router.get(
    "/employee/me",
    response_model=EmployeeProfileResponse,
    summary="Get authenticated employee profile",
)
async def get_my_profile(
    employee_id: str = Depends(require_employee_id),
    db: Session = Depends(get_db),
) -> EmployeeProfileResponse:
    """Return sanitized profile for the authenticated employee."""
    details = get_employee_details_by_id(db, employee_id, include_email=False)
    if details is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee {employee_id} not found.",
        )
    return EmployeeProfileResponse(**details)


@router.get(
    "/employee/leave-balance",
    response_model=LeaveBalanceResponse,
    summary="Get authenticated employee leave balance",
)
async def get_my_leave_balance(
    employee_id: str = Depends(require_employee_id),
    db: Session = Depends(get_db),
) -> LeaveBalanceResponse:
    """Return leave balance for the authenticated employee."""
    balance = get_leave_balance_by_id(db, employee_id)
    if balance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Leave balance for {employee_id} not found.",
        )
    return LeaveBalanceResponse(**balance)


@router.get(
    "/employee/leave-history",
    response_model=List[LeaveHistoryItem],
    summary="Get authenticated employee leave history",
)
async def get_my_leave_history(
    employee_id: str = Depends(require_employee_id),
    db: Session = Depends(get_db),
) -> List[LeaveHistoryItem]:
    """Return leave history for the authenticated employee."""
    history = get_leave_history_by_id(db, employee_id)
    return [LeaveHistoryItem(**item) for item in history]
