"""CI wave W3a (audit R13, R14, R30, R77): structural guarantees on .github/workflows.

Each test names the edit that makes it fail; see the verification recipe in the W3a
report. They parse the YAML (not grep), so a comment cannot satisfy or trip them.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
WF_DIR = ROOT / ".github" / "workflows"


def load(name: str) -> dict:
    return yaml.safe_load((WF_DIR / name).read_text(encoding="utf-8"))


def on(wf: dict) -> dict:
    return wf.get("on") or wf[True]  # PyYAML reads the bare key `on` as boolean True


WORKFLOWS = sorted(p.name for p in WF_DIR.glob("*.yml"))


def steps(wf: dict):
    for job_id, job in wf["jobs"].items():
        for st in job.get("steps", []):
            yield job_id, st


@pytest.mark.parametrize("name", WORKFLOWS)
def test_every_job_has_a_timeout(name):
    wf = load(name)
    # a job that calls a reusable workflow (`uses:`) cannot carry timeout-minutes (GitHub rejects
    # the key there); the callee's own jobs are checked as a workflow of their own below
    missing = [j for j, job in wf["jobs"].items() if "timeout-minutes" not in job and "uses" not in job]
    assert not missing, f"{name}: jobs without timeout-minutes: {missing} (R77/CI-07)"


@pytest.mark.parametrize("name", WORKFLOWS)
def test_every_workflow_declares_concurrency(name):
    wf = load(name)
    has = "concurrency" in wf or all("concurrency" in j for j in wf["jobs"].values())
    assert has, f"{name}: no concurrency group (R77/CI-07)"


@pytest.mark.parametrize("name", ["validate.yml", "a11y.yml"])
def test_main_runs_are_never_cancelled_and_never_share_a_group(name):
    """Only PR refs cancel; a push to main gets a per-run group so no red is superseded."""
    c = load(name)["concurrency"]
    assert c["cancel-in-progress"] == "${{ github.event_name == 'pull_request' }}"
    assert "github.run_id" in c["group"] and "pull_request" in c["group"]


@pytest.mark.parametrize("name", WORKFLOWS)
def test_no_expression_interpolated_into_a_run_script(name):
    bad = [(j, st.get("name")) for j, st in steps(load(name)) if "${{" in (st.get("run") or "")]
    assert not bad, f"{name}: `${{{{ }}}}` inside run: bodies (pass via env:): {bad}"


def test_validate_matrix_is_not_fail_fast_and_guards_survive_a_failed_step():
    job = load("validate.yml")["jobs"]["validate"]
    assert job["strategy"]["fail-fast"] is False
    names = [st.get("name", "") for st in job["steps"]]
    first_guard = names.index("Unit tests") + 1  # every step after the tests, whatever it is named
    assert first_guard < len(names)
    for st in job["steps"][first_guard:]:
        assert "!cancelled()" in str(st.get("if", "")), (
            f"step after Unit tests would be skipped by an earlier failure: {st.get('name')}")
    unit = next(st for st in job["steps"] if st.get("name") == "Unit tests")
    assert unit["timeout-minutes"] < job["timeout-minutes"], (
        "step cap must be below the job cap, or a hung test cancels the job and skips the guards")


def test_pytest_runs_show_skip_reasons_and_use_the_allowlist():
    """R14: every pytest run in CI uses -ra, full history, and the skip allowlist."""
    seen = 0
    for name in WORKFLOWS:
        wf = load(name)
        for job_id, job in wf["jobs"].items():
            for st in job.get("steps", []):
                run = st.get("run") or ""
                if re.search(r"(?m)^\s*make\s+test\b", run):
                    raise AssertionError(f"{name}:{job_id}: `make test` bypasses -ra and the skip gate; call pytest directly")
                if not re.search(r"(?m)^\s*(python3? -m )?pytest\b", run):
                    continue
                seen += 1
                where = f"{name}:{job_id}:{st.get('name')}"
                assert re.search(r"pytest tests .*-ra\b", run), f"{where}: no -ra"
                env = st.get("env") or {}
                assert env.get("GENAI_CI_SKIP_ALLOWLIST") == "tests/ci_skip_allowlist.json", where
                assert env.get("GENAI_CI_SKIP_CONTEXT") in {"validate", "refresh", "windows"}, where
                checkout = next(s for s in job["steps"] if "actions/checkout" in s.get("uses", ""))
                assert (checkout.get("with") or {}).get("fetch-depth") == 0, f"{where}: shallow checkout"
    assert seen == 5, f"expected 5 pytest invocations (validate, auto-refresh, atlas, cve-enrich, windows), saw {seen}"


def _paths(wf: dict, event: str) -> set[str]:
    return set(on(wf)[event]["paths"])


def test_a11y_path_filter_has_not_drifted_from_pages():
    a11y, pages = load("a11y.yml"), load("pages.yml")
    assert _paths(a11y, "push") == _paths(a11y, "pull_request"), "a11y push and PR filters differ"
    # What the a11y job consumes (verify_data_integrity, check_dead_filters, stats, licence
    # notices) must trigger it. Pages-only paths are the ones the a11y job never reads.
    pages_only = {"scripts/gen_site_feeds.py", "scripts/export_stix.py", "scripts/export_taxii.py",
                  "scripts/export_misp.py", ".github/workflows/pages.yml"}
    a11y_only = {"scripts/check_dead_filters.py", "scripts/verify_data_integrity.py", "tests/a11y/**",
                 ".github/workflows/a11y.yml"}
    assert _paths(pages, "push") - _paths(a11y, "push") == pages_only
    assert _paths(a11y, "push") - _paths(pages, "push") == a11y_only


def test_pages_build_waits_for_a_green_validate_on_the_same_commit():
    wf = load("pages.yml")
    jobs = wf["jobs"]
    assert "validate-gate" in jobs["build"]["needs"] if isinstance(jobs["build"]["needs"], list) \
        else jobs["build"]["needs"] == "validate-gate"
    run = next(st["run"] for st in jobs["validate-gate"]["steps"] if "ci_status.py" in st.get("run", ""))
    assert "--required-only" in run and "--wait" in run and '"$SHA"' in run
    assert jobs["validate-gate"]["permissions"]["actions"] == "read"
    assert jobs["deploy"]["needs"] == "build"


def test_package_classifiers_are_all_covered_by_ci():
    """R77/S6-09: every Python version the classifiers claim is exercised somewhere in CI."""
    meta = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    claimed = {c.rsplit(" :: ", 1)[1] for c in meta["classifiers"]
               if re.fullmatch(r"Programming Language :: Python :: 3\.\d+", c)}
    wf = load("validate.yml")["jobs"]
    tested = set(wf["validate"]["strategy"]["matrix"]["python-version"]) | \
        set(wf["package-compat"]["strategy"]["matrix"]["python-version"])
    assert claimed == tested, f"classifiers {sorted(claimed)} vs CI {sorted(tested)}"
    assert meta["requires-python"] == f">={min(claimed)}"


def test_main_red_alert_is_not_given_pull_request_code():
    """workflow_run must never check out the triggering ref (it would run PR code with write)."""
    wf = load("main-red-alert.yml")
    for _, st in steps(wf):
        if "actions/checkout" in st.get("uses", ""):
            assert "ref" not in (st.get("with") or {}), "main-red-alert must check out the default branch"


def _script_commands(run: str) -> list[str]:
    return [ln.strip() for ln in run.splitlines() if ln.strip().startswith("python scripts/")]


def test_validate_builds_the_pages_trees_and_runs_the_verifier_like_pages():
    """R30: a PR must exercise pages.yml's integrity gate. The command list is derived from
    pages.yml's build job, so the two cannot drift silently."""
    pages = load("pages.yml")["jobs"]["build"]["steps"]
    wanted = ["export_integrity.py notices", "gen_docs_core_data.py", "gen_site_feeds.py", "check_dead_filters.py",
              "export_stix.py", "export_taxii.py", "export_misp.py", "gen_data_integrity.py",
              "verify_data_integrity.py --require docs/data,docs/taxii2,docs/misp"]
    page_cmds = [c for st in pages for c in _script_commands(st.get("run") or "")]
    for w in wanted:
        assert any(c.startswith("python scripts/" + w) for c in page_cmds), f"pages.yml lost: {w}"
    vsteps = load("validate.yml")["jobs"]["validate"]["steps"]
    step = next(s for s in vsteps if s.get("name", "").startswith("Pages export trees"))
    assert "!cancelled()" in step["if"]
    got = _script_commands(step["run"])
    order = [next(i for i, c in enumerate(got) if c.startswith("python scripts/" + w)) for w in wanted]
    assert order == sorted(order), "validate runs the pages steps in a different order than pages.yml"
    assert "cp data/incidents.min.json docs/data/incidents.min.json" in step["run"]
    names = [s.get("name", "") for s in vsteps]
    assert names.index(step["name"]) > names.index("Validate the FULL STIX bundle with the reference validator (R04)")


