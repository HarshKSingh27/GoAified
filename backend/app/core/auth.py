"""Authentication and trusted MCP authorization token utilities."""

import hashlib
import hmac
import re
import time
from typing import Optional
from fastapi import Header, HTTPException, status

from app.core.config import get_settings

EMPLOYEE_ID_PATTERN = re.compile(r"^E\d{3,6}$", re.IGNORECASE)


def is_valid_employee_id_format(employee_id: str) -> bool:
    """Validate canonical employee ID format (e.g., E101)."""
    return bool(EMPLOYEE_ID_PATTERN.match(employee_id.strip()))


def create_mcp_auth_token(employee_id: str, ttl_seconds: int = 120) -> str:
    """Create a short-lived HMAC-SHA256 signed token binding an authenticated employee_id."""
    if not is_valid_employee_id_format(employee_id):
        raise ValueError("Invalid employee_id format")
    settings = get_settings()
    emp = employee_id.strip().upper()
    exp = int(time.time()) + ttl_seconds
    payload = f"{emp}:{exp}"
    sig = hmac.new(
        settings.auth_secret_key.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"{payload}:{sig}"


def verify_mcp_auth_token(token: str) -> Optional[str]:
    """Verify HMAC-SHA256 MCP auth token and return the trusted employee_id, or None."""
    if not token or token.count(":") != 2:
        return None
    emp, exp_str, sig = token.split(":", 2)
    try:
        exp = int(exp_str)
    except ValueError:
        return None
    if time.time() > exp:
        return None

    settings = get_settings()
    payload = f"{emp}:{exp_str}"
    expected_sig = hmac.new(
        settings.auth_secret_key.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(sig, expected_sig):
        return None
    if not is_valid_employee_id_format(emp):
        return None
    return emp


async def get_optional_employee_id(
    x_employee_id: Optional[str] = Header(default=None, alias="X-Employee-Id"),
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
) -> Optional[str]:
    """Resolve authenticated employee ID from trusted request headers (never from prompt text)."""
    if authorization and authorization.lower().startswith("bearer "):
        raw_token = authorization.split(" ", 1)[1].strip()
        verified = verify_mcp_auth_token(raw_token)
        if verified:
            return verified
        # Reject tampered bearer tokens explicitly
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        )

    if x_employee_id:
        candidate = x_employee_id.strip().upper()
        if not is_valid_employee_id_format(candidate):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid X-Employee-Id format. Expected format like E101.",
            )
        return candidate

    return None


async def require_employee_id(
    x_employee_id: Optional[str] = Header(default=None, alias="X-Employee-Id"),
    authorization: Optional[str] = Header(default=None, alias="Authorization"),
) -> str:
    """FastAPI dependency requiring an authenticated employee identity."""
    emp_id = await get_optional_employee_id(
        x_employee_id=x_employee_id, authorization=authorization
    )
    if not emp_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Provide a valid X-Employee-Id or Bearer token.",
        )
    return emp_id
