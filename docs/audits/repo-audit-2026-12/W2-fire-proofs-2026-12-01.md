# W2 fire proofs (2026-12-01)

Dated record (working agreement 4): this describes the guards as of the W2 branch `ws4/w2-guards-2026-12-01`.
Do not regenerate or edit to make it current; supersede with a dated note.

Every guard below was shown to FIRE on its named mutant (definitions: `05-vacuous-checks.md` section 6) and to PASS
after restore. The mutants were applied in a SCRATCH clone of the branch tip (origin removed, so nothing can be pushed;
the tracked tree and the worktree were never mutated). Special bytes were built numerically (`bytes([7])`).
The mutation helper and driver are not committed; the commands are shown in the transcript below.

## Summary

| Guard | Mutant | Fails with | Pass after restore |
|---|---|---|---|
| `scripts/check_text_hygiene.py`, `tests/test_no_control_bytes.py` (R12) | M14: BEL in README | rc 1, `README.md: 1 control byte(s), baseline allows 0`; pytest fails | rc 0 |
| `check_stats_drift.py` unseparated-total pattern (R11) | M11: `16123 incidents` in README | rc 1, `unseparated hardcoded total '16123'` | rc 0 |
| `scripts/check_live_docs.py` via `check_stats_drift.py` (R11) | M13b: "next release" in DATA_DICTIONARY | rc 1, `release-tense phrase 'next release' x1 (baseline allows 0)` | rc 0 |
| same | M34: stale `15,780` in DATA_DICTIONARY | rc 1, `hardcoded total '15,780' x1 (baseline allows 0)` | rc 0 |
| same | M35: stale `15,780` in SOURCE_LICENSES | rc 1, same, file named | rc 0 |
| `scripts/check_slim_projection.py` (H2-E1, R10a) | severity swap of INC-02454/INC-03211 in the wheel copy of `incidents.min.json` | rc 1, both rows named, `differing field(s): severity` | rc 0 |
| `scripts/check_field_delta.py` (R10b) | M32: merge bug swaps `severity` on two rows, full rebuild | rc 1, `UNDECLARED: field 'severity' changed on 2 row(s)` | rc 0 |
| `verify_data_integrity.py --require ...` (R22) | M20: docs/taxii2 and docs/misp absent | rc 1, `required tree is missing` x2 (without `--require`: rc 0, the survivor, kept for a11y) | rc 0 |
| `export_integrity.export_content_errors` (R22) | M21: one SDO removed, sums regenerated | rc 1, `15998 x-genai-incident SDO(s) ... missing ['INC-04853']` (sum check alone: `sum errors: []`) | rc 0 |

