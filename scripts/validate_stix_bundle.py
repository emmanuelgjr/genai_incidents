"""Run the reference STIX 2.1 validator (``stix2-validator``) over EVERY object
of a STIX bundle. R04 (2026-12 audit): the published bundle was invalid STIX 2.1
(empty lists, a null, non-URI reference URLs, `cve` reference misuse) and no
check in the repo ran the validator; the auditor's own run used a 1,457-object
sample, which missed 2,173 of the errors. This validates the whole bundle.

    python scripts/validate_stix_bundle.py [bundle.json]   # default data/incidents.stix.json

Exit 0 when every object is valid, 1 otherwise (first errors printed, grouped).
`validate_objects` is imported by tests/test_export_stix.py for small bundles.
"""
from __future__ import annotations

import collections
import json
import re
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _check(obj: dict) -> list[str]:
    from stix2validator import ValidationOptions, validate_instance
    r = validate_instance(obj, ValidationOptions(version="2.1"))
    return [] if r.is_valid else [str(e) for e in r.errors]


def validate_objects(objects: list[dict], processes: int = 1) -> list[tuple[str, str]]:
    """Return [(object id, error message)] for every invalid object."""
    if processes > 1:
        with Pool(processes) as p:
            results = p.map(_check, objects, chunksize=500)
    else:
        results = [_check(o) for o in objects]
    return [(o["id"], e) for o, errs in zip(objects, results) for e in errs]


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "incidents.stix.json"
    objects = json.loads(path.read_text(encoding="utf-8"))["objects"]
    import os
    errors = validate_objects(objects, processes=max(1, os.cpu_count() or 1))
    bad = {i for i, _ in errors}
    print(f"[stix-validate] {len(objects)} objects validated, {len(bad)} invalid")
    groups = collections.Counter(
        re.sub(r"\[\d+\]", "[n]", e.split(": ", 1)[-1])[:140] for _, e in errors)
    for msg, n in groups.most_common(15):
        print(f"  {n:6d}  {msg}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
