#!/usr/bin/env python3
"""Dev deploy for FinanceAssistant (Bé Tiền) on the Mac Mini, as one command.

Dev is the existing native runtime: one Git checkout with its virtualenvs and
`.env`, two launchd services (backend, scheduler), Postgres and Redis in Docker,
and a quick-tunnel supervisor that keeps MINIAPP_BASE_URL, the test bot's
webhook and the menu button pointing at the current public URL. This tool pins
that checkout to one exact commit and measures what the running process serves.

    python3 ops/fleet/deploy.py plan <sha> --source S --home H      # read-only
    python3 ops/fleet/deploy.py apply <sha> --source S --home H
    python3 ops/fleet/deploy.py verify <sha> --source S --home H    # read-only
    python3 ops/fleet/deploy.py rollback <sha> --source S --home H  # code only
    python3 ops/fleet/deploy.py resume --source S --home H          # after a reboot

S is a Git checkout that has the commit (only read). H is the private Dev home
outside Git: `dev.json` (where the runtime is and which bot it may use),
`backups/`, `deployments.jsonl`.

Every command prints one JSON object and exits non-zero when it did not reach
its goal. Output never contains a value from `.env`, except the on/off feature
flags the commit itself declares in `backend/config/dev-flags.env`.

Never: a moving branch (`pull`), `reset --hard`, deleting volumes, restoring an
older database over newer writes, or touching Production (the VPS).

Runs on the system Python of the Mac (3.9): standard library only, one file.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SHA = re.compile(r"[0-9a-f]{40}")
MIGRATIONS = "alembic/versions"
REQUIREMENTS = "backend/requirements.txt"
WEBHOOK_PATH = "/api/v1/telegram/webhook"
DEV_FLAGS = "backend/config/dev-flags.env"
FLAG = re.compile(r"[A-Z][A-Z0-9_]*_ENABLED")
REQUIRED_ENV = ("DATABASE_URL", "TELEGRAM_BOT_TOKEN", "MINIAPP_BASE_URL")
DEFAULTS = {
    "port": 8002,
    "services": ["com.financeassistant.backend", "com.financeassistant.scheduler"],
    "tunnel_service": "com.financeassistant.tunnel-dev",
    "containers": {"postgres": "finance-postgres", "redis": "finance-redis"},
}
START_SECONDS = 240
TOOL_DIRS = ("/opt/homebrew/bin", "/usr/local/bin", str(Path.home() / ".homebrew/bin"),
             "/Applications/Docker.app/Contents/Resources/bin")


class Refused(Exception):
    """Stopped before changing anything it could not undo."""


# ---------------------------------------------------------------- host access


class Host:
    """Everything that touches the machine, so tests can replace it."""

    def __init__(self):
        path = os.environ.get("PATH", "/usr/bin:/bin")
        self.path = os.pathsep.join([path, *TOOL_DIRS])

    def which(self, name):
        return shutil.which(name, path=self.path)

    def environment(self):
        """The same Docker endpoint for reading and for the backup: a dump from another daemon is no backup."""
        env = {k: os.environ[k] for k in ("HOME", "DOCKER_HOST", "DOCKER_CONTEXT", "LC_ALL") if k in os.environ}
        env["PATH"] = self.path
        return env

    def run(self, argv, *, cwd=None, timeout=120):
        try:
            return subprocess.run(argv, capture_output=True, text=True, timeout=timeout, env=self.environment(),
                                  cwd=str(cwd) if cwd else None)
        except FileNotFoundError:
            raise Refused(f"{argv[0]} is not installed") from None
        except subprocess.TimeoutExpired:
            raise Refused(f"{' '.join(str(a) for a in argv[:3])} did not finish in {timeout}s") from None

    def dump(self, argv, destination, *, timeout=600):
        with open(destination, "wb") as out:
            result = subprocess.run(argv, stdout=out, stderr=subprocess.PIPE, timeout=timeout,
                                    env=self.environment())
        return result.returncode

    def http(self, url, timeout=10):
        """(status, body). Never raises and never echoes the URL: a Telegram URL holds the token."""
        try:
            with urllib.request.urlopen(urllib.request.Request(url), timeout=timeout) as response:
                return response.status, response.read(65536)
        except urllib.error.HTTPError as error:
            return error.code, error.read(65536)
        except (urllib.error.URLError, OSError, ValueError):
            return None, b""

    def uid(self):
        return os.getuid()

    def sleep(self, seconds):
        time.sleep(seconds)

    def now(self):
        return time.time()


# ------------------------------------------------------------------ dev home


def settings(home):
    """`H/dev.json`: where Dev runs and which bot it may talk to. Host facts, no secrets."""
    path = Path(home) / "dev.json"
    try:
        given = json.loads(path.read_text())
    except OSError:
        raise Refused(f"{path} is missing: it names the Dev runtime checkout and the test bot "
                      '({"runtime": "/abs/path", "bot_id": 123}); see ops/fleet/README.md') from None
    except ValueError:
        raise Refused(f"{path} is not valid JSON") from None
    if not isinstance(given, dict):
        raise Refused(f"{path} must hold one JSON object")
    value = {**DEFAULTS, **given}
    runtime = value.get("runtime")
    if not isinstance(runtime, str) or not Path(runtime).is_absolute():
        raise Refused("dev.json needs `runtime`: the absolute path of the Dev checkout")
    if not isinstance(value.get("bot_id"), int) or isinstance(value["bot_id"], bool):
        raise Refused("dev.json needs `bot_id`: the numeric id of the Dev test bot, so Dev can never "
                      "be pointed at the Production bot")
    if not isinstance(value["port"], int) or not isinstance(value["services"], list) or not value["services"]:
        raise Refused("dev.json: `port` must be a number and `services` a list of launchd labels")
    value["runtime"] = Path(runtime)
    return value


def read_env(path):
    values = {}
    try:
        lines = Path(path).read_text().splitlines()
    except OSError:
        return values
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key.startswith("export "):
            key = key[len("export "):].strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        values[key] = value
    return values


def env_problems(cfg):
    """What is wrong with the runtime's `.env`; names only, never values."""
    path = cfg["runtime"] / ".env"
    if not path.is_file():
        return [f"{path} is missing"]
    values = read_env(path)
    problems = []
    missing = [k for k in REQUIRED_ENV if not values.get(k)]
    if missing:
        problems.append(".env lacks " + ", ".join(missing))
    if values.get("ENVIRONMENT", "development").lower() in ("production", "prod"):
        problems.append(".env says ENVIRONMENT is production; this tool only deploys Dev")
    return problems


