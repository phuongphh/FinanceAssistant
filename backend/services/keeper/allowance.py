"""Daily spending allowance for the keeper loop."""
from __future__ import annotations

import calendar
import uuid
from datetime import date
from decimal import ROUND_FLOOR, Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.expense import Expense

_THOUSAND = Decimal(1000)


def compute_allowance(
    income: Decimal,
    savings: Decimal,
    fixed: Decimal,
    spent_through_yesterday: Decimal,
    today: date,
) -> Decimal:
    days_in_month = calendar.monthrange(today.year, today.month)[1]
    days_remaining = days_in_month - today.day + 1
    left = (
        Decimal(income)
        - Decimal(savings)
        - Decimal(fixed)
        - Decimal(spent_through_yesterday)
    )
    if left <= 0:
        return Decimal(0)
    per_day = left / Decimal(days_remaining)
    return (per_day / _THOUSAND).to_integral_value(rounding=ROUND_FLOOR) * _THOUSAND


async def spent_before(db: AsyncSession, user_id: uuid.UUID, today: date) -> Decimal:
    month_key = today.strftime("%Y-%m")
    stmt = select(func.coalesce(func.sum(Expense.amount), 0)).where(
        Expense.user_id == user_id,
        Expense.transaction_type == "expense",
        Expense.month_key == month_key,
        Expense.expense_date < today,
        Expense.deleted_at.is_(None),
    )
    result = await db.execute(stmt)
    return Decimal(str(result.scalar_one()))