# ---- W3b (audit R24, RCF-F3): the refresh workflows run the same build as `make build` ----

MAKEFILE = ROOT / "Makefile"
# merge_and_dedupe.py runs both itself (input_guard.enforce / id_contract.enforce), so a
# workflow that runs the merge has run them; asserted below so the exception stays honest.
ENFORCED_INSIDE_MERGE = {"input_guard.py", "id_contract.py"}
# workflow -> (job holding the build, scripts of `make build` it deliberately runs elsewhere)
REFRESH_BUILDERS = {
    "auto-refresh.yml": ("refresh", {}),
    "atlas-refresh.yml": ("refresh", {
        "lint_atlas_ids.py": "its own recorded-not-fatal step: an id removed upstream needs a human decision "
                             "and must not stop the PR opening"}),
    "cve-enrich.yml": ("enrich", {}),
}


def make_build_scripts(makefile_text: str) -> list[str]:
    """The python scripts `make build` runs, in order, from the Makefile itself."""
    lines = makefile_text.splitlines()
    rules: dict[str, list[str]] = {}
    prereqs: dict[str, list[str]] = {}
    cur = None
    for ln in lines:
        m = re.match(r"^([A-Za-z0-9_.-]+):\s*(.*)$", ln)
        if m and not ln.startswith(("\t", " ", "#", ".")):
            cur = m.group(1)
            prereqs[cur] = m.group(2).split()
            rules[cur] = []
        elif ln.startswith("\t") and cur:
            rules[cur].append(ln.strip())
        elif ln.strip() and not ln.startswith("#"):
            cur = None
    out = []
    for t in prereqs["build"]:
        out += re.findall(r"python scripts/(\w+\.py)", " ".join(rules.get(t, [])))
    return out


