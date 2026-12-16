"""WS4-T14 (D25(c), D42): the weekly refresh must keep the AIID snapshot
current, ahead of the merge, loudly and without blocking the other sources."""

from __future__ import annotations

import re
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "auto-refresh.yml"


def _steps(text: str) -> list[str]:
    # split on the "- name:" / "- uses:" step markers at the steps indent
    return re.split(r"(?m)^      - (?=name:|uses:)", text)[1:]


def check_aiid_step(text: str) -> list[str]:
    problems = []
    steps = _steps(text)
    idx = next((i for i, s in enumerate(steps) if "scripts/ingest_aiid_snapshot.py" in s), None)
    if idx is None:
        return ["no step runs scripts/ingest_aiid_snapshot.py"]
    step = steps[idx]
    if "continue-on-error: true" not in step:
        problems.append("AIID step must be continue-on-error (it must not block the other sources)")
    if "id: ingest_aiid" not in step:
        problems.append("AIID step needs id: ingest_aiid so its outcome is reported")
    merge = next((i for i, s in enumerate(steps) if "scripts/merge_and_dedupe.py" in s), None)
    if merge is None or idx > merge:
        problems.append("AIID step must run before the merge step")
    if "steps.ingest_aiid.outcome" not in text:
        problems.append("AIID outcome must be reported in the ingest summary")
    return problems


def test_weekly_refresh_runs_the_aiid_snapshot_before_merge():
    assert check_aiid_step(WORKFLOW.read_text(encoding="utf-8")) == []


def test_check_fires_when_step_missing_or_misplaced_or_blocking():
    good = WORKFLOW.read_text(encoding="utf-8")
    assert check_aiid_step(good.replace("scripts/ingest_aiid_snapshot.py", "scripts/true.py"))
    assert check_aiid_step(good.replace("id: ingest_aiid", "id: other"))
    # blocking: strip continue-on-error from the AIID step only
    head, tail = good.split("id: ingest_aiid", 1)
    blocking = head + "id: ingest_aiid" + tail.replace("continue-on-error: true", "", 1)
    assert any("continue-on-error" in p for p in check_aiid_step(blocking))
    # misplaced: AIID step after the merge step
    moved = good.replace(
        "      - name: Refresh AIID snapshot (sanctioned bulk channel)\n        timeout-minutes: 15\n        id: ingest_aiid\n        run: python scripts/ingest_aiid_snapshot.py\n        continue-on-error: true\n",
        "",
    ) + "\n      - name: late\n        id: ingest_aiid\n        run: python scripts/ingest_aiid_snapshot.py\n        continue-on-error: true\n"
    assert any("before the merge" in p for p in check_aiid_step(moved))


# ---------------------------------------------------------------------------
# D142 (2026-10-28): the scheduled refresh was cancelled at the 60-minute job
# limit on 2026-10-18 and 2026-10-25. D146-1 (2026-10-29) then moved the OECD
# fetch into its own `oecd-fetch` job. These checks pin the budget arithmetic of
# BOTH jobs and the "a hang fails at its own step" rule.

REFRESH_MEASURED_NEED_MIN = 28.2  # tests 23.7 (CI-measured, with datasets) + other ~4.5 (RCF 2026-12-14; was 15)
OECD_MEASURED_MIN = 51           # 2026-10-18 / 10-25
OECD_JOB_OTHER_MIN = 3           # install + restore + probe + stash + uploads
TESTS_MEASURED_MIN = 23.7        # RCF 2026-12-14: worst of the last 10 green Validate runs on main (py3.13), which installs datasets like the refresh job now does; the refresh job itself measured 15.7 min WITHOUT datasets (run 49148641592). Was 10.8 (run 40921156247), 7.6 on 10-25
HEADROOM = 1.5
OTHER_MEASURED_MIN = 4.5         # refresh job total minus tests (63 - 50.8 OECD - 7.6 tests on 10-25, rounded up)
OECD_STEP = "Refresh OECD AI Incidents Monitor"


def _missing_step_caps(job: dict, label: str) -> list[str]:
    out = []
    for s in job["steps"]:
        name = s.get("name")
        if name is None:
            continue  # unnamed `uses:` steps: checkout, setup-python (seconds; the job cap covers them)
        if "timeout-minutes" not in s:
            out.append(f"{label}: step {name!r} has no step-level timeout-minutes")
    return out