def declared_flags(host, source, sha):
    """The feature flags the commit wants in Dev, from its DEV_FLAGS file; {} for a commit without one."""
    if not blob(host, source, sha, DEV_FLAGS):
        return {}
    flags = {}
    for line in git(host, source, "show", f"{sha}:{DEV_FLAGS}").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition("=")
        if not FLAG.fullmatch(key) or value not in ("true", "false"):
            # Only on/off feature flags: this file must never be a way to change a token or a URL.
            raise Refused(f"{DEV_FLAGS} may only hold NAME_ENABLED=true or =false lines; nothing was changed")
        flags[key] = value
    return flags


def flags_to_set(cfg, declared):
    """The declared flags Dev's `.env` does not have yet. An absent flag is off (its default)."""
    values = read_env(cfg["runtime"] / ".env")
    return {k: v for k, v in declared.items() if values.get(k, "false").lower() != v}


def set_flags(cfg, changes):
    """Write only these flags into `.env`; every other line stays byte for byte."""
    path = cfg["runtime"] / ".env"
    kept = [line for line in path.read_text().splitlines()
            if line.split("=", 1)[0].strip().replace("export ", "", 1).strip() not in changes]
    # Same directory, so the replace is atomic; the services never see half a file.
    handle, temp = tempfile.mkstemp(prefix=".env.", dir=str(path.parent))
    try:
        with os.fdopen(handle, "w") as out:
            out.write("\n".join([*kept, *(f"{k}={v}" for k, v in sorted(changes.items()))]) + "\n")
        shutil.copymode(path, temp)
        os.replace(temp, path)
    except OSError:
        with contextlib.suppress(OSError):
            os.unlink(temp)
        raise


