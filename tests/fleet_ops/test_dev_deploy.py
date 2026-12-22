"""ops/fleet/deploy.py on real Git repositories and a scripted Mac (launchd, Docker, HTTP)."""

import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("finance_dev_deploy", ROOT / "ops/fleet/deploy.py")
deploy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(deploy)

BOT = 8479144536
TOKEN = "8479144536:synthetic-token"
PUBLIC = "https://dev-example.trycloudflare.com"


def sh(cwd, *argv):
    return subprocess.run(argv, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def migration(revision, down):
    return f'"""m"""\nrevision = "{revision}"\ndown_revision = {down!r}\n\n\ndef upgrade():\n    pass\n'


class FakeMac(deploy.Host):
    """Real git and tar; launchd, Docker, pip, alembic and HTTP are scripted."""

    def __init__(self, runtime):
        super().__init__()
        self.runtime = Path(runtime)
        self.loaded = None          # commit the "process" loaded when it last started
        self.down = set()           # launchd labels / containers that are not running
        self.database = ["r1"]      # alembic_version rows; None = unreadable
        self.bot = BOT
        self.webhook = PUBLIC + deploy.WEBHOOK_PATH
        self.menu = PUBLIC + "/miniapp/wealth?b=abc"
        self.commands = []
        self.http_calls = []
        self.clock = 1_800_000_000.0
        self.fail = set()
        self.upgrade_to = None

    def which(self, name):
        return "/usr/bin/" + name

    def uid(self):
        return 501

    def now(self):
        return self.clock

    def sleep(self, seconds):
        self.clock += seconds

    def start_process(self):
        self.loaded = sh(self.runtime, "git", "rev-parse", "HEAD")

    def run(self, argv, *, cwd=None, timeout=120):
        argv = [str(a) for a in argv]
        done = lambda out="", code=0: subprocess.CompletedProcess(argv, code, out, "boom" if code else "")  # noqa: E731
        if argv[0] in ("git", "tar"):
            return super().run(argv, cwd=cwd, timeout=timeout)
        self.commands.append(argv)
        if argv[:2] == ["launchctl", "print"]:
            label = argv[2].split("/")[-1]
            return done("" if label in self.down else "\tstate = running\n\tpid = 1\n", 0)
        if argv[:2] == ["launchctl", "kickstart"]:
            label = argv[-1].split("/")[-1]
            if "kickstart" in self.fail:
                return done("", 1)
            self.down.discard(label)
            if label.endswith("backend"):
                self.start_process()
            return done()
        if argv[:2] == ["docker", "inspect"]:
            return done("starting\n" if argv[-1] in self.down else "healthy\n")
        if argv[:2] == ["docker", "exec"] and "psql" in argv:
            return done("", 1) if self.database is None else done("\n".join(self.database) + "\n")
        if "pip" in argv:
            return done("", 1 if "pip" in self.fail else 0)
        if "alembic" in argv:
            if "alembic" in self.fail:
                return done("", 1)
            self.database = list(self.upgrade_to)
            return done()
        return done("", 1)

    def dump(self, argv, destination, *, timeout=600):
        self.commands.append([str(a) for a in argv])
        Path(destination).write_bytes(b"PGDMP synthetic")
        return 0

    def http(self, url, timeout=10):
        self.http_calls.append(url)
        ok = lambda value: (200, json.dumps(value).encode())  # noqa: E731
        if "api.telegram.org" in url:
            if TOKEN not in url:
                return 401, b"{}"
            method = url.rsplit("/", 1)[-1]
            result = {"getMe": {"id": self.bot, "username": "be_tien_test_bot"},
                      "getWebhookInfo": {"url": self.webhook, "pending_update_count": 0},
                      "getChatMenuButton": {"type": "web_app", "text": "x", "web_app": {"url": self.menu}}}[method]
            return ok({"ok": True, "result": result})
        if self.loaded is None or "com.financeassistant.backend" in self.down:
            return None, b""
        if url.endswith("/health"):
            return ok({"data": {"status": "healthy"}, "error": None})
        if url.endswith("/miniapp/api/version"):
            return ok({"data": {"git_sha": self.loaded[:7], "static_version": "x"}, "error": None})
        return 404, b""


class DevDeployTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name).resolve()
        self.origin = root / "origin"
        self.origin.mkdir()
        sh(self.origin, "git", "init", "-q", "-b", "main")
        sh(self.origin, "git", "config", "user.email", "t@example.com")
        sh(self.origin, "git", "config", "user.name", "t")
        self.first = self.commit({"alembic/versions/a.py": migration("r1", None),
                                  "backend/requirements.txt": "fastapi==1\n", "backend/main.py": "one\n"})
        # The Dev runtime: its own clone, on a named branch like the hand-run one, with loose files.
        self.runtime = root / "FinanceAssistant"
        sh(root, "git", "clone", "-q", str(self.origin), str(self.runtime))
        sh(self.runtime, "git", "checkout", "-q", "-b", "deploy/1068")
        (self.runtime / ".env").write_text(
            f"ENVIRONMENT=development\nDATABASE_URL=postgresql+asyncpg://u:p@localhost:5433/finance_db\n"
            f"TELEGRAM_BOT_TOKEN={TOKEN}\nMINIAPP_BASE_URL={PUBLIC}\n")
        (self.runtime / ".git/info/exclude").write_text(".env\nvenv/\n.venv/\n")
        for name in ("venv", ".venv"):
            (self.runtime / name / "bin").mkdir(parents=True)
            (self.runtime / name / "bin/python").write_text("")
        (self.runtime / "notes.txt").write_text("untracked, harmless\n")
        # The controller checkout Fleet reads commits from.
        self.source = root / "controller"
        sh(root, "git", "clone", "-q", str(self.origin), str(self.source))
        self.home = root / "home"
        self.home.mkdir()
        (self.home / "dev.json").write_text(json.dumps({"runtime": str(self.runtime), "bot_id": BOT}))
        self.host = FakeMac(self.runtime)
        self.host.start_process()

    def commit(self, files, message="c"):
        for name, text in files.items():
            path = self.origin / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        sh(self.origin, "git", "add", "-A")
        sh(self.origin, "git", "commit", "-q", "-m", message)
        return sh(self.origin, "git", "rev-parse", "HEAD")

    def publish(self, files, branch="main"):
        """A new commit on the origin that only the controller checkout has fetched."""
        if branch != "main":
            sh(self.origin, "git", "checkout", "-q", "-b", branch)
        sha = self.commit(files)
        if branch != "main":
            sh(self.origin, "git", "checkout", "-q", "main")
        sh(self.source, "git", "fetch", "-q", "origin")
        return sha

    def call(self, *argv):
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = deploy.main([*argv, "--source", str(self.source), "--home", str(self.home)], host=self.host)
        return code, json.loads(out.getvalue())

    def test_plan_measures_the_hand_run_baseline(self):
        code, report = self.call("plan", self.first)
        self.assertEqual((code, report["ok"]), (0, True), report)
        self.assertEqual(report["running"], self.first)
        self.assertTrue(report["already_there"])
        self.assertEqual(report["migrations_to_apply"], [])
        self.assertNotIn(TOKEN, json.dumps(report))

    def test_apply_pins_a_commit_only_the_controller_has(self):
        self.host.upgrade_to = ["r2"]
        second = self.publish({"alembic/versions/b.py": migration("r2", "r1"),
                               "backend/requirements.txt": "fastapi==2\n", "backend/main.py": "two\n"},
                              branch="delivery/dev-1")
        code, planned = self.call("plan", second)
        self.assertEqual(code, 0, planned)
        self.assertEqual(planned["running"], self.first)
        self.assertEqual(planned["migrations_to_apply"], ["r2"])
        self.assertTrue(planned["requirements_changed"])
        code, log = self.call("apply", second)
        self.assertEqual((code, log["ok"]), (0, True), log)
        self.assertEqual(sh(self.runtime, "git", "rev-parse", "HEAD"), second)
        self.assertEqual(sh(self.runtime, "git", "rev-parse", "--abbrev-ref", "HEAD"), "HEAD")  # detached
        self.assertTrue(Path(log["backup"]).is_file())
        ran = [" ".join(c) for c in self.host.commands]
        order = [next(i for i, c in enumerate(ran) if word in c) for word in ("pg_dump", " pip ", "alembic upgrade", "kickstart")]
        self.assertEqual(order, sorted(order))
        self.assertEqual(sum(" pip " in c for c in ran), 2)  # venv and .venv
        self.assertTrue((self.runtime / "notes.txt").exists())
        code, checked = self.call("verify", second)
        self.assertEqual(code, 0, checked)
        self.assertEqual(set(checked["checks"]), {"artifact", "local_health", "services", "database", "isolation",
                                                  "public_health", "webhook", "menu"})
        self.assertEqual(json.loads((self.home / "deployments.jsonl").read_text().splitlines()[-1])["target"], second)

    def test_apply_turns_on_the_declared_feature_flags_before_the_restart(self):
        env = self.runtime / ".env"
        env.write_text(env.read_text() + "OLD_ENABLED=true\nKEPT='a = b'\n")
        env.chmod(0o600)
        before = env.read_text()
        second = self.publish({deploy.DEV_FLAGS: "# why\nNEW_ENABLED=true\nOLD_ENABLED=false\nOFF_ENABLED=false\n"})
        _, planned = self.call("plan", second)
        self.assertEqual(planned["flags_to_set"], {"NEW_ENABLED": "true", "OLD_ENABLED": "false"})
        self.assertEqual(env.read_text(), before)
        seen = []
        start = self.host.start_process
        self.host.start_process = lambda: (seen.append(env.read_text()), start())
        code, log = self.call("apply", second)
        self.assertEqual(code, 0, log)
        self.assertEqual(log["flags_set"], planned["flags_to_set"])
        self.assertEqual(seen, [before.replace("OLD_ENABLED=true\n", "") + "NEW_ENABLED=true\nOLD_ENABLED=false\n"])
        self.assertEqual(env.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.call("plan", second)[1]["flags_to_set"], {})

    def test_flag_file_cannot_change_anything_but_flags(self):
        before = (self.runtime / ".env").read_text()
        second = self.publish({deploy.DEV_FLAGS: "TELEGRAM_BOT_TOKEN=other\n"})
        code, log = self.call("apply", second)
        self.assertEqual(code, 1)
        self.assertIn("NAME_ENABLED", log["refused"])
        self.assertNotIn("other", json.dumps(log))
        self.assertEqual((self.runtime / ".env").read_text(), before)
        self.assertEqual(sh(self.runtime, "git", "rev-parse", "HEAD"), self.first)

    def test_code_only_change_skips_backup_pip_and_alembic(self):
        second = self.publish({"backend/main.py": "two\n"})
        code, log = self.call("apply", second)
        self.assertEqual(code, 0, log)
        ran = " ".join(" ".join(c) for c in self.host.commands)
        self.assertNotIn("pg_dump", ran)
        self.assertNotIn("pip", ran)
        self.assertNotIn("alembic upgrade", ran)

    def test_checkout_without_restart_is_not_deployed(self):
        second = self.publish({"backend/main.py": "two\n"})
        sh(self.runtime, "git", "fetch", "-q", "origin")
        sh(self.runtime, "git", "checkout", "-q", "--detach", second)
        code, checked = self.call("verify", second)
        self.assertEqual(code, 1)
        self.assertFalse(checked["checks"]["artifact"])
        self.assertEqual(checked["running"], self.first)
        _, planned = self.call("plan", second)
        self.assertEqual(planned["running"], self.first)

    def test_edited_tracked_file_blocks(self):
        (self.runtime / "backend/main.py").write_text("hot fix\n")
        code, planned = self.call("plan", self.first)
        self.assertEqual(code, 1)
        self.assertIn("backend/main.py", planned["blockers"][0])
        self.assertEqual(planned["running"], self.first)
        _, checked = self.call("verify", self.first)
        self.assertFalse(checked["checks"]["artifact"])

    def test_untracked_file_in_the_way_blocks_before_anything_moves(self):
        (self.runtime / "backend/new.py").write_text("local\n")
        second = self.publish({"backend/new.py": "from the commit\n"})
        code, log = self.call("apply", second)
        self.assertEqual(code, 1)
        self.assertIn("backend/new.py", log["refused"])
        self.assertEqual(sh(self.runtime, "git", "rev-parse", "HEAD"), self.first)
        self.assertEqual(self.host.commands and [c for c in self.host.commands if "kickstart" in c], [])

    def test_other_bot_is_refused(self):
        self.host.bot = 1
        second = self.publish({"backend/main.py": "two\n"})
        code, log = self.call("apply", second)
        self.assertEqual(code, 1)
        self.assertIn("test bot", log["refused"])
        self.assertEqual(sh(self.runtime, "git", "rev-parse", "HEAD"), self.first)

    def test_unconfirmed_bot_blocks_before_anything_moves(self):
        real = self.host.http
        self.host.http = lambda url, timeout=10: (None, b"") if "getMe" in url else real(url, timeout)
        second = self.publish({"backend/main.py": "two\n"})
        code, log = self.call("apply", second)
        self.assertEqual(code, 1)
        self.assertIn("could not confirm", log["refused"])
        self.assertEqual(sh(self.runtime, "git", "rev-parse", "HEAD"), self.first)
        self.assertEqual([c for c in self.host.commands if "kickstart" in c], [])

    def test_failed_pip_is_retried_on_the_next_apply(self):
        second = self.publish({"backend/requirements.txt": "fastapi==2\n"})
        self.host.fail.add("pip")
        code, log = self.call("apply", second)
        self.assertEqual(code, 1)
        self.assertIn("pip install failed", log["problems"][0])
        self.assertEqual(sh(self.runtime, "git", "rev-parse", "HEAD"), second)  # already pinned
        self.host.fail.clear()
        self.host.commands.clear()
        code, planned = self.call("plan", second)
        self.assertTrue(planned["requirements_changed"])
        code, log = self.call("apply", second)
        self.assertEqual((code, log["ok"]), (0, True), log)
        self.assertEqual(sum(" pip " in " ".join(c) for c in self.host.commands), 2)
        self.assertFalse(self.call("plan", second)[1]["requirements_changed"])

    def test_backup_uses_the_same_docker_endpoint(self):
        import os
        from unittest.mock import patch
        with patch.dict(os.environ, {"DOCKER_HOST": "unix:///dev.sock", "DOCKER_CONTEXT": "dev"}):
            env = deploy.Host().environment()
        self.assertEqual((env["DOCKER_HOST"], env["DOCKER_CONTEXT"]), ("unix:///dev.sock", "dev"))
        import inspect
        self.assertIn("self.environment()", inspect.getsource(deploy.Host.dump))

    def test_two_migration_heads_block(self):
        second = self.publish({"alembic/versions/b.py": migration("r2", "r1"),
                               "alembic/versions/c.py": migration("r3", "r1")})
        code, planned = self.call("plan", second)
        self.assertEqual(code, 1)
        self.assertIn("2 migration heads", planned["blockers"][0])

    def test_merge_migration_with_tuple_and_annotations(self):
        text = ('from typing import Sequence, Union\nrevision: str = "r4"\n'
                'down_revision: Union[str, Sequence[str], None] = (\n    "r2",\n    "r3",\n)\n')
        self.host.upgrade_to = ["r4"]
        second = self.publish({"alembic/versions/b.py": migration("r2", "r1"),
                               "alembic/versions/c.py": migration("r3", "r1"), "alembic/versions/d.py": text})
        code, planned = self.call("plan", second)
        self.assertEqual(code, 0, planned)
        self.assertEqual(planned["migrations_to_apply"], ["r2", "r3", "r4"])

    def test_unreadable_database_blocks(self):
        self.host.database = None
        code, planned = self.call("plan", self.first)
        self.assertEqual(code, 1)
        self.assertIn("cannot be read", planned["blockers"][0])

    def test_rollback_is_code_only_and_then_verifies(self):
        self.host.upgrade_to = ["r2"]
        second = self.publish({"alembic/versions/b.py": migration("r2", "r1"), "backend/main.py": "two\n"})
        self.assertEqual(self.call("apply", second)[0], 0)
        code, refused = self.call("apply", self.first)
        self.assertEqual(code, 1)
        self.assertIn("use `rollback`", refused["refused"])
        self.host.commands.clear()
        code, log = self.call("rollback", self.first)
        self.assertEqual((code, log["ok"]), (0, True), log)
        self.assertEqual(self.host.database, ["r2"])
        self.assertNotIn("alembic upgrade", " ".join(" ".join(c) for c in self.host.commands))
        self.assertEqual(self.call("verify", self.first)[0], 0)

    def test_failed_migration_is_reported_with_the_way_back(self):
        self.host.fail.add("alembic")
        second = self.publish({"alembic/versions/b.py": migration("r2", "r1")})
        code, log = self.call("apply", second)
        self.assertEqual(code, 1)
        self.assertIn("alembic upgrade failed", log["problems"][0])
        self.assertEqual(log["to_go_back"], f"rollback {self.first}")
        self.assertEqual([c for c in self.host.commands if "kickstart" in c], [])

    def test_verify_names_what_is_wrong(self):
        self.host.webhook = "https://old.trycloudflare.com" + deploy.WEBHOOK_PATH
        self.host.menu = "https://old.trycloudflare.com/miniapp/wealth"
        self.host.down.add("finance-redis")
        code, checked = self.call("verify", self.first)
        self.assertEqual(code, 1)
        failed = {k for k, v in checked["checks"].items() if not v}
        self.assertEqual(failed, {"webhook", "menu", "services"})
        self.assertIn("finance-redis", " ".join(checked["problems"]))

    def test_resume_starts_only_what_is_down(self):
        code, report = self.call("resume")
        self.assertEqual((code, report["resumed"]), (0, False), report)
        self.host.down.update({"com.financeassistant.backend", "com.financeassistant.scheduler"})
        code, report = self.call("resume")
        self.assertEqual((code, report["resumed"]), (0, True), report)
        starts = [c for c in self.host.commands if "kickstart" in c]
        self.assertEqual(len(starts), 2)
        self.assertTrue(all("-k" not in c for c in starts))

    def test_missing_settings_and_short_sha_are_refused(self):
        (self.home / "dev.json").unlink()
        code, report = self.call("plan", self.first)
        self.assertEqual(code, 1)
        self.assertIn("dev.json", report["refused"])
        code, report = self.call("plan", self.first[:12])
        self.assertIn("40-character", report["refused"])

    def test_token_never_leaves(self):
        second = self.publish({"backend/main.py": "two\n"})
        outputs = [self.call("plan", second)[1], self.call("apply", second)[1], self.call("verify", second)[1]]
        text = json.dumps(outputs) + (self.home / "deployments.jsonl").read_text()
        self.assertNotIn("synthetic-token", text)

    def test_runs_on_python_3_9_syntax(self):
        import ast
        ast.parse((ROOT / "ops/fleet/deploy.py").read_text(), feature_version=(3, 9))


if __name__ == "__main__":
    unittest.main()
