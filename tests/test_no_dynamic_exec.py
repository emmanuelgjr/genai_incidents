"""R21: no dynamic code execution in the build path, with an explicit allowlist.

Audit dimension 5 (M02b, M01, M28, M32) committed a two-line `exec(...)` hook into
scripts/merge_and_dedupe.py. CI's rebuild reproduced the altered output with clean
porcelain, and the full suite passed. This test scans every non-test Python file of the
repo for the ways Python turns data into code, and fails on any use that is not listed
in ALLOWED below with a reason.

Scope (and why). Scanned: scripts/, src/, ingest/ (recursively) and root-level *.py.
NOT scanned: tests/ (they patch and probe with `__import__`, and `make build` never
imports them) and docs/audits/ (dated scratch scripts of past audits; no Makefile target
or workflow runs them). `test_every_tracked_python_file_is_in_scope_or_excluded` makes
the scope itself checkable: a new directory of tracked .py files fails until it is
scanned or excluded here on purpose.

What it flags, by AST (a comment or string cannot trip or satisfy it):
  - any reference to the names exec, eval, compile, __import__, __builtins__ (a call, an
    alias `f = exec`, a pass-as-argument), so `re.compile` (an Attribute) is NOT flagged;
  - `import builtins` / `from builtins import ...`;
  - getattr(x, "exec" | "eval" | "compile" | "__import__") with a literal name;
  - the attributes importlib.import_module, runpy.run_path / run_module.
A file that does not parse is a finding, never a skip.

Limits, stated: an AST scan cannot see a determined obfuscation (`vars(...)["ex"+"ec"]`,
a string handed to `subprocess` as `python -c`). That is why this is the cheap first layer
and not the only one: the published-ID contract (scripts/id_contract.py, R06) and the
per-entity output guards (check_slim_projection.py, check_field_delta.py) catch the EFFECT
whatever the mechanism.

Allowlist discipline: an entry is (path, name) -> (max count, reason). A second use of
the same name in the same file exceeds the count and fails. An entry that no longer
matches anything also fails, so the list shrinks when the code does.
"""

from __future__ import annotations

import ast
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCAN_DIRS = ("scripts", "src", "ingest")
EXCLUDED_PREFIXES = ("tests/", "docs/audits/")

BANNED_NAMES = {"exec", "eval", "compile", "__import__", "__builtins__"}
BANNED_ATTRS = {"import_module", "run_path", "run_module"}

# (path, finding name) -> (max occurrences, reason). Paths are repo-relative, forward slash.
ALLOWED: dict[tuple[str, str], tuple[int, str]] = {
    ("scripts/check_slim_projection.py", "exec"): (
        1, "CI guard: compiles the build's own _slim_entry/_short out of scripts/merge_and_dedupe.py "
           "(AST-extracted from the committed source) so the slim copies are compared with the real projection"),
    ("scripts/check_slim_projection.py", "compile"): (
        1, "same line as the exec above: compile() of the AST module extracted from merge_and_dedupe.py"),
    ("scripts/readme_assets/tax.py", "exec"): (
        1, "outside the build path: an ad-hoc README-asset helper, run by no Makefile target or workflow; "
           "execs the sibling flow.py text. Retire or rewrite it rather than extend this entry"),
}


def _lit(node: ast.AST) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def findings_in_source(src: str, rel: str) -> list[tuple[str, int, str]]:
    """(path, line, name) for every banned construct in one file's source text."""
    try:
        tree = ast.parse(src)
    except SyntaxError as exc:
        return [(rel, exc.lineno or 0, "UNPARSEABLE")]
    out: list[tuple[str, int, str]] = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and n.id in BANNED_NAMES:
            out.append((rel, n.lineno, n.id))
        elif isinstance(n, ast.Attribute) and n.attr in BANNED_ATTRS:
            out.append((rel, n.lineno, n.attr))
        elif isinstance(n, ast.Import):
            out += [(rel, n.lineno, "import builtins") for a in n.names if a.name == "builtins"]
        elif isinstance(n, ast.ImportFrom) and n.module == "builtins":
            out.append((rel, n.lineno, "import builtins"))
        elif (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "getattr"
              and len(n.args) >= 2 and _lit(n.args[1]) in BANNED_NAMES):
            out.append((rel, n.lineno, f"getattr:{_lit(n.args[1])}"))
    return out


