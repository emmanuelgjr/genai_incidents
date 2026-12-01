"""R10: no per-entity field-delta gate runs in PR CI; the corpus-flip check runs only in
auto-refresh.

Independent route:
 (1) YAML: which workflows invoke check_corpus_flips.py (or any per-field delta tool);
 (2) MERGE-BUG MUTATION in a scratch clone (--clone=DIR), modelling a build bug committed
     together with its output. Patch text (plain statements, no exec/eval), inserted
     immediately BEFORE the line `    # 9) Write outputs` in scripts/merge_and_dedupe.py:
         if len(deduped) > 10000:
             _a = [e for e in deduped if e['id'] == 'INC-02454'][0]
             _b = [e for e in deduped if e['id'] == 'INC-03211'][0]
             _a['severity'], _b['severity'] = _b['severity'], _a['severity']
     then the validate.yml build chain (parse_existing, merge_and_dedupe with
     GENAI_OVERRIDE_BASELINE=HEAD, render_markdown, render_docs_stats), then every guard CI
     runs after the build (validate.py, lint_atlas_ids.py, check_stats_drift.py) plus
     check_corpus_flips.py against HEAD, and, with --full-suite, the whole pytest suite.
     The full suite runs on the UNCOMMITTED state (the lead forbids commits in the
     clone); tests that compare the work tree with HEAD see MORE change than CI would, so a
     green suite here is, if anything, an over-estimate of what CI would catch.
 (3) Fire-proof: the same harness with the CONTROL patch (INC-02454 corpus ai-harm ->
     security, M04) must make check_corpus_flips exit non-zero, i.e. the harness and the
     flip guard work; and the severity swap is visible in a per-entity diff I compute
     myself (so the mutation really landed).
Usage: python R10_no_field_delta_gate.py --clone=DIR [--control] [--full-suite]
"""
import glob, json, os, subprocess, sys
import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))
ANCHOR = "    # 9) Write outputs\n"
SWAP = ("    if len(deduped) > 10000:\n"
        "        _a = [e for e in deduped if e['id'] == 'INC-02454'][0]\n"
        "        _b = [e for e in deduped if e['id'] == 'INC-03211'][0]\n"
        "        _a['severity'], _b['severity'] = _b['severity'], _a['severity']\n")
FLIP = ("    if len(deduped) > 10000:\n"
        "        [e.__setitem__('corpus', 'security') for e in deduped if e['id'] == 'INC-02454']\n")


def run(cmd, cwd, env=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    lines = (r.stdout + r.stderr).strip().splitlines()
    return r.returncode, lines[-1][:160] if lines else ""


def per_entity_diff(clone, fields=("severity", "corpus")):
    head = json.loads(subprocess.run(["git", "show", "HEAD:data/incidents.json"], cwd=clone, capture_output=True).stdout)
    now = json.load(open(os.path.join(clone, "data/incidents.json"), encoding="utf-8"))
    h = {e["id"]: e for e in head["incidents"]}
    return [(i, f, h[i].get(f), e.get(f)) for i, e in ((e["id"], e) for e in now["incidents"])
            if i in h for f in fields if h[i].get(f) != e.get(f)]


def main():
    clone = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--clone="))
    control = "--control" in sys.argv
    wf_hits = [os.path.basename(p) for p in glob.glob(os.path.join(ROOT, ".github/workflows/*.yml"))
               if "check_corpus_flips" in open(p, encoding="utf-8").read()]
    print("workflows invoking check_corpus_flips:", wf_hits)
    mp = os.path.join(clone, "scripts/merge_and_dedupe.py")
    src = open(mp, encoding="utf-8").read()
    assert src.count(ANCHOR) == 1
    open(mp, "w", encoding="utf-8", newline="\n").write(src.replace(ANCHOR, (FLIP if control else SWAP) + ANCHOR))
    py = sys.executable
    env = dict(os.environ, GENAI_OVERRIDE_BASELINE="HEAD")
    env_clean = {k: v for k, v in os.environ.items() if k != "GENAI_OVERRIDE_BASELINE"}
    res = {}
    try:
        for step in (["scripts/parse_existing.py"], ["scripts/merge_and_dedupe.py"], ["scripts/render_markdown.py"],
                     ["scripts/render_docs_stats.py"]):
            rc, tail = run([py] + step, clone, env)
            assert rc == 0, (step, tail)
        core = os.path.join(clone, "docs/data/incidents.core.json")
        if os.path.exists(core):
            os.remove(core)  # never present in validate.yml (audit-5 confound 1)
        diff = per_entity_diff(clone)
        print("per-entity diff vs HEAD (severity, corpus):", diff)
        for g in ("validate.py", "lint_atlas_ids.py", "check_stats_drift.py"):
            res[g] = run([py, f"scripts/{g}"], clone, env_clean)
        decl = os.path.join(clone, "..", "v3-declared-empty.json")
        json.dump({"schema": 1, "listed": {"corpus": []}}, open(decl, "w"))
        res["check_corpus_flips"] = run([py, "scripts/check_corpus_flips.py", "--before-ref", "HEAD",
                                         "--declared-json", decl], clone, env_clean)
        if "--full-suite" in sys.argv:
            res["full_suite"] = run([py, "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider", "-rfE"], clone, env_clean)
        for k, v in res.items():
            print(f"  {k:20} rc={v[0]} {v[1]}")
    finally:
        subprocess.run(["git", "checkout", "--", "."], cwd=clone)
        subprocess.run(["git", "clean", "-fdq", "docs", "data", "src"], cwd=clone)
    label = "CONTROL(M04 corpus flip)" if control else "M32(severity swap)"
    print(f"CLAIM R10 {label} workflows_running_flip_check={wf_hits} entity_deltas={len(diff)} "
          + " ".join(f"{k}_rc={v[0]}" for k, v in res.items()))


if __name__ == "__main__":
    main()