def check_refresh_budget(text: str) -> list[str]:
    """Budget arithmetic for the refresh, oecd-fetch and finalize jobs.

    NOT checked, because it cannot be known offline (A1): whether the finalize
    job's `!cancelled()` still runs after a NEEDED job hits its job-level
    timeout. On 2026-10-25 a job-level timeout skipped even always() steps and
    the run concluded "cancelled". If so, a job-level timeout of oecd-fetch or
    refresh means finalize (counter, cursor persist) does not run that week.
    The step caps below exist so a hang fails at its step first; the job caps
    are only backstops. Unverified until a needed job actually hits its job-level
    timeout; no scheduled or dispatched run exercises this (no live dispatch, D148-2).
    """
    import yaml

    wf = yaml.safe_load(text)
    problems = []
    # --- refresh job: must not contain the OECD fetch, and must fit its own work
    job = wf["jobs"]["refresh"]
    if job.get("timeout-minutes", 0) < REFRESH_MEASURED_NEED_MIN * HEADROOM:
        problems.append(
            f"refresh job timeout {job.get('timeout-minutes')} min is under {HEADROOM}x the "
            f"measured {REFRESH_MEASURED_NEED_MIN} min need")
    problems += _missing_step_caps(job, "refresh")
    by = {s.get("name"): s for s in job["steps"]}
    if OECD_STEP in by or any("ingest_oecd_aim.py" in (s.get("run") or "") for s in job["steps"]):
        problems.append("the OECD fetch must not run in the refresh job (D146-1)")
    tests = by.get("Unit tests", {})
    if tests.get("timeout-minutes", 0) < TESTS_MEASURED_MIN * 2:
        problems.append("Unit tests step timeout is under 2x its measured duration")
    # `-ra` (R14) prints every skip reason; the skip allowlist is enforced by env, not flags.
    if (tests.get("run") or "").strip() != "pytest tests -q -ra":
        problems.append("the refresh path must run exactly `pytest tests -q -ra` (no -k / --deselect / -m / --ignore / path selectors)")
    # A1/A2 (D142 gate advisory): the step cap that dominates the job plus the
    # measured remainder must fit inside the job cap, so bumping one step cap
    # later cannot silently invert the budget.
    if tests.get("timeout-minutes", 0) + OTHER_MEASURED_MIN >= job.get("timeout-minutes", 0):
        problems.append("tests cap + measured other time must be below the refresh job cap")
    # --- oecd-fetch job: owns the fetch and its own budget
    oj = wf["jobs"].get("oecd-fetch")
    if oj is None:
        return problems + ["no oecd-fetch job"]
    problems += _missing_step_caps(oj, "oecd-fetch")
    oecd = {s.get("name"): s for s in oj["steps"]}.get(OECD_STEP, {})
    if oecd.get("timeout-minutes", 0) < OECD_MEASURED_MIN * 1.2:
        problems.append("OECD step timeout is under 1.2x its measured duration")
    if oecd.get("timeout-minutes", 0) + OECD_JOB_OTHER_MIN >= oj.get("timeout-minutes", 0):
        problems.append("OECD cap + measured other time must be below the oecd-fetch job cap")
    # --- finalize job: only needs a cap on every step
    if "finalize" in wf["jobs"]:
        problems += _missing_step_caps(wf["jobs"]["finalize"], "finalize")
    return problems


def test_refresh_job_budget_and_step_timeouts():
    assert check_refresh_budget(WORKFLOW.read_text(encoding="utf-8")) == []


def test_refresh_budget_check_fires():
    good = WORKFLOW.read_text(encoding="utf-8")
    nl = "\n"
    refresh_cap = "    timeout-minutes: 60" + nl + "    needs: cve-sweep" + nl
    assert refresh_cap in good

    def with_refresh_cap(n):
        return good.replace(refresh_cap, f"    timeout-minutes: {n}" + nl + "    needs: cve-sweep" + nl, 1)

    # a refresh cap under 1.5x the measured need
    assert check_refresh_budget(with_refresh_cap(15))
    # tests cap + other no longer fits: 60 -> 29
    assert any("below the refresh job cap" in x for x in check_refresh_budget(with_refresh_cap(29)))
    # a step with its cap stripped (the PR step, where the 10-25 run was killed)
    marker = "      - name: Open / update refresh PR" + nl + "        timeout-minutes: 10" + nl
    head, tail = good.split(marker, 1)
    assert check_refresh_budget(head + "      - name: Open / update refresh PR" + nl + tail)
    # ... and in the finalize job
    marker = "      - name: Enforce source health" + nl + "        timeout-minutes: 5" + nl
    head, tail = good.split(marker, 1)
    assert any("finalize" in x for x in check_refresh_budget(head + "      - name: Enforce source health" + nl + tail))
    # tests narrowed
    assert check_refresh_budget(good.replace("run: pytest tests -q", "run: pytest tests/test_x.py", 1))
    # narrowing variants must each fire (the old substring guard passed the first two)
    for narrowed in ("pytest tests -q -k aiid", "pytest tests -q --deselect tests/test_x.py::t",
                     "pytest tests -q -m fast", "pytest tests -q --ignore=tests/slow"):
        assert check_refresh_budget(good.replace("run: pytest tests -q", "run: " + narrowed, 1)), narrowed
    # OECD job: raising the step cap 65 -> 80 inverts that job's budget (80 + 3 >= 80)
    oecd_hdr = "name: Refresh OECD AI Incidents Monitor" + nl + "        timeout-minutes: "
    head, tail = good.split(oecd_hdr + "65", 1)
    assert any("oecd-fetch job cap" in x for x in check_refresh_budget(head + oecd_hdr + "80" + tail))
    # lowering the OECD step cap below 1.2x the measured fetch
    assert any("1.2x" in x for x in check_refresh_budget(head + oecd_hdr + "55" + tail))
    # putting the fetch back into the refresh job
    kev = "      - name: Refresh CISA KEV catalog" + nl
    back = good.replace(
        kev,
        "      - name: Refresh OECD AI Incidents Monitor" + nl + "        timeout-minutes: 65" + nl
        + "        run: python scripts/ingest_oecd_aim.py" + nl + kev, 1)
    assert any("must not run in the refresh job" in x for x in check_refresh_budget(back))