def scan_files(root: Path = ROOT) -> list[Path]:
    files = [p for d in SCAN_DIRS for p in sorted((root / d).rglob("*.py"))]
    files += sorted(root.glob("*.py"))
    return [p for p in files if "__pycache__" not in p.parts]


def scan(root: Path = ROOT) -> list[tuple[str, int, str]]:
    out: list[tuple[str, int, str]] = []
    for p in scan_files(root):
        out += findings_in_source(p.read_text(encoding="utf-8"), p.relative_to(root).as_posix())
    return out


def violations(found: list[tuple[str, int, str]], allowed=ALLOWED) -> list[str]:
    """Findings above their allowlist count, plus allowlist entries that matched nothing."""
    counts: dict[tuple[str, str], list[int]] = {}
    for path, line, name in found:
        counts.setdefault((path, name), []).append(line)
    bad = []
    for key, lines in sorted(counts.items()):
        cap = allowed.get(key, (0, ""))[0]
        if len(lines) > cap:
            bad.append(f"{key[0]}:{lines[cap]}: {key[1]} (allowed {cap}, found {len(lines)}); "
                       "dynamic code execution is banned in the build path (audit R21)")
    for key, (cap, why) in sorted(allowed.items()):
        if key not in counts:
            bad.append(f"stale allowlist entry {key}: nothing matches it any more, remove it")
        assert why.strip(), f"allowlist entry {key} needs a reason"
    return bad


def test_build_path_has_no_unlisted_dynamic_execution():
    assert violations(scan()) == []


def test_allowlist_entries_all_name_scanned_files_with_a_reason():
    scanned = {p.relative_to(ROOT).as_posix() for p in scan_files()}
    for (path, _name), (cap, why) in ALLOWED.items():
        assert path in scanned, f"{path} is not in the scan scope"
        assert cap >= 1 and len(why) > 20, (path, cap, why)


def test_every_tracked_python_file_is_in_scope_or_excluded():
    try:
        out = subprocess.run(["git", "ls-files", "*.py"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        import pytest
        pytest.skip("git not available")  # allowlisted in tests/ci_skip_allowlist.json only if it ever occurs
    scanned = {p.relative_to(ROOT).as_posix() for p in scan_files()}
    stray = [f for f in out.splitlines()
             if f and f not in scanned and not f.startswith(EXCLUDED_PREFIXES)]
    assert not stray, f"tracked .py files outside the R21 scan scope and not excluded on purpose: {stray}"


# --- fire proofs: each names the input that makes the check fail -----------------------------

M02B_STYLE_HOOK = (
    "deduped = []\n"
    "exec(\"deduped[:] = [e for e in deduped if e['id'] != 'INC-08880']\")\n"
)


def test_the_m02b_style_exec_hook_is_flagged():
    got = findings_in_source(M02B_STYLE_HOOK, "scripts/merge_and_dedupe.py")
    assert got == [("scripts/merge_and_dedupe.py", 2, "exec")]
    assert violations(got, allowed={})  # not allowlisted, so it fails


def test_every_banned_form_is_flagged_and_re_compile_is_not():
    for body, want in [
        ("eval('1')", "eval"),
        ("compile('1', 'f', 'eval')", "compile"),
        ("__import__('os')", "__import__"),
        ("f = exec\nf('1')", "exec"),                       # alias, not a call
        ("import builtins", "import builtins"),
        ("from builtins import exec as e", "import builtins"),
        ("getattr(__builtins__, 'exec')", "getattr:exec"),
        ("import importlib\nimportlib.import_module('x')", "import_module"),
        ("import runpy\nrunpy.run_path('x.py')", "run_path"),
    ]:
        names = {n for _p, _l, n in findings_in_source(body, "x.py")}
        assert want in names, (body, names)
    assert findings_in_source("import re\nre.compile('a')\nx.compile('b')\n", "x.py") == []
    assert findings_in_source("# exec('x')\ns = \"eval('x')\"\n", "x.py") == []  # comments/strings cannot trip it


def test_unparseable_file_is_a_finding_not_a_skip():
    assert findings_in_source("def (:\n", "scripts/x.py")[0][2] == "UNPARSEABLE"


def test_a_second_use_in_an_allowlisted_file_and_a_stale_entry_both_fail():
    found = [("scripts/readme_assets/tax.py", 2, "exec"), ("scripts/readme_assets/tax.py", 9, "exec")]
    assert any("allowed 1, found 2" in v for v in violations(found))
    assert any("stale allowlist entry" in v for v in violations([]))
