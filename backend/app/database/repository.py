"""Parameterized data-access functions for employee HR records."""

from typing import Any, Dict, List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import Employee, LeaveBalance, LeaveHistory


def get_employee_details_by_id(
    db: Session, employee_id: str, include_email: bool = False
) -> Optional[Dict[str, Any]]:
    """Fetch employee details using a parameterized query. Excludes email by default to minimize PII."""
    stmt = select(Employee).where(Employee.employee_id == employee_id)
    emp = db.execute(stmt).scalar_one_or_none()
    if emp is None:
        return None

    result: Dict[str, Any] = {
        "employee_id": emp.employee_id,
        "full_name": emp.full_name,
        "department": emp.department,
        "designation": emp.designation,
        "joining_date": emp.joining_date.isoformat(),
    }
    if include_email:
        result["email"] = emp.email
    return result


def get_leave_balance_by_id(db: Session, employee_id: str) -> Optional[Dict[str, Any]]:
    """Fetch current leave balance for a specific employee_id."""
    stmt = select(LeaveBalance).where(LeaveBalance.employee_id == employee_id)
    bal = db.execute(stmt).scalar_one_or_none()
    if bal is None:
        return None

    return {
        "employee_id": bal.employee_id,
        "casual_leave_balance": bal.casual_leave_balance,
        "sick_leave_balance": bal.sick_leave_balance,
        "earned_leave_balance": bal.earned_leave_balance,
        "updated_at": bal.updated_at.isoformat(),
    }


def get_leave_history_by_id(
    db: Session, employee_id: str, limit: int = 20
) -> List[Dict[str, Any]]:
    """Fetch leave history entries for a specific employee_id."""
    stmt = (
        select(LeaveHistory)
        .where(LeaveHistory.employee_id == employee_id)
        .order_by(LeaveHistory.start_date.desc())
        .limit(limit)
    )
    rows = db.execute(stmt).scalars().all()
    return [
        {
            "leave_type": row.leave_type,
            "start_date": row.start_date.isoformat(),
            "end_date": row.end_date.isoformat(),
            "status": row.status,
            "days_taken": row.days_taken,
        }
        for row in rows
    ]