# ---------------------------------------------------------------------------
# Independent CI for the refresh PR. A PR opened with GITHUB_TOKEN does not
# trigger pull_request workflows (runs stay action_required), so the refresh job
# dispatches them (workflow_dispatch is the documented GITHUB_TOKEN exception).

DISPATCHED = ("validate.yml", "a11y.yml")
WF_DIR = WORKFLOW.parent


def strip_shell_comments(text: str) -> str:
    """Drop `# ...` comments (own-line and trailing) from shell text, honouring quotes,
    so substring checks cannot be satisfied by a comment."""
    out = []
    for line in text.splitlines():
        quote = None
        cut = len(line)
        for i, ch in enumerate(line):
            if quote:
                if ch == quote:
                    quote = None
            elif ch in "\"'":
                quote = ch
            elif ch == "#" and (i == 0 or line[i - 1].isspace()):
                cut = i
                break
        out.append(line[:cut])
    return chr(10).join(out)


REUSABLE = WF_DIR / "dispatch-pr-ci.yml"
REUSABLE_USES = "./.github/workflows/dispatch-pr-ci.yml"
DISPATCH_PERMS = {"actions": "write", "statuses": "write"}
# caller workflow file -> (job that opens the PR, branch the PR is opened from)
CALLERS = {
    "auto-refresh.yml": ("refresh", "auto-refresh/data"),
    "atlas-refresh.yml": ("refresh", "atlas-refresh/monthly"),
    "cve-enrich.yml": ("enrich", "cve-enrich/data"),
}


def _perm_problems(label: str, perms) -> list[str]:
    # a string value (write-all, read-all, ...) is a violation: it grants every scope,
    # including actions, and `"actions" in "write-all"` is False
    if perms is not None and not isinstance(perms, dict):
        return [f"{label} permissions must be a mapping, not {perms!r}"]
    return [f"{label} must not hold an {s} permission (only dispatch-pr-ci may)" for s in ("actions", "statuses") if s in (perms or {})]


def check_caller_doc(top: dict, producer: str, branch: str) -> list[str]:
    """A refresh workflow's dispatch-pr-ci job: a call of the reusable workflow, guarded on
    an open PR, holding exactly actions+statuses write, and held by nothing else."""
    problems = []
    jobs = top["jobs"]
    prod = jobs[producer]
    problems += _perm_problems(f"the {producer} job", prod.get("permissions"))
    problems += _perm_problems("the workflow level", top.get("permissions"))
    if "steps.cpr.outputs.pull-request-number" not in str((prod.get("outputs") or {}).get("pr_number", "")):
        problems.append(f"{producer} must expose outputs.pr_number from the cpr step")
    if not any(str(s.get("uses", "")).startswith("peter-evans/create-pull-request") and s.get("id") == "cpr" for s in prod["steps"]):
        problems.append("the create-pull-request step must carry id: cpr")
    # whole-workflow rule: ONLY dispatch-pr-ci may hold actions/statuses, and no other job
    # may carry a string permission (write-all) that implies them
    for name, j in jobs.items():
        if name not in (producer, "dispatch-pr-ci"):
            problems += _perm_problems(f"job {name}", j.get("permissions"))
    job = jobs.get("dispatch-pr-ci")
    if job is None:
        return problems + ["no dispatch-pr-ci job"]
    if job.get("needs") != producer:
        problems.append(f"dispatch job must need {producer}")
    cond = re.sub(r"^\$\{\{|\}\}$", "", str(job.get("if", "")).strip()).strip()
    terms = [t.strip() for t in cond.split("&&")]
    if "||" in cond:
        problems.append("dispatch job if: must be a pure AND (an OR lets it run without a PR)")
    if f"needs.{producer}.outputs.pr_number != ''" not in terms:
        problems.append("dispatch job must be guarded on a non-empty pr_number")
    if "!cancelled()" not in terms:
        problems.append("dispatch job if: needs !cancelled() (implicit success() would skip it when an upstream job fails)")
    if job.get("permissions") != DISPATCH_PERMS:
        problems.append("dispatch job permissions must be exactly actions: write and statuses: write")
    if job.get("uses") != REUSABLE_USES:
        problems.append(f"dispatch job must call {REUSABLE_USES}")
    if "steps" in job or "runs-on" in job:
        problems.append("dispatch job must be a bare reusable-workflow call (no steps, no runs-on, no checkout)")
    if (job.get("with") or {}).get("branch") != branch:
        problems.append(f"dispatch job must pass branch: {branch}")
    for name, j in jobs.items():
        if "dispatch-pr-ci" in (j.get("needs") if isinstance(j.get("needs"), list) else [j.get("needs")]):
            problems.append(f"{name} must not depend on dispatch-pr-ci")
    return problems