Under M32 the aggregate and slim checks stay green (`check_slim_projection` rc 0 and `check_stats_drift` rc 0 in the log below,
after the audit recipe's `rm -f docs/data/incidents.core.json`): only the per-entity delta sees it. A declaration naming both rows passes;
a declaration naming one row fails (declarations are exact).

## Full transcript

Commands run from the scratch clone; `$M` is the mutation helper, `restore` is `git checkout -- . && git clean -fdq`.
The M32 hook is the audit's: inserted after `    # 9) Write outputs` in `scripts/merge_and_dedupe.py`, then
`GENAI_OVERRIDE_BASELINE=HEAD python scripts/merge_and_dedupe.py`, `render_markdown.py`, `render_docs_stats.py`.

```
=== BASELINE (unmutated) ===
$ python scripts/check_text_hygiene.py
[text-hygiene] clean: no control bytes beyond the pinned baseline, no new mojibake
rc=0

$ python scripts/check_stats_drift.py
[check-stats-drift] clean: 5 doc surfaces match data/stats.json, no unmarked hardcoded totals; Latest-release line, version metadata and HF card template consistent
rc=0

$ python scripts/check_slim_projection.py
[slim-projection] clean: every row of 3 slim copies equals _slim_entry(full row)
rc=0

$ python scripts/check_field_delta.py --base-ref HEAD

rows added 0 / removed 0; fields changed on existing rows: none

All deltas declared and matched.

[field-delta] added=0 removed=0 fields_changed={} errors=0
rc=0

$ python scripts/verify_data_integrity.py --require docs/data,docs/taxii2,docs/misp
[verify-data-integrity] clean: docs/data (38 files), docs/taxii2 (11 files), docs/misp (38 files)
rc=0

=== M14: BEL (0x07) inserted into README.md (built numerically) ===
$ python scripts/check_text_hygiene.py
::error::text hygiene (control bytes / mojibake):
  - README.md: 1 control byte(s), baseline allows 0 -- a C0 byte other than TAB/LF/CR (or DEL) was committed (an escape sequence collapsed?)
rc=1

$ python -m pytest tests/test_no_control_bytes.py -q -k real_repo
E         Use -v to get more diff

tests\test_no_control_bytes.py:37: AssertionError
=========================== short test summary info ===========================
FAILED tests/test_no_control_bytes.py::test_real_repo_is_clean_against_pinned_baseline
1 failed, 17 deselected in 3.47s
rc=1

--- restored ---
$ python scripts/check_text_hygiene.py
[text-hygiene] clean: no control bytes beyond the pinned baseline, no new mojibake
rc=0

=== M11 ===
$ python scripts/check_stats_drift.py
::error::Doc surfaces have drifted from data/stats.json (invariant 6):
  - README.md:44: unseparated hardcoded total '16123' found outside any <!-- stats:KEY --> marker (derive it from data/stats.json)
  - README.md: unseparated total '16123' x1 (baseline allows 0) outside any <!-- stats:KEY --> marker -- derive it from data/stats.json, drop it, or re-tense it
rc=1

--- restored ---
$ python scripts/check_stats_drift.py
[check-stats-drift] clean: 5 doc surfaces match data/stats.json, no unmarked hardcoded totals; Latest-release line, version metadata and HF card template consistent
rc=0

=== M13b ===
$ python scripts/check_stats_drift.py
::error::Doc surfaces have drifted from data/stats.json (invariant 6):
  - docs/DATA_DICTIONARY.md: release-tense phrase 'next release' x1 (baseline allows 0) outside any <!-- stats:KEY --> marker -- derive it from data/stats.json, drop it, or re-tense it
rc=1

--- restored ---
$ python scripts/check_stats_drift.py
[check-stats-drift] clean: 5 doc surfaces match data/stats.json, no unmarked hardcoded totals; Latest-release line, version metadata and HF card template consistent
rc=0

=== M34 ===
$ python scripts/check_stats_drift.py
::error::Doc surfaces have drifted from data/stats.json (invariant 6):
  - docs/DATA_DICTIONARY.md: hardcoded total '15,780' x1 (baseline allows 0) outside any <!-- stats:KEY --> marker -- derive it from data/stats.json, drop it, or re-tense it
rc=1

--- restored ---
$ python scripts/check_stats_drift.py
[check-stats-drift] clean: 5 doc surfaces match data/stats.json, no unmarked hardcoded totals; Latest-release line, version metadata and HF card template consistent
rc=0

=== M35 ===
$ python scripts/check_stats_drift.py
::error::Doc surfaces have drifted from data/stats.json (invariant 6):
  - docs/SOURCE_LICENSES.md: hardcoded total '15,780' x1 (baseline allows 0) outside any <!-- stats:KEY --> marker -- derive it from data/stats.json, drop it, or re-tense it
rc=1

--- restored ---
$ python scripts/check_stats_drift.py
[check-stats-drift] clean: 5 doc surfaces match data/stats.json, no unmarked hardcoded totals; Latest-release line, version metadata and HF card template consistent
rc=0

=== H2-E1: severity swapped between INC-02454 and INC-03211 in the WHEEL copy of incidents.min.json only ===
$ python scripts/check_slim_projection.py
::error::slim incidents.min.json rows differ from the projection of their full rows:
  - src/genai_incidents/data/incidents.min.json: INC-02454 is not _slim_entry(full row); differing field(s): severity
  - src/genai_incidents/data/incidents.min.json: INC-03211 is not _slim_entry(full row); differing field(s): severity
rc=1

--- restored ---
$ python scripts/check_slim_projection.py
[slim-projection] clean: every row of 3 slim copies equals _slim_entry(full row)
rc=0

=== M32: merge bug swaps severity of INC-02454 and INC-03211 (hook after '# 9) Write outputs'), then rebuild ===
merge rc=0
 data/incidents.min.json | 6 +++---
 data/stats.json         | 2 +-
 3 files changed, 6 insertions(+), 6 deletions(-)
--- aggregates that STAY GREEN under M32 (why a per-entity gate is needed) ---
$ python scripts/check_slim_projection.py
[slim-projection] clean: every row of 3 slim copies equals _slim_entry(full row)
rc=0

$ python scripts/check_stats_drift.py
[check-stats-drift] clean: 5 doc surfaces match data/stats.json, no unmarked hardcoded totals; Latest-release line, version metadata and HF card template consistent
rc=0

--- the new gate, baseline HEAD (the unmutated commit) ---
$ python scripts/check_field_delta.py --base-ref HEAD
[field-delta] baseline=HEAD
### Field-level delta vs `HEAD` (data/incidents.json)

rows added 0 / removed 0; fields changed on existing rows: severity x2

- UNDECLARED: field 'severity' changed on 2 row(s), e.g. INC-02454, INC-03211 -- if intended, declare it in .github/field-delta-declarations.json (field, ids or count, reason)

[field-delta] added=0 removed=0 fields_changed={'severity': 2} errors=1
rc=1

--- with an exact declaration of the two rows ---
$ python scripts/check_field_delta.py --base-ref HEAD
rows added 0 / removed 0; fields changed on existing rows: severity x2

All deltas declared and matched.

[field-delta] added=0 removed=0 fields_changed={'severity': 2} errors=0
rc=0

--- declaration naming only one of the two rows ---
$ python scripts/check_field_delta.py --base-ref HEAD

- field 'severity': declared ids != actual changed ids (declared-not-changed [], changed-not-declared ['INC-03211'])

[field-delta] added=0 removed=0 fields_changed={'severity': 2} errors=1
rc=1

--- restored (tree rebuilt from unmutated code) ---
$ python scripts/check_field_delta.py --base-ref HEAD

rows added 0 / removed 0; fields changed on existing rows: none

All deltas declared and matched.

[field-delta] added=0 removed=0 fields_changed={} errors=0
rc=0

=== M20: docs/taxii2 and docs/misp absent entirely ===
--- without --require (the survivor behaviour, unchanged for a11y) ---
$ python scripts/verify_data_integrity.py
[verify-data-integrity] clean: docs/data (38 files)
rc=0

--- with --require (pages.yml / release-assets) ---
$ python scripts/verify_data_integrity.py --require docs/data,docs/taxii2,docs/misp
::error::export integrity check failed (SHA256SUMS / build_manifest.json out of sync):
  - docs/taxii2: required tree is missing -- run the export steps before verifying
  - docs/misp: required tree is missing -- run the export steps before verifying
  - docs/taxii2: no collection objects.json -- run scripts/export_taxii.py
  - docs/misp: no event files -- run scripts/export_misp.py
rc=1

--- restored ---
$ python scripts/verify_data_integrity.py --require docs/data,docs/taxii2,docs/misp
[verify-data-integrity] clean: docs/data (38 files), docs/taxii2 (11 files), docs/misp (38 files)
rc=0

=== M21: one x-genai-incident SDO removed from the STIX bundle, then gen_data_integrity.py reseals the sums ===
removed INC-04853
[gen-data-integrity] docs/data: build_manifest.json + SHA256SUMS over 38 file(s)
[gen-data-integrity] docs/taxii2: build_manifest.json + SHA256SUMS over 11 file(s)
[gen-data-integrity] docs/misp: build_manifest.json + SHA256SUMS over 38 file(s)
--- sums verify (resealed): sum check alone passes ---
sum errors: []
--- full verify ---
$ python scripts/verify_data_integrity.py --require docs/data,docs/taxii2,docs/misp
::error::export integrity check failed (SHA256SUMS / build_manifest.json out of sync):
  - docs/data/incidents.stix.json: 15998 x-genai-incident SDO(s) (15998 distinct) but data/stats.json incident_count is 15999 and the corpus has 15999 standing rows (missing ['INC-04853'], extra [])
rc=1

--- restored ---
$ python scripts/verify_data_integrity.py --require docs/data,docs/taxii2,docs/misp
[verify-data-integrity] clean: docs/data (38 files), docs/taxii2 (11 files), docs/misp (38 files)
rc=0
```

## Existing violations found by the new guards (pinned, not fixed)

Pinned so only NEW ones fail; each baseline file is also the follow-up list. Nothing in `data/` was touched.

- Control bytes (`tests/baselines/text_hygiene_baseline.json`):
  - `scripts/ingest_arxiv_oaipmh.py`: 4 literal 0x08 bytes inside two `r"..."` regexes (`cves?`, `rce` word boundaries). A raw `\b` was collapsed
    into a backspace character, so those two alternations can never match a word boundary: the arXiv keyword filter silently
    matches less than it was written to. Fixing it changes which papers ingest accepts, so it is routed, not fixed here.
  - `docs/board-archive/PROGRESS-log-to-2026-10-04.md`: 1 NAK (0x15) in a quoted CSS snippet. A dated archive; left as is.
- Mojibake (`mojibake_fields`): 113 strings in 53 shipped rows (111 reference titles, 1 title, 1 description; 101 utf8-as-cp1252, 12 gbk-as-latin1),
  identical to RESULT.md row 6. Pinned as 54 `ROW-ID:field` pairs. Fix is a source-side repair via the ingest path or an override, not an edit of `data/*.json`.
- Live-doc totals and release-tense phrases (`tests/baselines/live_docs_baseline.json`): 178 occurrences across
  INCLUSION, NOTICE-DATA, .reuse/dep5, DATA_DICTIONARY (incl. the stale `3,767` at line 76), ID_POLICY, INGESTION_CONDUCT, SOURCE_LICENSES,
  VERSIONING and the latest release notes (3 "next release" quotations and `15999 core rows`). These are R49/R73 docs-wave items; shrinking the
  baseline is how that wave proves it. A count that falls fails until the baseline is lowered, so the list cannot go stale.

## Premises in the brief that did not hold

- `_slim_entry` cannot be imported: it is nested inside `main()` of `scripts/merge_and_dedupe.py`. The guard extracts the real
  function from that file's AST instead of duplicating it; hoisting it to module level (W1's file) would simplify this.
