"""Silence reminder ladder for the keeper loop (5 steps).

Pure decision function ``next_ladder_step`` plus async orchestration.
Services flush only; the caller commits.
"""
from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend import analytics
from backend.jobs.check_empathy_triggers import _is_quiet_hour
from backend.models.keeper import KeeperLimit, KeeperReminderLog, KeeperStreak
from backend.models.user import User
from backend.services.keeper.copy import render
from backend.services.keeper.loop_copy import user_tz
from backend.services.notifier_resolver import resolve_targets
from backend.services.onboarding.onboarding_service import salutation_of

logger = logging.getLogger(__name__)

LOCAL_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
MAX_REMINDERS_PER_DAY = 2

EVENT_STEP_SENT = "reminder_step_sent"
EVENT_REMINDERS_DISABLED = "reminders_disabled"

# step -> (silent_day, slot_start, slot_end_exclusive)
SLOTS: dict[int, tuple[int, time, time]] = {
    1: (1, time(20, 0), time(21, 0)),
    2: (1, time(21, 30), time(22, 0)),
    3: (2, time(20, 0), time(21, 0)),
    4: (4, time(20, 0), time(21, 0)),
    5: (7, time(20, 0), time(21, 0)),
}

NO_SPEND_CALLBACK = "keeper:no_spend"


def ladder_message(step: int, tone: str, salutation: str) -> str | None:
    """Reminder text for ``step`` from content/keeper_loop.yaml."""
    return render(f"ladder_{step}", tone=tone, salutation=salutation)


def no_spend_keyboard() -> dict | None:
    label = render("no_spend_button")
    if label is None:
        return None
    return {"inline_keyboard": [[{"text": label, "callback_data": NO_SPEND_CALLBACK}]]}


@dataclass(frozen=True)
class LadderState:
    last_activity_date: date | None
    ladder_step: int = 0
    stopped: bool = False
    reminders_enabled: bool = True
    tone: str | None = None
    sent_today: int = 0


def _tone(pref: str | None) -> str:
    return "gentle" if pref == "gentle" else "strict"


def next_ladder_step(state: LadderState, now_local: datetime) -> int | None:
    """Return the step to send now, or None. Pure; clock injected."""
    if state.stopped or not state.reminders_enabled:
        return None
    if state.last_activity_date is None:
        return None
    if state.sent_today >= MAX_REMINDERS_PER_DAY:
        return None
    if _is_quiet_hour(now_local):
        return None
    silent_days = (now_local.date() - state.last_activity_date).days
    t = now_local.time()
    for step, (day, start, end) in SLOTS.items():
        if step == 4 and state.tone == "gentle":
            continue
        if step <= state.ladder_step:
            continue
        if silent_days == day and start <= t < end:
            return step
    return None


def _to_local(now: datetime, tz: ZoneInfo = LOCAL_TZ) -> datetime:
    if now.tzinfo is None:
        now = now.replace(tzinfo=tz)
    return now.astimezone(tz)


