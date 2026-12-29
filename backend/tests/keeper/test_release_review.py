"""Findings of the Production release review (PR #1101) that must not come back."""
import asyncio
import contextlib
from datetime import date, datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy.exc import IntegrityError

from backend.models.keeper import KeeperLimit, KeeperStreak
from backend.services.keeper import chat, ladder
from backend.services.keeper.copy import load_copy
from backend.services.keeper.rows import get_or_create
from backend.services.keeper.streak import CloseResult, current_streak


class FakeDb:
    def __init__(self, **rows):
        self.rows = {KeeperLimit: rows.get("limit"), KeeperStreak: rows.get("streak")}

    async def get(self, model, _key):
        return self.rows[model]

    def add(self, row):
        self.rows[type(row)] = row

    def begin_nested(self):
        return contextlib.nullcontext()

    async def flush(self):
        pass


def make_user(**extra):
    base = dict(id="u1", timezone=None, monthly_income=None, salutation="anh", is_onboarded=True)
    return SimpleNamespace(**{**base, **extra})


@pytest.fixture
def flag_on(monkeypatch):
    monkeypatch.setattr(chat, "get_settings", lambda: SimpleNamespace(keeper_loop_enabled=True))


def test_setup_is_offered_once_and_does_not_capture_the_next_message(flag_on):
    db, user = FakeDb(), make_user()
    text, keyboard = asyncio.run(chat.setup_invite(db, user))
    assert text
    assert keyboard["inline_keyboard"][0][0]["callback_data"] == ladder.SETUP_CALLBACK
    assert not db.rows[KeeperLimit].setup_state
    assert asyncio.run(chat.handle_keeper_text(db, user, "50k cà phê")) is None
    assert asyncio.run(chat.setup_invite(db, user)) is None


def test_no_offer_during_onboarding_or_with_the_flag_off(flag_on, monkeypatch):
    assert asyncio.run(chat.setup_invite(FakeDb(), make_user(is_onboarded=False))) is None
    monkeypatch.setattr(chat, "get_settings", lambda: SimpleNamespace(keeper_loop_enabled=False))
    assert asyncio.run(chat.setup_invite(FakeDb(), make_user())) is None


def test_chat_uses_the_users_own_day(monkeypatch):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 2, 20, 0, tzinfo=ZoneInfo("UTC")).astimezone(tz)

    monkeypatch.setattr(chat, "datetime", Clock)
    assert chat._today(make_user(timezone="UTC")) == date(2026, 12, 2)
    assert chat._today(make_user()) == date(2026, 12, 3)


def test_scheduled_messages_go_to_telegram_only(monkeypatch):
    sent = []

    def target(channel, target_id):
        async def send_message(to, _text, reply_markup=None):
            sent.append((channel, to))
            return {"ok": True}

        return SimpleNamespace(
            channel=channel, target_id=target_id, notifier=SimpleNamespace(send_message=send_message)
        )

    telegram, zalo = target("telegram", "42"), target("zalo", "z1")
    monkeypatch.setattr(ladder, "resolve_targets", lambda _u: [zalo, telegram])
    assert asyncio.run(ladder.send_keeper(make_user(), "hi")) is True
    monkeypatch.setattr(ladder, "resolve_targets", lambda _u: [zalo])
    assert asyncio.run(ladder.send_keeper(make_user(), "hi")) is False
    assert sent == [("telegram", 42)]


def test_losing_a_concurrent_insert_returns_the_winners_row():
    winner = SimpleNamespace(user_id="u1")

    class Db:
        rows = [None, winner]

        async def get(self, _model, _key):
            return self.rows.pop(0)

        def add(self, _row):
            pass

        @contextlib.asynccontextmanager
        async def begin_nested(self):
            yield
            raise IntegrityError("insert", {}, Exception("duplicate key"))

    assert asyncio.run(get_or_create(Db(), KeeperStreak, "u1")) == (winner, False)


def test_a_missed_day_ends_the_shown_streak():
    streak = SimpleNamespace(current=5, last_kept_date=date(2026, 12, 1))
    assert current_streak(streak, date(2026, 12, 1)) == 5
    assert current_streak(streak, date(2026, 12, 2)) == 5  # today can still be kept
    assert current_streak(streak, date(2026, 12, 3)) == 0
    assert current_streak(None, date(2026, 12, 3)) == 0


def test_no_spend_on_a_milestone_day_carries_the_praise(monkeypatch):
    async def close(milestone, *_a, **_k):
        return CloseResult("kept", streak=7, longest=7, milestone=milestone)

    praise = [t.replace("{salutation}", "anh") for t in load_copy()["milestone_7"]]
    for milestone, expected in ((7, True), (None, False)):
        monkeypatch.setattr(chat, "close_day", lambda *a, m=milestone, **k: close(m))
        text = asyncio.run(chat.no_spend_for_user(FakeDb(), make_user()))
        assert any(p in text for p in praise) is expected


def test_opting_out_in_chat_is_recorded(flag_on, monkeypatch):
    events = []

    async def track(event, **kwargs):
        events.append((event, kwargs["properties"]))

    monkeypatch.setattr(ladder.analytics, "atrack", track)
    db = FakeDb(limit=SimpleNamespace(setup_state=None, reminders_enabled=True))
    assert asyncio.run(chat.handle_keeper_text(db, make_user(), "tắt nhắc"))
    assert db.rows[KeeperLimit].reminders_enabled is False
    assert events == [("reminders_disabled", {"reason": "user_request"})]