BUILD_STEP_OK_IF = ("success()", "${{ success() }}", "steps.changed.outputs.changed == 'true'")  # atlas: no-op when upstream is unchanged


_PIPE = re.compile(r"(?<!\|)\|(?!\|)")
_PF_ON = re.compile(r"\bset\b[^;&|]*\s-[A-Za-z]*o\s+pipefail\b")
_PF_OFF = re.compile(r"\bset\b[^;&|]*\s\+[A-Za-z]*o\s+pipefail\b")
_SEG_SPLIT = re.compile(r";|&&|\|\|")
_PS = re.compile(r"\$\{?PIPESTATUS\[[^\]]*\]\}?")  # one element, e.g. ${PIPESTATUS[0]}


def _acts_on(seg: str, ref: str) -> bool:
    """True if `seg` makes a decision from the value `ref` (a regex): exit/return with it as the
    argument, or it inside [ ], [[ ]], test or (( )). An assignment, a `:` no-op, an array copy,
    an echo, or `&&`/`||` after an assignment (they test the ASSIGNMENT's status) do not act on it."""
    seg = seg.strip()
    return bool(re.match(rf"(exit|return)\s+\"?{ref}", seg)
                or re.match(rf"(if\s+)?(\[\[?|test\b)[^\n]*{ref}", seg)
                or re.match(rf"(if\s+)?\(\([^)]*{ref}", seg))


def pipeline_hides_failure(lines: list[str], shell: str) -> str:
    """"" if every pipeline in the step keeps the left side's exit status, else why not.

    Structural, per pipeline, in command order (FU-1216; gate-w3bf bounce-2 advisory a, gate-fu1216
    bounce 1). Each command line is split into segments on `;`, `&&`, `||`. A pipeline segment is
    protected if EITHER `set -o pipefail` is in force at that point (an earlier segment set it and
    no later one, before the pipeline, switched it off), OR the NEXT segment acts on PIPESTATUS:
    `exit`/`return` with `${PIPESTATUS[i]}` as argument, or it inside `[ ]`, `[[ ]]`, `test`,
    `(( ))`; or the next segment assigns it to a variable (`rc=${PIPESTATUS[0]}`) and a later
    segment acts on that variable the same way. Not protection: an echoed/printed PIPESTATUS, a
    bare assignment nothing acts on, `: "${PIPESTATUS[0]}"`, an array copy, `rc=${PIPESTATUS[0]}
    && echo ok` (the `&&` tests the assignment), a read after an intervening command (it resets
    PIPESTATUS), or one pipeline's check standing in for a different pipeline's.
    Under `shell: sh` (`sh -e {0}`) neither escape counts: PIPESTATUS is bash-only (measured on
    dash: "Bad substitution") and pipefail is not portable to sh. The gate measured Ubuntu 24.04
    dash 0.5.12 under WSL: "set: Illegal option -o pipefail". A newer dash (the one this author
    measured, from Git for Windows) accepts it, so the rule is "no credit under sh", and the fix is
    `shell: bash`. Limits: no shell grammar (a pipe inside quotes, `if`/`while` bodies, a
    here-document or a subshell is segmented as plain text); `set -o pipefail` inside a function
    or a subshell counts as in force; `set -e` alone is assumed (the shell check enforces -e)."""
    segs = [(c.strip()) for c in lines for c in _SEG_SPLIT.split(c)]
    segs = [c for c in segs if c]
    pipes = [k for k, c in enumerate(segs) if _PIPE.search(c) and not c.startswith(("echo", "cat ", "printf"))]
    if not pipes:
        return ""
    if shell.split()[:1] == ["sh"]:
        return "`shell: sh` has no pipefail and no PIPESTATUS; use `shell: bash`"
    if shell == "bash" or "pipefail" in shell:
        return ""
    reasons = []
    for k in pipes:
        on = False
        for c in segs[:k + 1]:
            if c.startswith(("echo", "printf")):
                continue
            ev = sorted([(m.start(), True) for m in _PF_ON.finditer(c)] + [(m.start(), False) for m in _PF_OFF.finditer(c)])
            if c is segs[k]:
                ev = [e for e in ev if e[0] < _PIPE.search(c).start()]
            for _pos, v in ev:
                on = v
        if on:
            continue
        nxt = segs[k + 1] if k + 1 < len(segs) else ""
        flat = _PS.sub("PSX", nxt)
        if _acts_on(flat, r"\"?PSX"):
            continue
        v = re.match(r"(?:local\s+)?(\w+)=\"?PSX\"?$", flat)
        if v and any(_acts_on(d, rf"\"?\$\{{?{v.group(1)}\b") for d in segs[k + 2:]):
            continue
        reasons.append(k)
    if not reasons:
        return ""
    k = reasons[0]
    nxt = segs[k + 1] if k + 1 < len(segs) else ""
    later = [c for c in segs[k + 2:] if "PIPESTATUS" in c and not c.startswith(("echo", "printf"))]
    if "PIPESTATUS" in nxt and nxt.startswith(("echo", "printf")):
        return "PIPESTATUS appears but is only echoed, or comes before the pipeline"
    if "PIPESTATUS" in nxt:
        return ("PIPESTATUS is not acted on by the command right after the pipeline (an assignment nothing tests, "
                "`:`, an array copy or `&& echo` do not read its value)")
    if later:
        return "PIPESTATUS is read after an intervening command, which has already reset it"
    if any("PIPESTATUS" in c for c in segs):
        return "PIPESTATUS appears but is only echoed, or comes before the pipeline"
    if _PF_ON.search("\n".join(segs)):
        return "pipefail is set only after the pipeline (or switched off before it)"
    return "no pipefail before it and no PIPESTATUS check after it"


