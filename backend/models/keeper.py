from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class KeeperLimit(Base):
    __tablename__ = "keeper_limits"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), primary_key=True, index=True
    )
    monthly_savings: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))
    fixed_costs: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))
    monthly_income_override: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))
    setup_state: Mapped[str | None] = mapped_column(String(30))
    reminders_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )


class KeeperStreak(Base):
    __tablename__ = "keeper_streaks"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), primary_key=True, index=True
    )
    current: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    longest: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_kept_date: Mapped[date | None] = mapped_column(Date)
    silent_since: Mapped[date | None] = mapped_column(Date)
    ladder_step: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    last_activity_date: Mapped[date | None] = mapped_column(Date)
    stopped: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )


class KeeperDay(Base):
    __tablename__ = "keeper_days"
    __table_args__ = (UniqueConstraint("user_id", "day", name="uq_keeper_days_user_day"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    day: Mapped[date] = mapped_column(Date, nullable=False)
    allowance: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    spent: Mapped[Decimal] = mapped_column(Numeric(20, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False)


class KeeperReminderLog(Base):
    __tablename__ = "keeper_reminder_log"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    day: Mapped[date] = mapped_column(Date, nullable=False)
    step: Mapped[int] = mapped_column(Integer, nullable=False)
    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, nullable=False
    )
