import importlib.util
from pathlib import Path
import re
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "host_audit", ROOT / "ops/fleet/host_audit.py"
)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


@pytest.mark.parametrize("name", audit.CHECKS)
def test_every_check_is_valid_shell_and_changes_nothing(name):
    script = audit.CHECKS[name]
    assert subprocess.run(["bash", "-n", "-c", script]).returncode == 0
    assert not re.search(
        r"docker (rm|run|start|stop|restart|kill)|\\brm\\b|-delete|systemctl|[^2]>[^=& ]",
        script,
    )


def test_only_the_key_holder_can_read_the_report(tmp_path, monkeypatch):
    key, cert = tmp_path / "key.pem", tmp_path / "cert.pem"
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-subj",
            "/CN=test",
            "-keyout",
            str(key),
            "-out",
            str(cert),
        ],
        check=True,
        capture_output=True,
    )
    monkeypatch.setattr(audit, "RECIPIENT", cert.read_text())
    sealed = audit.encrypt("private finding")
    assert "BEGIN CMS" in sealed and "private finding" not in sealed
    opened = subprocess.run(
        ["openssl", "cms", "-decrypt", "-inform", "PEM", "-inkey", str(key)],
        input=sealed.encode(),
        capture_output=True,
        check=True,
    )
    assert opened.stdout == b"private finding"


def test_a_failure_prints_no_report_text(monkeypatch, capsys):
    def fail():
        raise RuntimeError("private finding")

    monkeypatch.setattr(audit.os, "getuid", lambda: 0)
    monkeypatch.setattr(audit, "collect", fail)
    with pytest.raises(SystemExit):
        audit.main()
    assert "private finding" not in capsys.readouterr().out
