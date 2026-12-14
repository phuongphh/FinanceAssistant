"""Keeper loop scheduler job — runs every 15 minutes."""
from __future__ import annotations

import logging
from datetime import date, datetime, time, timedelta

from sqlalchemy import select

from backend import analytics
from backend.config import get_settings
from backend.database import get_session_factory
from backend.jobs.check_empathy_triggers import _is_quiet_hour
from backend.models.keeper import KeeperDay, KeeperLimit, KeeperReminderLog, KeeperStreak
from backend.models.user import User
from backend.services.keeper import loop_copy as lc
from backend.services.keeper.allowance import compute_allowance, spent_before
from backend.services.keeper.chat import _income
from backend.services.keeper.ladder import no_spend_keyboard, run_ladder_for_user
from backend.services.keeper.streak import close_day
from backend.services.notifier_resolver import resolve_targets
from backend.services.onboarding.onboarding_service import salutation_of

logger = logging.getLogger(__name__)


async def _already(db, user_id, day: date, step: int) -> bool:
    row = await db.execute(
        select(KeeperReminderLog.id).where(
            KeeperReminderLog.user_id == user_id,
            KeeperReminderLog.day == day,
            KeeperReminderLog.step == step,
        )
    )
    return row.first() is not None


async def _send(user, text: str, keyboard=None) -> bool:
    ok = False
    for t in resolve_targets(user):
        try:
            res = await t.notifier.send_message(
                int(t.target_id) if t.channel == "telegram" else t.target_id,
                text,
                reply_markup=keyboard,
            )
        except Exception:
            logger.exception("keeper loop send failed user=%s", user.id)
            continue
        if res is not None:
            ok = True
    return ok


async def _process_user(db, user, limit, now_utc: datetime) -> int:
    tz = lc.user_tz(user)
    now_local = now_utc.astimezone(tz)
    today = now_local.date()
    sent = 0
    sal = salutation_of(user)
    streak = await db.get(KeeperStreak, user.id)
    # An override of 0 is a real answer, so no `or` here.
    income = _income(user, limit)
    if income is None or limit.monthly_savings is None:
        return 0
    # "tat nhac" and the ladder's last step both promise silence: the loop then
    # sends nothing by itself, but the day is still closed for the books.
    quiet = not limit.reminders_enabled or bool(streak and streak.stopped)
    prior = await spent_before(db, user.id, today)
    allowance = compute_allowance(
        income, limit.monthly_savings, limit.fixed_costs or 0, prior, today
    )
    morning = lc.in_window(now_local, time(7, 30))
    if morning and not quiet and not _is_quiet_hour(now_local):
        cur = streak.current if streak else 0
        if not await _already(db, user.id, today, lc.STEP_MORNING):
            if await _send(user, lc.morning_text(sal, allowance, cur)):
                db.add(KeeperReminderLog(user_id=user.id, day=today, step=lc.STEP_MORNING, sent_at=now_utc))
                await analytics.atrack("keeper_morning_sent", user_id=user.id, properties={})
                sent += 1
        if today.day == 1 and not await _already(db, user.id, today, lc.STEP_MONTHLY):
            last = today - timedelta(days=1)
            rows = (
                await db.execute(
                    select(KeeperDay).where(
                        KeeperDay.user_id == user.id,
                        KeeperDay.day >= last.replace(day=1),
                        KeeperDay.day <= last,
                    )
                )
            ).scalars().all()
            kept_rows = [r for r in rows if r.status == "kept"]
            kept_money = sum((r.allowance - r.spent for r in kept_rows), 0)
            longest = streak.longest if streak else 0
            if await _send(user, lc.monthly_text(sal, kept_money, len(kept_rows), longest)):
                db.add(KeeperReminderLog(user_id=user.id, day=today, step=lc.STEP_MONTHLY, sent_at=now_utc))
                await analytics.atrack("keeper_monthly_sent", user_id=user.id, properties={})
                sent += 1
    if lc.in_window(now_local, time(21, 0)) and not await _already(db, user.id, today, lc.STEP_CLOSE):
        res = await close_day(db, user.id, today, allowance)
        # status None: nothing logged and "no spend" not pressed, so the day
        # stays open and there is nothing to announce (the ladder asks instead).
        if res.status is not None and not quiet:
            # res.allowance: the figure the day was closed with, which may be
            # older than today's recomputed one (an early "no spend" press).
            text = lc.close_text(
                sal, res.status == "kept", res.streak, res.spent, res.allowance, res.milestone
            )
            if await _send(user, text, no_spend_keyboard()):
                db.add(KeeperReminderLog(user_id=user.id, day=today, step=lc.STEP_CLOSE, sent_at=now_utc))
                await analytics.atrack("keeper_close_sent", user_id=user.id, properties={})
                sent += 1
    if await run_ladder_for_user(db, user, now_utc) is not None:
        sent += 1
    return sent


async def run_keeper_loop(now: datetime | None = None) -> int:
    if not get_settings().keeper_loop_enabled:
        return 0
    now = now or datetime.now(lc.user_tz(None))
    total = 0
    factory = get_session_factory()
    async with factory() as db:
        rows = (
            await db.execute(
                select(User, KeeperLimit)
                .join(KeeperLimit, KeeperLimit.user_id == User.id)
                .where(User.is_active.is_(True), User.deleted_at.is_(None))
            )
        ).all()
    for user, limit in rows:
        try:
            async with factory() as db:
                u = await db.get(User, user.id)
                lim = await db.get(KeeperLimit, user.id)
                total += await _process_user(db, u, lim, now)
                await db.commit()
        except Exception:
            logger.exception("keeper loop failed user=%s", user.id)
    return total
