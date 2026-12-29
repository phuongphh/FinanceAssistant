"""Keeper streak logic. Flush only; never touches user_streaks."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend import analytics
from backend.models.expense import Expense
from backend.models.keeper import KeeperDay, KeeperStreak
from backend.services.keeper.rows import get_or_create

SENSITIVE_CATEGORIES: frozenset[str] = frozenset(
    {"health", "medicine", "hospital", "funeral", "education", "tuition", "transfer"}
)
MILESTONES: tuple[int, ...] = (3, 7, 14, 30)


def is_sensitive(category: str | None) -> bool:
    return (category or "").lower() in SENSITIVE_CATEGORIES


def decide_status(spent: Decimal, allowance: Decimal, no_spend: bool) -> str:
    if no_spend or spent <= allowance:
        return "kept"
    return "broken"


def next_streak(current: int, last_kept_date: date | None, day: date) -> int:
    """Streak after `day` is kept. The streak counts consecutive kept days, so a day
    that was never closed (no expense logged, no-spend not pressed) restarts it at 1."""
    if current and last_kept_date == day - timedelta(days=1):
        return current + 1
    return 1


@dataclass(frozen=True)
class CloseResult:
    status: str | None  # "kept" / "broken" / None when skipped
    allowance: Decimal = Decimal(0)
    spent: Decimal = Decimal(0)
    streak: int = 0
    longest: int = 0
    milestone: int | None = None


def current_streak(streak, today: date) -> int:
    """The streak as of ``today``. The stored count changes only when a day is
    closed, so once a whole day was missed it is out of date and reads 0."""
    if streak is None or streak.last_kept_date is None:
        return 0
    if streak.last_kept_date < today - timedelta(days=1):
        return 0
    return streak.current or 0


async def close_day(
    db: AsyncSession,
    user_id: uuid.UUID,
    day: date,
    allowance: Decimal,
    *,
    no_spend_pressed: bool = False,
) -> CloseResult:
    existing = (
        await db.execute(
            select(KeeperDay).where(KeeperDay.user_id == user_id, KeeperDay.day == day)
        )
    ).scalar_one_or_none()
    if existing is not None:
        streak = await db.get(KeeperStreak, user_id)
        return CloseResult(
            existing.status, existing.allowance, existing.spent,
            streak.current if streak else 0, streak.longest if streak else 0,
        )

    rows = (
        await db.execute(
            select(Expense.category, func.coalesce(func.sum(Expense.amount), 0))
            .where(
                Expense.user_id == user_id,
                Expense.expense_date == day,
                Expense.transaction_type == "expense",
                Expense.deleted_at.is_(None),
            )
            .group_by(Expense.category)
        )
    ).all()
    if not rows and not no_spend_pressed:
        return CloseResult(None)

    spent = Decimal(0)
    for cat, total in rows:
        if not is_sensitive(cat):
            spent += Decimal(str(total))

    status = decide_status(spent, allowance, no_spend_pressed)
    streak, _ = await get_or_create(
        db, KeeperStreak, user_id, current=0, longest=0, ladder_step=0, stopped=False
    )

    milestone = None
    if status == "kept":
        streak.current = next_streak(streak.current or 0, streak.last_kept_date, day)
        streak.longest = max(streak.longest or 0, streak.current)
        streak.last_kept_date = day
        if streak.current in MILESTONES:
            milestone = streak.current
    else:
        streak.current = 0

    db.add(
        KeeperDay(user_id=user_id, day=day, allowance=allowance, spent=spent, status=status)
    )
    await db.flush()

    analytics.track(
        "keeper_day_kept" if status == "kept" else "keeper_day_broken",
        user_id=user_id,
        properties={"streak": streak.current},
    )
    return CloseResult(status, allowance, spent, streak.current, streak.longest, milestone)


async def kept_this_month(db: AsyncSession, user_id: uuid.UUID, month: date) -> Decimal:
    start = month.replace(day=1)
    end = date(start.year + (start.month == 12), start.month % 12 + 1, 1)
    total = (
        await db.execute(
            select(func.coalesce(func.sum(KeeperDay.allowance - KeeperDay.spent), 0)).where(
                KeeperDay.user_id == user_id,
                KeeperDay.status == "kept",
                KeeperDay.day >= start,
                KeeperDay.day < end,
            )
        )
    ).scalar_one()
    return Decimal(str(total))