def refresh_build_problems(wf_text: str, job: str, makefile_text: str, exempt: dict) -> list[str]:
    doc = yaml.safe_load(wf_text)
    run = "\n".join(s.get("run", "") for s in doc["jobs"][job]["steps"])
    cmds = [ln.strip() for ln in run.splitlines() if not ln.strip().startswith("#")]
    problems = []
    uses_make_build = any(re.match(r"make build(\s|;|$)", c) for c in cmds)  # also `make build 2>&1 | tee x`: fatality is checked below
    for script in make_build_scripts(makefile_text):
        if uses_make_build or script in exempt:
            continue
        if script in ENFORCED_INSIDE_MERGE and any("python scripts/merge_and_dedupe.py" in c for c in cmds):
            continue
        if not any(f"python scripts/{script}" in c for c in cmds):
            problems.append(f"{job}: `make build` runs {script} but this workflow never does")
    if not (uses_make_build or any("python scripts/render_docs_stats.py" in c for c in cmds)):
        problems.append(f"{job}: render_docs_stats.py never runs")
    # P4 (W3b-F b): the step that runs the build must itself be fatal. A build that fails
    # but lets the job go green opens a PR from stale artifacts.
    for step in doc["jobs"][job]["steps"]:
        lines = [ln.strip() for ln in step.get("run", "").splitlines() if ln.strip() and not ln.strip().startswith("#")]
        if not any(re.match(r"make\b.*\bbuild\b", c) or "python scripts/merge_and_dedupe.py" in c for c in lines):
            continue
        label = f"{job}: build step {step.get('name')!r}"
        if step.get("continue-on-error"):
            problems.append(f"{label} must be fatal (continue-on-error)")
        if str(step.get("if", "success()")).strip() not in BUILD_STEP_OK_IF:
            problems.append(f"{label} must be fatal (disabling if: {step.get('if')!r})")
        run_text = "\n".join(lines)
        for c in lines:
            c_ = re.sub(r"\|\|\s*exit\s+[1-9]\d*\b", "", c)  # `|| exit 1` keeps the failure
            if re.search(r"\|\||;\s*(true|:)\s*$|\bset\s+\+e\b|\bset\s+\+o\s+errexit\b", c_):
                problems.append(f"{label} must be fatal (error-swallowing shell: {c!r})")
        shell = str(step.get("shell") or "").strip()
        if shell:
            if not re.match(r"(ba)?sh\b", shell):
                problems.append(f"{label} must be fatal (custom shell {shell!r})")
            elif shell not in ("bash", "sh") and not re.search(r"(^|\s)-[A-Za-z]*e[A-Za-z]*(\s|$)", shell):  # bare sh is `sh -e {0}`
                problems.append(f"{label} must be fatal (shell {shell!r} has no -e)")
        why = pipeline_hides_failure(lines, shell)
        if why:
            problems.append(f"{label} must be fatal (a pipeline without pipefail or a PIPESTATUS check hides the build's exit code: {why})")
    drift = [c for c in cmds if c in ("make check-stats-drift",) or "python scripts/check_stats_drift.py" in c]
    if not drift:
        problems.append(f"{job}: check_stats_drift.py (make check-stats-drift) never runs")
    else:
        step = next(s for s in doc["jobs"][job]["steps"] if "check_stats_drift" in s.get("run", "") or "check-stats-drift" in s.get("run", ""))
        if step.get("continue-on-error") or str(step.get("if", "success()")).strip() not in (
                "success()", "${{ success() }}", "always()", "steps.changed.outputs.changed == 'true'"):  # atlas: no-op when upstream is unchanged
            problems.append(f"{job}: the drift check must be a hard gate (no continue-on-error, no disabling if:)")
        steps = doc["jobs"][job]["steps"]
        cpr = next((i for i, s in enumerate(steps) if str(s.get("uses", "")).startswith("peter-evans/create-pull-request")), None)
        if cpr is None or steps.index(step) > cpr:
            problems.append(f"{job}: the drift check must precede create-pull-request")
    return problems


