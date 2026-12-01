"""R09: a red main is invisible (no alert on a failed validate run on main).

Independent route: (1) read the live run history via `gh run list` and compute the
push/PR split, push failures, failures on 2026-11-26 and the longest consecutive red
streak on main myself; (2) parse every workflow YAML and decide whether ANY workflow
could react to a failed validate run (workflow_run trigger, or a scheduled job that
reads validate's run list and writes an issue).

Fire-proof (--fire): the alert detector is run on an in-memory workflow that DOES
alert (workflow_run on "Validate dataset" + issues: write) and must report it, and the
streak counter is run on a synthetic list with a known streak of 3.

Read-only. Usage: python R09_red_main_invisible.py [--fire] [--repo-root PATH]
"""
import json, subprocess, sys, glob, os, collections
import yaml

REPO = "emmanuelgjr/genai_incidents"
ROOT = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--repo-root=")),
            os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6)))


def gh_json(args):
    out = subprocess.run(["gh"] + args, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return json.loads(out)


def longest_red_streak(runs):
    """runs: oldest->newest list of conclusions. Returns longest consecutive 'failure' run."""
    best = cur = 0
    for c in runs:
        if c == "failure":
            cur += 1
            best = max(best, cur)
        elif c in ("success",):
            cur = 0
        # cancelled / in_progress / action_required do not break or extend a streak
    return best


def on_block(wf):
    # PyYAML parses the bare key `on` as boolean True
    return wf.get("on", wf.get(True)) or {}


def alerting_workflows(workflows):
    """Return names of workflows that could alert on a failed validate run on main."""
    hits = []
    for name, wf in workflows.items():
        on = on_block(wf)
        if isinstance(on, dict) and "workflow_run" in on:
            wr = on["workflow_run"] or {}
            if any("Validate" in w for w in wr.get("workflows", [])):
                hits.append(name + " (workflow_run on validate)")
        text = json.dumps(wf)
        if "validate.yml" in text and ("issues" in json.dumps(wf.get("permissions", {}))
                                       or any("issues" in json.dumps(j.get("permissions", {}))
                                              for j in (wf.get("jobs") or {}).values())):
            if "gh workflow run" not in text:  # dispatching validate is not watching it
                hits.append(name + " (reads validate runs + issues: write)")
    return hits


def main():
    if "--fire" in sys.argv:
        fake = {"main-red-alert.yml": {True: {"workflow_run": {"workflows": ["Validate dataset"], "types": ["completed"]}},
                                       "permissions": {"issues": "write"}, "jobs": {"a": {"runs-on": "x"}}}}
        h = alerting_workflows(fake)
        print("FIRE alert-detector on a workflow that alerts ->", h, "=> no-defect" if h else "=> DETECTOR BROKEN")
        s = longest_red_streak(["success", "failure", "failure", "cancelled", "failure", "success", "failure"])
        print("FIRE streak on synthetic [S,F,F,C,F,S,F] ->", s, "(expected 3)")
        return
    runs = gh_json(["run", "list", "-R", REPO, "--workflow", "validate.yml", "--limit", "400",
                    "--json", "event,conclusion,headBranch,createdAt,databaseId,status"])
    ev = collections.Counter(r["event"] for r in runs)
    push_main = [r for r in runs if r["event"] == "push" and r["headBranch"] == "main"]
    push_fail = [r for r in push_main if r["conclusion"] == "failure"]
    by_day = collections.Counter(r["createdAt"][:10] for r in push_fail)
    streak = longest_red_streak([r["conclusion"] for r in sorted(push_main, key=lambda r: r["createdAt"])])
    window = (min(r["createdAt"] for r in runs)[:10], max(r["createdAt"] for r in runs)[:10])
    wfs = {os.path.basename(p): yaml.safe_load(open(p, encoding="utf-8"))
           for p in sorted(glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")))}
    alerts = alerting_workflows(wfs)
    # auto-refresh scheduled red streak
    ar = gh_json(["run", "list", "-R", REPO, "--workflow", "auto-refresh.yml", "--limit", "100",
                  "--json", "event,conclusion,createdAt"])
    sched = [r["conclusion"] for r in sorted(ar, key=lambda r: r["createdAt"]) if r["event"] == "schedule"]
    print(f"window {window[0]}..{window[1]} runs={len(runs)} events={dict(ev)}")
    print(f"push-to-main runs={len(push_main)} failed={len(push_fail)} top failure days={by_day.most_common(3)}")
    print(f"workflows parsed={len(wfs)} alerting-on-validate={alerts}")
    print(f"CLAIM R09 push={ev.get('push',0)} pr={ev.get('pull_request',0)} push_failed={len(push_fail)} "
          f"fail_2026-11-26={by_day.get('2026-11-26',0)} longest_main_red_streak={streak} "
          f"alerting_workflows={len(alerts)} autorefresh_longest_sched_red={longest_red_streak(sched)}")


if __name__ == "__main__":
    main()
