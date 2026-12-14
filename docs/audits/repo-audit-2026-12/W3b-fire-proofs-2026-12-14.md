# W3b (CI wave, slice 2): fire-proofs for R21, R24, R29 and RCF-F3

> **Dated record, do-not-regenerate** (CLAUDE.md agreement 4). Written 2026-12-14 on branch `ws4/w3b-ci-wave-2026-12-14`, created from `origin/main` `a3276272`.
> Every proof below names the input that makes the check fail, shows it failing, and says what restored it. Run ids are GitHub Actions runs on this branch.
> Expected data delta: zero. `git diff a3276272..HEAD --name-only | grep -c '^data/'` prints `0`.

## 0. Premises in the brief that did not hold

| Brief or register said | Measured |
|---|---|
| R21: "Today the grep over `scripts/*.py` and `src/` finds none, so the guard is cheap and currently clean" | An AST scan over `scripts/`, `src/`, `ingest/` (recursive) finds **three** files. `scripts/check_slim_projection.py:44` (`exec` + `compile`, a W2 guard that compiles `_slim_entry` out of `merge_and_dedupe.py`), `scripts/readme_assets/tax.py:2` (`exec`), `scripts/scrape_aiid.py:104` (`__import__("datetime")`). The carlini result (R21 PARTIAL) already corrected the recursion; it predates `check_slim_projection.py`, so its "2 allowlist entries" is now 3 sites. `scrape_aiid.py` was fixed (`import datetime`), leaving **3 allowlist entries over 2 files**. |
| R21 fire input "the M02b hook line" | The M02b hook text is not recorded verbatim anywhere in the audit (05 §5a names the commit `5a956f16`, which is not in the repo). The fire input used is the shape the audit describes: a one-line `exec("...")` appended to `scripts/merge_and_dedupe.py`. |
| R24: "`make build` plus `make check-stats-drift` in all three workflows" | Taken literally for `cve-enrich.yml` only. `atlas-refresh.yml` cannot run `make build` as written: `make build` ends in `lint-atlas`, and that workflow's lint is a deliberate recorded-not-fatal step (an id removed upstream needs a human decision and the PR must still open). `auto-refresh.yml` already ran every `make build` script plus `check_stats_drift.py` (its own comment says "Mirrors `make build` + `make check-stats-drift`"); rewriting that live-proven step was not worth the risk. All three are held to `make build` + drift by a parity test derived from the Makefile (section R24-c). |
| R24: "Dead `pull_request` a11y runs with zero jobs sit red on every refresh PR" | Not fixed here, and cannot be by this item: those runs are GitHub's own response to a GITHUB_TOKEN-opened PR. The commit statuses are what the PR now shows as a real signal. |
| `tests/test_check_corpus_flips.py` harness | `j["steps"]` raised `KeyError` once a job is a bare reusable-workflow call (8 tests, found only by the full suite, not the subset). Fixed with `j.get("steps", [])`. |
| Four tests skip without bash (R29) | On `windows-latest` and on this Windows box bash is found (Git for Windows), so none of them skipped. The only unlisted skip in the Windows context was the one the brief named, `test_udp_sendmsg_to_remote_raises`. |

## R21. AST ban on dynamic code execution

Guard: `tests/test_no_dynamic_exec.py`.

- **Scope:** `scripts/`, `src/`, `ingest/` (recursive) and root `*.py`. **Not scanned:** `tests/` (they patch with `__import__`; `make build` never imports them) and `docs/audits/` (dated scratch scripts that no Makefile target or workflow runs). `test_every_tracked_python_file_is_in_scope_or_excluded` makes that scope checkable: a new directory of tracked `.py` files fails until it is scanned or excluded on purpose.
- **Flags** (AST, so a comment or string cannot trip or satisfy it): any reference to `exec`, `eval`, `compile`, `__import__`, `__builtins__` (call, alias, or argument); `import builtins`; `getattr(x, "exec"...)`; `importlib.import_module`, `runpy.run_path`/`run_module`. `re.compile` is not flagged. An unparseable file is a finding, not a skip.
- **Allowlist** (count-capped per file, each with a reason; a stale entry also fails): `check_slim_projection.py` exec x1 and compile x1; `readme_assets/tax.py` exec x1.
- **Stated limit:** an AST scan cannot see a determined obfuscation. It is the cheap first layer; R06's id contract and the per-entity output guards catch the effect.