@pytest.mark.parametrize("name", sorted(REFRESH_BUILDERS))
def test_refresh_workflow_runs_every_make_build_step_and_the_drift_gate(name):
    job, exempt = REFRESH_BUILDERS[name]
    wf_text = (WF_DIR / name).read_text(encoding="utf-8")
    mk = MAKEFILE.read_text(encoding="utf-8")
    assert refresh_build_problems(wf_text, job, mk, exempt) == []
    # every documented exemption is a real step of the same workflow
    if "lint_atlas_ids.py" in exempt:
        step = next(s for s in yaml.safe_load(wf_text)["jobs"][job]["steps"] if "lint_atlas_ids.py" in s.get("run", ""))
        assert step.get("continue-on-error") is True


def test_the_scripts_exempted_as_enforced_inside_the_merge_really_are():
    src = (ROOT / "scripts" / "merge_and_dedupe.py").read_text(encoding="utf-8")
    assert "input_guard.enforce(" in src and "id_contract.enforce(" in src


def test_make_build_script_list_is_read_from_the_makefile():
    got = make_build_scripts(MAKEFILE.read_text(encoding="utf-8"))
    assert got[0] == "input_guard.py" and "merge_and_dedupe.py" in got and got[-1] == "lint_atlas_ids.py", got


def test_refresh_build_parity_check_fires():
    """Each mutation names the edit that must make the check fail (agreement 6)."""
    mk = MAKEFILE.read_text(encoding="utf-8")
    cve = (WF_DIR / "cve-enrich.yml").read_text(encoding="utf-8")
    atlas = (WF_DIR / "atlas-refresh.yml").read_text(encoding="utf-8")
    auto = (WF_DIR / "auto-refresh.yml").read_text(encoding="utf-8")
    ex_atlas = REFRESH_BUILDERS["atlas-refresh.yml"][1]

    def fires(text, job, exempt, needle):
        assert any(needle in p for p in refresh_build_problems(text, job, mk, exempt)), needle

    # cve-enrich as it was before R24: the hand-copied subset
    old = cve.replace("        run: make build", "        run: |\n          python scripts/parse_existing.py\n          python scripts/merge_and_dedupe.py\n          python scripts/render_markdown.py\n          python scripts/validate.py")
    assert old != cve
    fires(old, "enrich", {}, "render_docs_stats.py never runs")
    fires(old, "enrich", {}, "lint_atlas_ids.py but this workflow never does")
    # the drift gate removed, neutered, or moved after the PR step
    fires(cve.replace("        run: make check-stats-drift", "        run: echo skipped"), "enrich", {}, "never runs")
    fires(cve.replace("        run: make check-stats-drift", "        continue-on-error: true\n        run: make check-stats-drift"), "enrich", {}, "hard gate")
    fires(atlas.replace("          python scripts/check_stats_drift.py\n", ""), "refresh", ex_atlas, "never runs")
    fires(atlas.replace("python scripts/render_docs_stats.py", "python scripts/render_markdown.py", 1), "refresh", ex_atlas, "render_docs_stats.py")
    # the exempted lint script removed from its own step, and a build step switched off
    fires(atlas.replace("python scripts/lint_atlas_ids.py 2>&1 | tee", "echo | tee"), "refresh", {}, "lint_atlas_ids.py")
    fires(atlas.replace("        if: steps.changed.outputs.changed == 'true'\n        id: build", "        if: false\n        id: build"), "refresh", ex_atlas, "hard gate")
    fires(auto.replace("          python scripts/validate.py\n          python scripts/lint_atlas_ids.py\n", "          python scripts/lint_atlas_ids.py\n"), "refresh", {}, "validate.py")
    # P4: the build step made non-fatal, three ways (gate probe P4 was the first)
    fires(cve.replace("        run: make build", "        continue-on-error: true\n        run: make build"), "enrich", {}, "must be fatal (continue-on-error)")
    fires(cve.replace("        run: make build", "        run: make build || true"), "enrich", {}, "must be fatal (error-swallowing")
    fires(cve.replace("        run: make build", "        if: always() && false\n        run: make build"), "enrich", {}, "disabling if:")
    fires(auto.replace("          python scripts/merge_and_dedupe.py\n", "          python scripts/merge_and_dedupe.py || true\n", 1), "refresh", {}, "error-swallowing")
    fires(atlas.replace("        if: steps.changed.outputs.changed == 'true'\n        id: build", "        if: always()\n        id: build"), "refresh", ex_atlas, "disabling if:")
    # W3b-F bounce 1 (b): a pipe without pipefail, and a shell with no -e
    fires(cve.replace("        run: make build", "        run: make build 2>&1 | tee build.log"), "enrich", {}, "pipeline without pipefail")
    fires(cve.replace("        run: make build", "        shell: bash {0}\n        run: make build"), "enrich", {}, "has no -e")
    fires(cve.replace("        run: make build", "        shell: pwsh\n        run: make build"), "enrich", {}, "custom shell")
    # ... and the same edits made safe must stay allowed (controls)
    for ok in ("        run: make build 2>&1 | tee build.log; exit \"${PIPESTATUS[0]}\"",
               "        run: |\n          set -o pipefail\n          make build 2>&1 | tee build.log",
               "        shell: bash\n        run: make build 2>&1 | tee build.log",
               "        shell: bash -eo pipefail {0}\n        run: make build",
               "        run: make build || exit 1"):
        assert refresh_build_problems(cve.replace("        run: make build", ok, 1), "enrich", mk, {}) == [], ok
    # FU-1216 (gate-w3bf bounce-2 advisory a): the three textual false results, each a mutation
    # that the old `"PIPESTATUS" in text` / `set -o pipefail in text` / shell-name test accepted
    def pipe_fires(run_block, needle, shell=""):
        sh = f"        shell: {shell}\n" if shell else ""
        t = cve.replace("        run: make build", sh + run_block, 1)
        assert any(needle in p for p in refresh_build_problems(t, "enrich", mk, {})), (run_block, shell)

    pipe_fires("        run: |\n          make build 2>&1 | tee build.log\n          echo \"rc=${PIPESTATUS[0]}\"",
               "only echoed")                                                            # echo of PIPESTATUS
    pipe_fires("        run: make build 2>&1 | tee build.log; echo \"rc=${PIPESTATUS[0]}\"", "only echoed")
    pipe_fires("        run: |\n          make build 2>&1 | tee build.log\n          set -o pipefail",
               "only after the pipeline")                                          # pipefail after the pipe
    pipe_fires("        run: |\n          set -o pipefail\n          set +o pipefail\n          make build 2>&1 | tee b.log",
               "switched off before it")                                                 # switched off again
    pipe_fires("        run: |\n          set -o pipefail\n          make build 2>&1 | tee build.log", "`shell: sh`", "sh")
    pipe_fires("        run: |\n          set -o pipefail\n          make build 2>&1 | tee build.log", "`shell: sh`", "sh -e {0}")
    pipe_fires("        run: make build 2>&1 | tee b.log; exit \"${PIPESTATUS[0]}\"", "`shell: sh`", "sh")
    # FU-1216 gate-fu1216 bounce 1: PIPESTATUS that is read but not acted on, or read too late
    nope = "PIPESTATUS is"
    pipe_fires("        run: |\n          make build 2>&1 | tee b.log\n          rc=${PIPESTATUS[0]}\n          echo \"rc=$rc\"", nope)
    pipe_fires("        run: |\n          make build 2>&1 | tee b.log\n          rc=${PIPESTATUS[0]}", nope)
    pipe_fires("        run: |\n          make build 2>&1 | tee b.log\n          : \"${PIPESTATUS[0]}\"", nope)
    pipe_fires("        run: |\n          make build 2>&1 | tee b.log\n          st=(\"${PIPESTATUS[@]}\")", nope)
    pipe_fires("        run: |\n          make build 2>&1 | tee b.log\n          rc=${PIPESTATUS[0]} && echo ok", nope)
    pipe_fires("        run: make build 2>&1 | tee b.log; rc=${PIPESTATUS[0]} || echo x", nope)
    # A1: an intervening command resets PIPESTATUS; another pipeline's check does not cover this one
    pipe_fires("        run: |\n          make build 2>&1 | tee b.log\n          echo done\n          exit \"${PIPESTATUS[0]}\"", nope)
    pipe_fires("        run: |\n          make build 2>&1 | tee b.log\n          date\n          exit \"${PIPESTATUS[0]}\"", nope)
    pipe_fires("        run: |\n          ls | wc -l\n          [ \"${PIPESTATUS[0]}\" -eq 0 ] || exit 1\n          make build 2>&1 | tee b.log", "comes before the pipeline")
    pipe_fires("        run: |\n          make build 2>&1 | tee b.log\n          ls | wc -l\n          set -o pipefail", "only after the pipeline")
    # controls: sh with no pipe is fine (bare `shell: sh` is `sh -e {0}`, so it is not "no -e" either);
    # an assignment later consumed, and PIPESTATUS checked in a test, stay allowed
    for ok in ("        shell: sh\n        run: make build",
               "        run: |\n          make build 2>&1 | tee b.log\n          rc=${PIPESTATUS[0]}\n          exit $rc",
               "        run: |\n          make build 2>&1 | tee b.log\n          [ \"${PIPESTATUS[0]}\" -eq 0 ] || exit 1",
               "        run: |\n          set -eo pipefail\n          make build 2>&1 | tee b.log",
               "        run: |\n          make build 2>&1 | tee b.log\n          [[ \"${PIPESTATUS[0]}\" -eq 0 ]] || exit 1",
               "        run: make build 2>&1 | tee b.log; exit \"${PIPESTATUS[0]}\"",
               "        run: |\n          make build 2>&1 | tee b.log\n          rc=${PIPESTATUS[0]}\n          echo \"rc=$rc\"\n          exit $rc",
               "        run: |\n          set -o pipefail\n          ls | wc -l\n          make build 2>&1 | tee b.log"):
        assert refresh_build_problems(cve.replace("        run: make build", ok, 1), "enrich", mk, {}) == [], ok
    # control: the unmutated files are clean
    assert refresh_build_problems(cve, "enrich", mk, {}) == []


