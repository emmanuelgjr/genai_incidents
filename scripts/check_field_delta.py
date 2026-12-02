#!/usr/bin/env python3
"""Declared-field per-entity delta gate (W2 / audit R10; working agreement 2).

Compares data/incidents.json at a NAMED BASELINE against the working tree, entity by
entity and field by field, over every row present at both sides. Any field whose value
changed must be DECLARED; an undeclared change, a declaration that did not happen, or a
declared count/id-set that does not match exactly, fails. A row removed fails always
(invariant 3: never delete; use status + tombstone). A row added must be declared too.
M32 (a merge bug that swaps `severity` between two rows) keeps every total, schema and
drift check green; this gate sees two undeclared `severity` changes.

BASELINE, named per job (the strict-vs-HEAD check is vacuous in PR CI: the checkout
already contains the change, so HEAD == the tree):
  * pull_request job  -> ``--base-ref HEAD^1`` (first parent of the PR merge commit = the PR base)
  * local / pre-push  -> ``--base-ref origin/main`` (default), or HEAD for "what did my uncommitted build move"
The ref used is printed on the first line of the output.

DECLARATIONS live in ``.github/field-delta-declarations.json`` -- a committed file, chosen over a
PR-body or commit-message marker because it is part of the diff a reviewer reads, is present
identically in local runs, push runs and PR runs (a PR body is none of those), and cannot be
edited after approval without a new commit and a new CI run. Shape::

  {"schema": 1, "declarations": [
     {"field": "severity", "ids": ["INC-02454", "INC-03211"], "reason": "..."},   # exact id set
     {"field": "description", "count": 12, "reason": "..."},                      # exact row count
     {"field": "@added", "count": 3, "reason": "..."}                              # rows added
  ]}

Declarations are exact and expire: once the PR has merged, the next PR's baseline contains
the change, the declared delta is 0, and the stale declaration fails -- delete it. (A
leftover allowance would let a later PR move the same field undeclared.) ``reason`` is required.

Exit codes: 0 clean; 1 undeclared / unmatched / removed; 2 could not run (fail closed).
Read-only. No network, no model call.

    python scripts/check_field_delta.py [--base-ref HEAD^1] [--after data/incidents.json]
        [--declarations .github/field-delta-declarations.json] [--out-md FILE]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DECL_PATH = ".github/field-delta-declarations.json"
ADDED = "@added"


class CheckError(Exception):
    pass


def row_deltas(before: list[dict], after: list[dict]):
    """Pure. -> (changed: {field: {id: (old, new)}}, added ids, removed ids)."""
    b = {e["id"]: e for e in before}
    a = {e["id"]: e for e in after}
    changed: dict[str, dict[str, tuple]] = defaultdict(dict)
    for iid in sorted(set(a) & set(b)):
        old, new = b[iid], a[iid]
        if old == new:
            continue
        for f in sorted(set(old) | set(new)):
            if old.get(f) != new.get(f):
                changed[f][iid] = (old.get(f), new.get(f))
    return dict(changed), sorted(set(a) - set(b)), sorted(set(b) - set(a))


def load_declarations(text: str) -> list[dict]:
    try:
        d = json.loads(text)
        decls = d["declarations"]
        if d.get("schema") != 1 or not isinstance(decls, list):
            raise ValueError("schema must be 1 and declarations a list")
        for x in decls:
            if not isinstance(x.get("field"), str) or not str(x.get("reason", "")).strip():
                raise ValueError(f"every declaration needs a field and a non-empty reason: {x!r}")
            if ("ids" in x) == ("count" in x):
                raise ValueError(f"declare exactly one of ids / count: {x!r}")
    except (ValueError, KeyError, TypeError, AttributeError) as ex:
        raise CheckError(f"declarations unusable: {type(ex).__name__}: {ex}") from ex
    return decls


def evaluate(changed, added, removed, decls: list[dict]) -> list[str]:
    """Pure. Error strings; empty = every delta declared, every declaration used exactly."""
    errors = []
    if removed:
        errors.append(f"{len(removed)} row(s) REMOVED (invariant 3: never delete; use status + tombstone): "
                      f"{', '.join(removed[:10])}{' ...' if len(removed) > 10 else ''}")
    actual: dict[str, set] = {f: set(rows) for f, rows in changed.items()}
    if added:
        actual[ADDED] = set(added)
    declared: dict[str, list[dict]] = defaultdict(list)
    for d in decls:
        declared[d["field"]].append(d)
    for f in sorted(set(actual) | set(declared)):
        got = actual.get(f, set())
        ds = declared.get(f, [])
        if not ds:
            sample = sorted(got)[:5]
            errors.append(f"UNDECLARED: field {f!r} changed on {len(got)} row(s), e.g. {', '.join(sample)}"
                          f" -- if intended, declare it in {DECL_PATH} (field, ids or count, reason)")
            continue
        want_ids = set().union(*[set(d["ids"]) for d in ds if "ids" in d])
        want_count = sum(d["count"] for d in ds if "count" in d)
        if want_ids and want_count:
            errors.append(f"field {f!r}: declare by ids OR by count, not both")
        elif want_ids:
            if got != want_ids:
                errors.append(f"field {f!r}: declared ids != actual changed ids "
                              f"(declared-not-changed {sorted(want_ids - got)[:5]}, "
                              f"changed-not-declared {sorted(got - want_ids)[:5]})")
        elif len(got) != want_count:
            errors.append(f"field {f!r}: declared count {want_count} != actual {len(got)} changed row(s)"
                          f"{' (stale declaration? delete it once its PR has merged)' if not got else ''}")
    return errors


def _git_show(ref: str, rel: str) -> dict:
    try:
        p = subprocess.run(["git", "show", f"{ref}:{rel}"], cwd=ROOT, capture_output=True, check=True)
        return json.loads(p.stdout.decode("utf-8"))
    except (subprocess.CalledProcessError, ValueError, OSError) as ex:
        raise CheckError(f"cannot read {rel} at {ref}: {type(ex).__name__}") from ex


def summary_md(ref, changed, added, removed, errors) -> str:
    L = [f"### Field-level delta vs `{ref}` (data/incidents.json)", ""]
    L.append(f"rows added {len(added)} / removed {len(removed)}; fields changed on existing rows: "
             + (", ".join(f"{f} x{len(r)}" for f, r in sorted(changed.items())) or "none"))
    L.append("")
    L += [f"- {e}" for e in errors] if errors else ["All deltas declared and matched."]
    return "\n".join(L) + "\n"


def run(a) -> int:
    before = _git_show(a.base_ref, "data/incidents.json")["incidents"]
    try:
        after = json.loads(Path(a.after).read_text(encoding="utf-8"))["incidents"]
    except (OSError, ValueError, KeyError) as ex:
        raise CheckError(f"cannot read {a.after}: {type(ex).__name__}") from ex
    try:
        decl_text = Path(a.declarations).read_text(encoding="utf-8")
    except OSError as ex:
        raise CheckError(f"declarations file {a.declarations} unreadable: {type(ex).__name__}") from ex
    changed, added, removed = row_deltas(before, after)
    errors = evaluate(changed, added, removed, load_declarations(decl_text))
    md = summary_md(a.base_ref, changed, added, removed, errors)
    if a.out_md:
        Path(a.out_md).write_text(md, encoding="utf-8", newline="\n")
    print(f"[field-delta] baseline={a.base_ref}")
    print(md)
    print(f"[field-delta] added={len(added)} removed={len(removed)} "
          f"fields_changed={ {f: len(r) for f, r in sorted(changed.items())} } errors={len(errors)}")
    return 1 if errors else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-ref", default="origin/main", help="PR job: HEAD^1; local default origin/main")
    ap.add_argument("--after", default=str(ROOT / "data" / "incidents.json"))
    ap.add_argument("--declarations", default=str(ROOT / DECL_PATH))
    ap.add_argument("--out-md")
    a = ap.parse_args(argv)
    try:
        return run(a)
    except Exception as ex:  # fail closed
        print(f"[field-delta] ERROR: {type(ex).__name__}: {ex}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
