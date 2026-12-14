"""Pure copy helpers for the keeper loop messages (V5 voice)."""
from __future__ import annotations

from datetime import datetime, time
from decimal import Decimal
from zoneinfo import ZoneInfo

DEFAULT_TZ = "Asia/Ho_Chi_Minh"
STEP_MORNING = 100
STEP_CLOSE = 101
STEP_MONTHLY = 102
MILESTONES = (7, 30, 100)


def _fmt(v) -> str:
    return f"{int(Decimal(v)):,}".replace(",", ".") + "đ"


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
    return (
        f"Chào buổi sáng {salutation}! Hôm nay mình giữ mức {_fmt(allowance)}. "
        f"Chuỗi giữ tiền hiện tại: {streak} ngày."
    )


def close_text(salutation: str, kept: bool, streak: int, spent, allowance) -> str:
    if kept:
        base = (
            f"Hôm nay {salutation} giữ được tiền rồi: tiêu {_fmt(spent)} trên mức "
            f"{_fmt(allowance)}. Chuỗi {streak} ngày."
        )
        if streak in MILESTONES:
            base += f" Mốc {streak} ngày luôn nè!"
        return base
    return f"Hôm nay lố rồi, chuỗi về 0. Mai làm lại nhé {salutation}."


def monthly_text(salutation: str, kept_money, kept_days: int, longest: int) -> str:
    return (
        f"Tổng kết tháng trước của {salutation}: giữ được {_fmt(kept_money)}, "
        f"{kept_days} ngày giữ tiền, chuỗi dài nhất {longest} ngày."
    )


def expense_reply(
    item: str, remaining, allowance, category: str | None, sensitive: set[str], streak: int
) -> str:
    cat = (category or "").lower()
    if cat in sensitive:
        return f"Mình ghi {item} rồi, chuỗi {streak} ngày vẫn giữ nhé. Cứ lo việc chính trước."
    rem = Decimal(str(remaining))
    if rem < 0:
        return f"{item}. Lố {_fmt(-rem)} so với mức hôm nay."
    return f"{item}. Hôm nay còn {_fmt(rem)}."