- `scripts/check_corpus_flips.py` was left unchanged (its tests and the auto-refresh workflow depend on its D120 sidecar contract); the generalisation is a
  new `scripts/check_field_delta.py`, with `corpus` as one field among all.
- The 113-field / 53-row mojibake figure held exactly.
- No link-hygiene script exists, so `self_check` omits it (stated in its docstring).

## Addendum: gate bounce 1 fixes (CARD sweep, byte-value baseline, wider tense list)

Fired in a fresh origin-less scratch clone of commit 3b9da51e; mutants: CARD sentence (exactly the gate mutant), one 0x08 swapped for 0x0c in ingest_arxiv_oaipmh.py, "upcoming release" / "will ship in" in two live docs. Release-tense phrase list now: next release, upcoming release, will ship in, will land in, not yet in a PyPI release, DRAFT (+main outside notes/CARD); no new hits in the live docs or the CARD, so the baselines did not change except that the control-byte baseline is now {path: {byte value: count}}.

```
=== card ===
$ python scripts/check_stats_drift.py
::error::Doc surfaces have drifted from data/stats.json (invariant 6):
  - scripts/export_huggingface.py CARD: release-tense phrase 'next release' x1
  - scripts/export_huggingface.py CARD: release-tense phrase 'not yet in a pypi release' x1
rc=1

$ python scripts/check_text_hygiene.py
[text-hygiene] clean: no control bytes beyond the pinned baseline, no new mojibake
rc=0

$ python scripts/self_check.py --quick --base-ref HEAD
      - scripts/export_huggingface.py CARD: release-tense phrase 'next release' x1
      - scripts/export_huggingface.py CARD: release-tense phrase 'not yet in a pypi release' x1
[self-check] ok   slim projection (1.3s)
[self-check] ok   field delta vs HEAD (1.1s)
[self-check] ok   schema validate (8.5s)
[self-check] 4/5 passed; FAILED: stats drift + live-doc sweep
rc=1

--- restored ---
$ python scripts/check_stats_drift.py
[check-stats-drift] clean: 5 doc surfaces match data/stats.json, no unmarked hardcoded totals; Latest-release line, version metadata and HF card template consistent
rc=0

$ python scripts/check_text_hygiene.py
[text-hygiene] clean: no control bytes beyond the pinned baseline, no new mojibake
rc=0

=== swap ===
$ python scripts/check_stats_drift.py
[check-stats-drift] clean: 5 doc surfaces match data/stats.json, no unmarked hardcoded totals; Latest-release line, version metadata and HF card template consistent
rc=0

$ python scripts/check_text_hygiene.py
::error::text hygiene (control bytes / mojibake):
  - scripts/ingest_arxiv_oaipmh.py: 3 control byte(s) 0x08 but the baseline pins 4 -- violation fixed; lower tests/baselines/text_hygiene_baseline.json
  - scripts/ingest_arxiv_oaipmh.py: 1 control byte(s) 0x0c, baseline allows 0 -- a C0 byte other than TAB/LF/CR (or DEL) was committed (an escape sequence collapsed?)
rc=1

$ python scripts/self_check.py --quick --base-ref HEAD
      - scripts/ingest_arxiv_oaipmh.py: 1 control byte(s) 0x0c, baseline allows 0 -- a C0 byte other than TAB/LF/CR (or DEL) was committed (an escape sequence collapsed?)
[self-check] ok   stats drift + live-doc sweep (2.3s)
[self-check] ok   slim projection (1.3s)
[self-check] ok   field delta vs HEAD (1.2s)
[self-check] ok   schema validate (8.3s)
[self-check] 4/5 passed; FAILED: text hygiene
rc=1

--- restored ---
$ python scripts/check_stats_drift.py
[check-stats-drift] clean: 5 doc surfaces match data/stats.json, no unmarked hardcoded totals; Latest-release line, version metadata and HF card template consistent
rc=0

$ python scripts/check_text_hygiene.py
[text-hygiene] clean: no control bytes beyond the pinned baseline, no new mojibake
rc=0

=== tense ===
$ python scripts/check_stats_drift.py
::error::Doc surfaces have drifted from data/stats.json (invariant 6):
  - docs/DATA_DICTIONARY.md: release-tense phrase 'upcoming release' x1 (baseline allows 0) outside any <!-- stats:KEY --> marker -- derive it from data/stats.json, drop it, or re-tense it
  - docs/SOURCE_LICENSES.md: release-tense phrase 'will ship in' x1 (baseline allows 0) outside any <!-- stats:KEY --> marker -- derive it from data/stats.json, drop it, or re-tense it
rc=1

$ python scripts/check_text_hygiene.py
[text-hygiene] clean: no control bytes beyond the pinned baseline, no new mojibake
rc=0

$ python scripts/self_check.py --quick --base-ref HEAD
      - docs/DATA_DICTIONARY.md: release-tense phrase 'upcoming release' x1 (baseline allows 0) outside any <!-- stats:KEY --> marker -- derive it from data/stats.json, drop it, or re-tense it
      - docs/SOURCE_LICENSES.md: release-tense phrase 'will ship in' x1 (baseline allows 0) outside any <!-- stats:KEY --> marker -- derive it from data/stats.json, drop it, or re-tense it
[self-check] ok   slim projection (1.3s)
[self-check] ok   field delta vs HEAD (1.2s)
[self-check] ok   schema validate (8.5s)
[self-check] 4/5 passed; FAILED: stats drift + live-doc sweep
rc=1

--- restored ---
$ python scripts/check_stats_drift.py
[check-stats-drift] clean: 5 doc surfaces match data/stats.json, no unmarked hardcoded totals; Latest-release line, version metadata and HF card template consistent
rc=0

$ python scripts/check_text_hygiene.py
[text-hygiene] clean: no control bytes beyond the pinned baseline, no new mojibake
rc=0

```
