import re
import string
from decimal import Decimal

from backend.services.keeper.copy import all_templates, load_copy, render

_BANNED = ("ngu", "lười", "kém", "thất bại", "đừng", "không nên", "lãng phí")
_FORBIDDEN = ("Decision Engine", "CFO", "GPS tài chính")


def test_min_variants():
    for key, val in load_copy().items():
        groups = val.values() if isinstance(val, dict) else [val]
        for g in groups:
            assert len(g) >= 3, key


def test_all_variants_lint():
    for key, t in all_templates():
        sentences = [s for s in re.split(r"[.!?]+\s*", t.strip()) if s]
        assert len(sentences) <= 2, (key, t)
        low = t.lower()
        for w in _BANNED:
            assert not re.search(rf"\b{w}\b", low), (key, w)
        for p in _FORBIDDEN:
            assert p not in t, (key, p)


def test_render_money():
    for _ in range(20):
        out = render("expense_ok", salutation="anh", remaining=45000)
        assert "45k" in out


def test_render_decimal_money():
    # The keeper services return Decimal; it must be formatted like any other amount.
    for _ in range(20):
        out = render("expense_ok", salutation="anh", remaining=Decimal("45000.00"))
        assert "45k" in out and "45000" not in out


def test_close_kept_always_says_amount_and_streak():
    for template in load_copy()["close_kept"]:
        fields = {name for _, name, _, _ in string.Formatter().parse(template) if name}
        assert {"left", "streak"} <= fields, template
    for _ in range(20):
        out = render("close_kept", salutation="chị", left=Decimal("120000"), streak=5)
        assert "120k" in out and "5 ngày" in out
