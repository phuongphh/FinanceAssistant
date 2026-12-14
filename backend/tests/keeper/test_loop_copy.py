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


def test_expense_reply_overspend_and_sensitive():
    assert "Lố 20.000đ" in lc.expense_reply("cà phê", -20000, 100000, "food", {"health"}, 3)
    assert "còn 30.000đ" in lc.expense_reply("cà phê", 30000, 100000, "food", {"health"}, 3)
    warm = lc.expense_reply("viện phí", -5, 1, "health", {"health"}, 3)
    assert "Lố" not in warm and "3" in warm


def test_monthly_text():
    assert "12" in lc.monthly_text("bạn", 500000, 12, 9)


def test_flag_off_job_sends_nothing():
    from backend.jobs.keeper_loop_job import run_keeper_loop

    assert asyncio.run(run_keeper_loop()) == 0
