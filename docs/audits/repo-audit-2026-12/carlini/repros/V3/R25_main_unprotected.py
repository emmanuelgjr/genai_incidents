"""R25: main has no effective protection; the one ruleset targets no branch and requires a
status check (`security`) that nothing produces; CODEOWNERS is absent although the
ruleset requires code-owner review; signatures are required.

Independent route (read-only GitHub API): branch protection, effective rules on main,
the ruleset's conditions/rules/bypass actors, the set of check-run names AND commit-status
contexts actually produced on the last 30 commits of main, CODEOWNERS in all three
locations GitHub reads, and the signature-verification state of those 30 commits.

Fire-proof (--fire): the "required check produced?" detector is asked about a check that
does exist (`validate (3.12)`) and must answer yes.
"""
import json, subprocess, sys

REPO = "emmanuelgjr/genai_incidents"


def gh(args, ok_404=False):
    r = subprocess.run(["gh", "api"] + args, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        if ok_404 and "404" in (r.stdout + r.stderr):
            return None
        raise SystemExit(r.stderr)
    return json.loads(r.stdout)


def produced_contexts(n=30):
    commits = gh([f"repos/{REPO}/commits?sha=main&per_page={n}"])
    names, verified = set(), 0
    for c in commits:
        sha = c["sha"]
        verified += bool(c["commit"]["verification"]["verified"])
        for cr in gh([f"repos/{REPO}/commits/{sha}/check-runs?per_page=100"])["check_runs"]:
            names.add(cr["name"])
        for s in gh([f"repos/{REPO}/commits/{sha}/status"])["statuses"]:
            names.add(s["context"])
    return names, verified, len(commits)


def main():
    if "--fire" in sys.argv:
        names, _, n = produced_contexts(3)
        print("FIRE is 'validate (3.12)' produced on the last 3 main commits?", "validate (3.12)" in names, sorted(names))
        return
    prot = gh([f"repos/{REPO}/branches/main/protection"], ok_404=True)
    eff = gh([f"repos/{REPO}/rules/branches/main"])
    rulesets = gh([f"repos/{REPO}/rulesets"])
    detail = [gh([f"repos/{REPO}/rulesets/{r['id']}"]) for r in rulesets]
    req, rule_types, includes, bypass = [], [], [], []
    for d in detail:
        includes.append(d["conditions"]["ref_name"]["include"])
        bypass.append(d.get("bypass_actors"))
        for r in d["rules"]:
            rule_types.append(r["type"])
            if r["type"] == "required_status_checks":
                req += [c["context"] for c in r["parameters"]["required_status_checks"]]
            if r["type"] == "pull_request":
                print("pull_request rule params:", {k: r["parameters"][k] for k in
                      ("require_code_owner_review", "required_approving_review_count")})
    owners = {p: gh([f"repos/{REPO}/contents/{p}"], ok_404=True) is not None
              for p in (".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS")}
    names, verified, n = produced_contexts(30)
    missing = [c for c in req if c not in names]
    print("rulesets:", [(d["id"], d["name"], d["enforcement"]) for d in detail], "include:", includes, "bypass:", bypass)
    print("rule types:", rule_types)
    print("contexts produced on last 30 main commits:", sorted(names))
    print(f"CLAIM R25 branch_protection={'none(404)' if prot is None else 'present'} effective_rules_on_main={len(eff)} "
          f"ruleset_include={includes} required_checks={req} required_checks_never_produced={missing} "
          f"codeowners_present={any(owners.values())} signatures_required={'required_signatures' in rule_types} "
          f"verified_commits_last{n}={verified} update_rule_present={'update' in rule_types}")


if __name__ == "__main__":
    main()
