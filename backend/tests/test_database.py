"""Phase 3 tests: ORM models, parameterized repository queries, and idempotent seeding."""

import sys
from pathlib import Path
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from app.database.models import Base, Employee
from app.database.repository import (
    get_employee_details_by_id,
    get_leave_balance_by_id,
    get_leave_history_by_id,
)
from scripts.seed_database import seed_database


def _make_test_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine)
    return TestingSession()


def test_seed_database_is_idempotent_and_creates_five_employees() -> None:
    """Seeding inserts 5 employees and does not duplicate on re-run."""
    db = _make_test_session()
    first = seed_database(db)
    second = seed_database(db)
    assert first == 5
    assert second == 0
    total = len(db.execute(select(Employee)).scalars().all())
    assert total == 5


def test_repository_queries_return_structured_data_without_unnecessary_pii() -> None:
    """Repository functions return expected fields and omit email by default."""
    db = _make_test_session()
    seed_database(db)

    details = get_employee_details_by_id(db, "E101")
    assert details is not None
    assert details["full_name"] == "Aarav Sharma"
    assert "email" not in details

    balance = get_leave_balance_by_id(db, "E101")
    assert balance is not None
    assert balance["casual_leave_balance"] == 7.0
    assert balance["sick_leave_balance"] == 8.0

    history = get_leave_history_by_id(db, "E101")
    assert len(history) == 2


def test_repository_handles_missing_employee_safely() -> None:
    """Unknown employee IDs return None or empty list without raising."""
    db = _make_test_session()
    seed_database(db)

    assert get_employee_details_by_id(db, "E999") is None
    assert get_leave_balance_by_id(db, "E999") is None
    assert get_leave_history_by_id(db, "E999") == []