def check_reusable(text: str) -> list[str]:
    """dispatch-pr-ci.yml itself: no checkout, no `uses:` steps, exactly the two permissions,
    warns instead of failing, and posts commit statuses."""
    import yaml

    problems = []
    doc = yaml.safe_load(text)
    on_ = doc.get(True) or doc.get("on") or {}  # PyYAML parses `on` as True
    call = on_.get("workflow_call") if isinstance(on_, dict) else None
    if call is None:
        return ["dispatch-pr-ci.yml has no workflow_call trigger"]
    default = str(((call.get("inputs") or {}).get("workflows") or {}).get("default", "")).split()
    for wf in DISPATCHED:
        if wf not in default:
            problems.append(f"{wf} not in the default `workflows` input")
    if doc.get("permissions") != {}:
        problems.append("workflow-level permissions must be empty ({}); the job holds the two it needs")
    job = (doc.get("jobs") or {}).get("dispatch")
    if job is None:
        return problems + ["no dispatch job"]
    if job.get("permissions") != DISPATCH_PERMS:
        problems.append("dispatch job permissions must be exactly actions: write and statuses: write")
    if not job.get("timeout-minutes"):
        problems.append("dispatch job needs timeout-minutes")
    steps = job["steps"]
    if any("uses" in s for s in steps):
        problems.append("dispatch job must have no uses: steps (no checkout, no third-party action)")
    if not all(s.get("continue-on-error") is True for s in steps):
        problems.append("dispatch steps must be continue-on-error")
    for s in steps:
        if not s.get("timeout-minutes") or s["timeout-minutes"] >= (job.get("timeout-minutes") or 0):
            problems.append("every step needs a timeout-minutes below the job cap")
    run = strip_shell_comments(chr(10).join(s.get("run", "") for s in steps))
    if "gh workflow run" not in run:
        problems.append("dispatch job does not run `gh workflow run`")
    else:
        gwr_lines = [ln for ln in run.splitlines() if "gh workflow run" in ln]
        # conservative and lexical: every line naming the command must START with it
        if any(not re.match("[ " + BS + "t]*gh workflow run" + BS + "b", ln) for ln in gwr_lines):
            problems.append("`gh workflow run` must be at command position (line must start with the command)")
        if any('-R "$repo"' not in ln or '--ref "$BRANCH"' not in ln for ln in gwr_lines):
            problems.append('dispatch must pass --ref "$BRANCH" and -R "$repo" (no checkout, so gh has no repo context)')
    if 'repo="$GITHUB_REPOSITORY"' not in run:
        problems.append('repo must be set from "$GITHUB_REPOSITORY"')
    if "::warning::could not dispatch" not in run:
        problems.append("a failed dispatch must warn, not fail")
    if 'repos/$repo/statuses/$sha' not in run or "state=" not in run:
        problems.append("the job must post commit statuses (repos/$repo/statuses/$sha)")
    if run.strip().splitlines()[-1].strip() != "exit 0":
        problems.append("the script must end with exit 0 (a mirror failure must never flip the refresh)")
    for s_ in steps:
        if "gh " in s_.get("run", ""):
            env = s_.get("env") or {}
            tok = str(env.get("GH_TOKEN", "")).strip()
            if not re.fullmatch(r"[$][{][{]\s*(github[.]token|secrets[.]GITHUB_TOKEN)\s*[}][}]", tok):
                problems.append("the dispatch step GH_TOKEN must be exactly ${{ github.token }} or ${{ secrets.GITHUB_TOKEN }}")
            if str(env.get("BRANCH", "")).replace(" ", "") != "${{inputs.branch}}":
                problems.append("BRANCH must come from ${{ inputs.branch }} via env")
    return problems


def check_ci_dispatch(text: str, validate_text: str, a11y_text: str, reusable_text: str | None = None,
                      producer: str = "refresh", branch: str = "auto-refresh/data") -> list[str]:
    import yaml

    problems = check_caller_doc(yaml.safe_load(text), producer, branch)
    problems += check_reusable(reusable_text if reusable_text is not None else REUSABLE.read_text(encoding="utf-8"))
    for label, body in (("validate.yml", validate_text), ("a11y.yml", a11y_text)):
        if "workflow_dispatch" not in (yaml.safe_load(body).get(True) or {}):  # PyYAML parses `on` as True
            problems.append(f"{label} has no workflow_dispatch trigger")
    remerge = strip_shell_comments(validate_text.split("Re-merge from ingest sources", 1)[1].split("Validate incidents.json", 1)[0])
    if '"$EVENT_NAME" = "workflow_dispatch"' not in remerge:
        problems.append("validate.yml re-merge baseline does not handle workflow_dispatch (would fail closed)")
    else:
        branch_ = remerge.split('"$EVENT_NAME" = "workflow_dispatch"', 1)[1].split("else", 1)[0]
        if "origin/main" not in branch_ or not re.search(r"base=.*origin/main", branch_):
            problems.append("the workflow_dispatch baseline must be assigned from origin/main")
        if "exit 1" not in branch_:
            problems.append("the workflow_dispatch baseline must fail closed (exit 1)")
    return problems


