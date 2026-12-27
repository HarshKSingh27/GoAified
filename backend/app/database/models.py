"""SQLAlchemy ORM models for employees, leave balances, and leave history."""

from datetime import date, datetime, timezone
from typing import List
from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base declarative class for all ORM models."""


class Employee(Base):
    """Employee master record."""

    __tablename__ = "employees"

    employee_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    department: Mapped[str] = mapped_column(String(80), nullable=False)
    designation: Mapped[str] = mapped_column(String(80), nullable=False)
    email: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    joining_date: Mapped[date] = mapped_column(Date, nullable=False)

    leave_balance: Mapped["LeaveBalance"] = relationship(
        back_populates="employee",
        uselist=False,
        cascade="all, delete-orphan",
    )
    leave_history: Mapped[List["LeaveHistory"]] = relationship(
        back_populates="employee",
        cascade="all, delete-orphan",
        order_by="LeaveHistory.start_date.desc()",
    )


class LeaveBalance(Base):
    """Current leave balance per employee."""

    __tablename__ = "leave_balances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("employees.employee_id", ondelete="CASCADE"), unique=True, nullable=False
    )
    casual_leave_balance: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    sick_leave_balance: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    earned_leave_balance: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    employee: Mapped["Employee"] = relationship(back_populates="leave_balance")


class LeaveHistory(Base):
    """Historical leave requests and status per employee."""

    __tablename__ = "leave_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("employees.employee_id", ondelete="CASCADE"), nullable=False, index=True
    )
    leave_type: Mapped[str] = mapped_column(String(40), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    days_taken: Mapped[float] = mapped_column(Float, nullable=False)

    employee: Mapped["Employee"] = relationship(back_populates="leave_history")
