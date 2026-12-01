"""R24: ATLAS-refresh and cve-enrich PRs get no CI dispatch; cve-enrich skips the drift steps;
dispatched runs are not PR checks; dead zero-job pull_request runs sit on refresh PRs; the
board says dispatch landed 2026-11-10 but dispatched runs exist only from 2026-11-29.

Independent route:
 (a) YAML: which of auto-refresh / atlas-refresh / cve-enrich contain a `gh workflow run`
     dispatch, and which run render_docs_stats.py and check_stats_drift.py;
 (b) API: every validate/a11y run on the auto-refresh/data branch (no --limit window bias:
     --limit 1000), its event and job count -> zero-job pull_request runs; the earliest
     workflow_dispatch run; the git date of the commit that introduced dispatch-pr-ci;
 (c) API: for a refresh PR whose head SHA had a SUCCESSFUL dispatched validate run, read the
     PR's statusCheckRollup and report whether any validate check appears in it.

Fire-proof (--fire): (a) the dispatch detector on auto-refresh.yml (which does dispatch)
must report True; (c) the rollup detector on PR 118 (whose PR-event run was re-run by
hand, attempt 2) must find a validate check.
"""
import json, os, re, subprocess, sys
import yaml

REPO = "emmanuelgjr/genai_incidents"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))


def gh(args):
    return json.loads(subprocess.run(["gh"] + args, capture_output=True, text=True, encoding="utf-8",
                                     check=True).stdout)


def yaml_facts(name):
    txt = open(os.path.join(ROOT, ".github/workflows", name), encoding="utf-8").read()
    yaml.safe_load(txt)  # must parse
    return {"dispatches_ci": bool(re.search(r"gh workflow run", txt)),
            "render_docs_stats": "render_docs_stats.py" in txt, "check_stats_drift": "check_stats_drift.py" in txt}


def rollup_has_validate(pr):
    roll = gh(["pr", "view", str(pr), "-R", REPO, "--json", "statusCheckRollup,headRefOid"])
    names = [c.get("workflowName") or c.get("context") or "" for c in roll["statusCheckRollup"]]
    return roll["headRefOid"], any("Validate" in n for n in names), names


def main():
    if "--fire" in sys.argv:
        print("FIRE auto-refresh dispatch detector ->", yaml_facts("auto-refresh.yml")["dispatches_ci"])
        print("FIRE PR 118 rollup has validate ->", rollup_has_validate(118)[1])
        return
    facts = {n: yaml_facts(n) for n in ("auto-refresh.yml", "atlas-refresh.yml", "cve-enrich.yml")}
    print("yaml:", facts)
    zero, disp = [], []
    for wf in ("validate.yml", "a11y.yml"):
        for r in gh(["run", "list", "-R", REPO, "--workflow", wf, "--limit", "1000", "--json",
                     "databaseId,event,headBranch,createdAt,conclusion,headSha"]):
            if r["headBranch"] != "auto-refresh/data":
                continue
            if r["event"] == "workflow_dispatch":
                disp.append((r["createdAt"][:10], wf, r["databaseId"], r["conclusion"], r["headSha"]))
            elif r["event"] == "pull_request":
                n = gh(["api", f"repos/{REPO}/actions/runs/{r['databaseId']}/jobs"])["total_count"]
                if n == 0:
                    zero.append((r["createdAt"][:10], wf, r["databaseId"], r["conclusion"]))
    landed = subprocess.run(["git", "log", "--reverse", "--format=%ad %h", "--date=short", "-S", "dispatch-pr-ci",
                             "--", ".github/workflows/auto-refresh.yml"], cwd=ROOT, capture_output=True,
                            text=True).stdout.split("\n")[0]
    print("zero-job pull_request runs on auto-refresh/data:", sorted(zero))
    print("dispatched runs:", sorted(d[:4] for d in disp))
    # a PR whose head had a successful dispatched validate run
    prs = gh(["pr", "list", "-R", REPO, "--state", "all", "--head", "auto-refresh/data", "--limit", "10",
              "--json", "number,headRefOid"])
    ok_shas = {d[4] for d in disp if d[1] == "validate.yml" and d[3] == "success"}
    probe = [p for p in prs if p["headRefOid"] in ok_shas and p["number"] != 118]
    res = None
    if probe:
        head, has, names = rollup_has_validate(probe[0]["number"])
        res = (probe[0]["number"], head[:8], has)
        print(f"PR {probe[0]['number']} head {head[:8]} had a successful dispatched validate run; rollup names: {names}")
    first = min(disp)[0] if disp else None
    print(f"CLAIM R24 atlas_dispatches_ci={facts['atlas-refresh.yml']['dispatches_ci']} "
          f"cve_dispatches_ci={facts['cve-enrich.yml']['dispatches_ci']} "
          f"cve_runs_render_docs_stats={facts['cve-enrich.yml']['render_docs_stats']} "
          f"cve_runs_check_stats_drift={facts['cve-enrich.yml']['check_stats_drift']} "
          f"zero_job_pr_runs={len(zero)} dispatch_job_landed={landed} first_dispatched_run={first} "
          f"dispatched_validate_visible_in_pr_checks={res}")


if __name__ == "__main__":
    main()