# RCF-F3: cve-enrich had no step-level timeout-minutes anywhere, so one hung request ate the
# whole job cap and cancelled the job instead of failing a step.
CVE_ENRICH_MEASURED_MIN = {  # step name -> minutes (source in the comment)
    "Re-pull AI/ML CVEs (NVD + GHSA + OSV)": 35,        # run 28566729095 (2026-07-02), public NVD rate
    "Refresh CVE rejection snapshot": 45,                # ESTIMATE: 2,500 req x 1.07 s floor; not measured in this workflow
    "Unit tests": 24,                                    # validate.yml: up to 23.7 min with datasets
}
CVE_ENRICH_HEADROOM = 1.3


def cve_enrich_budget_problems(text: str) -> list[str]:
    job = yaml.safe_load(text)["jobs"]["enrich"]
    cap = job["timeout-minutes"]
    problems = [f"step {s.get('name') or s.get('uses')!r} has no step-level timeout-minutes"
                for s in job["steps"] if "timeout-minutes" not in s]
    by_name = {s.get("name"): s for s in job["steps"]}
    for name, measured in CVE_ENRICH_MEASURED_MIN.items():
        step = by_name.get(name)
        if step is None:
            problems.append(f"step {name!r} not found")
        elif step.get("timeout-minutes", 0) < measured * CVE_ENRICH_HEADROOM:
            problems.append(f"step {name!r} cap {step.get('timeout-minutes')} is under {CVE_ENRICH_HEADROOM}x its {measured} min")
    for s in job["steps"]:
        if s.get("timeout-minutes", 0) >= cap:
            problems.append(f"step {s.get('name') or s.get('uses')!r} cap is not below the job cap {cap}")
    if cap < sum(CVE_ENRICH_MEASURED_MIN.values()) * CVE_ENRICH_HEADROOM:
        problems.append(f"job cap {cap} is under {CVE_ENRICH_HEADROOM}x the sum of the long steps")
    return problems


