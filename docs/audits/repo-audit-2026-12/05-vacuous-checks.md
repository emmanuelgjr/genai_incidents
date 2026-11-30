# Repo audit 2026-12, dimension 5: tests and checks that cannot fail

**Date:** 2026-11-29/30 (work ran across midnight UTC). **Tree audited:** `main` at `6e071791`.
**Auditor:** audit-5 (read-only on every repo tree; all mutations ran in throwaway clones under the session scratchpad).
**Status: DATED RECORD. DO NOT REGENERATE.** Working agreement 4 applies: if later work overtakes a finding, add a dated
update below it that names what changed. Do not rewrite the finding.

Privacy guard honoured: `ingest/common.py` and `docs/INGESTION_CONDUCT.md` were never opened, read or mutated by me.
The repo's own `check_stats_drift.py` reads `common.py` when it runs, as it always does. I did not change that.

---

## 0. Summary for the foreman

- **Brief premise corrected.** The suite has **77 test files and 1,743 collected tests** (1,741 passed, 1 skipped,
  1 xfailed at `6e071791`, 686 s on Windows/Py 3.12). The brief said 1,285.
- **I applied 46 mutations:** 38 guard mutations (`M01`–`M35` plus `M02b`, `M13b` and `M26b`) and 8 known-instance
  mutations (`K1`–`K8`). K4 and K5 were also demonstrated as unit calls.
  - **30 were caught.**
  - **2 were caught only incidentally by the full suite:** M01 and M02. Neither was caught by the guard meant for it.
  - **14 survived:** M02b, M11, M13b, M14, M20, M21, M26 (standalone only; CI's re-render-and-porcelain step catches
    it), M28, M29, M32, M34, M35, K3a and K6.
- **The worst survivor is the ID contract.** If a build silently drops a published row, the next build mints the same
  content under a **new** ID (`INC-08880` → `INC-17590`). It writes **no tombstone** for the old ID, and `validate.py`,
  `check_stats_drift.py` and `lint_atlas_ids.py` all exit 0 (M02b). The **full 1,743-test suite is green on that state**
  (1,741 passed, 1 skipped, 1 xfailed). The "IDs are append-only, never delete" invariant has no machine check over the
  published ID set.
- **The second-worst survivor is licence compliance.** A merge bug that drops `content_license` from one AIAAIC row
  (CC-BY-SA, share-alike) or from one CVE-TOU row passes validate, the drift check and the **entire 1,743-test suite**
  (M28; M29 passes the guard scripts and the targeted tests). Nothing checks that a row from a licensed source keeps its
  marker.
- **There is no control-byte guard anywhere in the repo** (M14). The board's "0 control bytes" lines are foreman
  testimony from manual checks. No CI step enforces it.
- **Known instances re-tested:**
  - **Now fixed (they fire):** K1 (D140 baseline), K2 (`fields_clear`), K7 (DSGAI planted drift, no longer pinned) and
    K8 (corpus-flip step harness, on Windows).
  - **Still vacuous:** K3a (MISP freshness test, compensated by K3b), K4 (D71 content check with held inputs), K5
    (`cve_disjoint` on empty `cve_ids`, over-merge reproduced) and K6 (mutant X4).
  - **Not re-testable:** K9 (conduct-doc header version). The privacy guard forbids touching that file, and no guard
    for it exists (grep).

## 1. Method (and two confounds I hit and removed)

There are two classes of mutation:

- **File mutations** edit a committed or served file directly, then run the guard. A hand edit of a *generated* file
  (`data/*.json`, `stats.json`, docs with stats markers) is always caught in `validate.yml` by the re-merge,
  re-render and `git status --porcelain` step. That step catches any byte change, so it says nothing about whether the
  named guard works. For those files I record the named guard's own result.
- **Merge-bug mutations** model *a bug in the build that the author commits together with its output*. They are the
  only honest test of a content guard, because the CI rebuild then reproduces the bad output and the porcelain step
  stays clean.
  - **How it is built:** a hook is inserted at `scripts/merge_and_dedupe.py` `# 9) Write outputs`, guarded by
    `len(deduped) > 10000` so fixture builds inside tests are untouched. Then merge, `render_markdown` and
    `render_docs_stats` run. For full-suite runs the mutated code and data are committed in the scratch clone.

**Confounds found and removed (agreement 6: prove the check, not just run it):**

1. **A stale `docs/data/incidents.core.json`** (gitignored, left from a baseline export build) made
   `check_stats_drift` "catch" every merge mutation through its D132 `version_label` surface.
   - CI's `validate.yml` never has that file, so these catches were not real.
   - I deleted the file before the guards ran. The first batch is kept as `batch3_confounded` and none of its catches
     are counted.
   - **Side finding:** `check_stats_drift.py` gives a different verdict locally and in CI depending on whether that
     ignored file exists (`check_stats_drift.py`, "checked wherever it has been built"). A local green is not a CI
     green and vice versa.
