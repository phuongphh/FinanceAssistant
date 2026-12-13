"""Keeper loop copy loader (V5 voice). Pure formatting."""

from __future__ import annotations

import random
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

import yaml

from backend.bot.formatters.money import format_money_short

_PATH = Path(__file__).resolve().parents[3] / "content" / "keeper_loop.yaml"


@lru_cache(maxsize=1)
def load_copy() -> dict:
    with _PATH.open("r", encoding="utf-8") as fh:
        return dict(yaml.safe_load(fh) or {})


def all_templates() -> list[tuple[str, str]]:
    """Flatten every variant to (key, template)."""
    out: list[tuple[str, str]] = []
    for key, val in load_copy().items():
        if isinstance(val, dict):
            for sub, items in val.items():
                out.extend((f"{key}.{sub}", t) for t in items)
        else:
            out.extend((key, t) for t in val)
    return out


def render(
    key: str,
    *,
    tone: str | None = None,
    salutation: str = "bạn",
    **ctx: object,
) -> str | None:
    node = load_copy().get(key)
    if node is None:
        return None
    if isinstance(node, dict):
        node = node.get(tone or "default") or node.get("default")
        if node is None:
            return None
    template = random.choice(node)
    fmt = {
        k: (
            format_money_short(v)
            if k in _MONEY_KEYS and isinstance(v, (int, float, Decimal)) and not isinstance(v, bool)
            else v
        )
        for k, v in ctx.items()
    }
    return template.format(salutation=salutation, **fmt)


_MONEY_KEYS = {"allowance", "left", "over", "remaining", "amount"}
