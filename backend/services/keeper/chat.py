"""Keeper loop chat handling: setup, limit changes, queries, reminders."""
from __future__ import annotations

import re
import unicodedata
import uuid
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import get_settings
from backend.models.expense import Expense
from backend.models.keeper import KeeperLimit, KeeperStreak
from backend.services.keeper.allowance import compute_allowance, spent_before
from backend.services.keeper.amounts import parse_vn_amount
from backend.services.keeper.streak import SENSITIVE_CATEGORIES, close_day, kept_this_month

_TZ = ZoneInfo("Asia/Ho_Chi_Minh")

Q_INCOME = "Thu nhập mỗi tháng của bạn khoảng bao nhiêu? (ví dụ: 15 triệu)"
Q_SAVINGS = "Mỗi tháng bạn muốn để dành bao nhiêu? (ví dụ: 3 triệu)"
Q_FIXED = "Chi phí cố định mỗi tháng (tiền nhà, điện nước...) khoảng bao nhiêu? Không có thì gõ 'không có'."
_QUESTIONS = {"income": Q_INCOME, "savings": Q_SAVINGS, "fixed": Q_FIXED}
ABANDON = "Mình chưa hiểu số tiền nên tạm dừng thiết lập nhé. Khi nào sẵn sàng bạn gõ 'thiết lập giữ tiền' để làm lại."


def _norm(text: str) -> str:
    t = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", t).strip()


def classify_keeper_text(text: str) -> tuple[str, str] | None:
    """Return (kind, payload) for keeper-related text, else None."""
    t = _norm(text)
    if not t:
        return None
    if re.fullmatch(r"(?:hom nay )?(?:minh |toi |em )?(?:hom nay )?khong tieu gi(?: ca| het| hom nay)?", t):
        return ("no_spend", "")
    if "dung nhac" in t or "tat nhac" in t:
        return ("reminders_off", "")
    if "nhac lai" in t:
        return ("reminders_on", "")
    if "hom nay con bao nhieu" in t:
        return ("remaining", "")
    if "thang nay giu duoc bao nhieu" in t:
        return ("kept", "")
    if "thiet lap giu tien" in t or t == "thiet lap":
        return ("setup", "")
    m = re.match(r"^(?:doi|sua|chinh)\s+(.*?)\s+(?:thanh|la|con)\s+(.+)$", t)
    if m:
        field, amount = m.group(1), m.group(2)
        if "de danh" in field or "tiet kiem" in field:
            return ("set_savings", amount)
        if "co dinh" in field:
            return ("set_fixed", amount)
        if "thu nhap" in field or "luong" in field:
            return ("set_income", amount)
    return None


async def _get_limit(db: AsyncSession, user, create: bool = False) -> KeeperLimit | None:
    row = await db.get(KeeperLimit, user.id)
    if row is None and create:
        row = KeeperLimit(user_id=user.id, reminders_enabled=True)
        db.add(row)
        await db.flush()
    return row


def _income(user, limit: KeeperLimit | None) -> Decimal | None:
    if limit is not None and limit.monthly_income_override is not None:
        return Decimal(limit.monthly_income_override)
    if getattr(user, "monthly_income", None) is not None:
        return Decimal(str(user.monthly_income))
    return None


async def _start_setup(db, user) -> str:
    limit = await _get_limit(db, user, create=True)
    if _income(user, limit) is None:
        limit.setup_state = "income"
        await db.flush()
        return Q_INCOME
    limit.setup_state = "savings"
    await db.flush()
    return Q_SAVINGS


async def _continue_setup(db, user, limit: KeeperLimit, text: str) -> str:
    state = limit.setup_state or ""
    base = state.replace("_retry", "")
    is_retry = state.endswith("_retry")
    amount = parse_vn_amount(text)
    if amount is None:
        if is_retry:
            limit.setup_state = None
            await db.flush()
            return ABANDON
        limit.setup_state = f"{base}_retry"
        await db.flush()
        return "Mình chưa hiểu số tiền. " + _QUESTIONS[base]
    if base == "income":
        limit.monthly_income_override = amount
        limit.setup_state = "savings"
        await db.flush()
        return Q_SAVINGS
    if base == "savings":
        limit.monthly_savings = amount
        limit.setup_state = "fixed"
        await db.flush()
        return Q_FIXED
    limit.fixed_costs = amount
    limit.setup_state = None
    await db.flush()
    return "Xong rồi! Mình sẽ canh mức chi mỗi ngày giúp bạn. Hỏi 'hôm nay còn bao nhiêu' bất cứ lúc nào nhé."