def test_refresh_dispatches_independent_ci():
    v = (WF_DIR / "validate.yml").read_text(encoding="utf-8")
    a = (WF_DIR / "a11y.yml").read_text(encoding="utf-8")
    for name, (producer, branch) in CALLERS.items():
        assert check_ci_dispatch((WF_DIR / name).read_text(encoding="utf-8"), v, a, producer=producer, branch=branch) == [], name


def test_every_workflow_that_opens_a_refresh_pr_has_the_dispatch_job():
    """R24: ATLAS-refresh and cve-enrich had no CI dispatch. Any workflow that runs
    peter-evans/create-pull-request must be a CALLERS entry, so a fourth cannot be added bare."""
    import yaml

    openers = sorted(
        p.name for p in WF_DIR.glob("*.yml")
        if any(str(s.get("uses", "")).startswith("peter-evans/create-pull-request")  # parsed, so a comment cannot count
               for j in yaml.safe_load(p.read_text(encoding="utf-8"))["jobs"].values() for s in j.get("steps", [])))
    assert openers == sorted(CALLERS), (openers, sorted(CALLERS))
    for name in openers:
        assert "dispatch-pr-ci" in yaml.safe_load((WF_DIR / name).read_text(encoding="utf-8"))["jobs"], name


def test_ci_dispatch_check_fires():
    """Each mutation of the reusable workflow's text or of validate/a11y must produce a problem."""
    nl = chr(10)
    good = REUSABLE.read_text(encoding="utf-8").replace(chr(13) + nl, nl)
    caller = WORKFLOW.read_text(encoding="utf-8")
    v = (WF_DIR / "validate.yml").read_text(encoding="utf-8")
    a = (WF_DIR / "a11y.yml").read_text(encoding="utf-8")
    assert check_ci_dispatch(caller, v, a, good) == []  # control

    def fires(text, needle, vt=v, at=a):
        assert any(needle in p for p in check_ci_dispatch(caller, vt, at, text)), needle

    fires(good.replace("gh workflow run", "gh echo"), "gh workflow run")
    perm = "    permissions:" + nl + "      actions: write" + nl + "      statuses: write" + nl
    assert good.count(perm) == 1
    fires(good.replace(perm, perm + "      contents: read" + nl), "exactly actions: write and statuses: write")
    fires(good.replace(perm, "    permissions:" + nl + "      actions: write" + nl), "exactly actions: write and statuses: write")
    step = "      - name: Dispatch CI on the refresh branch and mirror it as commit statuses" + nl
    assert step in good
    fires(good.replace(step, "      - uses: actions/checkout@v6" + nl + step, 1), "no uses")
    fires(good.replace("::warning::could not dispatch", "::notice::could not dispatch"), "warn")
    fires(good.replace(' -R "$repo" ||', " ||", 1), '-R "$repo"')
    fires(good.replace("repos/$repo/statuses/$sha", "repos/$repo/x/$sha"), "commit statuses")
    fires(good.replace('        default: "validate.yml a11y.yml"', '        default: "validate.yml"'), "a11y.yml not in the default")
    fires(good.replace("permissions: {}" + nl, "", 1), "workflow-level permissions")
    fires(good.replace("        continue-on-error: true" + nl, "", 1), "continue-on-error")
    fires(good.replace("          exit 0" + nl, "", 1), "exit 0")
    fires(good.replace("        timeout-minutes: 95", "        timeout-minutes: 100"), "timeout-minutes below the job cap")
    fires(good.replace("          BRANCH: ${{ inputs.branch }}", "          BRANCH: auto-refresh/data"), "BRANCH must come from")
    # (M6) neutered command: a prefix token makes `gh workflow run` an argument, not a command
    gwr = 'gh workflow run "$wf"'
    assert good.count(gwr) == 1
    for prefix in ("echo ", ": ", "printf '%s' ", "true ", "cat <<< ", "echo do ", "echo then ", "echo " + BS + "; "):
        fires(good.replace(gwr, prefix + gwr), "command position")
    fires(good.replace(gwr, "echo '; " + gwr.replace(chr(34), "") + "'"), "command position")
    # (b) empty or look-alike token
    tok = "          GH_TOKEN: ${{ github.token }}" + nl
    assert good.count(tok) == 1
    for bad in ('""', '"github.token"', "${{ secrets.PAT || github.token }}", "${{ github.token }}x"):
        fires(good.replace(tok, "          GH_TOKEN: " + bad + nl), "GH_TOKEN")
    assert check_ci_dispatch(caller, v, a, good.replace(tok, "          GH_TOKEN: ${{secrets.GITHUB_TOKEN}}" + nl)) == []  # tolerated form stays clean
    # (c) the default input only in a comment
    fires(good.replace('        default: "validate.yml a11y.yml"', '        default: "validate.yml" # a11y.yml'), "a11y.yml not in the default")
    # validate.yml / a11y.yml baseline mutations
    assert any("workflow_dispatch" in p for p in check_ci_dispatch(caller, v.replace("  workflow_dispatch:" + nl, ""), a, good))
    assert any("workflow_dispatch" in p for p in check_ci_dispatch(caller, v, a.replace("  workflow_dispatch:" + nl, ""), good))
    vn = v.replace(chr(13) + nl, nl)
    vbase = "base=" + chr(34) + "$(git rev-parse --verify --quiet 'origin/main^{commit}')" + chr(34)
    assert vbase in vn
    fires(good, "origin/main", vt=vn.replace(vbase, 'base="HEAD"', 1))
    vexit = "exit 1" + nl + "            }" + nl
    assert vexit in vn
    fires(good, "fail closed", vt=vn.replace(vexit, ":" + nl + "            }" + nl, 1))
    fires(good, "workflow_dispatch", vt=vn.replace('"$EVENT_NAME" = "workflow_dispatch"', '"$EVENT_NAME" = "other"'))
    fires(good, "origin/main", vt=vn.replace(vbase, "base=HEAD # base=origin/main", 1))
    fires(good, "fail closed", vt=vn.replace(vexit, "# exit 1" + nl + "            }" + nl, 1))


