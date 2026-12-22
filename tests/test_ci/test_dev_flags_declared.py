"""Every feature flag has a decision for Dev in backend/config/dev-flags.env.

The keeper loop (#1083) reached Dev complete but with its flag off, so the owner's
acceptance found none of it. A new flag now cannot merge without saying whether Dev turns it on.
"""
from pathlib import Path

from backend.config import Settings

DECLARED = Path(__file__).resolve().parents[2] / "backend" / "config" / "dev-flags.env"


def _declared() -> dict[str, str]:
    lines = [line.strip() for line in DECLARED.read_text(encoding="utf-8").splitlines()]
    pairs = [line.split("=", 1) for line in lines if line and not line.startswith("#")]
    assert len({key for key, _ in pairs}) == len(pairs), "a flag is declared twice"
    return dict(pairs)


def test_every_feature_flag_is_declared_for_dev():
    flags = {
        name.upper()
        for name, field in Settings.model_fields.items()
        if name.endswith("_enabled") and field.annotation is bool
    }
    declared = _declared()
    assert flags == set(declared), (
        "backend/config/dev-flags.env must list exactly the *_enabled settings. "
        f"Missing: {sorted(flags - set(declared))}; unknown: {sorted(set(declared) - flags)}"
    )
    assert set(declared.values()) <= {"true", "false"}
