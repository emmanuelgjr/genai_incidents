"""H4 (round-3 hunter) shared helpers.

Read-only against the repo. Mutations happen ONLY in scratch clones named
h4-* under the session scratchpad (refused anywhere else). No exec/eval.
Python is always run with -B. Outputs of the repros go to repros/H4/ only.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]  # .../gi-wt-carlini
SCRATCH = Path(
    r"C:/Users/emman/AppData/Local/Temp/claude/e05d0f5ce3dc99fe/"
    r"5322e17f-1c5b-48a2-a789-90c5ee179498/scratchpad"
)


def _guard(p: Path) -> None:
    rp = str(p.resolve()).replace("\\", "/").lower()
    sp = str(SCRATCH.resolve()).replace("\\", "/").lower()
    if not rp.startswith(sp + "/h4-"):
        raise SystemExit(f"refusing to touch non-h4 scratch path {p}")


def clone(name: str) -> Path:
    dst = SCRATCH / f"h4-{name}"
    _guard(dst)
    if dst.exists():
        shutil.rmtree(dst, onerror=lambda f, p, e: (os.chmod(p, 0o700), f(p)))
    subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(REPO), str(dst)], check=True)
    return dst


def run_merge(c: Path) -> tuple[int, str]:
    """`make merge` = parse_existing.py then merge_and_dedupe.py."""
    _guard(c)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    log = ""
    for s in ("parse_existing.py", "merge_and_dedupe.py"):
        p = subprocess.run([sys.executable, "-B", f"scripts/{s}"], cwd=c, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", env=env)
        log += (p.stdout or "") + (p.stderr or "")
        if p.returncode:
            return p.returncode, log
    return 0, log


def load(c: Path, rel: str):
    return json.loads((c / rel).read_text(encoding="utf-8"))


def save(c: Path, rel: str, obj) -> None:
    _guard(c / rel)
    (c / rel).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def head(c: Path, rel: str):
    raw = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=c, capture_output=True, check=True).stdout
    return json.loads(raw.decode("utf-8"))


def per_row(c: Path):
    """{id: (before_row, after_row)} for ids present in both, from HEAD vs built."""
    b = {r["id"]: r for r in head(c, "data/incidents.json")["incidents"]}
    a = {r["id"]: r for r in load(c, "data/incidents.json")["incidents"]}
    return b, a


def changed_fields(br: dict, ar: dict) -> list[str]:
    return sorted(k for k in set(br) | set(ar) if br.get(k) != ar.get(k))


def write_out(name: str, lines: list[str]) -> None:
    (HERE / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