# ------------------------------------------------------------------- reading


def git(host, checkout, *args, timeout=120):
    result = host.run(["git", "--no-optional-locks", "-C", str(checkout), *args], timeout=timeout)
    if result.returncode:
        raise Refused(f"git {' '.join(args[:2])}: {(result.stderr or '').strip()[:200]}")
    return result.stdout


def has_commit(host, checkout, sha):
    return host.run(["git", "-C", str(checkout), "cat-file", "-e", f"{sha}^{{commit}}"]).returncode == 0


def resolve(host, source, ref):
    if not SHA.fullmatch(ref or ""):
        raise Refused("give the full 40-character commit")
    if not has_commit(host, source, ref):
        raise Refused(f"commit {ref[:12]} is not in {source}; fetch it first")
    return ref


def served(host, cfg):
    """What the running backend says about itself: health and the short commit it loaded at start."""
    base = f"http://127.0.0.1:{cfg['port']}"
    status, _ = host.http(base + "/health")
    _, body = host.http(base + "/miniapp/api/version")
    try:
        short = str((json.loads(body).get("data") or {}).get("git_sha") or "") if body else ""
    except (ValueError, AttributeError):
        short = ""
    return {"health": status, "short": short if re.fullmatch(r"[0-9a-f]{7,40}", short) else ""}


def checkout_head(host, cfg):
    result = host.run(["git", "--no-optional-locks", "-C", str(cfg["runtime"]), "rev-parse", "HEAD"])
    head = result.stdout.strip()
    return head if result.returncode == 0 and SHA.fullmatch(head) else None


def running_commit(host, cfg, answer=None):
    """The full commit the running process serves, or None.

    The backend reads `.git/HEAD` once, when it starts, and serves the first seven
    characters. The checkout's HEAD is only trusted while it agrees with that answer;
    after a checkout without a restart the process still runs the older commit, which
    is then looked up by its short name.
    """
    answer = answer or served(host, cfg)
    short, head = answer["short"], checkout_head(host, cfg)
    if not short:
        return None
    if head and head.startswith(short):
        return head
    found = host.run(["git", "-C", str(cfg["runtime"]), "rev-parse", "--verify", "--quiet", f"{short}^{{commit}}"])
    full = found.stdout.strip()
    return full if found.returncode == 0 and SHA.fullmatch(full) else None


def edited_files(host, cfg):
    """Tracked files changed in the Dev checkout: what runs is then not the commit."""
    out = git(host, cfg["runtime"], "status", "--porcelain", "--untracked-files=no")
    return sorted(line[3:] for line in out.splitlines() if line.strip())


def untracked_in_the_way(host, source, cfg, target):
    """Untracked files of the Dev checkout that the commit also has: checkout would refuse."""
    loose = set(git(host, cfg["runtime"], "ls-files", "--others", "--exclude-standard").splitlines())
    if not loose:
        return []
    return sorted(loose & set(git(host, source, "ls-tree", "-r", "--name-only", target).splitlines()))


def blob(host, checkout, sha, path):
    result = host.run(["git", "-C", str(checkout), "rev-parse", "--verify", "--quiet", f"{sha}:{path}"])
    return result.stdout.strip() if result.returncode == 0 else None


def _revisions(text):
    """(revision, [down revisions]) of one Alembic migration file, read without running it."""
    found = {}
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name, value = node.targets[0].id, node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            name, value = node.target.id, node.value
        else:
            continue
        if name in ("revision", "down_revision"):
            found[name] = ast.literal_eval(value)
    down = found.get("down_revision")
    down = [] if down is None else [down] if isinstance(down, str) else list(down)
    return found.get("revision"), down


