"""The migration history must end in exactly one head.

`alembic upgrade head` refuses to run with two heads, the backend runs it when it
starts in Production, and the Dev deploy tool blocks such a commit. A new migration
therefore has to continue from the current head, which is not always the file whose
name sorts last: on 13/12/2026 a migration was attached to `20261201rentalname`
(an old revision with a late-looking name) instead of the real head.

Read with `ast`, so no database and no Alembic import is needed.
"""
import ast
from pathlib import Path

VERSIONS = Path(__file__).resolve().parents[2] / "alembic" / "versions"


def _graph():
    graph = {}
    for path in sorted(VERSIONS.glob("*.py")):
        found = {}
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                name, value = node.targets[0].id, node.value
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value:
                name, value = node.target.id, node.value
            else:
                continue
            if name in ("revision", "down_revision"):
                found[name] = ast.literal_eval(value)
        down = found.get("down_revision")
        graph[found["revision"]] = (
            [] if down is None else [down] if isinstance(down, str) else list(down)
        )
    return graph


def test_exactly_one_migration_head():
    graph = _graph()
    parents = {parent for down in graph.values() for parent in down}
    heads = sorted(set(graph) - parents)
    assert len(heads) == 1, (
        f"{len(heads)} migration heads: {heads}. A new migration must set "
        "down_revision to the current head (run `alembic heads`), or add a merge migration."
    )


def test_every_down_revision_exists():
    graph = _graph()
    missing = sorted({p for down in graph.values() for p in down} - set(graph))
    assert not missing, f"down_revision names unknown revisions: {missing}"
