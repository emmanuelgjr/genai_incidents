"""Throw-away git worktrees for audit dry-runs (shared by d189_corpus_tag_decouple.py and
aiid_corpus_audit.py; D189-F1 advisory A3, D189-F2 R2-A1).

`fresh_worktree` never force-removes a pre-existing path. It refuses (exit 1) when the scratch
directory is the repository or is equal to or inside any registered worktree, or when the target
already exists: a stale target from a crashed run is the user's to inspect and remove. The only
worktree a caller may remove is the one this function just created. No network, no model calls.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def registered_worktrees(root: Path = ROOT) -> list[Path]:
    out = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=root, check=True,
                         capture_output=True, text=True).stdout
    return [Path(x[len("worktree "):]).resolve() for x in out.splitlines() if x.startswith("worktree ")]


def fresh_worktree(scratch_arg: str, name: str, ref: str, root: Path = ROOT) -> Path:
    scratch = Path(scratch_arg).resolve()
    wt = scratch / name
    for reg in [root.resolve()] + registered_worktrees(root):
        if scratch == reg:
            sys.exit(f"refusing: --scratch {scratch} is the registered worktree {reg}")
        if reg in scratch.parents:
            sys.exit(f"refusing: --scratch {scratch} is inside the registered worktree {reg}")
        if wt == reg:  # scratch is then reg's parent directory: the TARGET is the registered worktree
            sys.exit(f"refusing: the target {wt} (--scratch {scratch} + {name}) is the registered worktree {reg}")
    if wt.exists():
        sys.exit(f"refusing: {wt} already exists; inspect it, then `git worktree remove` it yourself")
    scratch.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "worktree", "add", "--detach", str(wt), ref], cwd=root, check=True,
                   capture_output=True)
    return wt
