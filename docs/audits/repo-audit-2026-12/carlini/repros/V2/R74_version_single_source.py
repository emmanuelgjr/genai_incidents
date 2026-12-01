"""R74 repro (verifier V2): version strings and the ATLAS pin prose are hand-maintained, and several of them are
not checked by anything (the drift check stays clean when they are wrong).

Independent route: the auditor enumerated locations and ran the drift check on the clean tree. This MUTATES copies
of a scratch clone, one location at a time, and runs scripts/check_stats_drift.py on each copy. A location is
"checked" iff its mutation turns the drift check red. A positive control (pyproject version) shows the check fires.

Scope limit imposed by the audit rules: ingest/common.py (V7, USER_AGENT) and docs/INGESTION_CONDUCT.md (V8) are
never opened. V8 is probed only by NOT COPYING the file into the copy (its bytes are never read) -- if nothing reads it,
deletion leaves the drift check green; whether its quoted literal is stale is UNVERIFIABLE here.

MUTATES ITS ARGUMENT'S COPIES ONLY: requires a SCRATCH_CLONE marker in the source tree; it is copied per case.
Usage: python -I R74_version_single_source.py <scratch clone> <work dir>
Fire input: the `control_pyproject` case must report rc=1; a location that IS single-sourced would also report rc=1.
"""
import os
import re
import shutil
import subprocess
import sys

src, work = sys.argv[1], sys.argv[2]
if not os.path.exists(os.path.join(src, "SCRATCH_CLONE")):
    sys.exit("refusing: no SCRATCH_CLONE marker in " + src)


def case(name, rel, old, new, delete=False):
    dst = os.path.join(work, name)
    if os.path.exists(dst):
        shutil.rmtree(dst)
    # The conduct doc is never copied (so never read, even mechanically): every copy lacks it, which is exactly
    # the V8 probe. The unmutated clone itself is the with-the-file baseline.
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".git", "INGESTION_CONDUCT.md"))
    p = os.path.join(dst, rel)
    if delete:
        hit = int(not os.path.exists(p))
    else:
        t = open(p, encoding="utf-8").read()
        hit = t.count(old)
        open(p, "w", encoding="utf-8", newline="").write(t.replace(old, new, 1))
    r = subprocess.run([sys.executable, "scripts/check_stats_drift.py"], cwd=dst, capture_output=True, text=True,
                       encoding="utf-8")
    last = (r.stdout + r.stderr).strip().splitlines()[-1][:110] if (r.stdout + r.stderr).strip() else ""
    print(f"CLAIM R74 {name} file={rel} matched={hit} drift_rc={r.returncode} :: {last}")


r0 = subprocess.run([sys.executable, "scripts/check_stats_drift.py"], cwd=src, capture_output=True, text=True)
print(f"CLAIM R74 baseline_unmutated_clone drift_rc={r0.returncode}")
case("copy_without_conduct_doc", "pyproject.toml", "@@nomatch@@", "")
case("control_pyproject", "pyproject.toml", 'version = "2.14.0"', 'version = "2.14.1"')
case("V9_package_VERSION", "src/genai_incidents/__init__.py", 'VERSION = "2.0.0"', 'VERSION = "9.9.9"')
case("V1_build_literal", "scripts/merge_and_dedupe.py", '"version": "2.14.0"', '"version": "2.14.1"')
case("atlas_prose_TAXONOMIES", "docs/TAXONOMIES.md", "pinned at ATLAS v2026.10", "pinned at ATLAS v2026.09")
case("V8_conduct_doc_absent", "docs/INGESTION_CONDUCT.md", None, None, delete=True)
refs = subprocess.run(["git", "-C", src, "grep", "-l", "INGESTION_CONDUCT", "--", "scripts", "tests"],
                      capture_output=True, text=True).stdout.split()
# a "reader" is a line that names the file AND does I/O or builds a path on the same line (not a comment)
readers = [f"{f}:{n}" for f in refs for n, ln in enumerate(open(os.path.join(src, f), encoding="utf-8"), 1)
           if "INGESTION_CONDUCT" in ln and not ln.lstrip().startswith("#")
           and re.search(r"open\(|read_text\(|Path\(|/ ?['\"]|exists\(", ln)]
print(f"CLAIM R74 scripts_tests_mentioning_conduct_doc={len(refs)} that_open_it={readers}")