def migration_graph(host, source, sha):
    """{revision: [down revisions]} of the commit's migrations, from Git objects only."""
    names = [n for n in git(host, source, "ls-tree", "--name-only", f"{sha}:{MIGRATIONS}").splitlines()
             if n.endswith(".py")]
    graph = {}
    with tempfile.TemporaryDirectory() as temp:
        archive = Path(temp) / "migrations.tar"
        if host.run(["git", "-C", str(source), "archive", "--format=tar", "-o", str(archive), sha,
                     MIGRATIONS]).returncode:
            raise Refused(f"could not read the migrations of {sha[:12]}")
        if host.run(["tar", "-xf", str(archive), "-C", temp]).returncode:
            raise Refused("could not unpack the migrations")
        for name in names:
            try:
                revision, down = _revisions((Path(temp) / MIGRATIONS / name).read_text())
            except (OSError, SyntaxError, ValueError):
                raise Refused(f"could not read the revision of {MIGRATIONS}/{name}") from None
            if revision:
                graph[revision] = down
    return graph


def heads(graph):
    parents = {d for down in graph.values() for d in down}
    return sorted(set(graph) - parents)


def ancestors(graph, revisions):
    seen, todo = set(), list(revisions)
    while todo:
        revision = todo.pop()
        if revision in seen or revision not in graph:
            continue
        seen.add(revision)
        todo.extend(graph[revision])
    return seen


def database_revisions(host, cfg):
    """Alembic revisions the Dev database is at, or None when it cannot be read."""
    values = read_env(cfg["runtime"] / ".env")
    result = host.run(["docker", "exec", cfg["containers"]["postgres"], "psql", "-U",
                       values.get("POSTGRES_USER", "finance"), "-d", values.get("POSTGRES_DB", "finance_db"),
                       "-tA", "-c", "select version_num from alembic_version"])
    if result.returncode:
        return None
    return sorted(line.strip() for line in result.stdout.splitlines() if line.strip())


def recorded_schema(home):
    try:
        value = json.loads((Path(home) / "schema.json").read_text())
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def record_schema(host, source, home, cfg, sha):
    """Remember every revision the database now holds, as of this commit.

    After a code-only rollback the database sits at a revision the older commit does not
    list; this record is then what says the older commit's own migrations are all applied.
    """
    done = database_revisions(host, cfg)
    graph = migration_graph(host, source, sha)
    if done is None or not set(done) <= set(graph):
        return
    path = Path(home) / "schema.json"
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps({"revisions": done, "includes": sorted(ancestors(graph, done))}, indent=2))
    temp.replace(path)


def applied_revisions(home, graph, done):
    """Every revision the database holds, or None when that cannot be said."""
    if done is None:
        return None
    if set(done) <= set(graph):
        return ancestors(graph, done)
    record = recorded_schema(home)
    return set(record.get("includes") or []) if record.get("revisions") == done else None


def service_states(host, cfg):
    """{name: running?} for the launchd services, the tunnel supervisor and both containers."""
    states = {}
    for label in [*cfg["services"], cfg["tunnel_service"]]:
        result = host.run(["launchctl", "print", f"gui/{host.uid()}/{label}"])
        states[label] = result.returncode == 0 and re.search(r"^\s*state = running\s*$", result.stdout, re.M) is not None
    for container in cfg["containers"].values():
        result = host.run(["docker", "inspect", "--format", "{{.State.Health.Status}}", container])
        states[container] = result.returncode == 0 and result.stdout.strip() == "healthy"
    return states


def telegram(host, cfg, method):
    """`result` of one read-only Bot API call with Dev's token, or None. The token is never returned."""
    token = read_env(cfg["runtime"] / ".env").get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        return None
    status, body = host.http(f"https://api.telegram.org/bot{urllib.parse.quote(token, safe=':')}/{method}")
    try:
        data = json.loads(body) if body else {}
    except ValueError:
        return None
    return data.get("result") if status == 200 and data.get("ok") is True else None


