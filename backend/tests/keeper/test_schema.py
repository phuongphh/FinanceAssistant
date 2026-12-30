import pytest

from backend.models.keeper import (
    KeeperDay,
    KeeperLimit,
    KeeperReminderLog,
    KeeperStreak,
)


@pytest.mark.parametrize(
    "model", [KeeperLimit, KeeperStreak, KeeperDay, KeeperReminderLog]
)
def test_user_id_not_null(model):
    col = model.__table__.c.user_id
    assert col.nullable is False
    assert col.index or col.primary_key


def test_flag_default_false():
    from backend.config import Settings

    assert Settings.model_fields["keeper_loop_enabled"].default is False
