"""Idempotent database seeding script with 5 fictional employees."""

import sys
from datetime import date, datetime, timezone
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.database.models import Employee, LeaveBalance, LeaveHistory
from app.database.session import SessionLocal, init_db

SEED_EMPLOYEES = [
    {
        "employee_id": "E101",
        "full_name": "Aarav Sharma",
        "department": "Engineering",
        "designation": "Senior Software Engineer",
        "email": "aarav.sharma@acmedemo.example",
        "joining_date": date(2023, 3, 15),
        "balance": {"casual": 7.0, "sick": 8.0, "earned": 14.5},
        "history": [
            ("Casual Leave", date(2026, 2, 10), date(2026, 2, 11), "Approved", 2.0),
            ("Sick Leave", date(2026, 5, 4), date(2026, 5, 5), "Approved", 2.0),
        ],
    },
    {
        "employee_id": "E102",
        "full_name": "Maya Lin",
        "department": "Product",
        "designation": "Product Manager",
        "email": "maya.lin@acmedemo.example",
        "joining_date": date(2022, 7, 1),
        "balance": {"casual": 4.0, "sick": 9.0, "earned": 21.0},
        "history": [
            ("Earned Leave", date(2026, 1, 12), date(2026, 1, 16), "Approved", 5.0),
        ],
    },
    {
        "employee_id": "E103",
        "full_name": "Liam O'Connor",
        "department": "IT Operations",
        "designation": "Systems Administrator",
        "email": "liam.oconnor@acmedemo.example",
        "joining_date": date(2024, 1, 10),
        "balance": {"casual": 10.0, "sick": 10.0, "earned": 11.0},
        "history": [
            ("Casual Leave", date(2026, 4, 20), date(2026, 4, 21), "Approved", 2.0),
        ],
    },
    {
        "employee_id": "E104",
        "full_name": "Priya Nair",
        "department": "Human Resources",
        "designation": "HR Business Partner",
        "email": "priya.nair@acmedemo.example",
        "joining_date": date(2021, 11, 5),
        "balance": {"casual": 6.0, "sick": 7.0, "earned": 26.0},
        "history": [
            ("Sick Leave", date(2026, 3, 2), date(2026, 3, 4), "Approved", 3.0),
            ("Casual Leave", date(2026, 6, 18), date(2026, 6, 18), "Pending", 1.0),
        ],
    },
    {
        "employee_id": "E105",
        "full_name": "Noah Alvarez",
        "department": "Security",
        "designation": "Security Analyst",
        "email": "noah.alvarez@acmedemo.example",
        "joining_date": date(2024, 9, 2),
        "balance": {"casual": 9.0, "sick": 8.5, "earned": 8.0},
        "history": [
            ("Sick Leave", date(2026, 7, 14), date(2026, 7, 15), "Approved", 1.5),
        ],
    },
]


def seed_database(db: Session) -> int:
    """Insert fictional employees, leave balances, and leave history idempotently."""
    now = datetime.now(timezone.utc)
    inserted = 0

    for item in SEED_EMPLOYEES:
        existing = db.execute(
            select(Employee).where(Employee.employee_id == item["employee_id"])
        ).scalar_one_or_none()
        if existing is not None:
            continue

        emp = Employee(
            employee_id=item["employee_id"],
            full_name=item["full_name"],
            department=item["department"],
            designation=item["designation"],
            email=item["email"],
            joining_date=item["joining_date"],
        )
        db.add(emp)
        db.add(
            LeaveBalance(
                employee_id=item["employee_id"],
                casual_leave_balance=item["balance"]["casual"],
                sick_leave_balance=item["balance"]["sick"],
                earned_leave_balance=item["balance"]["earned"],
                updated_at=now,
            )
        )
        for leave_type, start_dt, end_dt, status, days in item["history"]:
            db.add(
                LeaveHistory(
                    employee_id=item["employee_id"],
                    leave_type=leave_type,
                    start_date=start_dt,
                    end_date=end_dt,
                    status=status,
                    days_taken=days,
                )
            )
        inserted += 1

    db.commit()
    return inserted


def main() -> None:
    """Initialize schema if needed and seed fictional employee data."""
    init_db()
    with SessionLocal() as db:
        count = seed_database(db)
        print(f"Seeded {count} new employee records (total seeded set: {len(SEED_EMPLOYEES)}).")


if __name__ == "__main__":
    main()
