"""Shared helpers for the H1 (round-2 hunter, build/ingest variants) repros.

Read-only against the repo. Every mutation happens ONLY in a scratch clone
under H1_SCRATCH (refuses any path that is not under a Temp scratch dir).
No exec/eval. No network. Python is always run with -B.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True

REPO = Path(__file__).resolve().parents[6]  # .../gi-wt-carlini
SCRATCH = Path(os.environ.get(
    "H1_SCRATCH",
    r"C:/Users/emman/AppData/Local/Temp/claude/e05d0f5ce3dc99fe/"
    r"5322e17f-1c5b-48a2-a789-90c5ee179498/scratchpad",
))


def _assert_scratch(p: Path) -> None:
    rp = str(p.resolve()).replace("\\", "/").lower()
    if "/temp/" not in rp or rp.startswith(str(REPO).replace("\\", "/").lower()):
        raise SystemExit(f"refusing to mutate non-scratch path {p}")


def make_clone(name: str) -> Path:
    """Fresh git clone of the worktree at SCRATCH/h1-<name>."""
    dst = SCRATCH / f"h1-{name}"
    _assert_scratch(dst)
    if dst.exists():
        shutil.rmtree(dst, onerror=lambda f, p, e: (os.chmod(p, 0o700), f(p)))
    subprocess.run(["git", "clone", "-q", str(REPO), str(dst)], check=True)
    return dst


def run(clone: Path, script: str, *args: str) -> tuple[int, str]:
    _assert_scratch(clone)
    e = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([sys.executable, "-B", f"scripts/{script}", *args], cwd=clone,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=e)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def make_build(clone: Path) -> dict:
    """The `make build` sequence (Makefile: merge = parse_existing + merge;
    render; render-docs-stats; validate; lint-atlas). Returns each rc plus
    the merge log. check_stats_drift is NOT run (it reads ingest/common.py)."""
    out = {}
    for step, script in (("parse", "parse_existing.py"), ("merge", "merge_and_dedupe.py"),
                         ("render", "render_markdown.py"), ("docs_stats", "render_docs_stats.py"),
                         ("validate", "validate.py"), ("lint_atlas", "lint_atlas_ids.py")):
        rc, log = run(clone, script)
        out[step] = rc
        out[step + "_log"] = log
        if step == "merge" and rc != 0:
            break
    return out


def head_json(root: Path, rel: str):
    raw = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=root, capture_output=True, check=True).stdout
    return json.loads(raw.decode("utf-8"))


def load(root: Path, rel: str):
    return json.loads((root / rel).read_text(encoding="utf-8"))


def dump(root: Path, rel: str, obj) -> None:
    _assert_scratch(root / rel)
    (root / rel).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def row_diff(before: list[dict], after: list[dict], ignore=("updated", "last_seen")):
    """Per-row per-field diff keyed by id -> (changed_ids, field Counter,
    only_before, only_after)."""
    b = {r["id"]: r for r in before}
    a = {r["id"]: r for r in after}
    fields: Counter = Counter()
    changed = []
    for i in sorted(set(a) & set(b)):
        ks = (set(a[i]) | set(b[i])) - set(ignore)
        d = sorted(k for k in ks if a[i].get(k) != b[i].get(k))
        if d:
            changed.append(i)
            fields.update(d)
    return changed, fields, sorted(set(b) - set(a)), sorted(set(a) - set(b))


def corpus_delta(clone: Path) -> tuple[list[str], Counter, list[str], list[str], dict, dict]:
    before = head_json(clone, "data/incidents.json")["incidents"]
    after = load(clone, "data/incidents.json")["incidents"]
    ch, f, ob, oa = row_diff(before, after)
    return ch, f, ob, oa, {r["id"]: r for r in before}, {r["id"]: r for r in after}
