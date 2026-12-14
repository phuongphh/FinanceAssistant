"""Keeper loop messages: which template of content/keeper_loop.yaml says what.

No user-facing text lives here; every sentence comes from the YAML through
``keeper.copy.render`` so it carries the user's salutation and the copy checks.
"""
from __future__ import annotations

from datetime import datetime, time
from decimal import Decimal
from zoneinfo import ZoneInfo

from backend.services.keeper.copy import render

DEFAULT_TZ = "Asia/Ho_Chi_Minh"
STEP_MORNING = 100
STEP_CLOSE = 101
STEP_MONTHLY = 102


def user_tz(user) -> ZoneInfo:
    name = getattr(user, "timezone", None) or DEFAULT_TZ
    try:
        return ZoneInfo(name)
    except Exception:
        return ZoneInfo(DEFAULT_TZ)


def in_window(now_local: datetime, start: time, minutes: int = 15) -> bool:
    cur = now_local.hour * 60 + now_local.minute
    s = start.hour * 60 + start.minute
    return 0 <= cur - s < minutes


def morning_text(salutation: str, allowance, streak: int) -> str:
    return render("morning", salutation=salutation, allowance=Decimal(str(allowance)), streak=streak) or ""


def close_text(
    salutation: str, kept: bool, streak: int, spent, allowance, milestone: int | None = None
) -> str:
    spent, allowance = Decimal(str(spent)), Decimal(str(allowance))
    if not kept:
        return render("close_broken", salutation=salutation, over=spent - allowance) or ""
    text = render("close_kept", salutation=salutation, left=allowance - spent, streak=streak) or ""
    extra = render(f"milestone_{milestone}", salutation=salutation) if milestone else None
    return f"{text} {extra}" if extra else text


def monthly_text(salutation: str, kept_money, kept_days: int, longest: int) -> str:
    return (
        render(
            "month_summary",
            salutation=salutation,
            amount=Decimal(str(kept_money)),
            kept_days=kept_days,
            longest=longest,
        )
        or ""
    )


def expense_reply(
    item: str,
    remaining,
    allowance,
    category: str | None,
    sensitive: set[str],
    streak: int,
    salutation: str | None = None,
) -> str:
    """Follow-up to a logged expense: the item, then what is left today."""
    who = {"salutation": salutation} if salutation else {}
    if (category or "").lower() in sensitive:
        text = render("expense_sensitive_warm", streak=streak, **who)
    else:
        rem = Decimal(str(remaining))
        text = (
            render("expense_over", over=-rem, **who)
            if rem < 0
            else render("expense_ok", remaining=rem, **who)
        )
    return f"{item}. {text}" if text else ""