| Fire input | Where | Result |
|---|---|---|
| `exec("pass")  # M02b-style hook` appended to `scripts/merge_and_dedupe.py` (local, restored with `git checkout`) | real tree | `test_build_path_has_no_unlisted_dynamic_execution` FAILED: `scripts/merge_and_dedupe.py:4386: exec (allowed 0, found 1); dynamic code execution is banned in the build path (audit R21)`; restored: 7 passed |
| The same planted hook, committed as `010aa385` and pushed | CI, Linux, run **49384292328** (`Validate dataset`, push) | both legs red at `Unit tests`: `FAILED tests/test_no_dynamic_exec.py::test_build_path_has_no_unlisted_dynamic_execution` with the same message. Reverted in `6253ffbe`; the run on that commit, **49390572588**, is green |
| Every banned form, `re.compile`, comment/string, unparseable file, second use in an allowlisted file, stale entry | `test_every_banned_form_is_flagged_and_re_compile_is_not` and neighbours | in-suite fire cases |

## R24. Reusable dispatch + commit statuses (RU-19 option a; no PAT, no App)

New: `.github/workflows/dispatch-pr-ci.yml` (`workflow_call`; no checkout, no `uses:` steps, `permissions` exactly `actions: write` + `statuses: write`). `auto-refresh.yml`, `atlas-refresh.yml` and `cve-enrich.yml` each carry a bare `dispatch-pr-ci` caller job guarded on `needs.<producer>.outputs.pr_number != ''` and `!cancelled()`. Contexts posted: `dispatched-ci / validate`, `dispatched-ci / a11y`.

### R24-a. Live proof (branch probe, since deleted)

A temporary probe workflow called the reusable one for this branch. Statuses are read back from the API (`gh api repos/.../commits/<sha>/statuses`).

| Commit | `dispatched-ci / validate` | `dispatched-ci / a11y` | Combined state | Cause |
|---|---|---|---|---|
| `010aa385` (planted exec hook + removed windows allowlist entry) | **failure** (run 49384308835, red at Unit tests) | success (run 49384315665) | **failure** | the failure path of the status mirror, on a really red dispatched run |
| `6253ffbe` (plants reverted) | **success** (run 49390592607) | success (run 49390599203) | **success** | the success path |

Both commits also show the `pending` rows posted first (`dispatched; waiting for the run to start`, then `run in_progress` with the run URL), so the run-discovery filter (`headSha`, `createdAt >= t0`, `--event workflow_dispatch`) and the real `gh run list --json` shape work against GitHub. **Not proven live:** a real refresh PR (the `pr_number` output and branch names are test-proven only); that the statuses render on a PR page (statuses on a PR head are the documented mechanism).

### R24-b. The status machine, executed (`tests/test_dispatch_pr_ci.py`)

The step's `run:` text is extracted from the workflow and executed under bash against a fake `gh`. Each row is a mutation of the real workflow file; the named test fails.

| Mutation | Failing test |
|---|---|
| drop the `headSha` filter | `test_a_run_on_another_head_is_not_taken_for_ours` |
| drop the `createdAt >= t0` filter | `test_a_run_from_before_this_dispatch_is_not_taken_for_ours` |
| `failure` posted as `success` | `test_a_failed_validate_run_posts_failure_not_success` |
| cancelled/other conclusions posted as `success` | `test_cancelled_run_is_error_not_success` |
| a status-post failure exits non-zero | `test_status_post_failures_never_flip_the_exit_code` |
| wait cap ignored (never gives up) | `test_a_run_that_never_finishes_gives_up_with_error` (the harness times out) |
| "no run appeared" error removed | `test_no_run_ever_appearing_is_an_error_status` |
| dispatch failure not reported | `test_failed_dispatch_posts_error_and_the_other_workflow_still_runs` |

