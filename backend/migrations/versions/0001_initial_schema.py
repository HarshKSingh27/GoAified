"""Initial schema: employees, leave_balances, leave_history.

Revision ID: 0001
Revises:
Create Date: 2026-12-25
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "employees",
        sa.Column("employee_id", sa.String(length=20), primary_key=True),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("department", sa.String(length=80), nullable=False),
        sa.Column("designation", sa.String(length=80), nullable=False),
        sa.Column("email", sa.String(length=160), nullable=False, unique=True),
        sa.Column("joining_date", sa.Date(), nullable=False),
    )
    op.create_table(
        "leave_balances",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "employee_id",
            sa.String(length=20),
            sa.ForeignKey("employees.employee_id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("casual_leave_balance", sa.Float(), nullable=False, server_default="0"),
        sa.Column("sick_leave_balance", sa.Float(), nullable=False, server_default="0"),
        sa.Column("earned_leave_balance", sa.Float(), nullable=False, server_default="0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "leave_history",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "employee_id",
            sa.String(length=20),
            sa.ForeignKey("employees.employee_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("leave_type", sa.String(length=40), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("days_taken", sa.Float(), nullable=False),
    )
    op.create_index("ix_leave_history_employee_id", "leave_history", ["employee_id"])


def downgrade() -> None:
    op.drop_index("ix_leave_history_employee_id", table_name="leave_history")
    op.drop_table("leave_history")
    op.drop_table("leave_balances")
    op.drop_table("employees")
