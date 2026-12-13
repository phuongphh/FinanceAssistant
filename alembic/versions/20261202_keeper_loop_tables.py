"""keeper loop tables (V5 daily money-keeping loop)

Revision ID: 20261202keeper
Revises: 20261201rentalname
Create Date: 2026-12-02 00:00:00.000000
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261202keeper"
down_revision = "20261201rentalname"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "keeper_limits",
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            primary_key=True,
        ),
        sa.Column("monthly_savings", sa.Numeric(20, 2), nullable=True),
        sa.Column("fixed_costs", sa.Numeric(20, 2), nullable=True),
        sa.Column("monthly_income_override", sa.Numeric(20, 2), nullable=True),
        sa.Column("setup_state", sa.String(30), nullable=True),
        sa.Column(
            "reminders_enabled",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
    )
    op.create_index("ix_keeper_limits_user_id", "keeper_limits", ["user_id"])

    op.create_table(
        "keeper_streaks",
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            primary_key=True,
        ),
        sa.Column("current", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("longest", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_kept_date", sa.Date(), nullable=True),
        sa.Column("silent_since", sa.Date(), nullable=True),
        sa.Column("ladder_step", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_activity_date", sa.Date(), nullable=True),
        sa.Column(
            "stopped", sa.Boolean(), nullable=False, server_default=sa.text("false")
        ),
    )
    op.create_index("ix_keeper_streaks_user_id", "keeper_streaks", ["user_id"])

    op.create_table(
        "keeper_days",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("allowance", sa.Numeric(20, 2), nullable=False),
        sa.Column("spent", sa.Numeric(20, 2), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.UniqueConstraint("user_id", "day", name="uq_keeper_days_user_day"),
    )
    op.create_index("ix_keeper_days_user_id", "keeper_days", ["user_id"])

    op.create_table(
        "keeper_reminder_log",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("step", sa.Integer(), nullable=False),
        sa.Column(
            "sent_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
        ),
    )
    op.create_index(
        "ix_keeper_reminder_log_user_id", "keeper_reminder_log", ["user_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_keeper_reminder_log_user_id", table_name="keeper_reminder_log")
    op.drop_table("keeper_reminder_log")
    op.drop_index("ix_keeper_days_user_id", table_name="keeper_days")
    op.drop_table("keeper_days")
    op.drop_index("ix_keeper_streaks_user_id", table_name="keeper_streaks")
    op.drop_table("keeper_streaks")
    op.drop_index("ix_keeper_limits_user_id", table_name="keeper_limits")
    op.drop_table("keeper_limits")
