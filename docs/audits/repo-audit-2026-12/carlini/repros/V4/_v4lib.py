"""V4 shared helpers. Read-only. Written independently of the 02/08 auditors' measure_lib/fire.py
(not imported, not read). Loads committed files only; no network, no model calls, never touches
ingest/common.py.

Source class here is V4's own definition (stated, not copied): a row's class is decided by its
source_ids with this precedence: atlas (ATLAS-/AML.CS) > legacy (LEGACY-/INC-) > aiid (AIID-) >
aiaaic (AIAAIC) > oecd (OECD-) > avid (AVID-) > cve (CVE-/GHSA-) > hack (HIAI-) > other.
"""
from __future__ import annotations

import ast
import json
import math
import random
import re
import sys
from collections import Counter
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[6]  # .../gi-wt-carlini
assert (ROOT / "data" / "incidents.json").exists(), ROOT
SEED = 20261130  # V4's seed; deliberately NOT the auditor's 20261129

NOT_STANDING = {"retracted", "unverified"}


def load(standing_only: bool = False) -> list[dict]:
    d = json.loads((ROOT / "data" / "incidents.json").read_text(encoding="utf-8"))
    rows = d["incidents"]
    if standing_only:
        rows = [r for r in rows if r.get("status") not in NOT_STANDING]
    return rows


def L(r: dict, k: str) -> list:
    v = r.get(k)
    return list(v) if isinstance(v, list) else ([] if v in (None, "") else [v])


def src_class(r: dict) -> str:
    ids = L(r, "source_ids")
    def has(*p):
        return any(str(s).startswith(p) for s in ids)
    if has("ATLAS-", "AML.CS"):
        return "atlas"
    if has("LEGACY-", "INC-"):
        return "legacy"
    if has("AIID-"):
        return "aiid"
    if has("AIAAIC"):
        return "aiaaic"
    if has("OECD-"):
        return "oecd"
    if has("AVID-"):
        return "avid"
    if has("CVE-", "GHSA-"):
        return "cve"
    if has("HIAI-"):
        return "hack"
    return "other"


def wilson(x: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Textbook Wilson score interval, own implementation (cross-checked against
    scripts/wilson_ci.wilson in V4_selfcheck.py)."""
    if n == 0:
        return (0.0, 1.0)
    p = x / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def fmt_rate(x: int, n: int) -> str:
    lo, hi = wilson(x, n)
    return f"{x}/{n} = {100*x/n:.0f}% (Wilson95 {100*lo:.0f}-{100*hi:.0f}%)" if n else "0/0"


def sample(rows: list[dict], n: int, salt: str) -> list[dict]:
    """Seeded sample over rows sorted by id; salt makes per-item draws independent."""
    rows = sorted(rows, key=lambda r: r["id"])
    rng = random.Random(f"{SEED}:{salt}")
    return rng.sample(rows, min(n, len(rows)))


def literal_assign(path: Path, name: str):
    """Pull a module-level literal (dict/list/tuple) out of a .py file with ast, no import."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        targets = []
        if isinstance(node, ast.Assign):
            targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
            val = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            targets = [node.target.id]
            val = node.value
        if name in targets:
            return ast.literal_eval(val), node.lineno
    raise KeyError(name)


def grep_line(path: Path, pattern: str) -> list[tuple[int, str]]:
    rx = re.compile(pattern)
    return [(i, l.rstrip()) for i, l in enumerate(path.read_text(encoding="utf-8").splitlines(), 1) if rx.search(l)]


def claim(cid: str, msg: str) -> None:
    print(f"CLAIM {cid} {msg}")
    sys.stdout.flush()


def show(rows: list[dict], fields=("attack_vector", "severity", "owasp_llm", "owasp_asi", "mitre_atlas", "corpus")) -> None:
    for r in rows:
        bits = " | ".join(f"{f}={r.get(f)}" for f in fields)
        print(f"  {r['id']} [{src_class(r)}] {r.get('title','')[:110]!r} | {bits}")
