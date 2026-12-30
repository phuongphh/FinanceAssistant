from pathlib import Path

from backend.config import Settings
from backend.services.keeper import copy as kcopy
from backend.services.keeper import loop_copy as lc


def test_flag_default_off():
    assert Settings(_env_file=None).keeper_loop_enabled is False


def test_morning_has_allowance_and_streak():
    for _ in range(10):
        text = lc.morning_text("bạn", 200000, 7)
        assert "200k" in text and "7" in text


def test_dialogue_lines_in_content_file():
    keys = set(kcopy.load_copy())
    for k in ("setup_income", "setup_abandon", "setup_done", "over_today", "no_spend_done"):
        assert k in keys
    src = Path("backend/services/keeper/chat.py").read_text(encoding="utf-8")
    for frag in ("Xong rồi", "Ghi nhận hôm nay", "tạm dừng thiết lập"):
        assert frag not in src


def test_worker_routes_keeper_before_expense_and_touches_activity():
    src = Path("backend/workers/telegram_worker.py").read_text(encoding="utf-8")
    assert src.index("touch_activity") < src.index("handle_keeper_text")
    assert src.index("handle_keeper_text") < src.index("await handle_text_message(db, message)")


def test_followup_used_for_quick_entry_and_multi():
    a = Path("backend/bot/handlers/message.py").read_text(encoding="utf-8")
    b = Path("backend/intent/handlers/action_quick_transaction.py").read_text(encoding="utf-8")
    assert "_keeper_followup" in a
    assert b.count("_keeper_followup(") >= 3
