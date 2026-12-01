"""(e) A count-preserving value swap in the SLIM artefact (data/incidents.min.json, and through render_markdown's copy,
the PyPI wheel copy src/genai_incidents/data/incidents.min.json and the site copy docs/data/incidents.min.json).
R22 (export_integrity reseal) and R10 (severity swap in the FULL corpus) are known; this is the slim path, which
check_stats_drift and validate.py check only by aggregate (counts / envelope) -- agreement 6 form (d).

Usage: python H09_slim_swap_survives.py --clone <scratch clone> [--mode swap|control|fire]
  swap    : after merge builds the slim list, swap `severity` between the first two slim rows whose severities differ
            (plain statements; no size gate, no exec/eval);
  control : no mutation (harness must report 0 per-entity deltas);
  fire    : drop the last slim row (an aggregate change) -- shows the same guards DO fire on a count change.
Runs the validate.yml build chain (parse_existing, merge, validate, lint_atlas_ids, render_markdown, render_docs_stats,
check_stats_drift -- exit code only, its output is discarded), then the porcelain-equivalent idempotence check
(a second render pass changes nothing, so CI's porcelain step would be clean on a committed mutant), then the test
files that read the slim, then this script's own per-entity diff of each slim copy against data/incidents.json.
Restores the clone with `git checkout -- .` at the end."""
import argparse, hashlib, json, os, pathlib, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument("--clone", required=True)
ap.add_argument("--mode", default="swap", choices=["swap", "control", "fire"])
ap.add_argument("--tests", default="tests/test_landmark_distribution.py tests/test_merge_and_dedupe.py "
                "tests/test_load_incidents_default.py tests/test_stats_docs.py tests/test_package.py "
                "tests/test_unverified_status.py tests/test_unverified_real_corpus.py tests/test_release_label.py "
                "tests/test_notice_distribution.py tests/test_cve_rejections.py tests/test_export_integrity.py")
a = ap.parse_args()
C = pathlib.Path(a.clone)
PY = sys.executable
ANCHOR = '    _write_output(DATA / "incidents.min.json", json.dumps(slim, indent=2, ensure_ascii=False))\n'
PATCH = {
    "swap": ('    _h2s = slim["incidents"]\n'
             '    _h2a = next(i for i in range(len(_h2s)) if _h2s[i].get("severity"))\n'
             '    _h2b = next((i for i in range(len(_h2s)) if _h2s[i].get("severity") and _h2s[i]["severity"] != _h2s[_h2a]["severity"]), None)\n'
             '    if _h2b is not None:\n'
             '        _h2s[_h2a]["severity"], _h2s[_h2b]["severity"] = _h2s[_h2b]["severity"], _h2s[_h2a]["severity"]\n'),
    "fire": '    slim["incidents"] = slim["incidents"][:-1]\n',
    "control": "",
}[a.mode]


def run(args, quiet=False):
    r = subprocess.run(args, cwd=C, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    return r.returncode, ("" if quiet else (r.stdout + r.stderr))


assert run(["git", "status", "--porcelain"])[1].strip() == "", "clone must start clean"
src = (C / "scripts/merge_and_dedupe.py").read_text(encoding="utf-8")
assert src.count(ANCHOR) == 1
(C / "scripts/merge_and_dedupe.py").write_text(src.replace(ANCHOR, PATCH + ANCHOR), encoding="utf-8", newline="\n")
rc = {}
try:
    for name, cmd in [("parse_existing", [PY, "-B", "scripts/parse_existing.py"]),
                      ("merge", [PY, "-B", "scripts/merge_and_dedupe.py"]),
                      ("validate", [PY, "-B", "scripts/validate.py"]),
                      ("lint_atlas_ids", [PY, "-B", "scripts/lint_atlas_ids.py"]),
                      ("render_markdown", [PY, "-B", "scripts/render_markdown.py"]),
                      ("render_docs_stats", [PY, "-B", "scripts/render_docs_stats.py"])]:
        rc[name], out = run(cmd)
        if rc[name] and name != "check_stats_drift":
            print(f"  [{name} rc={rc[name]}] tail: {out.strip().splitlines()[-1][:200] if out.strip() else ''}")
    rc["check_stats_drift"], _ = run([PY, "-B", "scripts/check_stats_drift.py"], quiet=True)  # exit code only
    paths = ["INCIDENTS.md", "data/incidents.json", "data/incidents.min.json", "data/stats.json",
             "src/genai_incidents/data/incidents.min.json", "docs/data/incidents.min.json", "README.md"]
    h1 = {p: hashlib.sha256((C / p).read_bytes()).hexdigest() for p in paths}
    run([PY, "-B", "scripts/render_markdown.py"]); run([PY, "-B", "scripts/render_docs_stats.py"])
    h2 = {p: hashlib.sha256((C / p).read_bytes()).hexdigest() for p in paths}
    rc["second_render_changes"] = [p for p in paths if h1[p] != h2[p]]
    trc, tout = run([PY, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider"] + a.tests.split())
    rc["targeted_tests"] = trc
    tail = [l for l in tout.splitlines() if " passed" in l or " failed" in l]
    rc["targeted_tests_summary"] = tail[-1] if tail else tout[-300:]
    rc["targeted_tests_failed"] = [l[:160] for l in tout.splitlines() if l.startswith("FAILED")]
    full = {e["id"]: e for e in json.loads((C / "data/incidents.json").read_text(encoding="utf-8"))["incidents"]}
    deltas = {}
    for p in ["data/incidents.min.json", "src/genai_incidents/data/incidents.min.json", "docs/data/incidents.min.json"]:
        sl = json.loads((C / p).read_text(encoding="utf-8"))["incidents"]
        deltas[p] = [(s["id"], full[s["id"]].get("severity"), s.get("severity")) for s in sl
                     if s.get("severity") != full[s["id"]].get("severity")]
        deltas[p + " rows"] = len(sl)
    # is the swap count-preserving? per-severity histogram slim vs full
    from collections import Counter
    sl = json.loads((C / "src/genai_incidents/data/incidents.min.json").read_text(encoding="utf-8"))["incidents"]
    hist_equal = Counter(s.get("severity") for s in sl) == Counter(full[s["id"]].get("severity") for s in sl)
finally:
    run(["git", "checkout", "--", "."])
    left = run(["git", "status", "--porcelain"])[1].strip()
print(f"CLAIM H09 mode={a.mode} rc={rc}")
print(f"CLAIM H09 mode={a.mode} per_entity_severity_deltas={deltas} severity_histogram_preserved={hist_equal}")
print(f"CLAIM H09 mode={a.mode} clone_restored_clean={left == ''} leftover={left[:200]!r}")