# ---- threshold <-> PR-warning text -------------------------------------------------
SOURCE_HEALTH = Path(__file__).resolve().parents[1] / "scripts" / "check_source_health.py"
BS = chr(92)


def check_threshold_text(workflow_text: str, health_text: str) -> list[str]:
    """The PR warning says "failed N weeks running". N must equal the effective
    consecutive-failure threshold (the --threshold the workflow passes to
    check_source_health.py, else its DEFAULT_THRESHOLD) and the cron must be weekly,
    otherwise one failed refresh is not one week."""
    import yaml

    problems = []
    said = re.findall(r"failed (\d+) weeks running", workflow_text)
    if len(said) != 1:
        return [f"expected exactly one 'failed N weeks running' sentence, found {len(said)}"]
    d = re.search(r"(?m)^DEFAULT_THRESHOLD\s*=\s*(\d+)", health_text)
    if not d:
        return ["DEFAULT_THRESHOLD not found in check_source_health.py"]
    call = re.search(r"python scripts/check_source_health[.]py((?:[^\n]*" + re.escape(BS) + r"\n)*[^\n]*)", workflow_text)
    if not call:
        return ["workflow does not invoke check_source_health.py"]
    passed = re.search(r"--threshold[ =](\d+)", call.group(1))
    effective = int(passed.group(1)) if passed else int(d.group(1))
    if int(said[0]) != effective:
        problems.append(f"PR text says {said[0]} weeks but the effective threshold is {effective}")
    crons = [c["cron"] for c in (yaml.safe_load(workflow_text).get(True) or {}).get("schedule", [])]
    if len(crons) != 1:
        problems.append(f"expected one cron entry, found {len(crons)}")
    else:
        f = crons[0].split()
        if not (len(f) == 5 and f[2] == "*" and f[3] == "*" and re.fullmatch(r"[0-6]", f[4])):
            problems.append(f"cron {crons[0]!r} is not weekly, so 'N weeks' != N consecutive failures")
    return problems


def test_pr_text_weeks_match_effective_threshold():
    wf = WORKFLOW.read_text(encoding="utf-8")
    assert check_threshold_text(wf, SOURCE_HEALTH.read_text(encoding="utf-8")) == []


def test_threshold_text_check_fires():
    wf = WORKFLOW.read_text(encoding="utf-8").replace(chr(13) + chr(10), chr(10))
    h = SOURCE_HEALTH.read_text(encoding="utf-8")
    assert "DEFAULT_THRESHOLD = 3" in h and "failed 3 weeks running" in wf and 'cron: "0 4 * * 0"' in wf
    assert any("effective threshold" in p for p in check_threshold_text(wf.replace("failed 3 weeks", "failed 4 weeks"), h))
    assert any("effective threshold" in p for p in check_threshold_text(wf, h.replace("DEFAULT_THRESHOLD = 3", "DEFAULT_THRESHOLD = 2")))
    call = "python scripts/check_source_health.py " + BS + chr(10)
    assert call in wf
    pad = "            "
    assert any("effective threshold" in p for p in check_threshold_text(wf.replace(call, call + pad + "--threshold 5 " + BS + chr(10)), h))
    # an explicit threshold equal to the text is fine (control: the check is not just always-red)
    assert check_threshold_text(wf.replace(call, call + pad + "--threshold 3 " + BS + chr(10)), h) == []
    assert any("not weekly" in p for p in check_threshold_text(wf.replace('"0 4 * * 0"', '"0 4 * * *"'), h))


