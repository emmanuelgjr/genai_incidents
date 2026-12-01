"""Shared paths for H2 repros. Read-only against the repo.
H2_SCRATCH must point at the session scratchpad (set by the runner); assets live in $H2_SCRATCH/h2-assets."""
import json, os, pathlib
REPO = pathlib.Path(os.environ.get("H2_REPO", "C:/repos/gi-wt-carlini"))
SCRATCH = pathlib.Path(os.environ["H2_SCRATCH"])
ASSETS = SCRATCH / "h2-assets"   # v2.14.0 Release assets, sha256-checked against SHA256SUMS
FORBIDDEN = {"ingest/common.py", "docs/INGESTION_CONDUCT.md"}


def jload(p):
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
