from decimal import Decimal

import pytest

from backend.services.keeper.amounts import parse_vn_amount


@pytest.mark.parametrize(
    "text,expected",
    [
        ("15 triệu", Decimal(15_000_000)),
        ("2tr", Decimal(2_000_000)),
        ("khoảng 4 củ", Decimal(4_000_000)),
        ("không có", Decimal(0)),
        ("1tr5", Decimal(1_500_000)),
        ("500k", Decimal(500_000)),
        ("1.500.000", Decimal(1_500_000)),
    ],
)
def test_parse_ok(text, expected):
    assert parse_vn_amount(text) == expected


@pytest.mark.parametrize("text", ["", "asdf qwer", "xin chào"])
def test_parse_gibberish(text):
    assert parse_vn_amount(text) is None