async def run_ladder_for_user(db: AsyncSession, user, now: datetime) -> int | None:
    """Send the due ladder step for ``user`` if any. Returns step sent."""
    # The user's own clock, like the morning and closing messages.
    now_local = _to_local(now, user_tz(user))
    streak = await db.get(KeeperStreak, user.id)
    if streak is None:
        return None
    limit = await db.get(KeeperLimit, user.id)
    enabled = True if limit is None else bool(limit.reminders_enabled)
    today = now_local.date()
    sent_today = int(
        (
            await db.execute(
                select(func.count())
                .select_from(KeeperReminderLog)
                .where(
                    KeeperReminderLog.user_id == user.id,
                    KeeperReminderLog.day == today,
                    # Only ladder steps use up the two reminders a day; the
                    # morning and closing messages log their own step numbers.
                    KeeperReminderLog.step.in_(tuple(SLOTS)),
                )
            )
        ).scalar()
        or 0
    )
    tone = _tone(getattr(user, "tone_preference", None))
    state = LadderState(
        last_activity_date=streak.last_activity_date,
        ladder_step=streak.ladder_step or 0,
        stopped=bool(streak.stopped),
        reminders_enabled=enabled,
        tone=tone,
        sent_today=sent_today,
    )
    step = next_ladder_step(state, now_local)
    if step is None:
        return None
    text = ladder_message(step, tone, salutation_of(user))
    if text is None:
        logger.error("ladder: no copy for step=%s tone=%s", step, tone)
        return None
    keyboard = no_spend_keyboard() if step <= 2 else None
    targets = resolve_targets(user)
    delivered = False
    for target in targets:
        try:
            result = await target.notifier.send_message(
                int(target.target_id) if target.channel == "telegram" else target.target_id,
                text,
                reply_markup=keyboard,
            )
        except Exception:
            logger.exception("ladder: send failed user=%s step=%s", user.id, step)
            continue
        if result is not None:
            delivered = True
    if not delivered:
        return None
    db.add(KeeperReminderLog(user_id=user.id, day=today, step=step, sent_at=now))
    streak.ladder_step = step
    if step == 5:
        streak.stopped = True
    await db.flush()
    await analytics.atrack(
        EVENT_STEP_SENT, user_id=user.id, properties={"step": step, "tone": tone}
    )
    if step == 5:
        await analytics.atrack(
            EVENT_REMINDERS_DISABLED, user_id=user.id, properties={"reason": "ladder_end"}
        )
    return step


async def on_user_activity(db: AsyncSession, user_id: uuid.UUID, day: date) -> None:
    """User messaged: reset silence; restart loop at streak 0 if stopped."""
    streak = await db.get(KeeperStreak, user_id)
    if streak is None:
        return
    if streak.stopped:
        streak.stopped = False
        streak.current = 0
    streak.last_activity_date = day
    streak.silent_since = None
    streak.ladder_step = 0
    await db.flush()


async def touch_activity(db: AsyncSession, user) -> None:
    """The user wrote on any channel: reset the silence. No-op with the flag off.

    Never raises: a keeper fault must not block the message being handled.
    """
    from backend.config import get_settings

    if not get_settings().keeper_loop_enabled:
        return
    try:
        day = datetime.now(user_tz(user)).date()
        if await db.get(KeeperStreak, user.id) is None:
            # First message after setup: without a row the ladder has no
            # "last heard from" date and would never start for this user.
            limit = await db.get(KeeperLimit, user.id)
            if limit is None or limit.monthly_savings is None:
                return
            db.add(
                KeeperStreak(
                    user_id=user.id, current=0, longest=0, ladder_step=0,
                    stopped=False, last_activity_date=day,
                )
            )
            await db.flush()
            return
        await on_user_activity(db, user.id, day)
    except Exception:
        logger.exception("keeper touch_activity failed")


async def _confirmation(db: AsyncSession, user_id: uuid.UUID, key: str) -> str:
    user = await db.get(User, user_id)
    return render(key, salutation=salutation_of(user)) or ""


async def stop_reminders(db: AsyncSession, user_id: uuid.UUID) -> str:
    limit = await db.get(KeeperLimit, user_id)
    if limit is None:
        limit = KeeperLimit(user_id=user_id, reminders_enabled=False)
        db.add(limit)
    else:
        limit.reminders_enabled = False
    await db.flush()
    await analytics.atrack(
        EVENT_REMINDERS_DISABLED, user_id=user_id, properties={"reason": "user_request"}
    )
    return await _confirmation(db, user_id, "reminders_off")


async def resume_reminders(db: AsyncSession, user_id: uuid.UUID) -> str:
    limit = await db.get(KeeperLimit, user_id)
    if limit is None:
        limit = KeeperLimit(user_id=user_id, reminders_enabled=True)
        db.add(limit)
    else:
        limit.reminders_enabled = True
    await db.flush()
    return await _confirmation(db, user_id, "reminders_on")
