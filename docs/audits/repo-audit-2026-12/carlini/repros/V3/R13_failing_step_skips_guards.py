"""R13: one failing validate step skips every later guard; the matrix is fail-fast.

Independent route: (1) parse validate.yml and list the steps after "Unit tests" that
carry no `if:` (GitHub's implicit `if: success()` skips them once any earlier step
fails), and read strategy.fail-fast (default true when absent); (2) read the ACTUAL
job/step conclusions of the failed push runs on main from the API and count runs in
which the Unit tests step failed and all later guard steps were `skipped`, and runs in
which a matrix leg was `cancelled` because the other leg failed.

Fire-proof (--fire): the static detector is run on an in-memory copy of validate.yml
whose later steps carry `if: ${{ !cancelled() }}` and strategy.fail-fast: false; it must
report zero unguarded steps and fail_fast=False.
"""
import json, subprocess, sys, os, copy
import yaml

REPO = "emmanuelgjr/genai_incidents"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))


def gh_json(args):
    return json.loads(subprocess.run(["gh"] + args, capture_output=True, text=True,
                                     encoding="utf-8", check=True).stdout)


def static(wf):
    job = wf["jobs"]["validate"]
    steps = job["steps"]
    names = [s.get("name", s.get("uses", "?")) for s in steps]
    i = names.index("Unit tests")
    unguarded = [n for s, n in zip(steps[i + 1:], names[i + 1:]) if "if" not in s]
    ff = (job.get("strategy") or {}).get("fail-fast", True)
    return unguarded, ff


def main():
    wf = yaml.safe_load(open(os.path.join(ROOT, ".github/workflows/validate.yml"), encoding="utf-8"))
    if "--fire" in sys.argv:
        w2 = copy.deepcopy(wf)
        steps = w2["jobs"]["validate"]["steps"]
        names = [s.get("name") for s in steps]
        for s in steps[names.index("Unit tests") + 1:]:
            s["if"] = "${{ !cancelled() }}"
        w2["jobs"]["validate"]["strategy"]["fail-fast"] = False
        print("FIRE corrected workflow ->", static(w2), "(expected ([], False))")
        return
    unguarded, ff = static(wf)
    print("steps after Unit tests with no if:", unguarded)
    runs = gh_json(["run", "list", "-R", REPO, "--workflow", "validate.yml", "--limit", "400",
                    "--json", "databaseId,event,conclusion,headBranch,createdAt"])
    failed = [r for r in runs if r["event"] == "push" and r["conclusion"] == "failure"]
    n_tests_red_all_skipped = n_leg_cancelled = examined = 0
    example = None
    for r in failed:
        jobs = gh_json(["api", f"repos/{REPO}/actions/runs/{r['databaseId']}/jobs"])["jobs"]
        examined += 1
        concl = {j["name"]: j["conclusion"] for j in jobs}
        if any(c == "cancelled" for c in concl.values()) and any(c == "failure" for c in concl.values()):
            n_leg_cancelled += 1
        for j in jobs:
            st = {s["name"]: s["conclusion"] for s in j.get("steps", [])}
            if st.get("Unit tests") == "failure":
                later = [n for n in unguarded if n in st]
                if later and all(st[n] == "skipped" for n in later):
                    n_tests_red_all_skipped += 1
                    if example is None:
                        example = (r["databaseId"], j["name"], {n: st[n] for n in later})
    print("example:", example)
    print(f"CLAIM R13 unguarded_later_steps={len(unguarded)} fail_fast={ff} failed_push_runs_examined={examined} "
          f"jobs_with_tests_red_and_all_later_guards_skipped={n_tests_red_all_skipped} "
          f"runs_with_a_leg_cancelled_by_failfast={n_leg_cancelled}")


if __name__ == "__main__":
    main()
