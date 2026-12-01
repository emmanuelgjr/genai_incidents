"""H3 (round 2) shared helpers. Read-only. Written fresh for round 2; imports no repo module that
pulls in the guarded ingest helper, and never opens it. Rule tables are read from the scripts with
`ast` (literal extraction), so the repro tests the code as committed, not a retyped copy.
"""
from __future__ import annotations

import ast
import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[6]
assert (ROOT / "data" / "incidents.json").exists(), ROOT
SEED = 20261201  # H3's seed (not V4's 20261130, not 02's 20261129)
sys.path.insert(0, str(ROOT / "scripts"))
from wilson_ci import wilson as _wilson  # noqa: E402  (pure function; module has no ingest import)


def wilson(x: int, n: int) -> tuple[float, float]:
    return _wilson(x, n)


def rate(x: int, n: int) -> str:
    lo, hi = wilson(x, n)
    return f"{x}/{n} wrong, Wilson95 [{lo:.2f}, {hi:.2f}]"


def claim(cid: str, text: str) -> None:
    print(f"CLAIM {cid} {text}")


def J(rel: str):
    x = json.loads((ROOT / rel).read_text(encoding="utf-8"))
    return x if isinstance(x, list) else x.get("incidents")


def shipped() -> list[dict]:
    return J("data/incidents.json")


def by_source_id(rows: list[dict]) -> dict[str, list[dict]]:
    m = defaultdict(list)
    for r in rows:
        for s in r.get("source_ids") or []:
            m[s].append(r)
    return m


def L(r: dict, k: str) -> list:
    v = r.get(k)
    return list(v) if isinstance(v, list) else ([] if v in (None, "") else [v])


def literal(script: str, name: str):
    """Return (lineno, value) of a module-level literal assignment NAME in scripts/SCRIPT."""
    src = (ROOT / "scripts" / script).read_text(encoding="utf-8")
    for node in ast.parse(src).body:
        tgt = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            tgt, val = node.targets[0].id, node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            tgt, val = node.target.id, node.value
        if tgt == name:
            try:
                return node.lineno, ast.literal_eval(val)
            except ValueError:
                # tuples of string constants joined by implicit concatenation / .split()
                if isinstance(val, ast.Call) and isinstance(val.func, ast.Attribute) and val.func.attr == "split":
                    return node.lineno, ast.literal_eval(val.func.value).split()
                raise
    raise KeyError(name)


def grep_line(script: str, pattern: str) -> list[tuple[int, str]]:
    out = []
    for i, ln in enumerate((ROOT / "scripts" / script).read_text(encoding="utf-8").splitlines(), 1):
        if re.search(pattern, ln.strip()):
            out.append((i, ln.strip()))
    return out


def sample(rows: list, k: int = 10, tag: str = "") -> list:
    rnd = random.Random(f"{SEED}:{tag}")
    rows = sorted(rows, key=lambda r: r["id"] if isinstance(r, dict) and "id" in r else str(r))
    return rows if len(rows) <= k else rnd.sample(rows, k)


def judge_report(cid: str, J: dict, population: int) -> None:
    w = sum(1 for v, _ in J.values() if v == "W")
    n = len(J)
    for rid, (v, why) in J.items():
        print(f"    {rid} {v}: {why}")
    claim(cid, f"judged sample n={n} of {population}: {rate(w, n)} (B counted as not-wrong)")


# --- CVSS v3.x base score (FIRST spec, section 7.1), own implementation -------------------
_W = {
    "AV": {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.2},
    "AC": {"L": 0.77, "H": 0.44},
    "UI": {"N": 0.85, "R": 0.62},
    "C": {"H": 0.56, "L": 0.22, "N": 0.0},
}


def _roundup(x: float) -> float:
    i = int(round(x * 100000))
    return i / 100000.0 if i % 10000 == 0 else (math.floor(i / 10000) + 1) / 10.0


def cvss3_base(vector: str) -> float | None:
    if not vector or not vector.startswith("CVSS:3"):
        return None
    m = dict(p.split(":", 1) for p in vector.split("/")[1:] if ":" in p)
    try:
        s_changed = m["S"] == "C"
        pr = {"N": 0.85, "L": 0.68 if s_changed else 0.62, "H": 0.5 if s_changed else 0.27}[m["PR"]]
        iss = 1 - (1 - _W["C"][m["C"]]) * (1 - _W["C"][m["I"]]) * (1 - _W["C"][m["A"]])
        impact = 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15 if s_changed else 6.42 * iss
        expl = 8.22 * _W["AV"][m["AV"]] * _W["AC"][m["AC"]] * pr * _W["UI"][m["UI"]]
    except KeyError:
        return None
    if impact <= 0:
        return 0.0
    return _roundup(min(1.08 * (impact + expl), 10)) if s_changed else _roundup(min(impact + expl, 10))


def band(score: float) -> str:
    if score == 0:
        return "None"
    if score < 4:
        return "Low"
    if score < 7:
        return "Medium"
    if score < 9:
        return "High"
    return "Critical"
