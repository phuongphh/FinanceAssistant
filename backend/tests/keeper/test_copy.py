import re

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
