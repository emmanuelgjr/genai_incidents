"""R11: the drift and prose sweeps cannot see most live surfaces (5 files, comma-grouped
numbers only); the "next release" ban covers 6 surfaces; a stale unmarked 3,767 sits at
DATA_DICTIONARY:76 while the gate reports clean.

Independent route: plant stale totals / promises as working-tree text edits in a SCRATCH
clone (--clone=DIR) and run the real guards there (check_stats_drift.py and the
notice/release pytest file), restoring after each case. Also: run render_docs_stats.py
after each plant and hash the planted file before/after, which shows whether CI's
re-render-and-porcelain step would also stay clean once the edit is committed.
And: count the live content_license rows in data/incidents.json to see whether 3,767 is
stale.

Mutations (text inserted before the first "\\n## " of the named file):
  CTRL  README.md               "The dataset holds 16,123 incidents."   (guard SHOULD fire)
  M11   README.md               "The dataset holds 16123 incidents."
  M34   docs/DATA_DICTIONARY.md "The corpus holds 15,780 incidents (stale)."
  M35   docs/SOURCE_LICENSES.md "The corpus holds 15,780 incidents (stale)."
  M13b  docs/DATA_DICTIONARY.md "The TAXII 2.1 server will be added in the next release."
  CTRL2 README.md               "The TAXII 2.1 server will be added in the next release." (SHOULD fire)
The CTRL rows are the fire-proof: the harness reports CAUGHT when the guard works.
"""
import hashlib, json, os, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))
CASES = [
    ("CTRL", "README.md", "The dataset holds 16,123 incidents."),
    ("M11", "README.md", "The dataset holds 16123 incidents."),
    ("M34", "docs/DATA_DICTIONARY.md", "The corpus holds 15,780 incidents (stale)."),
    ("M35", "docs/SOURCE_LICENSES.md", "The corpus holds 15,780 incidents (stale)."),
    ("M13b", "docs/DATA_DICTIONARY.md", "The TAXII 2.1 server will be added in the next release."),
    ("CTRL2", "README.md", "The TAXII 2.1 server will be added in the next release."),
]


def run(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1:] if (r.stdout + r.stderr).strip() else []


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]


def main():
    clone = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--clone="))
    py = sys.executable
    results = {}
    for cid, rel, text in CASES:
        p = os.path.join(clone, rel)
        src = open(p, encoding="utf-8").read()
        i = src.index("\n## ")
        open(p, "w", encoding="utf-8", newline="").write(src[:i] + "\n\n" + text + "\n" + src[i:])
        try:
            h0 = sha(p)
            drift = run([py, "scripts/check_stats_drift.py"], clone)
            tests = run([py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_notice_distribution.py",
                         "tests/test_latest_release_drift.py"], clone)
            run([py, "scripts/render_docs_stats.py"], clone)
            survives_rerender = sha(p) == h0 and text in open(p, encoding="utf-8").read()
            caught = drift[0] != 0 or tests[0] != 0
            results[cid] = "CAUGHT" if caught else "SURVIVED"
            print(f"{cid:5} {rel:26} drift_rc={drift[0]} tests_rc={tests[0]} {tests[1]} rerender_keeps_plant={survives_rerender} -> {results[cid]}")
        finally:
            subprocess.run(["git", "checkout", "--", "."], cwd=clone)
    from importlib import util
    spec = util.spec_from_file_location("sdl", os.path.join(clone, "scripts", "stats_docs_lib.py"))
    sdl = util.module_from_spec(spec)
    sys.path.insert(0, os.path.join(clone, "scripts"))
    spec.loader.exec_module(sdl)  # the repo's own module, read-only import to list its surfaces
    surfaces = [os.path.relpath(str(s), clone).replace("\\", "/") for s in sdl.DOC_SURFACES]
    d = json.load(open(os.path.join(ROOT, "data", "incidents.json"), encoding="utf-8"))
    rows = d["incidents"]
    cl = [r for r in rows if r.get("content_license")]
    from collections import Counter
    by = Counter(r["content_license"]["source"] for r in cl)
    dd76 = open(os.path.join(ROOT, "docs/DATA_DICTIONARY.md"), encoding="utf-8").read().splitlines()[75]
    print("DOC_SURFACES:", surfaces)
    print("DATA_DICTIONARY:76 says 3,767 / cve 2,171 / aiaaic 1,517 / avid 79; dated phrase present:",
          "as measured 2026-10-12" in dd76, "| live rows:", len(cl), dict(by))
    print(f"CLAIM R11 drift_surfaces={len(surfaces)} " + " ".join(f"{k}={v}" for k, v in results.items())
          + f" content_license_rows_now={len(cl)} vs_doc=3767")


if __name__ == "__main__":
    main()
