import asyncio
from datetime import datetime, time
from zoneinfo import ZoneInfo

from backend.services.keeper import loop_copy as lc


def test_window_local_time_other_utc_offset():
    utc = datetime(2026, 12, 2, 0, 35, tzinfo=ZoneInfo("UTC"))
    local = utc.astimezone(lc.user_tz(None))
    assert local.hour == 7 and lc.in_window(local, time(7, 30))
    utc2 = datetime(2026, 12, 2, 14, 5, tzinfo=ZoneInfo("UTC"))
    assert lc.in_window(utc2.astimezone(lc.user_tz(None)), time(21, 0))
    assert not lc.in_window(utc2, time(21, 0))


def _variants(key, **ctx):
    from backend.services.keeper.copy import load_copy

    return [t.format(**ctx) for t in load_copy()[key]]


def test_expense_reply_overspend_and_sensitive():
    over = lc.expense_reply("ca phe", -20000, 100000, "food", {"health"}, 3, "chị")
    assert over in ["ca phe. " + t for t in _variants("expense_over", salutation="chị", over="20k")]
    left = lc.expense_reply("ca phe", 30000, 100000, "food", {"health"}, 3, "chị")
    assert left in ["ca phe. " + t for t in _variants("expense_ok", salutation="chị", remaining="30k")]
    warm = lc.expense_reply("vien phi", -5, 1, "health", {"health"}, 3, "chị")
    assert warm in ["vien phi. " + t for t in _variants("expense_sensitive_warm", salutation="chị")]


def test_morning_close_and_monthly_come_from_the_copy_file():
    assert lc.morning_text("anh", 150000, 4) in _variants("morning", salutation="anh", allowance="150k", streak=4)
    kept = lc.close_text("anh", True, 7, 80000, 100000, 7)
    assert any(
        kept == f"{a} {b}"
        for a in _variants("close_kept", salutation="anh", left="20k", streak=7)
        for b in _variants("milestone_7", salutation="anh")
    )
    assert lc.close_text("anh", True, 5, 80000, 100000) in _variants(
        "close_kept", salutation="anh", left="20k", streak=5
    )
    assert lc.close_text("anh", False, 0, 130000, 100000) in _variants(
        "close_broken", salutation="anh", over="30k"
    )
    assert lc.monthly_text("anh", 500000, 12, 9) in _variants(
        "month_summary", salutation="anh", kept_days=12, amount="500k"
    )


def test_loop_copy_and_the_expense_handler_hold_no_channel_or_copy_text():
    import inspect
    import pathlib

    assert inspect.getsource(lc).isascii()
    handler = pathlib.Path(lc.__file__).parents[2] / "intent" / "handlers" / "action_quick_transaction.py"
    source = handler.read_text(encoding="utf-8")
    followup = source[source.index("async def _keeper_followup") : source.index("class ActionQuickTransactionHandler")]
    assert "send_message" not in followup and "telegram" not in followup


def test_flag_off_job_sends_nothing():
    from backend.jobs.keeper_loop_job import run_keeper_loop

    assert asyncio.run(run_keeper_loop()) == 0
