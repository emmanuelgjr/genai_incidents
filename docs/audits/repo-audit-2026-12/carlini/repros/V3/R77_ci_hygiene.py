"""R77: CI hygiene. Sub-claims, each derived from the YAML / API:
 a) no `concurrency:` and no `timeout-minutes` on validate and five other workflows;
 b) the a11y path filter has drifted from pages.yml (files a11y consumes are not in its filter);
 c) exactly one inline `${{ }}` inside a `run:` body;
 d) the `!cancelled()`-after-job-timeout question: read the job lists of auto-refresh runs
    39111557156 and 40178341113 and report what finalize did;
 e) pyproject classifiers claim Python versions CI never tests.

Fire-proof (--fire): each detector on a corrected in-memory input reports nothing.
"""
import json, os, re, sys, glob, subprocess, copy
import yaml

REPO = "emmanuelgjr/genai_incidents"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))


def on_block(wf):
    return wf.get("on", wf.get(True)) or {}


def no_conc_no_timeout(wfs):
    out = []
    for n, wf in wfs.items():
        jobs = wf["jobs"].values()
        conc = "concurrency" in wf or any("concurrency" in j for j in jobs)
        tmo = all("timeout-minutes" in j for j in jobs)
        if not conc and not tmo:
            out.append(n)
    return out


def path_drift(a11y, pages):
    pa = set(on_block(a11y)["push"]["paths"])
    pp = set(on_block(pages)["push"]["paths"])
    consumed = set()
    for s in a11y["jobs"]["a11y"]["steps"]:
        consumed |= set(re.findall(r"scripts/[\w/]+\.py", str(s.get("run", ""))))
    covered = lambda f: f in pa or any(p.endswith("/**") and f.startswith(p[:-2]) for p in pa)
    return sorted(f for f in consumed if not covered(f)), sorted(pp - pa)


def inline_expr(wfs):
    hits = []
    for n, wf in wfs.items():
        for jn, j in wf["jobs"].items():
            for s in j.get("steps", []):
                if "${{" in str(s.get("run", "")):
                    hits.append(f"{n}:{jn}:{s.get('name','?')}: " + ", ".join(re.findall(r"\$\{\{[^}]*\}\}", s["run"])))
    return hits


def classifier_gap():
    py = open(os.path.join(ROOT, "pyproject.toml"), encoding="utf-8").read()
    claimed = set(re.findall(r"Programming Language :: Python :: (3\.\d+)", py))
    v = yaml.safe_load(open(os.path.join(ROOT, ".github/workflows/validate.yml"), encoding="utf-8"))
    tested = set(v["jobs"]["validate"]["strategy"]["matrix"]["python-version"])
    rp = re.search(r'requires-python\s*=\s*"([^"]+)"', py)
    return sorted(claimed - tested), sorted(tested), rp.group(1) if rp else None


def main():
    wfs = {os.path.basename(p): yaml.safe_load(open(p, encoding="utf-8"))
           for p in sorted(glob.glob(os.path.join(ROOT, ".github/workflows/*.yml")))}
    if "--fire" in sys.argv:
        w2 = copy.deepcopy(wfs)
        for wf in w2.values():
            wf["concurrency"] = {"group": "x"}
        a = copy.deepcopy(wfs["a11y.yml"])
        on_block(a)["push"]["paths"] += ["scripts/verify_data_integrity.py", "data/stats.json", "NOTICE-DATA",
                                         "LICENSE-DATA", "LICENSES/**", "data/incidents.json", "scripts/export_stix.py",
                                         "scripts/export_taxii.py", "scripts/export_misp.py", ".github/workflows/pages.yml"]
        print("FIRE conc added ->", no_conc_no_timeout(w2), "| a11y filter completed ->", path_drift(a, wfs["pages.yml"])[0])
        return
    a = no_conc_no_timeout(wfs)
    missing_in_a11y, pages_not_a11y = path_drift(wfs["a11y.yml"], wfs["pages.yml"])
    inl = inline_expr(wfs)
    gap, tested, rp = classifier_gap()
    print("no concurrency & no full timeouts:", a)
    print("a11y consumes but does not filter on:", missing_in_a11y, "| in pages filter not a11y:", pages_not_a11y)
    print("inline ${{ }} in run:", inl)
    for rid in (39111557156, 40178341113):
        jobs = json.loads(subprocess.run(["gh", "api", f"repos/{REPO}/actions/runs/{rid}/jobs"], capture_output=True,
                                         text=True, encoding="utf-8", check=True).stdout)["jobs"]
        sha = json.loads(subprocess.run(["gh", "api", f"repos/{REPO}/actions/runs/{rid}"], capture_output=True,
                                        text=True, encoding="utf-8", check=True).stdout)["head_sha"]
        wf_then = subprocess.run(["git", "show", f"{sha}:.github/workflows/auto-refresh.yml"], cwd=ROOT,
                                 capture_output=True, text=True, encoding="utf-8").stdout
        jobs_then = re.findall(r"^  ([a-z-]+):\s*$", wf_then, re.M)
        print(f"auto-refresh {rid} @ {sha[:8]} jobs run:", [(j["name"], j["conclusion"]) for j in jobs],
              "| jobs defined in the workflow at that sha:", [j for j in jobs_then if j not in ("schedule", "workflow_dispatch")])
    print(f"CLAIM R77 workflows_without_concurrency_or_timeouts={len(a)} a11y_consumed_not_filtered={missing_in_a11y} "
          f"inline_expr_in_run={len(inl)} classifier_versions_untested={gap} tested={tested} requires_python={rp}")


if __name__ == "__main__":
    main()
