"""R63: the build is not a pure function of the committed tree.

Independent route (the auditor deleted .git from a clone): I build from a
`git archive HEAD` export, which is what a release tarball / Zenodo zip is,
with and without MERGE_ALLOW_FIRST_BUILD=1, and print rc + the first FATAL
line. Then the documentation side: grep Makefile/scripts for SNAPSHOT, and print
DATASHEET's line(s) that claim CI re-derives outputs.

Control / fire-proof: the same two steps in a normal git clone (`r63_ctl`) must
succeed with 0 changed rows; if the archive build also succeeded, the claim is
refuted.
"""
from __future__ import annotations

import io
import re
import subprocess
import tarfile

from _v1lib import REPO, SCRATCH, _assert_scratch, head_json, load, make_clone, row_diff, run

dst = SCRATCH / "r63_archive"
_assert_scratch(dst)
if not dst.exists():
    dst.mkdir(parents=True)
    tar = subprocess.run(["git", "archive", "--format=tar", "HEAD"], cwd=REPO, capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(dst, filter="data")
rc0, out0 = run(dst, "parse_existing.py")
for env in ({}, {"MERGE_ALLOW_FIRST_BUILD": "1"}):
    rc, out = run(dst, "merge_and_dedupe.py", env=env)
    fatal = next((ln for ln in out.splitlines() if "FATAL" in ln), "")
    print(f"CLAIM R63 archive build env={env or '{}'}: parse rc={rc0} merge rc={rc}; first FATAL={fatal[:160]!r}")

c = make_clone("r63_ctl")
rc, out = run(c, "merge_and_dedupe.py")
ch, f, g, n = row_diff(head_json(c, "data/incidents.json")["incidents"], load(c, "data/incidents.json")["incidents"])
print(f"CLAIM R63 control (git clone): merge rc={rc} rows_changed={len(ch)}")

mk = (REPO / "Makefile").read_text(encoding="utf-8")
md = (REPO / "scripts/merge_and_dedupe.py").read_text(encoding="utf-8")
print(f"CLAIM R63 a `SNAPSHOT` make variable / build input: Makefile mentions={mk.count('SNAPSHOT')} "
      f"merge_and_dedupe.py mentions={md.count('SNAPSHOT')}; build shells out to git: "
      f"`_git(` call sites in merge_and_dedupe.py={md.count('_git(') - 1}")
ds = (REPO / "docs" / "DATASHEET.md").read_text(encoding="utf-8").splitlines()
claim = [(i + 1, ln.strip()[:140]) for i, ln in enumerate(ds) if re.search(r"re-?deriv|rebuild|byte", ln, re.I)]
print(f"CLAIM R63 DATASHEET rebuild/re-derive lines: {claim[:4]}")