2. **`GENAI_OVERRIDE_BASELINE=HEAD` leaked from my harness into pytest.** It made
   `test_cve_rejections.py::test_build_retracts_keeps_entry_and_excludes_it_from_count` fail on *every* mutation, with
   `[FATAL] D140 ... does not resolve`.
   - Pytest now runs without that variable.
   - **Side finding (low):** that test is not hermetic against the variable. CI sets it only for the merge step, so CI
     is unaffected.
3. **Order-dependent test (low, but real).**
   - `test_d42_refresh_merge_gate.py::test_merge_of_published_oecd_row_without_approval_aborts` **fails whenever it
     runs after `tests/test_cve_rejections.py` in the same process**. It passes in the full alphabetical suite only
     because files in between reset the state.
   - **Repro:** `pytest tests/test_cve_rejections.py tests/test_d42_refresh_merge_gate.py` → 1 failed. Reversed order →
     65 passed.
   - **Cause:** module-level abort-sentence state. After `test_cve_rejections` its build wrote files, so the sentence no
     longer contains "Nothing was written".
4. **Date artefact.** `test_oecd_stage1_freeze.py::test_committed_inputs_do_not_abort` failed in all four committed
   mutation clones.
   - The only byte difference is `"generated"` (`2026-11-29` vs `2026-11-30`, because the run crossed UTC midnight). It
     passes on a clean clone.
   - It is **not counted as a catch**.

## 2. Mutation table

**Columns:**
- **Guards run** lists what ran on the mutated tree.
- **Expected** is what the target guard should do.
- **Result** is **CAUGHT** (a non-zero exit from the named guard, or from a test that is a legitimate guard for it) or
  **SURVIVED** (every listed guard exited 0).
- **Commands** are in §6.
- "Full suite" means all 1,743 tests on a committed mutation (§1). Its date artefact is excluded.

