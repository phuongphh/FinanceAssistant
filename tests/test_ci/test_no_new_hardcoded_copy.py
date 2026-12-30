"""User-facing Vietnamese text lives in `content/*.yaml`, not in Python code.

CLAUDE.md says so ("Hardcoded Vietnamese strings in code" is a forbidden action), but
nothing checked it, so only a reviewer could catch a breach, after the pull request was
open. On 14/12/2026 two coding-agent PRs (#1090, #1094) wrote reminder texts straight
into `backend/services/keeper/*.py` although the copy file and its renderer existed; both
were fixed by hand.

The code already holds about two thousand such strings, so this test is a ratchet: a
file may not hold more of them than `hardcoded_copy_baseline.json` records, and a file
not listed there may hold none. Moving text to YAML is always allowed; lower the number
in the baseline when you do. A literal that must stay (a word the parser matches in the
user's input, for example) is exempt when its line ends with `# copy-ok`.

A "Vietnamese string" here is a string literal (docstrings excluded) of two or more words
with at least one Vietnamese letter, so a unit like "đ" or a word like "bạn" is not one.
Read with `ast`; nothing is imported.
"""
import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
BASELINE = Path(__file__).with_name("hardcoded_copy_baseline.json")
# Only letters Vietnamese uses: the precomposed vowels with marks, ă â đ ê ô ơ ư, and the
# U+1EA0-U+1EF9 block. A plain range like À-ỹ would also take ×, ÷, Greek and Cyrillic.
VIETNAMESE = re.compile(
    "[àáâãèéêìíòóôõùúýăđĩũơưÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚÝĂĐĨŨƠƯ\u1ea0-\u1ef9]"
)
MARKER = "# copy-ok"


def _docstrings(tree):
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            first = node.body[0] if node.body else None
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                found.add(id(first.value))
    return found


def hardcoded_copy(source):
    """Line numbers of the Vietnamese string literals in one file's source."""
    tree = ast.parse(source)
    lines = source.splitlines()
    skip = _docstrings(tree)
    return [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and id(node) not in skip
        and VIETNAMESE.search(node.value)
        and len(node.value.split()) >= 2
        and not _marked(lines, node)
    ]


def _marked(lines, node):
    """`# copy-ok` on any line the literal spans, so a closing triple quote can carry it."""
    last = getattr(node, "end_lineno", None) or node.lineno
    return any(lines[n - 1].rstrip().endswith(MARKER) for n in range(node.lineno, last + 1))


def current_counts():
    counts = {}
    for path in sorted(BACKEND.rglob("*.py")):
        if "tests" in path.relative_to(BACKEND).parts:
            continue
        found = hardcoded_copy(path.read_text(encoding="utf-8"))
        if found:
            counts[path.relative_to(ROOT).as_posix()] = found
    return counts


def test_no_file_gains_hardcoded_vietnamese_copy():
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    over = {
        path: (len(lines), baseline.get(path, 0), lines)
        for path, lines in current_counts().items()
        if len(lines) > baseline.get(path, 0)
    }
    assert not over, (
        "New user-facing Vietnamese text in Python code. Put it in content/*.yaml and render "
        "it through the module's copy helper (for the keeper: backend/services/keeper/copy.py "
        "or loop_copy.py with content/keeper_loop.yaml). File: now vs allowed, lines:\n"
        + "\n".join(f"  {p}: {n} > {allowed}, lines {lines}" for p, (n, allowed, lines) in sorted(over.items()))
    )


def test_the_rule_reads_what_it_should():
    source = (
        '"""Mô tả module có dấu."""\n'
        'UNIT = "đ"\n'
        'WHO = "bạn"\n'
        'ASK = "Thu nhập mỗi tháng của bạn?"\n'
        'KEY = "triệu đồng"  # copy-ok\n'
        'TEXT = f"Hôm nay bạn còn {1}"\n'
        'ENGLISH = "plain words only"\n'
        'MATH = "2 × 3 ÷ α"\n'
        'LONG = """triệu\nđồng"""  # copy-ok\n'
        'PARTS = ("hai "\n'
        '         "nghìn đồng")  # copy-ok\n'
    )
    assert hardcoded_copy(source) == [4, 6]