async def _today_spent(db, user_id: uuid.UUID, today) -> Decimal:
    total = (
        await db.execute(
            select(func.coalesce(func.sum(Expense.amount), 0)).where(
                Expense.user_id == user_id,
                Expense.expense_date == today,
                Expense.transaction_type == "expense",
                Expense.deleted_at.is_(None),
                func.lower(func.coalesce(Expense.category, "")).not_in(
                    list(SENSITIVE_CATEGORIES)
                ),
            )
        )
    ).scalar_one()
    return Decimal(str(total))


def _fmt(v: Decimal) -> str:
    return f"{int(v):,}".replace(",", ".") + "đ"


async def _remaining(db, user) -> str:
    limit = await _get_limit(db, user)
    income = _income(user, limit)
    if limit is None or income is None or limit.monthly_savings is None:
        return "Bạn chưa thiết lập mức giữ tiền. Gõ 'thiết lập giữ tiền' để bắt đầu nhé."
    today = datetime.now(_TZ).date()
    prior = await spent_before(db, user.id, today)
    allowance = compute_allowance(
        income, limit.monthly_savings, limit.fixed_costs or Decimal(0), prior, today
    )
    spent = await _today_spent(db, user.id, today)
    left = allowance - spent
    if left < 0:
        return f"Hôm nay bạn đã vượt mức {_fmt(-left)} (mức hôm nay {_fmt(allowance)})."
    return f"Hôm nay bạn còn {_fmt(left)} trong mức {_fmt(allowance)}."


async def _set_limit(db, user, kind: str, amount_text: str) -> str:
    amount = parse_vn_amount(amount_text)
    if amount is None:
        return "Mình chưa hiểu số tiền bạn muốn đổi. Thử lại kiểu '3 triệu' nhé."
    limit = await _get_limit(db, user, create=True)
    if kind == "set_savings":
        limit.monthly_savings = amount
    elif kind == "set_fixed":
        limit.fixed_costs = amount
    else:
        limit.monthly_income_override = amount
    await db.flush()
    return f"Đã cập nhật thành {_fmt(amount)} mỗi tháng."


async def is_setup_active(db: AsyncSession, user) -> bool:
    if not get_settings().keeper_loop_enabled:
        return False
    limit = await _get_limit(db, user)
    return bool(limit is not None and limit.setup_state)


async def no_spend_for_user(db: AsyncSession, user) -> str:
    limit = await _get_limit(db, user)
    income = _income(user, limit)
    today = datetime.now(_TZ).date()
    allowance = Decimal(0)
    if limit is not None and income is not None and limit.monthly_savings is not None:
        prior = await spent_before(db, user.id, today)
        allowance = compute_allowance(
            income, limit.monthly_savings, limit.fixed_costs or Decimal(0), prior, today
        )
    res = await close_day(db, user.id, today, allowance, no_spend_pressed=True)
    streak_row = await db.get(KeeperStreak, user.id)
    if streak_row is not None:
        streak_row.last_activity_date = today
        streak_row.ladder_step = 0
        streak_row.silent_since = None
        await db.flush()
    return f"Ghi nhận hôm nay không tiêu gì. Chuỗi giữ tiền: {res.streak} ngày."


async def handle_keeper_text(db: AsyncSession, user, text: str) -> str | None:
    if not get_settings().keeper_loop_enabled:
        return None
    if not text or not text.strip():
        return None
    limit = await _get_limit(db, user)
    if limit is not None and limit.setup_state:
        return await _continue_setup(db, user, limit, text)
    cls = classify_keeper_text(text)
    if cls is None:
        return None
    kind, payload = cls
    if kind == "setup":
        return await _start_setup(db, user)
    if kind in ("set_savings", "set_fixed", "set_income"):
        return await _set_limit(db, user, kind, payload)
    if kind == "remaining":
        return await _remaining(db, user)
    if kind == "kept":
        today = datetime.now(_TZ).date()
        kept = await kept_this_month(db, user.id, today)
        streak = await db.get(KeeperStreak, user.id)
        cur = streak.current if streak else 0
        return f"Tháng này bạn giữ được {_fmt(kept)}. Chuỗi hiện tại: {cur} ngày."
    if kind == "reminders_off":
        lim = await _get_limit(db, user, create=True)
        lim.reminders_enabled = False
        await db.flush()
        return "Ok, mình tắt nhắc nhở. Khi nào cần gõ 'nhắc lại đi' nhé."
    if kind == "reminders_on":
        lim = await _get_limit(db, user, create=True)
        lim.reminders_enabled = True
        streak = await db.get(KeeperStreak, user.id)
        if streak is not None:
            streak.stopped = False
            streak.ladder_step = 0
            streak.silent_since = None
            streak.last_activity_date = datetime.now(_TZ).date()
        await db.flush()
        return "Đã bật nhắc lại rồi nhé."
    if kind == "no_spend":
        return await no_spend_for_user(db, user)
    return None
