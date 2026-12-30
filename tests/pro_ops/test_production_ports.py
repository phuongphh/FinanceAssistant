from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def test_production_data_stores_listen_on_the_server_only():
    """Redis has no password, and Docker-published ports bypass ufw."""
    compose = yaml.safe_load(
        (ROOT / "deploy/production/docker-compose.yml").read_text(encoding="utf-8")
    )
    for name in ("postgres", "redis"):
        for port in compose["services"][name].get("ports", []):
            assert str(port).startswith("127.0.0.1:"), f"{name} publishes {port}"