### R24-c. Structure and parity (`tests/test_auto_refresh_workflow.py`, `tests/test_ci_workflows.py`), real-file plants

Each row edits a real workflow file, runs the named test file, and restores the file with `git checkout`.

| Plant | Result |
|---|---|
| `cve-enrich.yml`: `run: make check-stats-drift` -> `run: echo skipped` | `test_refresh_workflow_runs_every_make_build_step_and_the_drift_gate[cve-enrich.yml]` FAILED |
| `cve-enrich.yml`: `make build` -> `python scripts/validate.py` | same test FAILED |
| `atlas-refresh.yml`: drop the `check_stats_drift.py` line | `...[atlas-refresh.yml]` FAILED |
| `atlas-refresh.yml`: dispatch job calls `other.yml` | `test_refresh_dispatches_independent_ci` FAILED |
| `auto-refresh.yml`: dispatch job gains `contents: read` | same FAILED |
| `cve-enrich.yml`: dispatch job loses its `if:` guard | same FAILED |
| `dispatch-pr-ci.yml`: a checkout step added | same FAILED |
| (in-suite) every caller mutation, on all three callers: OR for AND, no `!cancelled()`, string permissions, extra scope, wrong branch, a job that `needs` the dispatch, a second job holding `actions` | `test_ci_dispatch_caller_check_fires_for_every_caller` |

Before this change `cve-enrich.yml` ran `parse_existing`, `merge`, `render_markdown`, `validate` and nothing else (no `render_docs_stats.py`, no `check_stats_drift.py`, no `lint_atlas_ids.py`): the parity test fails on that exact text (`test_refresh_build_parity_check_fires`).

## RCF-F3. cve-enrich step caps

`cve-enrich.yml` had no step-level `timeout-minutes` anywhere (verified on the base commit). Every step now has one, all below the job cap. The job cap went 120 -> **150**: the NVD pull alone took 35 min (run 28566729095), the rejection sweep is capped at 2,500 requests (about 45 min at the 1.07 s floor; **estimated from auto-refresh, not measured in this workflow**), and the suite now runs the datasets tests (up to 23.7 min). `test_cve_enrich_every_step_has_a_cap_and_the_job_cap_fits_the_measured_path` pins 1.3x headroom on those three. Plants: `Unit tests` cap removed (FAILED), job cap back to 120 (fires), pull cap 40 < 1.3 x 35 (fires), a step cap equal to the job cap (fires).

## R29. Windows job

New: `.github/workflows/windows.yml` (`windows-latest`, Python 3.12, `datasets` installed, `REQUIRE_DATASETS=1`, `GENAI_CI_SKIP_CONTEXT=windows`). Allowlist: `windows` added to the two structural entries, plus one windows-only entry for `test_udp_sendmsg_to_remote_raises` (on Linux that test must RUN, so it is not listed there).

- **Measured cost (not guessed):** run **49377843252**, 22.3 min wall (Unit tests 20.4 min); run 49390572586, green. Linux `validate` legs: 19.0 to 30.3 min wall (runs 49377966106, 49390803618). **Chosen: every PR, every push to main, and nightly**, because it runs in parallel with the Linux legs (extra runner minutes, no extra wall time).
- The Windows job is a separate workflow, not a job of `validate.yml`, so `required-gate` and the Pages gate are unchanged. Whether `windows` becomes a required check is R25's call.

| Fire input | Result |
|---|---|
| Windows-context run with the `test_udp_sendmsg_to_remote_raises` entry removed (local, this Windows box) | `tests/test_network_guard.py`: exit **1**; with the entry: exit 0; same skip under the `validate` context: exit 1 |
| The entry removed and pushed (`010aa385`) | CI, `windows-latest`, run **49384292513**: red at `Unit tests`: `UNLISTED SKIP tests/test_network_guard.py::test_udp_sendmsg_to_remote_raises: 'socket.sendmsg is not available on this platform'`. Restored in `6253ffbe`: run 49390572586 green |
| `windows-latest` -> `ubuntu-latest`; context `windows` -> `validate` (real file) | `test_windows_job_is_wired_like_the_other_pytest_jobs` FAILED |

