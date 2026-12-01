"""R75: workflow-token least privilege.

Independent route: compute each job's EFFECTIVE token permissions from the YAML
(job-level block overrides workflow-level; absent both => repo default, read from the
API), then flag (a) write scopes held by a job that has no step needing them, using a
simple need-model (pages:write / id-token:write needed only by deploy-pages or
pypi-publish/attest steps), (b) jobs holding contents:write that also run network ingest
scripts, (c) checkouts without persist-credentials:false; and read the repo-level
settings (default permissions, PR approval, sha pinning).

Fire-proof (--fire): the same analysis on an in-memory pages.yml with permissions moved
to the deploy job reports 0 over-privileged jobs.
"""
import json, subprocess, sys, os, glob, copy, re
import yaml

REPO = "emmanuelgjr/genai_incidents"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))
NEEDS = {"pages": ("actions/deploy-pages",), "id-token": ("actions/deploy-pages", "pypa/gh-action-pypi-publish",
                                                           "attest", "cosign")}


def gh(path):
    return json.loads(subprocess.run(["gh", "api", path], capture_output=True, text=True, encoding="utf-8",
                                     check=True).stdout)


def perms(wf, job, default):
    p = job.get("permissions", wf.get("permissions"))
    if p is None:
        return {"*": default}
    if isinstance(p, str):
        return {"*": p}
    return p


def analyse(wfs, default="write"):
    over, ingest_write, no_persist = [], [], 0
    for name, wf in wfs.items():
        for jn, job in (wf.get("jobs") or {}).items():
            p = perms(wf, job, default)
            text = json.dumps(job.get("steps", []))
            for scope, users in NEEDS.items():
                if p.get(scope) == "write" and not any(u in text for u in users):
                    over.append(f"{name}:{jn} holds {scope}:write unused")
            if (p.get("contents") == "write" or p.get("*") == "write") and re.search(r"scripts/ingest_|fetch_atlas", text):
                ingest_write.append(f"{name}:{jn}")
            for s in job.get("steps", []):
                if str(s.get("uses", "")).startswith("actions/checkout") and \
                        str((s.get("with") or {}).get("persist-credentials", "true")).lower() != "false":
                    no_persist += 1
    return over, ingest_write, no_persist


def load():
    return {os.path.basename(p): yaml.safe_load(open(p, encoding="utf-8"))
            for p in sorted(glob.glob(os.path.join(ROOT, ".github/workflows/*.yml")))}


def main():
    wfs = load()
    if "--fire" in sys.argv:
        pg = copy.deepcopy(wfs["pages.yml"])
        pg["permissions"] = {"contents": "read"}
        pg["jobs"]["deploy"]["permissions"] = {"pages": "write", "id-token": "write"}
        print("FIRE pages.yml with perms on deploy only ->", analyse({"pages.yml": pg})[0], "(expected [])")
        return
    wp = gh(f"repos/{REPO}/actions/permissions/workflow")
    ap = gh(f"repos/{REPO}/actions/permissions")
    over, ingest_write, no_persist = analyse(wfs, wp["default_workflow_permissions"])
    total_co = sum(1 for wf in wfs.values() for j in wf["jobs"].values() for s in j.get("steps", [])
                   if str(s.get("uses", "")).startswith("actions/checkout"))
    print("over-privileged:", over)
    print("contents:write jobs running ingest/fetch code:", ingest_write)
    print(f"CLAIM R75 overprivileged_jobs={len(over)} write_jobs_running_ingest={len(ingest_write)} "
          f"checkouts_without_persist_false={no_persist}/{total_co} default_perm={wp['default_workflow_permissions']} "
          f"actions_can_approve={wp['can_approve_pull_request_reviews']} sha_pinning_required={ap.get('sha_pinning_required')}")


if __name__ == "__main__":
    main()
