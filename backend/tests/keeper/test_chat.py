import asyncio
from types import SimpleNamespace

from backend.services.keeper.chat import classify_keeper_text, handle_keeper_text


def test_flag_off_returns_none():
    user = SimpleNamespace(id=None, monthly_income=None)
    assert asyncio.run(handle_keeper_text(None, user, "hôm nay còn bao nhiêu")) is None


def test_classify():
    assert classify_keeper_text("Hôm nay còn bao nhiêu?")[0] == "remaining"
    assert classify_keeper_text("tháng này giữ được bao nhiêu")[0] == "kept"
    assert classify_keeper_text("đừng nhắc nữa")[0] == "reminders_off"
    assert classify_keeper_text("Nhắc lại đi")[0] == "reminders_on"
    assert classify_keeper_text("Hôm nay không tiêu gì")[0] == "no_spend"
    assert classify_keeper_text("đổi mức để dành thành 3 triệu") == ("set_savings", "3 trieu")
    assert classify_keeper_text("đổi chi phí cố định thành 2tr")[0] == "set_fixed"
    assert classify_keeper_text("đổi thu nhập thành 15 triệu")[0] == "set_income"
    assert classify_keeper_text("xin chào") is None