## Extra scope (commit `ba3b3133`), ruled in scope by the foreman (FD-4), and its bounce-1 fix

FD-4: the foreman ruled commit `ba3b3133` (main-red-alert and `ci_status` watching "Windows tests") IN scope for R29, extending agreement 7(e) to the new platform.

**FD-4b (foreman, supersedes FD-4 for the `ci_status.py` half):** the alert half of `ba3b3133` (`main-red-alert.yml`, `scripts/main_red.py`) is ruled into R29; the `scripts/ci_status.py` half ("Windows tests" in OPTIONAL) was reverted to `origin/main` behaviour pending the user's RU-15, because an in-progress Windows run would make every gate wait 18-28 min and a later red nightly would flip an already-green SHA red. `main_red.ALERT_ONLY` carries the name instead, and a test fails if Windows is added to `ci_status`.

**Bounce 1 (red-reviewer, on `880386d5`):** the first version only added the name to the watch lists. The alert path was push-only in three places (the alert job's `if:`, `main_red._is_main_push`, `collect()`'s `--event push`), so a red NIGHTLY Windows run raised nothing, although this section claimed it would. Fixed: `scripts/main_red.py` now has an `EVENTS` table (`"Windows tests": {push, schedule}`; every other workflow stays push-only), `streak()` and `collect()` use it (collect issues one query per workflow and event), and the alert job's `if:` admits `schedule` runs only when `workflow_run.name == 'Windows tests'` on `main`. Scheduled runs of other workflows are deliberately not alerts: none of them is scheduled today, and adding one is an edit of `EVENTS`.

Fire-proofs (`tests/test_main_red.py`): a red scheduled Windows run on main opens an issue (`decide` and `collect` through a fake `gh` that returns the run only for `--event schedule`); a green one does not, and a later green push ends a red nightly streak; a red scheduled `Validate dataset` run and a red scheduled Windows run on another branch do not alert; the `if:` expression is evaluated for five (event, workflow, branch) cases. `test_main_red_alert_watches_every_workflow_ci_status_gates_on` only compares name lists; these behavioural tests are what prove the nightly path.

This does NOT change `ci_status.py` (see FD-4b).

### Bounce-1 plants (real files, restored with `git checkout`)

| Plant | Result |
|---|---|
| `main_red.py`: `EVENTS = {}` (push-only as before) | 3 FAILED, incl. `test_red_scheduled_windows_run_on_main_opens_an_issue` |
| `main-red-alert.yml`: `if:` back to push-only | `test_alert_job_condition_admits_scheduled_windows_runs_and_nothing_else_scheduled` FAILED |
| same `if:` admitting ANY scheduled workflow | same test FAILED |
| `collect()` queries `push` only | 2 FAILED (`test_collect_...`) |
| `dispatch-pr-ci.yml`: head read from `git/ref/heads/main` (the reviewer's mutation) | 9 FAILED, first `test_both_runs_succeed_posts_pending_then_success_for_each` |
| `dispatch-pr-ci.yml`: status posted to `/statuses/main` | 10 FAILED |

The fake `gh` in `tests/test_dispatch_pr_ci.py` now resolves only `repos/o/r/git/ref/heads/<FAKE_BRANCH>`, accepts a POST only at `repos/o/r/statuses/<head sha>`, and the test asserts that exact path (the old `"statuses" in p` could not fail).

## Verification

- `actionlint 1.7.12` (`-shellcheck= -pyflakes=`; shellcheck and pyflakes are not installed here): clean on all workflows.
- Full suite on the final tree, Linux: see the report (run id of the `workflow_dispatch` of `validate.yml` on the final HEAD).
- Not runnable on this box: `make` is not installed, so `make build` / `make test` were not run locally; CI's `validate` job runs the same steps.
