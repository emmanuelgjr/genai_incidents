# Carlini loop round 2: H2 (exports / CI variant analysis)

> **Dated record, do-not-regenerate** (CLAUDE.md agreement 4). Written 2026-11-30 by hunter H2 on branch `audit/carlini-2026-12`. HEAD moved during the run (`d803ee9b` → `76eb73b6` → `00b66d3c`) through other hunters' commits; `data/`, `schema/` and `scripts/` did not change.
> **Scratch:** every mutation ran in an origin-less scratch clone (`scratchpad/h2-clone`, `h2-shallow`, `h2-mut`, `h2-fmt`). Nothing was committed in any clone, and each mutation was restored with `git checkout -- .`, with porcelain verified clean. Venv: `scratchpad/h2-venv` (jsonschema 4.26 + rfc3987, pymisp 3.0.0, stix2-validator 3.3.2, PyYAML, pytest 8; `datasets` 5.2.0 was added part-way, see the (d) caveat).
> **Inputs:** the v2.14.0 Release assets (sha-checked against the Release `SHA256SUMS`: all OK), the live HF repo files (sha-checked against the Hub's own `SHA256SUMS`: OK), MISP `misp-taxonomies` MANIFEST/tlp and the `misp-galaxy` ATLAS cluster from GitHub main. All were plain GETs with no identifying headers.
> **Not opened:** `ingest/common.py`, `docs/INGESTION_CONDUCT.md`. They are filtered out of H06's file list before any `open()`. `check_stats_drift.py` was run with its output discarded (exit code only).
> **Novelty:** `repros/H2/H00_novelty.py` → `H00.out`. It greps REGISTER, 01-09, JUDGE-round1 and V1-V6-round1, and separately the other round-2 reports. The fire term `U+FFFD` hits 7 times.

## Summary

| id | finding | tier | novelty |
|---|---|---|---|
| **H2-A1** | `validate.py` never enforces the schema's own `format` assertions (no FormatChecker anywhere in scripts/tests/src). `added`/`updated` have `format: date` and **no pattern**. A row with `added: "2026-02-30"`, `updated: "yesterday"` and a reference URL `"not a uri"` passes `validate.py` (16040/16040 valid, rc 0) and the STIX exporter emits `created: 2026-02-30T00:00:00.000Z`. The only thing that catches it is the D182 HF load test, by a date32 cast, and only in validate.yml, the one gate that installs `datasets` (V3 N02). Today **116 rows / 175 URLs** already violate the published schema's `format: uri`. | **P1** (a declared constraint whose check cannot fail; silent) | new: 0 hits for format checking in any base or round-2 file. The 175/116 data count equals V2 N01's ("same in data"); the unenforced-schema guard gap is new. |
| **H2-E1** | A count-preserving `severity` swap between two rows of the **slim** artefact (`data/incidents.min.json`, copied by render_markdown into the PyPI wheel and the site) passes merge, validate, lint_atlas_ids, render_markdown, render_docs_stats and check_stats_drift (all rc 0). A second render changes nothing, so CI's porcelain step would be clean on a committed mutant. My per-entity diff shows the swap landed in **all 3 slim copies** (INC-04853 High→Medium, INC-04560 Medium→High). The histogram is preserved (form d). | **P1** (silent failure on a shipped channel) | new: 0 hits for slim swap / per-entity slim fidelity. R10 is the full corpus and R22 the reseal; this is a third path. Caveat below on 2 test failures. |
| **H2-B1** | The MISP feed emits **31,238** `mitre-atlas:technique="…"` tags in a namespace that **no MISP taxonomy defines** (0 of 186 in the misp-taxonomies MANIFEST). MISP's ATLAS support is the galaxy `mitre-atlas-attack-pattern`, which holds 51 of the 54 emitted ids. The tags do not link to it. The `genai-incidents:` namespace (227,745 uses) is also unregistered, and the feed ships no `machinetag.json` for it. That is documented self-namespacing, so it is listed but not counted as a defect. | **P3** (variant of R82/F10, the veris values) | new: the `galaxy` / `mitre-atlas:` terms have 0 relevant hits (2 hits are an unrelated "unregistered digest URL"). |
| (H2-C0) | Mojibake in data: 96 strings / 48 standing rows (UTF-8 read as Latin-1/cp1252; 1,524 C1 chars, 38 of them U+0085). The same 96 appear in the HF jsonl and the STIX bundle, and 1 in a MISP attribute. Side effect: the HF jsonl breaks under `str.splitlines()` (U+0085). | (P2) | **duplicate of H1-E2** (113 fields / 53 rows; H1 also counts GBK-as-Latin-1). It is listed as an independent-route corroboration plus per-channel propagation only. |

No variant was found for class (c) beyond V3's N01/R12, for (d) beyond 05 §5 and V3 N02, or for the TAXII, MISP-core, HF-card and stats.json parts of (a) and (b). Each is recorded below with what was checked.

---

## (a) Published formats against their own reference schemas

| channel / file | reference used | result | repro / output |
|---|---|---|---|
| `data/incidents.json` (16,040 rows) | `schema/incident.schema.json`, jsonschema Draft 2020-12 run directly | As validate.py runs it (no FormatChecker): **0 invalid**. With the schema's own formats: **116 invalid rows, 175 errors, all `format` on `references[].url`**. | `H01_data_vs_own_schema.py` → `H01.out` |
| `data/id_deprecations.json`, `data/source_freshness.json` | own schemas, plain and with formats | 0 / 0 | H01 |
| `build_manifest.json` (Release, misp/, taxii/) | `build_manifest.schema.json` | 0 errors each | H01 |
| Release `incidents.min.json` | `incident.schema.json` | 16,040 / 16,040 "invalid" (missing `category`/`references`, extra `primary_reference`). **Not a defect:** the slim is a projection, and no surface claims it conforms. Recorded only so nobody re-runs it. There is no schema for the slim shape. | H01 |
| MISP feed: 31 events, 102,748 attributes | PyMISP 3.0.0 `schema.json` (strict) and `schema-lax.json`; `describeTypes.json`; feed `hashes.csv` rule; manifest↔event | **0 / 0** invalid events; **0** type/category violations; hashes.csv 102,748 lines = 101,896 distinct md5s (attribute values repeat; harmless), missing 0, extra 0; manifest↔events 0 mismatches | `H02_misp_core_format.py` → `H02.out` |
| TAXII 2.1 discovery / api-root / collections / collection / manifest / envelope | TAXII 2.1 CS01 required-key and type rules, coded in the repro | 0 rule errors; 65,556 manifest records = 65,556 envelope objects, 0 `version ≠ modified`; **the envelope is byte-equal per object to the Release STIX bundle**, so R04's validator count (15,993 + 2,289) carries over unchanged and adds nothing new | `H03_taxii_envelope.py` → `H03.out` |
| HF card YAML `dataset_info` | the card's own declared features and its "Dates" rule | 50 declared = 50 keys; 0 ragged rows; 0 date32-rule violations; `num_examples` 15,999 = lines | `H04_hf_card_vs_rows.py` → `H04.out` |

### H2-A1 detail

- **CLAIM** (`H01.out`): `incidents.json rows=16040 invalid_as_validate_py_runs=0 invalid_with_schema_formats=116 error_kinds={('format', 'references.[].url'): 175}`. Examples: INC-02671 (Cyrillic path), INC-00498, INC-06923 (Arabic).
- **CLAIM** (`H01b.out`, real `scripts/validate.py` in scratch clone `h2-fmt`, row INC-04853):
  - control: `validate_rc=0 16040/16040`, STIX `created=2026-05-11T00:00:00.000Z`; export tests 79 passed (82 with datasets).
  - mutated (`added=2026-02-30`, `updated=yesterday`, url `not a uri`): `validate_rc=0 ['16040/16040 entries valid; 0 with errors.']`, STIX `created= 2026-02-30T00:00:00.000Z`. `test_export_modified`, `test_validate`, `test_export_stix` and `test_export_huggingface`: **79 passed, 0 failed** (without `datasets`). With `datasets` + `REQUIRE_DATASETS=1` (validate.yml's environment): **2 failed**, both in `test_hf_load_dataset.py` (`test_load_dataset_on_the_built_folder_like_the_hub`, `test_documented_raw_jsonl_recipe_runs_verbatim`).
  - soft mutant (valid `added`; only `updated=yesterday` + bad URL): validate rc 0; the same 2 HF tests fail with `datasets`.
- **Fire-proof:** H01's control row is clean in both passes. A planted `"not a uri"` gives `plain=0 formats=1`, so the format pass detects what the plain pass cannot. H01b's control leg gives the same rc with no mutation.
- **Reading:** the schema's `format` keywords are documentation, not checks. The only incidental catch is the HF date32 cast, and per V3 N02 that test skips in the atlas-refresh, auto-refresh and cve-enrich gates. A bad URL alone is caught by nothing in the repo.
- **Fix:** `Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER)` with `rfc3987` in requirements, and a `pattern` on `added`/`updated`. This makes the 116 existing rows fail, so it lands together with V2 N01's percent-encoding fix (in the data, not only at export).
- **Novelty** (`H00.out`): `'H01 schema format not enforced': base_hits=0 round2_hits=0`.

## (b) Declared vs carried

| channel | check | result | repro |
|---|---|---|---|
| HF card prose vs jsonl and manifest | "15,999 records", "22 … disputed", dsgai "well under 1%" (69 rows = 0.43%), pinned versions line vs `build_manifest.taxonomy_versions`, landmark 2,089 | all agree | `H04.out` |
| TAXII discovery / collection metadata vs objects | media types, manifest↔objects | agree (H03). The collection description says "full taxonomy mappings", while STIX carries no DSGAI/MAESTRO/CAPEC property. That is J2's N03, restated on one more surface, not a new finding. | `H03.out` |
| DATA_DICTIONARY field tables vs schema vs keys | 48 documented rows (`added`/`updated` and `first_seen`/`last_seen` share a row) | no undocumented or unused field; HF keys = data keys | `H08_field_list_vs_keys.py` → `H08.out` |
| `data/stats.json` vs my own recount | every key, plus `last_release.rows_sha256` recomputed from `git show v2.14.0:data/incidents.json`; four `build_manifest.json` copies; min envelope; STIX identity pins | **0 mismatches anywhere**. The HF manifest names commit `aa10fc4f` (the D182 republish), not the tag; J2 R31 already showed the rows are identical. | `H11_stats_json_recount.py` → `H11.out` |
| MISP tag namespaces vs MISP's taxonomy registry | see **H2-B1** | 2 unregistered namespaces | `H10_misp_tag_namespaces.py` → `H10.out` |

### H2-B1 detail

- **CLAIM:** `namespaces_in_feed={'genai-incidents': (227745, False), 'mitre-atlas': (31238, False), 'veris': (12862, True), 'tlp': (31, True)}`.
- **CLAIM:** `mitre-atlas:technique distinct=54 uses=31238 values_present_in_MISP_ATLAS_galaxy=51/54 (uses 29421)`.
- **Fire-proof:** `tlp_registered=True veris_registered=True tlp_clear_value=True bogus_registered=False`.
- **Fix:** emit `misp-galaxy:mitre-atlas-attack-pattern="<galaxy value>"` (with the 3 missing ids reported upstream), or ship a `machinetag.json` for both custom namespaces.

## (c) Escape sequences collapsed into control bytes

`H06_control_chars_all_tracked.py` → `H06.out` scans all 820 tracked text files (2 binary skipped, 2 forbidden excluded) at three layers:
- **L1, raw C0 bytes:** 5. These are exactly V3's (4 × 0x08 in `scripts/ingest_arxiv_oaipmh.py`, 1 × 0x15 in `docs/board-archive/PROGRESS-log-to-2026-10-04.md`).
- **L2, Python string constants whose value holds a C0 char (ast, never executed):** 5. One is V3 N01's raw-byte literal. Three are V3's own R12 repro and two test fixtures (`test_atlas_refresh.py:375` `"line\x01ctl"`, `test_persist_refresh_state.py:100` `b"\0"*…`), all **deliberate**. 0 hits are an escape inside a regex call.
- **L3, JSON/YAML string values holding a C0 char after parsing** (a JSON `"\b"` is a backspace): **0**.
- No `RegExp(` constructor exists in any tracked JS file.
- **Fire-proof:** a non-raw `"\bcve\b"` in `re.compile` is flagged `escape` + `in_regex=True`; `r"\bcve\b"` is clean; JSON `"\\bx"` gives 0 and `"\bx"` gives 1.
- **Result:** no variant beyond V3 N01/R12.

The data-layer analogue (UTF-8 decoded as Latin-1) is H2-C0 = **H1-E2** (`H05_mojibake_in_data.py` → `H05.out`): `data/incidents.json mojibake_strings=96 rows=48 standing_rows=48 c1_chars_in_them=1524 by_path={'.references[].title': 94, '.title': 1, '.description': 1}`. It is carried 1:1 into HF (96) and STIX (96, in `external_references[].description`, `name` and `description`), and into 1 MISP attribute. Source prefixes: OECD 45, AIID 2, CVE 1. Fire-proof: `café`, `naïve` and `Zürich` are not flagged; a planted mojibake string is flagged and repairs to the original.

## (d) Tests that skip in every gate that runs them

- **pytest-reported skips:** 05 §5 and V3 N02 already list every site. My own runs reproduce them: full-history clone `1745 passed, 4 skipped, 1 xfailed`; `--depth 1` clone `1740 passed, 9 skipped, 1 xfailed`. The 5 extra are 05's history-dependent five. The others are 3 × `datasets` absent and 1 × `sendmsg` on Windows. Every `-rs` skip identity is in `H07b.out`. The single xfail (`test_site_csv_export_carries_tier`) is `strict=True` and already in 05 §5 and 08 #99.
- **New route, silent skips pytest reports as PASSED:**
  - Static pass `H07_silent_skip_inventory.py` → `H07.out`: 17 early-return-before-assert sites and 42 assert-only-in-loop tests. On reading, the early-return sites are almost all nested helper functions, not guards.
  - Dynamic pass: the plugin `_h2_assert_tracer.py` traced every test in both full-suite runs → `H07b_zero_check_passes.py` → `H07b.out`. **21 tests pass with 0 check lines executed in their own module, identical in both checkouts (only_shallow=[]).** By hand, all 21 are legitimate:
    - 12 `test_d42_refresh_merge_gate.py` "is not gated / allowed" cases and `test_key_matching_a_row_is_not_dangling` assert "this call does not raise".
    - 4 `test_unverified_real_corpus.py` tests delegate to assertions in other test modules (`tld.*`, `tei.*`), which the tracer does not count.
    - The others are `encode("ascii")` / `connect` "does not raise" checks, and `test_at_most_one_unfrozen_row`, whose branch raises when violated.
  - **Fire-proof** (`H07b_tracer_selftest.out`): an empty test and a guard-return test record 0; a one-assert test records 1.
- **Result:** no variant beyond 05 §5 and V3 N02.
- **Caveat:** `datasets` was installed into the venv while both traced runs were in progress. Both summaries still show the 3 `datasets` skips, so the HF tests had already been collected and skipped by then.

## (e) Can a count-preserving value swap fool another guard?

| guard | status | evidence |
|---|---|---|
| export_integrity / gen_data_integrity / verify_data_integrity | fooled | **known: R22** (J2 swapped and resealed). Not re-run. |
| check_stats_drift, validate, lint, corpus-flips, full suite (full-corpus swap) | fooled | **known: R10** (V3 M32). |
| HF load test (`test_non_null_values_equal_the_source_rows`) | **not fooled for an exporter-side swap**: it compares every HF row to its source row by id, type-exact (code read). A data-side swap is outside its scope. | Not run as a mutant. |
| **slim min.json → wheel → site** | **fooled: H2-E1** | below |

### H2-E1 detail

Repro: `H09_slim_swap_survives.py --clone scratchpad/h2-mut --mode {control,swap,fire}` → `H09_control.out`, `H09_swap.out`, `H09_fire.out`. The mutant is 5 plain statements inserted before the slim `_write_output`, with no size gate.

| mode | merge / validate / lint / render / render_docs_stats / **check_stats_drift** | 2nd render changes | per-entity slim≠full severity (each of 3 copies) | targeted tests (11 slim-reading files) |
|---|---|---|---|---|
| control | 0/0/0/0/0/**0** | none | 0, 0, 0 | 341 passed, 1 xfailed |
| **swap** | 0/0/0/0/0/**0** | none | **INC-04853 High→Medium, INC-04560 Medium→High** in `data/`, `src/genai_incidents/data/` (wheel) and `docs/data/`; histogram preserved | **2 failed**, 339 passed: `test_missing_legacy_consolidated_opt_out_still_builds`, `test_ruled_appends_land_once_and_never_edit` |
| fire (drop 1 slim row) | validate **1** ("16039 entries"), drift **1** | none | 0 | 7 failed |

- **Caveat on the 2 swap failures (not measured, code-read only):** both tests run `merge_and_dedupe.main()` on tiny fixture corpora. My mutant's first `next(...)` has no default, so it most likely raises StopIteration on a fixture with no severity-bearing row. That would be the mutant crashing, not a fidelity check firing: neither test compares slim values to full rows. I did not re-run with a guarded `next(..., None)`, per the lead's stop instruction. **The judge should re-run this one leg.** If both failures disappear with that change, H2-E1 holds against the whole guard set. Until then the claim is limited to the build chain, check_stats_drift, and the 339 tests that read the slim and passed.
- **Fire-proof:** the control gives 0 deltas, and the fire mode shows validate and drift do fire on an aggregate change.
- **Fix:** a per-entity check that each slim row equals `_slim_entry(full_row)` (or a projection), in validate.py, over all three copies.
- **Novelty:** `'H09 slim per-entity fidelity': base_hits=0 round2_hits=0`.

## Files

`repros/H2/`: `_h2lib.py`, `_h2_assert_tracer.py`, `H00_novelty.py`, `H01_data_vs_own_schema.py`, `H01b_validate_ignores_format.py`, `H02_misp_core_format.py`, `H03_taxii_envelope.py`, `H04_hf_card_vs_rows.py`, `H05_mojibake_in_data.py`, `H06_control_chars_all_tracked.py`, `H07_silent_skip_inventory.py`, `H07b_zero_check_passes.py`, `H08_field_list_vs_keys.py`, `H09_slim_swap_survives.py`, `H10_misp_tag_namespaces.py`, `H11_stats_json_recount.py`, and the `.out` file for each. Runner: set `H2_SCRATCH` to the session scratchpad, then use `scratchpad/h2-venv/Scripts/python -B <repro>`.

## Limits

- H2-E1's 2 test failures are not attributed by measurement; see the caveat above.
- H2-A1's "only the HF test catches it" was measured on 5 test files plus validate.py, not the full suite.
- The full-suite traced runs had no mutation.
- Live HF and Release were fetched 2026-11-30. The other round-2 reports read for novelty were those on disk at writing time (H1, H3).
