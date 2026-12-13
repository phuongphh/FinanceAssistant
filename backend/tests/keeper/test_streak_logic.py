from datetime import date
from decimal import Decimal

from backend.services.keeper.streak import decide_status, is_sensitive, next_streak


def test_status_rules():
    assert decide_status(Decimal(100), Decimal(100), False) == "kept"
    assert decide_status(Decimal(101), Decimal(100), False) == "broken"
    assert decide_status(Decimal(500), Decimal(100), True) == "kept"


def test_sensitive():
    assert is_sensitive("health")
    assert is_sensitive("Education")
    assert not is_sensitive("food")
    assert not is_sensitive(None)


def test_streak_counts_only_consecutive_days():
    assert next_streak(0, None, date(2026, 12, 10)) == 1
    assert next_streak(2, date(2026, 12, 9), date(2026, 12, 10)) == 3
    # 8th and 9th kept, 10th never closed, 11th kept: not a 3-day milestone.
    assert next_streak(2, date(2026, 12, 9), date(2026, 12, 11)) == 1
    assert next_streak(5, date(2026, 11, 30), date(2026, 12, 1)) == 6
    assert next_streak(5, None, date(2026, 12, 1)) == 1
