from datetime import date
from decimal import Decimal

import pytest

from backend.services.keeper.allowance import compute_allowance

D = Decimal


@pytest.mark.parametrize(
    "income,savings,fixed,spent,today,expected",
    [
        # start of 30-day month: 30M-5M-10M=15M /30 = 500k
        (D(30_000_000), D(5_000_000), D(10_000_000), D(0), date(2026, 4, 1), D(500_000)),
        # mid month (31 days, day 16 -> 16 days left): 10M/16=625k
        (D(30_000_000), D(5_000_000), D(10_000_000), D(5_000_000), date(2026, 5, 16), D(625_000)),
        # last day 31-day month
        (D(20_000_000), D(0), D(0), D(19_000_000), date(2026, 5, 31), D(1_000_000)),
        # overspent
        (D(10_000_000), D(0), D(0), D(12_000_000), date(2026, 5, 10), D(0)),
        # Feb 28 days
        (D(28_000_000), D(0), D(0), D(0), date(2026, 2, 1), D(1_000_000)),
        # Feb 29 (leap)
        (D(29_000_000), D(0), D(0), D(0), date(2028, 2, 1), D(1_000_000)),
        # 30-day month
        (D(30_000_000), D(0), D(0), D(0), date(2026, 6, 1), D(1_000_000)),
        # floor to thousand
        (D(10_000_000), D(0), D(0), D(0), date(2026, 5, 1), D(322_000)),
    ],
)
def test_compute_allowance(income, savings, fixed, spent, today, expected):
    assert compute_allowance(income, savings, fixed, spent, today) == expected