def test_ci_dispatch_caller_check_fires_for_every_caller():
    """R24 caller side, on all three workflows: each structural mutation must produce a problem."""
    import copy

    import yaml

    for name, (producer, branch) in CALLERS.items():
        top = yaml.safe_load((WF_DIR / name).read_text(encoding="utf-8"))
        assert check_caller_doc(top, producer, branch) == [], name  # control

        def fires(mutate, needle, name=name, top=top, producer=producer, branch=branch):
            doc = copy.deepcopy(top)
            mutate(doc)
            assert any(needle in p for p in check_caller_doc(doc, producer, branch)), (name, needle)

        d = lambda doc: doc["jobs"]["dispatch-pr-ci"]  # noqa: E731
        # (a) OR in place of AND; guard removed; !cancelled() removed
        guard = f"needs.{producer}.outputs.pr_number != ''"
        fires(lambda doc: d(doc).update({"if": f"${{{{ !cancelled() || {guard} }}}}"}), "pure AND")
        fires(lambda doc: d(doc).update({"if": "${{ !cancelled() }}"}), "guarded")
        fires(lambda doc: d(doc).update({"if": f"${{{{ {guard} }}}}"}), "!cancelled()")
        fires(lambda doc: d(doc).pop("if"), "guarded")
        # permissions: extra scope, missing scope, string form, at the producer, at workflow level
        fires(lambda doc: d(doc)["permissions"].update({"contents": "read"}), "exactly actions")
        fires(lambda doc: d(doc)["permissions"].pop("statuses"), "exactly actions")
        fires(lambda doc: d(doc).update({"permissions": "write-all"}), "exactly actions")
        fires(lambda doc: doc["jobs"][producer].update({"permissions": {"actions": "write"}}), f"the {producer} job must not hold an actions")
        fires(lambda doc: doc["jobs"][producer].update({"permissions": {"statuses": "write"}}), f"the {producer} job must not hold an statuses")
        fires(lambda doc: doc["jobs"][producer].update({"permissions": "write-all"}), "must be a mapping")
        fires(lambda doc: doc.update({"permissions": "read-all"}), "must be a mapping")
        fires(lambda doc: doc.update({"permissions": {"contents": "write", "statuses": "write"}}), "workflow level must not hold")
        # the call itself: a different workflow, inline steps (a checkout), the wrong branch
        fires(lambda doc: d(doc).update({"uses": "./.github/workflows/other.yml"}), "must call")
        fires(lambda doc: d(doc).update({"steps": [{"uses": "actions/checkout@v6"}]}), "bare reusable-workflow call")
        fires(lambda doc: d(doc)["with"].update({"branch": "main"}), "must pass branch")
        fires(lambda doc: d(doc).update({"needs": "finalize" if producer == "refresh" else "x"}), "must need")
        # outputs and the cpr id the guard reads
        fires(lambda doc: doc["jobs"][producer].pop("outputs"), "pr_number")
        fires(lambda doc: [s.pop("id") for s in doc["jobs"][producer]["steps"] if s.get("id") == "cpr"], "id: cpr")
        # nothing may wait on it, and no sneaky second job may hold actions
        fires(lambda doc: doc["jobs"].update({"after": {"needs": ["dispatch-pr-ci"], "runs-on": "x"}}), "must not depend")
        fires(lambda doc: doc["jobs"].update({"sneaky": {"runs-on": "x", "permissions": {"actions": "write"}, "steps": []}}), "only dispatch-pr-ci may")
        fires(lambda doc: doc["jobs"].update({"sneaky": {"runs-on": "x", "permissions": "write-all", "steps": []}}), "must be a mapping")
        fires(lambda doc: doc["jobs"].pop("dispatch-pr-ci"), "no dispatch-pr-ci job")


# ---- execute the workflow_dispatch / push / pull_request baseline shell block ------
def _baseline_script(validate_text: str) -> str:
    """The `run:` of validate.yml's re-merge step up to (excluding) the export, with the
    resolved baseline printed instead of running the python scripts."""
    import yaml

    steps = yaml.safe_load(validate_text)["jobs"]["validate"]["steps"]
    run = next(s["run"] for s in steps if s.get("name") == "Re-merge from ingest sources")
    head = run.split('export GENAI_OVERRIDE_BASELINE="$base"', 1)[0]
    return head + 'printf %s "$base"' + chr(10)


def _run_baseline(script: str, cwd, env_extra: dict):
    import os
    import subprocess

    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid", **env_extra}
    r = subprocess.run([_find_bash(), "-e", "-s"], input=script.encode(), cwd=cwd, env=env, capture_output=True)
    r.stdout = r.stdout.decode()  # bytes in/out: text mode would turn LF into CRLF on Windows and break bash
    return r


def _find_bash():
    """A bash that forwards the environment (on Windows `bash` on PATH is often WSL, which
    does not, so prefer the bash next to Git for Windows). None if there is no usable one."""
    import os
    import shutil
    import subprocess

    cands = []
    git = shutil.which("git")
    if git:
        root = os.path.dirname(os.path.dirname(git))
        cands += [os.path.join(root, "bin", "bash.exe"), os.path.join(root, "usr", "bin", "bash.exe")]
    cands.append(shutil.which("bash"))
    for c in cands:
        if not c or not os.path.exists(c):
            continue
        try:
            r = subprocess.run([c, "-c", 'echo "$GI_PROBE"; git --version'], capture_output=True, text=True,
                               timeout=30, env={**os.environ, "GI_PROBE": "ok"})
        except Exception:
            continue
        if r.returncode == 0 and r.stdout.startswith("ok"):
            return c
    return None


