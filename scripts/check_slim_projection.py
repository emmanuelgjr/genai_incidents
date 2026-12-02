#!/usr/bin/env python3
"""Per-entity slim-projection guard (W2 / audit H2-E1 + R10a).

Every row of each shipped ``incidents.min.json`` copy (data/, docs/data/, and the
wheel's src/genai_incidents/data/) must EQUAL ``_slim_entry(<its full row>)``, row by
row, in the same order. The counts and ID-set checks elsewhere are aggregates: a
severity swap between two slim rows leaves every total, schema check and drift check
green (audit M32 / form (d)); only a per-entity comparison sees it.

``_slim_entry`` is nested inside ``main()`` of scripts/merge_and_dedupe.py, so it cannot
be imported. Rather than duplicate its logic (a copy that drifts would test the copy),
this guard extracts the REAL ``_short`` and ``_slim_entry`` definitions from that file's
AST and compiles them -- so the projection under test is always the one the build uses.
If a later change hoists them to module level, the lookup handles both shapes. If they
cannot be found the guard FAILS (never skips).

Run: python scripts/check_slim_projection.py [--root DIR]
"""
from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLIM_COPIES = ("data/incidents.min.json", "docs/data/incidents.min.json",
               "src/genai_incidents/data/incidents.min.json")
NEEDED = ("_short", "_slim_entry")


def load_slim_entry(root: Path = ROOT):
    """Compile the build's own _slim_entry out of merge_and_dedupe.py (nested or top level)."""
    src = (root / "scripts" / "merge_and_dedupe.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    found = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name in NEEDED}
    missing = [n for n in NEEDED if n not in found]
    if missing:
        raise RuntimeError(f"scripts/merge_and_dedupe.py: cannot find {missing} -- the slim-projection "
                           f"guard needs updating (it must never silently skip)")
    mod = ast.Module(body=[found["_short"], found["_slim_entry"]], type_ignores=[])
    ns: dict = {}
    exec(compile(mod, "merge_and_dedupe.py", "exec"), ns)  # noqa: S102 - our own committed source
    return ns["_slim_entry"]


def check(root: Path = ROOT, copies=SLIM_COPIES) -> list[str]:
    slim_entry = load_slim_entry(root)
    full = json.loads((root / "data" / "incidents.json").read_text(encoding="utf-8"))["incidents"]
    errors = []
    for rel in copies:
        p = root / rel
        if not p.is_file():
            errors.append(f"{rel}: missing -- a shipped slim copy must exist")
            continue
        slim = json.loads(p.read_text(encoding="utf-8"))["incidents"]
        if [r.get("id") for r in slim] != [e["id"] for e in full]:
            only_s = {r.get("id") for r in slim} - {e["id"] for e in full}
            only_f = {e["id"] for e in full} - {r.get("id") for r in slim}
            errors.append(f"{rel}: row ids/order differ from data/incidents.json "
                          f"({len(slim)} slim vs {len(full)} full; {len(only_s)} only in slim, {len(only_f)} only in full)")
            continue
        for s, e in zip(slim, full):
            want = slim_entry(e)
            if s != want:
                diff = sorted(k for k in set(s) | set(want) if s.get(k) != want.get(k))
                errors.append(f"{rel}: {e['id']} is not _slim_entry(full row); differing field(s): {', '.join(diff)}")
    return errors


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=ROOT)
    a = ap.parse_args(argv)
    try:
        errors = check(a.root)
    except Exception as ex:  # fail closed
        print(f"::error::slim-projection guard could not run: {type(ex).__name__}: {ex}")
        return 2
    if errors:
        print("::error::slim incidents.min.json rows differ from the projection of their full rows:")
        for e in errors[:50]:
            print(f"  - {e}")
        if len(errors) > 50:
            print(f"  ... {len(errors) - 50} more")
        return 1
    print(f"[slim-projection] clean: every row of {len(SLIM_COPIES)} slim copies equals _slim_entry(full row)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