| # | Target guard | Mutation | Guards run | Expected | Result |
|---|---|---|---|---|---|
| M01 | validate.py | merge bug: row[1].id := row[0].id (two live rows, one id) | validate, drift, lint, **full suite** | validate rc 1 | **validate SURVIVED** (rc 0; it checks duplicate `cve_ids` and `source_ids` but never duplicate `id`). The full suite CAUGHT it incidentally: test_export_huggingface `15998 == 15999`, test_d127 e2e, and the WS4-T19 split guard firing inside test_unverified_real_corpus rebuilds |
| M02 | validate / ID append-only | merge bug: live row INC-03211 dropped, no tombstone | validate, drift, lint, full suite | rc 1 | guard scripts **SURVIVED**. Full suite CAUGHT incidentally: INC-03211 carries DSGAI codes, so the TAXONOMIES recount failed, and it is a pick in test_every_class_is_marked_and_kept |
| M02b | validate / ID append-only | merge bug: unremarkable row INC-08880 (GHSA-only, no DSGAI/CVE/licence/landmark) dropped | validate, drift, lint; CI rebuild | rc 1 | **SURVIVED**: validate 0, drift 0, lint 0. The CI rebuild then *re-mints the content as INC-17590* with no tombstone for INC-08880. Once that is committed, validate still exits 0. **Full suite on the committed second build: 1741 passed, 1 skipped, 1 xfailed** |
| M03 | validate envelope | hand-delete a row from data/incidents.json (envelope stale) | validate, drift | rc 1 | CAUGHT (validate: `incident_count 15999 + 29 + 12 != 16039`; drift: stats vs rows) |
| M04 | check_corpus_flips | merge bug: INC-02454 corpus ai-harm→security | validate, drift, corpus_flips, data tests | flips rc 1 | CAUGHT by check_corpus_flips (rc 1, 1 UNDECLARED). validate and drift: rc 0. **Note:** corpus_flips runs only in auto-refresh.yml, never in validate.yml, so a flip from a code PR is not flagged at all |
| M05 | check_corpus_flips (form d) | merge bug: two rows swap corpus (per-corpus totals unchanged) | validate, drift, corpus_flips | flips rc 1 | CAUGHT by corpus_flips (2 flips). validate and drift rc 0 (aggregate-invariant, as expected). Same refresh-only caveat |
| M06 | check_stats_drift mode 1/3/7 | stats.json incident_count +1 (hand) | drift, validate | drift rc 1 | CAUGHT (drift: index.html markers + D132) |
| M07 | check_stats_drift mode 1 | stats.json year_min −1 (hand) | drift, validate, test_stats_docs | drift rc 1 | CAUGHT (README `stats:year_min`) |
| M08 | check_stats_drift mode 5 | pyproject version 2.14.0→2.14.1 | drift | rc 1 | CAUGHT |
| M09 | check_stats_drift mode 5 | CITATION.cff date-released rewritten | drift | rc 1 | CAUGHT |
| M10 | check_stats_drift mode 2 | README prose "holds 16,123 incidents" | drift | rc 1 | CAUGHT (`hardcoded total '16,123'`) |
| M11 | check_stats_drift mode 2 | README prose "holds 16123 incidents" (no thousands separator) | drift, test_stats_docs, test_latest_release_drift | rc 1 | **SURVIVED** (`NUMBER_LITERAL_RE` only matches comma-grouped numbers) |
| M12 | next-release phrase (D175/D177) | README: "LLM rewrite … ships in the next release" | drift, notice/release tests | test rc 1 | CAUGHT (test_live_surfaces_do_not_promise_the_llm_rewrite_for_the_next_release) |
| M13 | same | README: "TAXII 2.1 server will be added in the next release" | same | rc 1 | CAUGHT (same test; it bans any "next release" on its surfaces) |
| M13b | same, coverage | "next release" promise in docs/DATA_DICTIONARY.md | same | rc 1 | **SURVIVED**. The test covers only README, TAXONOMIES, DATASHEET, NOTICE-DATA, .reuse/dep5 and SOURCE_LICENSES |
| M14 | any control-byte guard | BEL (0x07) inserted into README.md | drift, validate, 5 doc/notice test files | rc 1 | **SURVIVED**. No guard for control bytes exists (grep: only `atlas_pin.py` rejects them, in ATLAS names) |
| M15 | lint_atlas_ids (corpus) | merge bug: AML.T9999 on INC-04853 | lint, validate | lint rc 1 | CAUGHT (lint). validate rc 0 |
| M16 | lint_atlas_ids (mappings) | AML.T9999 planted in mappings/nist_ai_rmf.json | lint | rc 1 | CAUGHT |
| M17 | lint_atlas_ids (pin) | mitre_atlas.json version hand-edited | lint | rc 1 | CAUGHT (2 pin-integrity problems) |
| M18 | verify_data_integrity | first SHA256SUMS line dropped in docs/misp | verify | rc 1 | CAUGHT (`served but not listed`) |
| M19 | verify_data_integrity D172 | NOTICE-DATA removed from docs/taxii2 | verify | rc 1 | CAUGHT |
| M20 | verify_data_integrity (form a) | docs/taxii2 **and** docs/misp absent entirely | verify | rc 1 | **SURVIVED**: `clean: docs/data (38 files)`. `verify_all` checks only the trees that exist and fails only when **none** exists |
| M21 | verify_data_integrity (form b) | one SDO removed from the STIX bundle, then `gen_data_integrity.py` re-run | verify, test_export_stix, test_export_integrity, test_notice_distribution | rc 1 | **SURVIVED**. The sums are written by the same pipeline they verify, and the manifest counts come from stats.json, not from the bundle |
| M22 | validate check_status | live INC-03211's CVE set REJECTED in ingest/cve_rejections.json, data not rebuilt | validate | rc 1 | CAUGHT |
| M23 | validate check_status | merge bug: retracted INC-04061 un-retracted, counts re-derived | validate, drift | rc 1 | CAUGHT (validate, 2 violations). drift rc 0 |
| M24 | ID append-only (tombstones) | first record removed from id_deprecations.json | validate, test_package, test_resolve_id_status | rc 1 | CAUGHT by test_resolve_id_status golden. validate rc 0 |
| M25 | same | record #500 removed | same | rc 1 | CAUGHT by test (golden). validate rc 0 |
| M26 | check_stats_drift mode 7 | data/last_release.json version → 2.13.9, not re-rendered | drift, validate | rc 1 | standalone **SURVIVED**: drift reads the `last_release` copy inside stats.json. CI's render-and-porcelain catches it |
| M26b | same | same, then re-rendered | drift | rc 1 | CAUGHT |
| M27 | check_dead_filters | new `<select data-filter-field="no_such_field">` | dead_filters | rc 1 | CAUGHT |
| M28 | licence marker | merge bug: AIAAIC row INC-04359 loses `content_license` (CC-BY-SA share-alike) | validate, drift, licence tests, **full suite** | rc 1 | **SURVIVED everything** (full suite: only the §1.4 date artefact) |
| M29 | licence marker | merge bug: one CVE-TOU row loses `content_license` | validate, drift, licence/notice/HF tests | rc 1 | **SURVIVED** |
| M30 | drift slim path | src/genai_incidents/data/incidents.min.json loses a row | drift, validate, test_package | rc 1 | CAUGHT (drift: slim rows give 15998) |
| M31 | REVISIONS append-only | first REVISIONS row's atlas 2026.09→2026.08 | validate, test_taxonomy_revisions_frozen | rc 1 | CAUGHT (test) |
| M32 | form d, per-field | merge bug: two rows swap `severity` | validate, drift, corpus_flips, **full suite** | — (no guard is designed for this) | **SURVIVED everything** |
| M33 | D172 byte identity | root NOTICE-DATA altered after the exports were built | verify | rc 1 | CAUGHT (3 trees) |
| M34 | drift surface coverage | stale "15,780 incidents" in docs/DATA_DICTIONARY.md | drift, doc tests | rc 1 | **SURVIVED**. DOC_SURFACES = README, DATASHEET, index.html, _config.yml and CITATION.cff only |
| M35 | same | stale "15,780 incidents" in docs/SOURCE_LICENSES.md | same | rc 1 | **SURVIVED** |