def public_base(cfg):
    base = read_env(cfg["runtime"] / ".env").get("MINIAPP_BASE_URL", "").rstrip("/")
    return base if base.startswith("https://") else ""


def bot_problem(host, cfg):
    """Why Dev's token is not proven to be its own test bot, or None.

    Unproven blocks like a mismatch: the backend registers commands and the menu button
    with whatever token it holds as soon as it starts, before any later check could object.
    """
    me = telegram(host, cfg, "getMe")
    if me is None:
        return ("could not confirm with Telegram that Dev's TELEGRAM_BOT_TOKEN is the registered Dev test bot; "
                "nothing is deployed until it is confirmed")
    if me.get("id") != cfg["bot_id"]:
        return "Dev's TELEGRAM_BOT_TOKEN is not the registered Dev test bot; nothing is deployed onto another bot"
    return None


# --------------------------------------------------------------------- plan


def plan(host, source, home, target, *, allow_older_code=False):
    target = resolve(host, source, target)
    cfg = settings(home)
    blockers, warnings = [], []
    for tool in ("git", "docker", "launchctl"):
        if not host.which(tool):
            blockers.append(f"{tool} is not installed")
    if not (cfg["runtime"] / ".git").exists():
        raise Refused(f"{cfg['runtime']} is not a Git checkout")
    blockers += env_problems(cfg)
    answer = served(host, cfg)
    current = running_commit(host, cfg, answer)
    head = checkout_head(host, cfg)
    if current is None:
        warnings.append("the backend does not answer with a commit; what Dev runs is unknown")
    elif head != current:
        warnings.append(f"the checkout is at {(head or 'nothing')[:12]} but the process still runs "
                        f"{current[:12]}: it was not restarted after the last checkout")
    edited = edited_files(host, cfg)
    if edited:
        blockers.append("tracked files were edited in the Dev checkout: " + ", ".join(edited[:10])
                        + "; commit them through a PR or restore them by hand")
    if head != target:
        clash = untracked_in_the_way(host, source, cfg, target)
        if clash:
            blockers.append("untracked files in the Dev checkout are in the way of this commit: "
                            + ", ".join(clash[:10]) + "; move them aside by hand")
    graph = migration_graph(host, source, target)
    tips = heads(graph)
    if len(tips) != 1:
        blockers.append(f"the commit has {len(tips)} migration heads ({', '.join(tips) or 'none'}); "
                        "merge them in a new migration")
    done = database_revisions(host, cfg)
    to_apply = []
    if done is None:
        blockers.append("the Dev database's migration revision cannot be read (is "
                        f"{cfg['containers']['postgres']} running?); nothing would back it up before migrating")
    else:
        unknown = sorted(set(done) - set(graph))
        if unknown:
            note = "the Dev database is at a revision this commit does not know: " + ", ".join(unknown)
            (warnings if allow_older_code else blockers).append(
                note + ("; code-only rollback, the schema stays newer" if allow_older_code else
                        "; this is a rollback, use `rollback`"))
        else:
            to_apply = sorted(ancestors(graph, tips) - ancestors(graph, done))
    blocker = bot_problem(host, cfg)
    if blocker:
        blockers.append(blocker)
    wanted = blob(host, source, target, REQUIREMENTS)
    return {"command": "plan", "ok": not blockers, "target": target, "running": current,
            "already_there": current == target and head == target, "checkout": head,
            "migrations_to_apply": to_apply,
            "requirements_changed": requirements_pending(home, cfg, wanted,
                                                         blob(host, cfg["runtime"], head, REQUIREMENTS) if head else None),
            "flags_to_set": flags_to_set(cfg, declared_flags(host, source, target)),
            "services": service_states(host, cfg), "url": public_base(cfg) or None,
            "blockers": blockers, "warnings": warnings}


# -------------------------------------------------------------------- apply


