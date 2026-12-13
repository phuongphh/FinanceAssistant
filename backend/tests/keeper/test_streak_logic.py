from decimal import Decimal

from backend.services.keeper.streak import decide_status, is_sensitive


def test_status_rules():
    assert decide_status(Decimal(100), Decimal(100), False) == "kept"
    assert decide_status(Decimal(101), Decimal(100), False) == "broken"
    assert decide_status(Decimal(500), Decimal(100), True) == "kept"


def test_sensitive():
    assert is_sensitive("health")
    assert is_sensitive("Education")
    assert not is_sensitive("food")
    assert not is_sensitive(None)