Also measured:
- **The `validate.yml` stored-XSS scan passes when `docs/incidents/` is missing.** `grep` errors to stderr, `|| true`
  swallows it, and the step prints "shards clean". The earlier porcelain step compensates, because the directory is
  tracked, so this is **low**.
- **With the shard present, a planted `<script>` fires** (control).

## 3. Survivors, ranked by consumer harm

| Rank | Survivor | Harm to whom | Severity | Suggested fix (and the input that must make it fail) |
|---|---|---|---|---|
| S1 | **M02/M02b: published ID vanishes with no tombstone; content re-minted under a new ID** | Everyone who cites an INC-ID (papers, STIX/MISP consumers, `resolve_id` users). The ID is the citation contract and the "never delete" invariant | **HIGH** | Add to validate.py: *every ID in the last release (the `last_release.tag`'s `data/incidents.json`, or a committed ID ledger) is live or has a tombstone.* Must fail on M02b. Also assert no new ID's `source_ids` equal a vanished ID's (re-mint detection) |
| S2 | **M28/M29: licensed row loses `content_license`** | Downstream redistributors: share-alike and attribution obligations silently not shipped (licence exposure, cf. E13) | **HIGH** | validate.py: a row whose `source_ids` include a licensed source class (AIAAIC, CVE, AVID, hackingincidents) must carry the matching marker. Per-row, not a count. Must fail on M28 and M29. (The CVE half overlaps dimension 3's finding that only 2,150 of 7,443 CVE rows are marked. Rule which population is in scope first) |
| S3 | **M01: duplicate `id` not checked by validate** | `by_id` / `resolve_id` users get one of two rows; per-incident pages collide | **MED-HIGH** (the full suite catches it incidentally; validate should catch it by design) | One line in `check_integrity`: `len(live_ids) != len(incidents)` → violation. Must fail on M01 |
| S4 | **M21: export content resealed** | TAXII, MISP and STIX subscribers: a wrong bundle with valid sums | **MED** | In verify_all, re-derive from the export itself (STIX `incident`/`vulnerability` SDO count, MISP attribute incident-id set) and compare with stats.json and the standing rows. Or rebuild the exports and diff. Must fail on M21 |
| S5 | **M32 (and every non-corpus field): no per-entity field-delta gate in PR CI** | Consumers of severity, labels and taxonomy mappings; agreement 2's delta rule is only enforced by hand | **MED** | Generalise `check_corpus_flips` to a declared-field delta over all fields vs the PR base. Run it in validate.yml on pull_request (base = HEAD^1), not only in auto-refresh. **Also fixes:** M04/M05 currently fire only in the refresh job |
| S6 | **K4: D71 content check vacuous with held inputs** | Published OECD/AIID rows: content changes driven by the lifted AIID snapshot are never held, only listed (D120 report, AIID rows only) | **MED** (known, partly compensated) | Either run the content check whenever *any* gated input changed (include `aiid_full.json`), or document it as flag-only. Must hold on the K4 unit input |
| S7 | **K5: `cve_disjoint` vacuous on no-CVE rows; one aggregate pattern registered** | Incident-corpus users: distinct no-CVE incidents that share an unregistered digest URL merge into one row (reproduced: 2 → 1) | **MED** | Refuse URL-key merges of two no-CVE rows with different source families unless `_same_prior`. Or make the aggregate registry fan-out-aware for *reporting* (not refusal). Must keep the K5 pair at 2 rows |
| S8 | **M20: verify passes on a subset of trees** | Pages deploy: a missing TAXII/MISP tree ships unverified (404 rather than corruption) | **LOW-MED** | `verify_data_integrity.py --require docs/data,docs/taxii2,docs/misp` in pages.yml and release-assets. Must fail on M20 |
| S9 | **M14: no control-byte guard** | Readers of rendered docs, the HF card and release notes. The repo has a recorded failure mode for this ("escape sequences collapse") | **LOW-MED** | A test that scans tracked text files (`git ls-files '*.md' '*.yml' '*.json' '*.cff' '*.html'`) for `[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]`. Must fail on M14 |
| S10 | **M11/M34/M35/M13b: drift and next-release sweeps cover too few surfaces** | Readers of DATA_DICTIONARY, SOURCE_LICENSES, VERSIONING and TAXONOMIES totals | **LOW-MED** | Extend `check_unmarked_totals` to every live doc surface (all non-dated `docs/*.md`, the HF card, NOTICE-DATA). Add a "5+ digit bare number followed by incidents/rows/entries" pattern. Extend the next-release test to the same list. Must fail on M11, M13b, M34 and M35 |
| S11 | **K6: mutant X4 still survives** | Refresh-PR reviewers: an rc-0 checker that writes no report gives an empty note with no UNKNOWN flag | **LOW** | Add `'exit 0'` (no file written) to the parametrize list of `test_step_checker_failure_without_a_report_flags_unknown`. Must fail with X4 applied |
| S12 | **K3a: MISP freshness test self-consistent** | none directly (K3b, `test_real_exports_drop_every_class`, catches the exporter mutation) | **LOW** | Make `test_misp_real_feed_marked_incident_set_equals_marked_rows` run `export_misp.main()` on the unfiltered rows instead of filtering them itself |
| S13 | **History-dependent tests skip silently in shallow jobs** (§5) | Reviewers of refresh, atlas and cve-enrich PRs | **LOW-MED** | `fetch-depth: 0` (tags) in auto-refresh, atlas-refresh and cve-enrich before `pytest`, or `-rs` with a fail-on-skip allowlist |
| S15 | **No CI check rejects `exec`/`eval` (or any unreviewed code-path injection) in build-path scripts.** M02b, M01, M28 and M32 were each a two-line `exec(...)` hook committed into `scripts/merge_and_dedupe.py`. With the hook committed, CI's rebuild reproduced the bad output and the porcelain step stayed clean. M02b's state (one row silently removed and re-minted) passed validate, drift, lint and **the full suite**. (Raised by the foreman's automated security review of the scratch clone. I confirmed it.) Today `grep -nE "\b(exec\|eval)\s*\("` over `scripts/*.py` and `src/` finds none, so the guard would be cheap and currently clean | Supply-chain: a malicious or careless PR can suppress or alter specific rows through the build path, and no test notices (cf. S1, S5) | **MED** | A pytest that AST-scans `scripts/*.py` and `src/**/*.py` for `exec`/`eval`/`compile` calls and `__import__`, with an explicit allowlist (empty today). Or ruff `S102`/`S307` in validate.yml. Fire-proof input: the M02b hook line must make it fail. This does not replace S1: the ID-ledger check is what catches the *effect* whatever the mechanism |
| S14 | Order-dependent d42 test; env-sensitive cve_rejections test; XSS scan on a missing dir | Maintainers (false red or false green under reordering) | **LOW** | Reset the abort-sentence module state in a fixture. `monkeypatch.delenv(GENAI_OVERRIDE_BASELINE)` in that test. `test -d docs/incidents \|\| exit 1` before the scan |

## 4. Known instances, re-tested

| Known instance (board) | Re-test | Verdict now |
|---|---|---|
| K1. D140 baseline vacuous in CI | validate.yml PR `base="HEAD^1"`→`"HEAD"` | **Fires**: `test_auto_refresh_workflow.py::test_baseline_shell_block_executes` fails. `test_ci_baseline_head_is_vacuous_and_head_parent_is_strict` documents both halves. **Residual (unproven, form a):** in PR CI the D42/D67/D71 refresh gate compares the build with `git show HEAD:data/incidents.json`, and HEAD is the merge commit. The check that does the work is the one in the refresh job |
| K2. `test_build_clear_removes_field_from_output` | `for f in ov.get(_CLEAR_KEY) or []:` → `for f in []:` | **Fires**: the test is renamed `test_build_clear_removes_a_field_the_source_carries`. It and 2 others fail |
| K3. MISP freshness test | `export_misp.main` stops filtering with `stands()` | **Still vacuous as a guard** (K3a: 12 MISP tests pass). Compensated: `test_unverified_real_corpus.py::test_real_exports_drop_every_class` fails (`INC-00001 leaked into misp`) |
| K4. D71 content check with held inputs | direct call: AIID row, description+severity changed, `pair_inputs_changed=False` vs `True` | **Still vacuous** when held inputs equal HEAD: it passes with False and holds with True. By design since D114, flag-only via D120 |
| K5. `cve_disjoint` on empty cve_ids | `dedupe_entries` on two distinct no-CVE AIAAIC rows sharing `news.example.com/2025/weekly-ai-incidents-digest` | **Still vacuous**: `cve_disjoint=False`, merged to **1 row**. Control (disjoint CVEs, same URL) stays at 2 |
| K6. corpus-flip mutant X4 | remove `&& [ -s "$RUNNER_TEMP/corpus-flips.md" ]` from the rc-0 branch of auto-refresh.yml | **Still survives**: test_check_corpus_flips.py 30 passed |
| K7. planted-drift test pins literal 29 | test-side comparator → `return []`; and a doc DSGAI count +1 | **Fixed**: both fire. The test now derives its expectation (`recount 29` is computed, not pinned) |
| K8. `test_step_harness_fires_on_mutants`, vacuous before D166 | M1 (`\|\| flip_rc=$?` removed) applied to the real workflow | **Fires on Windows** (several step tests fail). The D166 fault was Linux-only (exec bit). Windows Git Bash ignores the mode, so I **could not re-prove the Linux half here**. It rests on gate-d166's CI neg-chmod run 45890945513 [A] |
| K9. header-version drift check (conduct doc) | not mutated (privacy guard) | **No guard exists**: grep of tests/ scripts/ .github finds no test reading that doc's version. Only `test_ingest_common.py:125` references the doc, by comment. Unresolved: a guard needs to be designed by someone allowed to read the file |

## 5. Skipped and xfailed tests, and whether CI runs them

**At `6e071791` (Windows):**
- 1 skipped: `test_network_guard.py:134` (`socket.sendmsg` is unavailable on Windows; it runs on Linux CI).
- 1 xfailed: `test_landmark_distribution.py::test_site_csv_export_carries_tier`.
  - It is `strict=True`, so an XPASS turns CI red. This is sound: it is a deliberate deferred defect (WS6-T9 defect 3).

**Conditional skips in the code** (`grep pytest.skip|skipif|importorskip`):

| Skip | Condition | validate.yml (fetch-depth 0, ubuntu) | auto-refresh / atlas-refresh / cve-enrich (default checkout, depth 1) |
|---|---|---|---|
| test_release_label.py:84 | tag missing | runs | **skips** (measured in a `--depth 1` clone) |
| test_precision_audit.py:181/198/662 | pinned commit 6da13032 missing | runs | **skips** (3, measured) |
| test_resolve_id_status.py:338 | tag v2.10.0 missing | runs | **skips** (measured) |
| test_owasp_asi_naming.py:159 | not a git checkout | runs | runs |
| test_check_corpus_flips.py:256, test_newly_retracted_report.py:145, test_auto_refresh_workflow.py:528, test_persist_refresh_state.py (module) | no bash | runs | runs |
| test_check_corpus_flips.py:321 | data/incidents.json dirty | runs (clean checkout) | **skips in the refresh job if pytest runs after the rebuild** (the tree is dirty there by construction) |
| test_check_corpus_flips.py:241 / test_notice_distribution.py:224 | yaml / tomllib import | runs (PyYAML in requirements; Py ≥ 3.11) | runs |
| a11y JS checks (tests/a11y) | not pytest | only a11y.yml (path-filtered) | no |

**Consequences:**
- **5 history-dependent tests never run in the refresh, atlas-refresh and cve-enrich jobs.** auto-refresh compensates by
  dispatching validate.yml.
- **atlas-refresh's PR does not get validate.yml** unless it is closed and reopened (its own PR body says so). Its
  history tests then run only in that later CI.

### 5a. Process note: committed mutations (foreman instruction, 2026-11-30)

- **What I did:** for the full-suite runs (M01, M02, M02b, M28, M32) I committed each mutation, the `exec` hook
  included, to a **detached HEAD in a scratch clone** (`audit-5/fa`–`fd`; the M02b commit was `5a956f16`).
- **Push status:** nothing was pushed. Each scratch clone's `origin` is the real local repo.
- **Checked after the foreman's note:**
  - `git log --all --grep "audit mutation|audit M02b"` in `C:/repos/genai_incidents` finds only the foreman's own board
    commit, which names the flag.
  - `5a956f16` is not an object in the real repo.
  - I deleted the four clones. The remaining clones (`mut`, `tree`, `ro`) sit at `6e071791` with empty porcelain.
- **For the next auditor:** apply mutations as working-tree edits only and restore them with `git checkout -- <file>`.
  Never commit a mutation and never push from a scratch clone.
- **Committing is not optional for some cases.** A full-suite result that needs the mutation committed (tests that
  compare HEAD with the working tree) should be run in a clone **whose `origin` is removed first**
  (`git remote remove origin`). A push then has nowhere to go.

## 6. Reproduce

**Setup** (scratch only, never in a repo tree; use absolute forward-slash paths):

```bash
S=<scratch>/audit-5; mkdir -p $S && cd $S
git clone -q C:/repos/genai_incidents mut && git -C mut checkout -q 6e071791
cd mut && python scripts/parse_existing.py   # writes ignored data/legacy_consolidated.json, needed by merge
```

**Export trees** (for M18–M21, M27, M33). These are the pages.yml steps, in order:

```bash
mkdir -p docs/data && cp data/incidents.min.json docs/data/incidents.min.json
python scripts/export_integrity.py notices --out docs && python scripts/gen_docs_core_data.py
python scripts/check_dead_filters.py && python scripts/export_stix.py && python scripts/export_taxii.py
python scripts/export_misp.py && python scripts/gen_data_integrity.py
```

**Restore after each case:** `git checkout -- . && git clean -fdq`. Re-run the export block if the case touched an
ignored tree.

**Merge-bug hook** (M01, M02, M02b, M04, M05, M15, M23, M28, M29, M32). Insert directly after the line
`    # 9) Write outputs` in `scripts/merge_and_dedupe.py`:

```python
    if len(deduped) > 10000:  # real corpus only; fixture builds untouched
        exec(SNIPPET, {'deduped': deduped, 'json': json})
```

Then run `GENAI_OVERRIDE_BASELINE=HEAD python scripts/merge_and_dedupe.py && python scripts/render_markdown.py && python scripts/render_docs_stats.py`.
Then `rm -f docs/data/incidents.core.json`; validate.yml never has that file (§1.1).
Then run the guards **without** `GENAI_OVERRIDE_BASELINE` in the environment.
For a full-suite run, do it **only in an origin-less clone** (§5a): commit everything, including the hook, there, then run `pytest tests -q -rfEsx`. Never commit in a clone whose origin is the real repo.

**SNIPPET per case:**

| Case | SNIPPET |
|---|---|
| M01 | `deduped[1]['id'] = deduped[0]['id']` |
| M02 | `deduped[:] = [e for e in deduped if e['id'] != 'INC-03211']` |
| M02b | `deduped[:] = [e for e in deduped if e['id'] != 'INC-08880']`, then, as CI would, run `GENAI_OVERRIDE_BASELINE=HEAD^1 python scripts/merge_and_dedupe.py` once more. Result: `grep -c '"id": "INC-08880"' data/incidents.json` → 0; the GHSA rows now carry `INC-17590`; `git diff --stat data/id_deprecations.json` is empty; `python scripts/validate.py` → rc 0 |
| M04 | `[e.__setitem__('corpus','security') for e in deduped if e['id']=='INC-02454']`; guard: `python scripts/check_corpus_flips.py --before-ref HEAD --declared-json D` with `D` = `{"schema":1,"listed":{"corpus":[]}}` |
| M05 | M04, plus `[e.__setitem__('corpus','ai-harm') for e in deduped if e['id']=='INC-03211']` |
| M15 | `[e.__setitem__('mitre_atlas', e['mitre_atlas']+['AML.T9999']) for e in deduped if e['id']=='INC-04853']` |
| M23 | `[(e.pop('status'), e.pop('status_reason'), e.pop('rejected_cve_ids', None)) for e in deduped if e['id']=='INC-04061']` |
| M28 | `[e.pop('content_license') for e in deduped if e['id']=='INC-04359']` |
| M29 | `n=[e for e in deduped if (e.get('content_license') or {}).get('source')=='cve'][0]; n.pop('content_license')` |
| M32 | `a=[e for e in deduped if e['id']=='INC-02454'][0]; b=[e for e in deduped if e['id']=='INC-03211'][0]; a['severity'], b['severity'] = b['severity'], a['severity']` |

**File mutations.** Each is followed by the guard named in §2.

| Case | Mutation |
|---|---|
| M03 | `python -c "import json;p='data/incidents.json';d=json.load(open(p,encoding='utf-8'));d['incidents'].pop(5);open(p,'w',encoding='utf-8',newline='\n').write(json.dumps(d,indent=2,ensure_ascii=False))"` |
| M06 / M07 | same pattern on `data/stats.json`: `incident_count += 1` / `year_min -= 1` |
| M08 | `sed -i 's/^version = "2.14.0"/version = "2.14.1"/' pyproject.toml` |
| M09 | CITATION.cff `date-released: "2026-11-30"` → `date-released: 2026-01-01` |
| M10 / M11 | insert `The dataset holds 16,123 incidents.` / `… 16123 incidents.` before README's first `\n## ` |
| M12 / M13 / M13b | insert `The LLM rewrite of descriptions ships in the next release.` / `The TAXII 2.1 server will be added in the next release.` before the first `\n## ` of README / README / docs/DATA_DICTIONARY.md; then `pytest tests/test_notice_distribution.py` |
| M14 | insert the byte 0x07 into README.md. **Build it numerically** (`bytes([0x07])` in Python), not from a typed escape; see the memory note on collapsing escape sequences. Then run the full doc test set and confirm nothing fails |
| M16 | add key `"_audit_probe": "AML.T9999"` to `mappings/nist_ai_rmf.json`, then `python scripts/lint_atlas_ids.py` |
| M17 | `mappings/mitre_atlas.json` `version` += `-x` |
| M18 | `sed -i 1d docs/misp/SHA256SUMS`, then `python scripts/verify_data_integrity.py` |
| M19 | `rm docs/taxii2/NOTICE-DATA` |
| M20 | `rm -rf docs/taxii2 docs/misp`, then verify. Survivor output: `clean: docs/data (38 files)` |
| M21 | remove the first non-identity/marking SDO from `docs/data/incidents.stix.json`; `python scripts/gen_data_integrity.py`; verify. Survivor: rc 0 |
| M22 | in `ingest/cve_rejections.json`, set `states["CVE-2024-50050"].state = "REJECTED"`; `python scripts/validate.py` |
| M24 / M25 | remove `deprecations[0]` / `[500]` from `data/id_deprecations.json`; `pytest tests/test_resolve_id_status.py` |
| M26 / M26b | `data/last_release.json` `version` → `2.13.9` (M26b: then `render_markdown.py` + `render_docs_stats.py`); `check_stats_drift.py` |
| M27 | before `<select id="page_size"` in docs/index.html insert `<select id="audit_probe" data-filter-field="no_such_field"><option value="x">x</option></select>`; `check_dead_filters.py` (needs core.json) |
| M30 | remove `incidents[3]` from `src/genai_incidents/data/incidents.min.json`; `check_stats_drift.py` |
| M31 | in `scripts/taxonomy_versions.py` REVISIONS row 1, `"atlas": "2026.09"` → `"2026.08"`; `pytest tests/test_taxonomy_revisions_frozen.py` |
| M33 | append a line to the root `NOTICE-DATA` after the exports are built; verify |
| M34 / M35 | insert `The corpus holds 15,780 incidents (stale).` before the first `\n## ` of docs/DATA_DICTIONARY.md / docs/SOURCE_LICENSES.md; `check_stats_drift.py` |

**Known instances.** Each is run in its own clean clone, then restored.

| Case | Mutation |
|---|---|
| K1 | `.github/workflows/validate.yml` `base="HEAD^1"` → `base="HEAD"`; `pytest tests/test_auto_refresh_workflow.py tests/test_override_delete_mechanisms.py` |
| K2 | `scripts/merge_and_dedupe.py` `    for f in ov.get(_CLEAR_KEY) or []:` → `    for f in []:`; `pytest tests/test_override_delete_mechanisms.py` |
| K3a / K3b | `scripts/export_misp.py` `incidents = [e for e in incidents if stands(e)]` → `incidents = list(incidents)`; `pytest tests/test_export_integrity.py tests/test_export_misp.py -k misp` (K3a passes) / `pytest tests/test_unverified_real_corpus.py -k drop_every_class` (K3b fails) |
| K4 | `merge_and_dedupe._check_refresh_merge_authorization(prev, cur, [], approval_path=<file {"approvals": []}>, pair_inputs_changed=False)` with prev `[{"id":"INC-1","title":"T","source_ids":["AIID-5"],"description":"old","severity":"Low"}]` and cur = prev with description and severity changed → returns. With `True` → `[FATAL] D42/D25(a)+D67+D71` |
| K5 | `m.dedupe_entries([a, b])`. Here a and b have `cve_ids: []`, `source_ids` `AIAAIC-1` / `AIAAIC-2`, different titles, and the same reference `https://news.example.com/2025/weekly-ai-incidents-digest`. Result: 1 surviving row |
| K6 | `.github/workflows/auto-refresh.yml` `if [ "$flip_rc" = "0" ] && [ -s "$RUNNER_TEMP/corpus-flips.md" ]; then` → `if [ "$flip_rc" = "0" ]; then`; `pytest tests/test_check_corpus_flips.py` → 30 passed |
| K7a | in `tests/test_owasp_dsgai_vocab.py` `doc_mismatches`, the final `return out` → `return []` |
| K7b | +1 on the first `` | `DSGAI..` | … | N | `` row of docs/TAXONOMIES.md |
| K8 | auto-refresh.yml: delete ` \|\| flip_rc=$?`; `pytest tests/test_check_corpus_flips.py` |
| Order dependence | `pytest tests/test_cve_rejections.py tests/test_d42_refresh_merge_gate.py` → 1 failed |
| Shallow skips | `git clone --depth 1 file:///C:/repos/genai_incidents sh && cd sh && pytest -rs tests/test_release_label.py tests/test_precision_audit.py tests/test_resolve_id_status.py` → 5 skipped |
| XSS scan, missing dir | run the validate.yml scan block with `docs/incidents/` absent → "shards clean" |
