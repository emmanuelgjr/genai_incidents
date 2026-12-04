#!/usr/bin/env python3
"""sample_w6_r32.py -- W6 / audit R32: seeded, stratified sample of the rows that
carried ``AML.T0115.001`` ("Publish Poisoned Models") through the OWASP LLM07
(Misinformation) mapping cell, for a single-annotator correctness judgement.

Frame: every row of ``data/incidents.json`` AT A NAMED GIT REVISION (default
``8baac707``, the base of the R32 branch, i.e. before the cell was removed) whose
``mitre_atlas`` contains ``AML.T0115.001``. The frame is read with
``git show <rev>:data/incidents.json`` so the draw reproduces after the rebuild has
removed the label from the working tree.

Strata (by ``attack_vector``; fixed allocation, sampled without replacement):
  deepfake 8, misinformation 8, hallucination 6, other 4, every remaining vector
  pooled as "rest" 4  -> 30 rows.
Within a stratum: ``random.Random(SEED).sample`` over the ids sorted ascending.

Output: a Markdown table (id, stratum, attack_vector, title, description excerpt)
on stdout. Deterministic; read-only; no network; no model call.

    python scripts/sample_w6_r32.py [--rev 8baac707] [--seed 20261204]
"""
from __future__ import annotations

import argparse
import json
import random
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = "AML.T0115.001"
ALLOC = (("deepfake", 8), ("misinformation", 8), ("hallucination", 6), ("other", 4), ("rest", 4))


def frame(rev: str) -> list[dict]:
    raw = subprocess.run(["git", "show", f"{rev}:data/incidents.json"], cwd=ROOT,
                         capture_output=True, check=True).stdout
    rows = json.loads(raw.decode("utf-8"))["incidents"]
    return [e for e in rows if TARGET in (e.get("mitre_atlas") or [])]


def stratum(e: dict) -> str:
    av = e.get("attack_vector") or ""
    return av if av in {s for s, _ in ALLOC} else "rest"


def draw(rows: list[dict], seed: int) -> list[tuple[str, dict]]:
    out = []
    for name, k in ALLOC:
        pool = sorted((e for e in rows if stratum(e) == name), key=lambda e: e["id"])
        rng = random.Random(f"{seed}:{name}")
        out += [(name, e) for e in sorted(rng.sample(pool, min(k, len(pool))), key=lambda e: e["id"])]
    return out


def _cell(s: str, n: int) -> str:
    s = " ".join((s or "").split()).replace("|", "/")
    return s if len(s) <= n else s[: n - 3] + "..."


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rev", default="8baac707")
    ap.add_argument("--seed", type=int, default=20261204)
    a = ap.parse_args(argv)
    rows = frame(a.rev)
    sizes = {name: sum(1 for e in rows if stratum(e) == name) for name, _ in ALLOC}
    print(f"frame: {len(rows)} rows carrying {TARGET} at {a.rev}; strata {sizes}; seed {a.seed}")
    print()
    print("| # | id | stratum | attack_vector | title | description (first 220 chars) |")
    print("|---|---|---|---|---|---|")
    for i, (name, e) in enumerate(draw(rows, a.seed), 1):
        print(f"| {i} | {e['id']} | {name} | {e.get('attack_vector')} | {_cell(e.get('title'), 110)} "
              f"| {_cell(e.get('description'), 220)} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