def test_cve_enrich_every_step_has_a_cap_and_the_job_cap_fits_the_measured_path():
    assert cve_enrich_budget_problems((WF_DIR / "cve-enrich.yml").read_text(encoding="utf-8")) == []


def test_cve_enrich_budget_check_fires():
    t = (WF_DIR / "cve-enrich.yml").read_text(encoding="utf-8")
    assert any("no step-level" in p for p in cve_enrich_budget_problems(t.replace("        timeout-minutes: 5\n        run: |\n          echo \"::group::Diff stats\"", "        run: |\n          echo \"::group::Diff stats\"", 1)))
    assert any("job cap" in p for p in cve_enrich_budget_problems(t.replace("timeout-minutes: 150", "timeout-minutes: 120")))
    assert any("under 1.3x" in p for p in cve_enrich_budget_problems(t.replace("timeout-minutes: 60  # measured 35", "timeout-minutes: 40  # measured 35")))
    assert any("not below the job cap" in p for p in cve_enrich_budget_problems(t.replace("timeout-minutes: 60  # measured 35", "timeout-minutes: 150  # measured 35")))


# ---- W3b (audit R29): the Windows job and its skip context ----

ALLOWLIST = ROOT / "tests" / "ci_skip_allowlist.json"


def windows_problems(wf_text: str, allowlist_text: str) -> list[str]:
    import json

    problems = []
    doc = yaml.safe_load(wf_text)
    job = doc["jobs"]["windows"]
    if job.get("runs-on") != "windows-latest":
        problems.append("the windows job must run on windows-latest")
    trig = on(doc)
    for t in ("pull_request", "schedule", "workflow_dispatch"):
        if t not in trig:
            problems.append(f"windows.yml must trigger on {t}")
    if "main" not in (trig.get("push") or {}).get("branches", []):
        problems.append("windows.yml must run on push to main")
    step = next((s for s in job["steps"] if re.search(r"(?m)^\s*pytest tests\b", s.get("run", ""))), None)
    if step is None:
        return problems + ["the windows job runs no pytest"]
    env = step.get("env") or {}
    if env.get("GENAI_CI_SKIP_CONTEXT") != "windows":
        problems.append("the windows pytest step must use GENAI_CI_SKIP_CONTEXT: windows")
    if env.get("GENAI_CI_SKIP_ALLOWLIST") != "tests/ci_skip_allowlist.json":
        problems.append("the windows pytest step must use the skip allowlist")
    if env.get("REQUIRE_DATASETS") != "1":
        problems.append("the windows pytest step must set REQUIRE_DATASETS=1")
    if not any("datasets" in s.get("run", "") and "pip install" in s.get("run", "") for s in job["steps"]):
        problems.append("the windows job must install datasets")
    checkout = next(s for s in job["steps"] if "actions/checkout" in s.get("uses", ""))
    if (checkout.get("with") or {}).get("fetch-depth") != 0:
        problems.append("the windows checkout must be fetch-depth: 0")
    if not step.get("timeout-minutes") or step["timeout-minutes"] >= job["timeout-minutes"]:
        problems.append("the unit-test step cap must be below the job cap")
    entries = json.loads(allowlist_text)["skips"]
    win = [e for e in entries if "windows" in e.get("contexts", [])]
    if not any(e["test"].endswith("test_udp_sendmsg_to_remote_raises") for e in win):
        problems.append("the Windows-only sendmsg skip is not allowlisted for context windows")
    for e in entries:
        if e["test"].endswith("test_udp_sendmsg_to_remote_raises") and set(e.get("contexts", [])) != {"windows"}:
            problems.append("the sendmsg skip is structural on Windows only: on Linux that test must RUN")
    return problems


