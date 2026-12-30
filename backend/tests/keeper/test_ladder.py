from datetime import date, datetime

from backend.services.keeper.ladder import LOCAL_TZ, LadderState, next_ladder_step

BASE = date(2026, 12, 1)


def at(day_offset: int, hh: int, mm: int = 0) -> datetime:
    d = date.fromordinal(BASE.toordinal() + day_offset)
    return datetime(d.year, d.month, d.day, hh, mm, tzinfo=LOCAL_TZ)


def st(**kw):
    kw.setdefault("last_activity_date", BASE)
    return LadderState(**kw)


def test_step1_in_slot():
    assert next_ladder_step(st(), at(1, 20, 5)) == 1


def test_not_late():
    assert next_ladder_step(st(), at(1, 21, 10)) is None


def test_step2_same_day():
    assert next_ladder_step(st(ladder_step=1, sent_today=1), at(1, 21, 35)) == 2


def test_step3_day2():
    assert next_ladder_step(st(ladder_step=2), at(2, 20, 0)) == 3


def test_step4_and_gentle_skip():
    assert next_ladder_step(st(ladder_step=3), at(4, 20, 0)) == 4
    assert next_ladder_step(st(ladder_step=3, tone="gentle"), at(4, 20, 0)) is None


def test_step5_day7():
    assert next_ladder_step(st(ladder_step=4), at(7, 20, 0)) == 5


def test_stopped_silent():
    assert next_ladder_step(st(stopped=True, ladder_step=5), at(8, 7, 30)) is None
    assert next_ladder_step(st(stopped=True), at(1, 20, 0)) is None


def test_max_two_per_day_and_disabled():
    assert next_ladder_step(st(sent_today=2), at(1, 20, 0)) is None
    assert next_ladder_step(st(reminders_enabled=False), at(1, 20, 0)) is None


def test_reminder_text_comes_from_the_copy_file_with_salutation():
    from backend.services.keeper.copy import load_copy
    from backend.services.keeper.ladder import ladder_message, no_spend_keyboard

    copy = load_copy()
    for step in range(1, 6):
        for tone, branch in (("strict", "default"), ("gentle", "gentle")):
            text = ladder_message(step, tone, "chị")
            variants = [t.format(salutation="chị") for t in copy[f"ladder_{step}"][branch]]
            assert text in variants, (step, tone, text)
    keyboard = no_spend_keyboard()
    button = keyboard["inline_keyboard"][0][0]
    assert button["text"] in copy["no_spend_button"]
    assert button["callback_data"] == "keeper:no_spend"


def test_ladder_module_holds_no_user_facing_text():
    import inspect

    from backend.services.keeper import ladder

    assert inspect.getsource(ladder).isascii()
