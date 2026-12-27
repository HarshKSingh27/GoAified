"""Real MCP Server using the official Python MCP SDK (FastMCP)."""

import json
import logging
from typing import Any, Dict, Optional
from mcp.server.fastmcp import FastMCP
from sqlalchemy.exc import SQLAlchemyError

from app.core.auth import is_valid_employee_id_format, verify_mcp_auth_token
from app.core.config import get_settings
from app.database.repository import (
    get_employee_details_by_id,
    get_leave_balance_by_id,
    get_leave_history_by_id,
)
from app.database.session import SessionLocal

logger = logging.getLogger("helpdesk.mcp_server")

settings = get_settings()
mcp = FastMCP(settings.mcp_server_name)


def _authorize(
    auth_token: str, requested_employee_id: Optional[str] = None
) -> tuple[Optional[str], Optional[Dict[str, Any]]]:
    """Verify cryptographic auth_token and enforce employee-level access control."""
    trusted_emp_id = verify_mcp_auth_token(auth_token)
    if not trusted_emp_id:
        return None, {
            "error": "UNAUTHORIZED",
            "message": "Valid authentication token is required to access employee records.",
        }

    if requested_employee_id:
        req = requested_employee_id.strip().upper()
        if not is_valid_employee_id_format(req):
            return None, {
                "error": "INVALID_EMPLOYEE_ID",
                "message": "Invalid employee ID format.",
            }
        if req != trusted_emp_id:
            return None, {
                "error": "FORBIDDEN",
                "message": "Unauthorized: you are not permitted to access another employee's private records.",
            }

    return trusted_emp_id, None


@mcp.tool()
def get_employee_details(
    auth_token: str, requested_employee_id: Optional[str] = None
) -> str:
    """Retrieve authenticated employee's profile details (department, designation, joining date)."""
    emp_id, auth_error = _authorize(auth_token, requested_employee_id)
    if auth_error:
        return json.dumps(auth_error)

    try:
        with SessionLocal() as db:
            details = get_employee_details_by_id(db, emp_id, include_email=False)
            if details is None:
                return json.dumps(
                    {
                        "error": "NOT_FOUND",
                        "message": f"No employee record found for {emp_id}.",
                    }
                )
            return json.dumps({"employee": details})
    except SQLAlchemyError:
        logger.exception("Database error in get_employee_details")
        return json.dumps(
            {
                "error": "DATABASE_UNAVAILABLE",
                "message": "Employee database is temporarily unavailable.",
            }
        )


@mcp.tool()
def get_leave_balance(
    auth_token: str, requested_employee_id: Optional[str] = None
) -> str:
    """Retrieve authenticated employee's current casual, sick, and earned leave balances."""
    emp_id, auth_error = _authorize(auth_token, requested_employee_id)
    if auth_error:
        return json.dumps(auth_error)

    try:
        with SessionLocal() as db:
            balance = get_leave_balance_by_id(db, emp_id)
            if balance is None:
                return json.dumps(
                    {
                        "error": "NOT_FOUND",
                        "message": f"No leave balance record found for {emp_id}.",
                    }
                )
            return json.dumps({"leave_balance": balance})
    except SQLAlchemyError:
        logger.exception("Database error in get_leave_balance")
        return json.dumps(
            {
                "error": "DATABASE_UNAVAILABLE",
                "message": "Employee database is temporarily unavailable.",
            }
        )


@mcp.tool()
def get_leave_history(
    auth_token: str,
    requested_employee_id: Optional[str] = None,
    limit: int = 10,
) -> str:
    """Retrieve authenticated employee's leave history records."""
    emp_id, auth_error = _authorize(auth_token, requested_employee_id)
    if auth_error:
        return json.dumps(auth_error)

    safe_limit = max(1, min(int(limit), 50))
    try:
        with SessionLocal() as db:
            history = get_leave_history_by_id(db, emp_id, limit=safe_limit)
            return json.dumps({"employee_id": emp_id, "leave_history": history})
    except SQLAlchemyError:
        logger.exception("Database error in get_leave_history")
        return json.dumps(
            {
                "error": "DATABASE_UNAVAILABLE",
                "message": "Employee database is temporarily unavailable.",
            }
        )


if __name__ == "__main__":
    mcp.run(transport="stdio")
