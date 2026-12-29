"""The scheduled keeper loop: who gets a message, and when it stays silent."""
import asyncio
import contextlib
from datetime import datetime
from decimal import Decimal
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from backend.jobs import keeper_loop_job as job
from backend.models.keeper import KeeperReminderLog, KeeperStreak
from backend.services.keeper.streak import CloseResult

TZ = ZoneInfo("Asia/Ho_Chi_Minh")
MORNING = datetime(2026, 12, 2, 7, 35, tzinfo=TZ)
CLOSING = datetime(2026, 12, 2, 21, 5, tzinfo=TZ)


class FakeDb:
    def __init__(self, streak=None):
        self.streak, self.added = streak, []

    async def get(self, model, _key):
        return self.streak if model is KeeperStreak else None

    def add(self, row):
        self.added.append(row)


def run(monkeypatch, now, *, limit=None, streak=None, close=None, user_income=None):
    """Run one user through the job; returns (texts sent, db, allowance inputs)."""
    sent, seen = [], {}

    async def fake_send(_user, text, keyboard=None):
        sent.append(text)
        return True

    async def none(*_a, **_k):
        return None

    async def not_yet(*_a, **_k):
        return False

    async def fake_close(_db, _uid, _day, _allowance, **_k):
        seen["closed"] = True
        return close or CloseResult(None)

    async def zero(*_a, **_k):
        return Decimal(0)

    def fake_allowance(income, *_a):
        seen["income"] = income
        return Decimal(100000)

    monkeypatch.setattr(job, "send_keeper", fake_send)
    monkeypatch.setattr(job, "_already", not_yet)
    monkeypatch.setattr(job, "close_day", fake_close)
    monkeypatch.setattr(job, "spent_before", zero)
    monkeypatch.setattr(job, "compute_allowance", fake_allowance)
    monkeypatch.setattr(job, "run_ladder_for_user", none)
    monkeypatch.setattr(job.analytics, "atrack", none)
    monkeypatch.setattr(job, "_is_quiet_hour", lambda _now: False)
    user = SimpleNamespace(id="u1", timezone=None, monthly_income=user_income, salutation="anh")
    limit = limit or {}
    lim = SimpleNamespace(
        monthly_income_override=limit.get("income", Decimal(10_000_000)),
        monthly_savings=Decimal(1_000_000),
        fixed_costs=Decimal(0),
        reminders_enabled=limit.get("reminders", True),
    )
    db = FakeDb(streak)
    asyncio.run(job._process_user(db, user, lim, now))
    return sent, db, seen


def test_morning_message_goes_out_and_is_logged(monkeypatch):
    sent, db, _ = run(monkeypatch, MORNING)
    assert len(sent) == 1
    assert [type(r) for r in db.added] == [KeeperReminderLog]


def test_reminders_switched_off_means_no_scheduled_message(monkeypatch):
    kept = CloseResult("kept", Decimal(100000), Decimal(40000), 2, 2)
    for now in (MORNING, CLOSING):
        sent, db, seen = run(monkeypatch, now, limit={"reminders": False}, close=kept)
        assert sent == [] and db.added == []
    assert seen["closed"]  # the day is still closed for the books


def test_after_the_last_ladder_step_the_closing_message_is_silent_too(monkeypatch):
    stopped = SimpleNamespace(stopped=True, current=0, longest=3)
    kept = CloseResult("kept", Decimal(100000), Decimal(40000), 1, 3)
    sent, _, _ = run(monkeypatch, CLOSING, streak=stopped, close=kept)
    assert sent == []


def test_a_day_that_was_not_closed_is_not_announced(monkeypatch):
    sent, db, seen = run(monkeypatch, CLOSING, close=CloseResult(None))
    assert seen["closed"] and sent == [] and db.added == []


def test_closed_day_is_announced_once(monkeypatch):
    broken = CloseResult("broken", Decimal(100000), Decimal(130000), 0, 4)
    sent, db, _ = run(monkeypatch, CLOSING, close=broken)
    assert len(sent) == 1 and len(db.added) == 1


def test_income_override_of_zero_is_kept(monkeypatch):
    _, _, seen = run(monkeypatch, MORNING, limit={"income": Decimal(0)}, user_income=Decimal(9_000_000))
    assert seen["income"] == Decimal(0)


def test_only_ladder_steps_count_toward_the_two_reminders_a_day():
    import inspect

    from backend.services.keeper import ladder

    source = inspect.getsource(ladder.run_ladder_for_user)
    assert "KeeperReminderLog.step.in_(tuple(SLOTS))" in source
    assert not {100, 101, 102} & set(ladder.SLOTS)


def test_touch_activity_is_a_no_op_with_the_flag_off():
    from backend.services.keeper.ladder import touch_activity

    class Boom:
        async def get(self, *_a):
            raise AssertionError("flag off must not touch the database")

    asyncio.run(touch_activity(Boom(), SimpleNamespace(id="u1", timezone=None)))


def test_both_channels_reset_the_silence():
    import pathlib

    handlers = pathlib.Path(job.__file__).parents[1] / "bot" / "handlers"
    for name in ("message.py", "zalo_inbound.py"):
        assert "touch_activity(db, user)" in (handlers / name).read_text(encoding="utf-8"), name


def test_closing_message_uses_the_allowance_the_day_was_closed_with(monkeypatch):
    early = CloseResult("kept", Decimal(200000), Decimal(0), 1, 1)
    sent, _, _ = run(monkeypatch, CLOSING, close=early)  # today's recomputed figure is 100k
    assert "200k" in sent[0] and "100k" not in sent[0]


def test_first_message_after_setup_starts_the_activity_record():
    from backend.models.keeper import KeeperLimit
    from backend.services.keeper import ladder

    class Db:
        def __init__(self, limit):
            self.limit, self.added = limit, []

        async def get(self, model, _key):
            return self.limit if model is KeeperLimit else None

        def add(self, row):
            self.added.append(row)

        def begin_nested(self):
            return contextlib.nullcontext()

    user = SimpleNamespace(id="u1", timezone=None)
    import backend.config as config

    real = config.get_settings
    config.get_settings = lambda: SimpleNamespace(keeper_loop_enabled=True)
    try:
        ready = Db(SimpleNamespace(monthly_savings=Decimal(1)))
        asyncio.run(ladder.touch_activity(ready, user))
        assert len(ready.added) == 1 and ready.added[0].last_activity_date is not None
        for limit in (None, SimpleNamespace(monthly_savings=None)):
            not_set_up = Db(limit)
            asyncio.run(ladder.touch_activity(not_set_up, user))
            assert not_set_up.added == []
    finally:
        config.get_settings = real


def test_ladder_runs_on_the_users_own_clock():
    from backend.services.keeper.ladder import _to_local

    utc_evening = datetime(2026, 12, 2, 20, 5, tzinfo=ZoneInfo("UTC"))
    assert _to_local(utc_evening, ZoneInfo("UTC")).hour == 20
    assert _to_local(utc_evening).hour == 3
    import inspect

    from backend.services.keeper import ladder

    assert "_to_local(now, user_tz(user))" in inspect.getsource(ladder.run_ladder_for_user)
