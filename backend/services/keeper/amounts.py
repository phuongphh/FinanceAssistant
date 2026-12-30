"""Parse Vietnamese free-text money amounts for the keeper loop."""
from __future__ import annotations

import re
import unicodedata
from decimal import Decimal

_ZERO_WORDS = {"khong co", "khong", "0", "chua co", "ko co", "k co", "khong co gi"}
_FILLER = ("khoang", "tam", "gan", "chung", "hon", "tren", "duoi", "vnd", "dong", "d")

# unit -> multiplier; fraction digit after the unit means tenths of the unit.
_UNITS = {
    "ty": Decimal(1_000_000_000),
    "trieu": Decimal(1_000_000),
    "tr": Decimal(1_000_000),
    "cu": Decimal(1_000_000),
    "m": Decimal(1_000_000),
    "nghin": Decimal(1_000),
    "ngan": Decimal(1_000),
    "k": Decimal(1_000),
}

_RE = re.compile(r"^(\d+(?:[.,]\d+)*)\s*([a-z]+)?\s*(\d+)?$")


def _norm(text: str) -> str:
    t = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", t).strip()


def parse_vn_amount(text: str) -> Decimal | None:
    if not text or not text.strip():
        return None
    t = _norm(text)
    if t in _ZERO_WORDS:
        return Decimal(0)
    for word in _FILLER:
        t = re.sub(rf"^{word}\b\s*", "", t)
        t = re.sub(rf"\s*\b{word}$", "", t) if word in ("vnd", "dong", "d") else t
    t = t.strip()
    m = _RE.match(t)
    if not m:
        return None
    num, unit, frac = m.group(1), m.group(2), m.group(3)
    if unit is None:
        if frac is not None:
            return None
        # plain number: dotted/comma groups of 3 are thousands separators
        if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", num):
            return Decimal(re.sub(r"[.,]", "", num))
        if re.fullmatch(r"\d+", num):
            return Decimal(num)
        return None
    mult = _UNITS.get(unit)
    if mult is None:
        return None
    if frac is not None:
        if not re.fullmatch(r"\d+", num):
            return None
        base = Decimal(f"{num}.{frac}")
    else:
        base = Decimal(num.replace(",", ".")) if re.fullmatch(
            r"\d+[.,]\d{1,2}", num
        ) else Decimal(re.sub(r"[.,]", "", num))
    return base * mult
