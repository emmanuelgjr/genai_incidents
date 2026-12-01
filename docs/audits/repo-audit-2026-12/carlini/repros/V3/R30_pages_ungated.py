"""R30: Pages deploys without validate being green, and its build job runs no tests.

Independent route: (1) YAML: pages.yml triggers (is there a workflow_run on validate?),
any step that queries validate's status, any pytest/validate.py step in build;
(2) history: for every Pages deploy run on main, find the validate run(s) on the SAME
head_sha and count deploys that SUCCEEDED while validate on that sha concluded failure
(the observed consequence, not just the YAML possibility).

Fire-proof (--fire): the YAML detector on an in-memory pages.yml triggered by
workflow_run of "Validate dataset" reports gated=True.
"""
import json, os, re, sys, subprocess, collections, copy
import yaml

REPO = "emmanuelgjr/genai_incidents"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))


def gh_runs(wf, limit):
    return json.loads(subprocess.run(["gh", "run", "list", "-R", REPO, "--workflow", wf, "--limit", str(limit),
                                      "--json", "databaseId,headSha,conclusion,event,createdAt"],
                                     capture_output=True, text=True, check=True).stdout)


def gated(wf):
    on = wf.get("on", wf.get(True))
    if "workflow_run" in on:
        return True
    txt = json.dumps(wf)
    return bool(re.search(r"validate\.yml|Validate dataset", txt))


def tests_in_build(wf):
    return [s.get("name") for s in wf["jobs"]["build"]["steps"] if re.search(r"pytest|scripts/validate\.py", str(s.get("run", "")))]


def main():
    wf = yaml.safe_load(open(os.path.join(ROOT, ".github/workflows/pages.yml"), encoding="utf-8"))
    if "--fire" in sys.argv:
        w2 = copy.deepcopy(wf)
        w2.pop(True, None)
        w2["on"] = {"workflow_run": {"workflows": ["Validate dataset"], "types": ["completed"]}}
        print("FIRE workflow_run-gated pages ->", gated(w2))
        return
    pages = [r for r in gh_runs("pages.yml", 200) if r["event"] == "push"]
    val = collections.defaultdict(list)
    for r in gh_runs("validate.yml", 600):
        if r["event"] == "push":
            val[r["headSha"]].append(r["conclusion"])
    red_deploys = [(r["databaseId"], r["headSha"][:8], r["createdAt"][:10]) for r in pages
                   if r["conclusion"] == "success" and "failure" in val.get(r["headSha"], [])]
    print("pages deploys that succeeded on a sha whose validate failed (first 5):", red_deploys[:5])
    print(f"CLAIM R30 pages_gated_on_validate={gated(wf)} test_steps_in_build={tests_in_build(wf)} "
          f"pages_push_runs={len(pages)} successful_deploys_on_red_validate_sha={len(red_deploys)}")


if __name__ == "__main__":
    main()
