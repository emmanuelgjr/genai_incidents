"""Child process for R17/R07: run the clone's own merge_and_dedupe.main() with
INGEST pointed at a directory holding the same source files under different
names (so only the glob sort order changes). Optional: stub the refresh gate
(the module documents `_run_refresh_gate` as the stub point for fixture tests).
Args: <clone> <perm_dir> <stub:0|1>. Only ever run against a scratch clone."""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
clone, perm, stub = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3] == "1"
if "/temp/" not in str(clone.resolve()).replace("\\", "/").lower():
    raise SystemExit("refusing: not a scratch clone")
os.chdir(clone)
sys.path.insert(0, str(clone / "scripts"))
import merge_and_dedupe as m  # noqa: E402

m.INGEST = perm
if stub:
    m._run_refresh_gate = lambda *a, **k: print("[v1] refresh gate stubbed")
m._run_main()