def backup(host, home, cfg, running):
    directory = Path(home) / "backups"
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    values = read_env(cfg["runtime"] / ".env")
    path = directory / f"{time.strftime('%Y%m%dT%H%M%S')}-{(running or 'unknown')[:12]}.dump"
    code = host.dump([host.which("docker") or "docker", "exec", cfg["containers"]["postgres"], "pg_dump", "-U",
                      values.get("POSTGRES_USER", "finance"), "-Fc", values.get("POSTGRES_DB", "finance_db")], path)
    if code or not path.exists() or path.stat().st_size == 0:
        raise Refused("database backup failed; nothing was changed")
    path.chmod(0o600)
    return str(path)


def pin(host, source, cfg, sha):
    """The Dev checkout at exactly this commit, detached: no branch can move it afterwards."""
    runtime = cfg["runtime"]
    if not has_commit(host, runtime, sha):
        # From the local checkout that already holds the reviewed commit; no network, no credentials.
        fetched = host.run(["git", "-C", str(runtime), "fetch", "--quiet", "--no-tags", str(source),
                            "+refs/heads/*:refs/fleet-source/heads/*",
                            "+refs/remotes/*:refs/fleet-source/remotes/*"], timeout=600)
        if fetched.returncode or not has_commit(host, runtime, sha):
            raise Refused(f"commit {sha[:12]} could not be brought from {source} into the Dev checkout "
                          "(no branch there reaches it?); nothing was changed")
    moved = host.run(["git", "-C", str(runtime), "checkout", "--quiet", "--detach", sha], timeout=300)
    if moved.returncode:
        raise Refused("git checkout refused: " + (moved.stderr or "").strip()[-300:])


def environments(cfg):
    """The virtualenvs of the runtime: `venv` runs the services, `.venv` the tooling (CLAUDE.md)."""
    return [cfg["runtime"] / name for name in ("venv", ".venv") if (cfg["runtime"] / name / "bin/python").exists()]


def installed(home):
    """{virtualenv name: blob id of the requirements file last installed into it completely}."""
    try:
        value = json.loads((Path(home) / "requirements.json").read_text())
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def requirements_pending(home, cfg, wanted, at_head):
    """Whether some virtualenv does not hold the commit's requirements.

    Asked of the record this tool keeps per virtualenv, not of the checkout: after a failed
    `pip install` the checkout is already at the commit, and a retry must install again.
    Before the first recorded install, the hand-run checkout is taken as installed.
    """
    record = installed(home)
    return any(record.get(env.name, at_head) != wanted for env in environments(cfg))


def note_installed(home, name, value):
    record = installed(home)
    record[name] = value
    path = Path(home) / "requirements.json"
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(record, indent=2, sort_keys=True))
    temp.replace(path)


def install(host, home, cfg, wanted):
    found = environments(cfg)
    if not found:
        raise Refused(f"{cfg['runtime']} has no venv/ or .venv/ to install requirements into")
    for env in found:
        if installed(home).get(env.name) == wanted:
            continue
        note_installed(home, env.name, None)  # incomplete until pip ends well
        done = host.run([str(env / "bin/python"), "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
                         "-r", str(cfg["runtime"] / REQUIREMENTS)], cwd=cfg["runtime"], timeout=1800)
        if done.returncode:
            return f"pip install failed in {env.name}: " + (done.stderr or "")[-300:]
        note_installed(home, env.name, wanted)
    return None


def migrate(host, cfg):
    env = environments(cfg)[-1]
    done = host.run([str(env / "bin/python"), "-m", "alembic", "upgrade", "head"], cwd=cfg["runtime"], timeout=900)
    return None if done.returncode == 0 else "alembic upgrade failed: " + ((done.stderr or "") + (done.stdout or ""))[-300:]


def restart(host, cfg, *, kill=True):
    """Restart (or, without `kill`, only start what is down) the backend and the scheduler."""
    failed = []
    for label in cfg["services"]:
        argv = ["launchctl", "kickstart", *(["-k"] if kill else []), f"gui/{host.uid()}/{label}"]
        if host.run(argv, timeout=90).returncode:
            failed.append(label)
    return failed