def _git_repo(path, with_origin_main: bool):
    import subprocess

    def g(*args):
        subprocess.run(["git", *args], cwd=path, check=True, capture_output=True,
                       env={**__import__("os").environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@e.invalid",
                            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@e.invalid"})

    g("init", "-q")
    for n in ("one", "two"):
        (path / n).write_text(n)
        g("add", n)
        g("-c", "commit.gpgsign=false", "commit", "-qm", n)
    if with_origin_main:
        g("update-ref", "refs/remotes/origin/main", "HEAD")
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=path, capture_output=True, text=True).stdout.strip()


def test_baseline_shell_block_executes(tmp_path):
    import pytest

    if _find_bash() is None:
        pytest.skip("no usable bash+git available")
    v = (WF_DIR / "validate.yml").read_text(encoding="utf-8").replace(chr(13) + chr(10), chr(10))
    script = _baseline_script(v)
    no_origin = tmp_path / "no_origin"
    with_origin = tmp_path / "with_origin"
    no_origin.mkdir()
    with_origin.mkdir()
    _git_repo(no_origin, False)
    tip = _git_repo(with_origin, True)

    # workflow_dispatch: fail closed without origin/main, resolve it with
    def fails_closed(sc):
        r_ = _run_baseline(sc, no_origin, {"EVENT_NAME": "workflow_dispatch", "PUSH_BEFORE": ""})
        return r_.returncode != 0 and "workflow_dispatch baseline" in r_.stdout

    assert fails_closed(script)
    r = _run_baseline(script, with_origin, {"EVENT_NAME": "workflow_dispatch", "PUSH_BEFORE": ""})
    assert r.returncode == 0 and r.stdout.strip() == tip, (r.returncode, r.stdout, r.stderr)

    # push: valid before-SHA resolves; empty / all-zero / unknown SHA fail closed
    first = __import__("subprocess").run(["git", "rev-parse", "HEAD^1"], cwd=with_origin, capture_output=True, text=True).stdout.strip()
    r = _run_baseline(script, with_origin, {"EVENT_NAME": "push", "PUSH_BEFORE": first})
    assert r.returncode == 0 and r.stdout.strip() == first, (r.returncode, r.stdout, r.stderr)
    for bad in ("", "0" * 40, "1" * 40):
        r = _run_baseline(script, with_origin, {"EVENT_NAME": "push", "PUSH_BEFORE": bad})
        assert r.returncode != 0 and "D141" in r.stdout, (bad, r.returncode, r.stdout)

    # pull_request: HEAD^1
    r = _run_baseline(script, with_origin, {"EVENT_NAME": "pull_request", "PUSH_BEFORE": ""})
    assert r.returncode == 0 and r.stdout == "HEAD^1"

    # m1 (`|| base=HEAD; true || {`) passed the old grep-based check; m2
    # (`exit 1` -> `true`) was already caught by it. Executing the block catches both.
    vbase = "base=" + chr(34) + "$(git rev-parse --verify --quiet 'origin/main^{commit}')" + chr(34) + " || {"
    assert vbase in script
    for mutated in (script.replace(vbase, vbase.replace(" || {", " || base=HEAD; true || {"), 1),
                    script.replace("exit 1", "true")):
        assert not fails_closed(mutated)  # the fail-open mutant is detected by the executed check


# ---- W3b-F (d): the refresh PR bodies name the status contexts and state the skipped gate ----

def _body_text(name: str) -> str:
    """Everything a refresh workflow can put in a PR body: its `run:` scripts (the body is
    written there) and any create-pull-request `with.body`. Parsed, so a YAML comment cannot count."""
    import yaml

    doc = yaml.safe_load((WF_DIR / name).read_text(encoding="utf-8"))
    parts = []
    for job in doc["jobs"].values():
        for st in job.get("steps") or []:
            parts.append(str(st.get("run", "")))
            parts.append(str((st.get("with") or {}).get("body", "")))
    return "\n".join(parts)


def body_problems(text: str) -> list[str]:
    problems = []
    for ctx in ("dispatched-ci / validate", "dispatched-ci / a11y"):
        if ctx not in text:
            problems.append(f"PR body does not name the status context {ctx!r}")
    if not re.search(r"(skips|does NOT run)[^.]*declared-field|declared-field[^.]*delta gate", text):
        problems.append("PR body does not say the dispatched validate run skips the declared-field delta gate")
    return problems


@__import__("pytest").mark.parametrize("name", sorted(CALLERS))
def test_refresh_pr_body_names_the_dispatched_statuses_and_the_skipped_gate(name):
    assert body_problems(_body_text(name)) == [], name


def test_body_check_fires_when_a_context_or_the_gap_sentence_is_dropped():
    for name in sorted(CALLERS):
        t = _body_text(name)
        assert t.replace("dispatched-ci / a11y", "x") != t
        assert any("a11y" in p for p in body_problems(t.replace("dispatched-ci / a11y", "x"))), name
        assert any("declared-field" in p for p in body_problems(t.replace("declared-field", "x"))), name


def test_reusable_never_expands_workflows_unquoted():
    """W3b-F (c): `for wf in $WORKFLOWS` globs and word-splits an input; the validated array must be used."""
    run = strip_shell_comments(REUSABLE.read_text(encoding="utf-8"))
    assert not re.search(r"\bin\s+\$\{?WORKFLOWS", run), "unquoted $WORKFLOWS expansion"
    planted = run.replace('"${wf_list[@]}"', "$WORKFLOWS", 1)
    assert re.search(r"\bin\s+\$\{?WORKFLOWS", planted)  # the pattern fires on the old form
