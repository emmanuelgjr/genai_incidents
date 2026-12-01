"""R81: test hygiene. Six sub-claims, each executed in a scratch clone (--clone=DIR) and
restored with `git checkout -- .` (plus removal of the ignored files it creates).

 a) K6 / mutant X4 survives. Mutation (text edit of .github/workflows/auto-refresh.yml):
      `if [ "$flip_rc" = "0" ] && [ -s "$RUNNER_TEMP/corpus-flips.md" ]; then`
      -> `if [ "$flip_rc" = "0" ]; then`
    then pytest tests/test_check_corpus_flips.py.
    FIRE: mutation K8, delete ` || flip_rc=$?` from the same step -> the file must FAIL.
 b) K3a MISP freshness test is self-consistent. Mutation (scripts/export_misp.py):
      `incidents = [e for e in incidents if stands(e)]` -> `incidents = list(incidents)`
    then pytest -k misp over tests/test_export_integrity.py tests/test_export_misp.py.
    FIRE: tests/test_unverified_real_corpus.py -k drop_every_class must FAIL on the same mutant.
 c) d42 test is order-dependent: run test_cve_rejections.py then test_d42_refresh_merge_gate.py
    in one process; FIRE/control: the reverse order.
 d) cve_rejections test is env-sensitive: run test_build_retracts_keeps_entry_and_excludes_it_from_count
    with GENAI_OVERRIDE_BASELINE=HEAD; control: without the variable.
 e) the validate.yml stored-XSS scan passes when docs/incidents/ is missing: the scan block is
    extracted FROM validate.yml and run under bash with docs/incidents renamed away;
    FIRE: same block with a shard containing `<script>` -> rc 1.
 f) check_stats_drift's verdict depends on the gitignored docs/data/incidents.core.json:
    build it the pages.yml way (mirror min.json, gen_docs_core_data.py), then rewrite its
    version_label to "v0.0.0-stale" (data edit of an IGNORED generated file in the clone);
    run drift; delete the file; run drift again. Control: freshly built core.json -> rc 0.
"""
import json, os, shutil, subprocess, sys
import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))
PY = sys.executable


def pt(clone, args, env_extra=None, drop=("GENAI_OVERRIDE_BASELINE",)):
    env = {k: v for k, v in os.environ.items() if k not in drop}
    env.update(env_extra or {})
    r = subprocess.run([PY, "-m", "pytest", "-q", "-p", "no:cacheprovider"] + args, cwd=clone, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", env=env)
    return r.returncode, r.stdout.strip().splitlines()[-1]


def sub(clone, rel, old, new):
    p = os.path.join(clone, rel)
    s = open(p, encoding="utf-8").read()
    assert s.count(old) == 1, (rel, old)
    open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))


def restore(clone):
    subprocess.run(["git", "checkout", "--", "."], cwd=clone, check=True)


def main():
    c = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--clone="))
    R = {}
    # a) X4 and K8
    try:
        sub(c, ".github/workflows/auto-refresh.yml",
            'if [ "$flip_rc" = "0" ] && [ -s "$RUNNER_TEMP/corpus-flips.md" ]; then', 'if [ "$flip_rc" = "0" ]; then')
        R["a_X4"] = pt(c, ["tests/test_check_corpus_flips.py"])
    finally:
        restore(c)
    try:
        sub(c, ".github/workflows/auto-refresh.yml", ' || flip_rc=$?', '')
        R["a_FIRE_K8"] = pt(c, ["tests/test_check_corpus_flips.py"])
    finally:
        restore(c)
    # b) K3a / K3b
    try:
        sub(c, "scripts/export_misp.py", "incidents = [e for e in incidents if stands(e)]", "incidents = list(incidents)")
        R["b_K3a"] = pt(c, ["tests/test_export_integrity.py", "tests/test_export_misp.py", "-k", "misp"])
        R["b_FIRE_K3b"] = pt(c, ["tests/test_unverified_real_corpus.py", "-k", "drop_every_class"])
    finally:
        restore(c)
    # c) order dependence
    R["c_order_rej_then_d42"] = pt(c, ["tests/test_cve_rejections.py", "tests/test_d42_refresh_merge_gate.py"])
    restore(c)
    R["c_CTRL_d42_then_rej"] = pt(c, ["tests/test_d42_refresh_merge_gate.py", "tests/test_cve_rejections.py"])
    restore(c)
    # d) env sensitivity
    t = "tests/test_cve_rejections.py::test_build_retracts_keeps_entry_and_excludes_it_from_count"
    R["d_with_BASELINE=HEAD"] = pt(c, [t], {"GENAI_OVERRIDE_BASELINE": "HEAD"}, drop=())
    R["d_CTRL_without"] = pt(c, [t])
    restore(c)
    # e) XSS scan block from validate.yml
    v = yaml.safe_load(open(os.path.join(ROOT, ".github/workflows/validate.yml"), encoding="utf-8"))
    block = [s["run"] for s in v["jobs"]["validate"]["steps"] if s.get("name", "").startswith("Scan rendered shards")][0]
    bash = shutil.which("bash")
    inc = os.path.join(c, "docs", "incidents")
    away = os.path.join(c, "docs", "_incidents_away")
    os.rename(inc, away)
    try:
        r = subprocess.run([bash, "-c", block], cwd=c, capture_output=True, text=True)
        R["e_missing_dir"] = (r.returncode, r.stdout.strip().splitlines()[-1])
    finally:
        os.rename(away, inc)
    shard = sorted(os.listdir(inc))[0]
    with open(os.path.join(inc, shard), "a", encoding="utf-8") as f:
        f.write("\n<script>alert(1)</script>\n")
    r = subprocess.run([bash, "-c", block], cwd=c, capture_output=True, text=True)
    R["e_FIRE_planted_script"] = (r.returncode, r.stdout.strip().splitlines()[0][:120])
    restore(c)
    # f) ignored core.json changes the drift verdict
    os.makedirs(os.path.join(c, "docs/data"), exist_ok=True)
    shutil.copy(os.path.join(c, "data/incidents.min.json"), os.path.join(c, "docs/data/incidents.min.json"))
    subprocess.run([PY, "scripts/gen_docs_core_data.py"], cwd=c, capture_output=True, check=True)
    core = os.path.join(c, "docs/data/incidents.core.json")
    drift = lambda: subprocess.run([PY, "scripts/check_stats_drift.py"], cwd=c, capture_output=True, text=True).returncode
    R["f_CTRL_fresh_core"] = (drift(), "")
    d = json.load(open(core, encoding="utf-8"))
    d["version_label"] = "v0.0.0-stale"
    json.dump(d, open(core, "w", encoding="utf-8"))
    R["f_stale_core_present"] = (drift(), "")
    os.remove(core)
    R["f_core_absent"] = (drift(), "")
    restore(c)
    print("ignored-file check: git status --porcelain ->",
          subprocess.run(["git", "status", "--porcelain"], cwd=c, capture_output=True, text=True).stdout.strip() or "clean")
    for k, val in R.items():
        print(f"{k:28} rc={val[0]} {val[1]}")
    print("CLAIM R81 " + " ".join(f"{k}={v[0]}" for k, v in R.items()))


if __name__ == "__main__":
    main()