def wait_for(host, source, home, cfg, target):
    """Verify until it passes or the start window ends: the app sets its menu button while it starts."""
    deadline = host.now() + START_SECONDS
    while True:
        checked = verify(host, source, home, target, cfg=cfg)
        if checked["ok"] or host.now() >= deadline:
            return checked
        host.sleep(10)


@contextlib.contextmanager
def deploy_lock(home):
    """One deployment of Dev at a time, held across everything that touches the runtime."""
    home = Path(home)
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    with open(home / ".deploy.lock", "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Refused("another deploy of FinanceAssistant Dev is running") from None
        yield


def deploy(host, source, home, target, *, rollback=False):
    with deploy_lock(home):
        return _deploy(host, source, home, target, rollback=rollback)


def _deploy(host, source, home, target, *, rollback):
    home = Path(home)
    planned = plan(host, source, home, target, allow_older_code=rollback)
    if not planned["ok"]:
        raise Refused("; ".join(planned["blockers"]))
    cfg = settings(home)
    log = {"command": "rollback" if rollback else "apply", "target": target, "from": planned["running"],
           "checkout_before": planned["checkout"], "started_at": host.now(), "warnings": planned["warnings"]}
    migrating = bool(planned["migrations_to_apply"]) and not rollback
    if migrating:
        log["backup"] = backup(host, home, cfg, planned["running"])
    pin(host, source, cfg, target)
    problem = None
    if planned["requirements_changed"]:
        problem = install(host, home, cfg, blob(host, source, target, REQUIREMENTS))
    if problem is None and migrating:
        problem = migrate(host, cfg)
        log["migrated"] = planned["migrations_to_apply"] if problem is None else []
    if problem is None and not rollback:
        record_schema(host, source, home, cfg, target)
    if problem is None and planned["flags_to_set"]:
        try:
            set_flags(cfg, planned["flags_to_set"])
            log["flags_set"] = planned["flags_to_set"]
        except OSError as error:
            problem = f"could not write the feature flags into .env: {error.strerror}"
    if problem is None:
        failed = restart(host, cfg)
        problem = "launchctl could not restart: " + ", ".join(failed) if failed else None
    if problem:
        # The checkout is already at the target and the old process may still be serving. Nothing
        # is undone by itself: the operator reads this and decides (usually `rollback <from>`).
        log.update(ok=False, problems=[problem])
    else:
        log["verify"] = wait_for(host, source, home, cfg, target)
        log["ok"] = log["verify"]["ok"]
        log["url"] = log["verify"]["url"]
    if not log["ok"] and planned["running"]:
        log["to_go_back"] = f"rollback {planned['running']}"
    log["finished_at"] = host.now()
    with open(home / "deployments.jsonl", "a") as out:
        out.write(json.dumps(log) + "\n")
    return log


def last_deployed(home):
    """The commit of the newest deployment that ended well, from deployments.jsonl."""
    try:
        lines = (Path(home) / "deployments.jsonl").read_text().splitlines()
    except OSError:
        return None
    for line in reversed(lines):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if entry.get("ok") is True and SHA.fullmatch(str(entry.get("target", ""))):
            return entry["target"]
    return None


def resume(host, source, home):
    """Bring Dev back for the commit it last ran. Deploys nothing new.

    launchd starts the services by itself after a reboot; this only starts what is
    still down and measures again. The checkout is never moved here.
    """
    with deploy_lock(home):
        cfg = settings(home)
        target = last_deployed(home) or running_commit(host, cfg) or checkout_head(host, cfg)
        if not target:
            raise Refused("no deployment of Dev is recorded and nothing answers; use `apply <sha>`")
        checked = verify(host, source, home, target, cfg=cfg)
        if checked["ok"]:
            return {**checked, "command": "resume", "resumed": False}
        if checkout_head(host, cfg) != target:
            raise Refused(f"the Dev checkout is not at {target[:12]}, the commit Dev last ran; use `apply`")
        restart(host, cfg, kill=False)
        return {**wait_for(host, source, home, cfg, target), "command": "resume", "resumed": True}


# ------------------------------------------------------------------- verify


def verify(host, source, home, target, *, cfg=None):
    target = resolve(host, source, target)
    cfg = cfg or settings(home)
    problems, checks = [], {}
    answer = served(host, cfg)
    current, head = running_commit(host, cfg, answer), checkout_head(host, cfg)
    edited = edited_files(host, cfg)
    checks["artifact"] = current == target and head == target and not edited
    if current != target:
        problems.append(f"Dev answers {(current or answer['short'] or 'nothing')[:12]}, not {target[:12]}")
    elif head != target:
        problems.append(f"the checkout moved to {(head or 'nothing')[:12]} after the process started")
    if edited:
        problems.append("tracked files were edited in the Dev checkout: " + ", ".join(edited[:10]))
    checks["local_health"] = answer["health"] == 200
    if not checks["local_health"]:
        problems.append(f"local /health answered {answer['health']}")
    states = service_states(host, cfg)
    checks["services"] = all(states.values())
    if not checks["services"]:
        problems.append("not running: " + ", ".join(sorted(k for k, v in states.items() if not v)))
    done = database_revisions(host, cfg)
    graph = migration_graph(host, source, target)
    held = applied_revisions(home, graph, done)
    missing = sorted(ancestors(graph, heads(graph)) - held) if held is not None else []
    checks["database"] = held is not None and not missing
    if done is None:
        problems.append("could not read the Dev database's migration revision")
    elif held is None:
        problems.append("the database is at a revision this commit does not know (" + ", ".join(done)
                        + ") and no deployment recorded what it holds")
    elif missing:
        problems.append("migrations not applied: " + ", ".join(missing))
    blocker = bot_problem(host, cfg)
    checks["isolation"] = not blocker and not env_problems(cfg)
    problems += ([blocker] if blocker else []) + env_problems(cfg)
    base = public_base(cfg)
    status, body = host.http(base + "/miniapp/api/version") if base else (None, b"")
    try:
        public = str((json.loads(body).get("data") or {}).get("git_sha") or "") if body else ""
    except (ValueError, AttributeError):
        public = ""
    checks["public_health"] = status == 200 and bool(public) and target.startswith(public)
    if not checks["public_health"]:
        problems.append("the public URL does not serve this commit" if base else ".env has no https MINIAPP_BASE_URL")
    hook = telegram(host, cfg, "getWebhookInfo") or {}
    checks["webhook"] = bool(base) and hook.get("url") == base + WEBHOOK_PATH
    if not checks["webhook"]:
        problems.append("the test bot's webhook does not point at Dev's public URL")
    button = telegram(host, cfg, "getChatMenuButton") or {}
    menu = urllib.parse.urlsplit(str((button.get("web_app") or {}).get("url") or ""))
    checks["menu"] = bool(base) and button.get("type") == "web_app" and menu.netloc == urllib.parse.urlsplit(base).netloc
    if not checks["menu"]:
        problems.append("the test bot's menu button does not open Dev's public URL")
    return {"command": "verify", "ok": all(checks.values()), "target": target, "running": current,
            "url": base or None, "pending_updates": hook.get("pending_update_count"),
            "checks": checks, "problems": problems}


# --------------------------------------------------------------------- main


def main(argv=None, host=None):
    host = host or Host()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("plan", "apply", "verify", "rollback", "resume"))
    parser.add_argument("sha", nargs="?")
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--home", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "plan":
            result = plan(host, args.source, args.home, args.sha)
        elif args.command == "verify":
            result = verify(host, args.source, args.home, args.sha)
        elif args.command == "resume":
            result = resume(host, args.source, args.home)
        else:
            result = deploy(host, args.source, args.home, args.sha, rollback=args.command == "rollback")
    except Refused as refusal:
        result = {"command": args.command, "ok": False, "refused": str(refusal)}
    print(json.dumps(result, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