def test_windows_job_is_wired_like_the_other_pytest_jobs():
    assert windows_problems(WF_DIR.joinpath("windows.yml").read_text(encoding="utf-8"),
                            ALLOWLIST.read_text(encoding="utf-8")) == []


def test_windows_check_fires():
    t = (WF_DIR / "windows.yml").read_text(encoding="utf-8")
    al = ALLOWLIST.read_text(encoding="utf-8")
    assert windows_problems(t, al) == []  # control

    def fires(text, needle, allow=al):
        assert any(needle in p for p in windows_problems(text, allow)), needle

    fires(t.replace("windows-latest", "ubuntu-latest"), "windows-latest")
    fires(t.replace("GENAI_CI_SKIP_CONTEXT: windows", "GENAI_CI_SKIP_CONTEXT: validate"), "GENAI_CI_SKIP_CONTEXT")
    fires(t.replace("          GENAI_CI_SKIP_ALLOWLIST: tests/ci_skip_allowlist.json\n", ""), "skip allowlist")
    fires(t.replace('REQUIRE_DATASETS: "1"', 'REQUIRE_DATASETS: "0"'), "REQUIRE_DATASETS")
    fires(t.replace("  pull_request:\n", ""), "pull_request")
    fires(t.replace("  schedule:\n    - cron: \"17 3 * * *\"\n", ""), "schedule")
    fires(t.replace("          fetch-depth: 0", "          fetch-depth: 1"), "fetch-depth")
    fires(t.replace("        timeout-minutes: 60\n        run: pytest", "        timeout-minutes: 75\n        run: pytest"), "below the job cap")
    # the allowlist side: drop the windows entry, or widen it to Linux
    import json
    d = json.loads(al)
    d["skips"] = [e for e in d["skips"] if not e["test"].endswith("test_udp_sendmsg_to_remote_raises")]
    fires(t, "not allowlisted", json.dumps(d))
    d = json.loads(al)
    for e in d["skips"]:
        if e["test"].endswith("test_udp_sendmsg_to_remote_raises"):
            e["contexts"] = ["windows", "validate"]
    fires(t, "must RUN", json.dumps(d))


def test_no_measurement_only_trigger_or_temp_workflow_is_left_in_the_tree():
    """W3b used branch-push triggers and a probe workflow to measure and prove the new jobs
    live. They must not ship: a `push` trigger on a feature branch re-runs the suite on every commit."""
    leftovers = []
    for p in sorted(WF_DIR.glob("*.yml")):
        text = p.read_text(encoding="utf-8")
        if p.name.startswith("tmp-") or "MEASUREMENT-ONLY" in text:
            leftovers.append(p.name)
        push = on(yaml.safe_load(text)).get("push") or {}
        extra = [b for b in push.get("branches", []) if b != "main"]
        if extra:
            leftovers.append(f"{p.name}: push branches {extra}")
    assert not leftovers, leftovers


def test_main_red_alert_watches_every_workflow_ci_status_gates_on():
    """W3b/R29: the name lists only. This compares the alert's workflow_run list with
    ci_status's gated names plus main_red.ALERT_ONLY; it cannot show that a red nightly run
    alerts. That is proved behaviourally in tests/test_main_red.py (scheduled-run cases and the
    `if:` evaluation). "Windows tests" is deliberately NOT in ci_status (FD-4b, pending RU-15)."""
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    import ci_status
    import main_red

    watched = set(on(load("main-red-alert.yml"))["workflow_run"]["workflows"])
    gated = set(ci_status.REQUIRED) | set(ci_status.OPTIONAL)
    assert "Windows tests" not in gated, "making Windows a PASS-gate input is the user's RU-15 ruling"
    assert watched == (gated - {"CodeQL"}) | set(main_red.ALERT_ONLY), (watched, gated)  # CodeQL is GitHub's own default setup, not a repo workflow file
    names = {load(p)["name"] for p in WORKFLOWS}
    assert watched <= names, watched - names  # every watched name is a real workflow's `name:`
