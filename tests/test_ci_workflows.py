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
    missing = [j for j, job in wf["jobs"].items() if "timeout-minutes" not in job]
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
                assert env.get("GENAI_CI_SKIP_CONTEXT") in {"validate", "refresh"}, where
                checkout = next(s for s in job["steps"] if "actions/checkout" in s.get("uses", ""))
                assert (checkout.get("with") or {}).get("fetch-depth") == 0, f"{where}: shallow checkout"
    assert seen == 4, f"expected 4 pytest invocations (validate, auto-refresh, atlas, cve-enrich), saw {seen}"


def _paths(wf: dict, event: str) -> set[str]:
    return set(on(wf)[event]["paths"])


def test_a11y_path_filter_has_not_drifted_from_pages():
    a11y, pages = load("a11y.yml"), load("pages.yml")
    assert _paths(a11y, "push") == _paths(a11y, "pull_request"), "a11y push and PR filters differ"
    # What the a11y job consumes (verify_data_integrity, check_dead_filters, stats, licence
    # notices) must trigger it. Pages-only paths are the ones the a11y job never reads.
    pages_only = {"data/incidents.json", "scripts/export_stix.py", "scripts/export_taxii.py",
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
    wanted = ["export_integrity.py notices", "gen_docs_core_data.py", "check_dead_filters.py",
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
