# C1: per-label provenance (`label_method`), field-level delta, 2026-12-03

**Dated record (working agreement 4): do not regenerate.** This describes the tree at the
commit that introduced `label_method` on branch `ws3/c1-label-method-2026-12-03`, measured
against `origin/main` = `1b6ff806`. Later builds move these counts; the live definition is
[`docs/DATA_DICTIONARY.md`](../../DATA_DICTIONARY.md#label-provenance-label_method).

Plan: Track C1 of the approved 2026-12 audit/accuracy/labels plan ("WS3/WS2-T3: per-label
provenance"). Register: prerequisite "C1 before W6" (REGISTER.md, wave table); R41 names
`label_method: default` as the way to mark the default Medium.

## 1. What changed in the data

One new field, `label_method`, on 16,031 of the 16,040 rows of `data/incidents.json`. No
other field of any row changed. The 9 rows without it are the `source_status: retained`
rows (all `GHSA-*`), carried verbatim from a pre-C1 build; their inputs are no longer
committed, so their provenance cannot be re-derived (section 5, finding 3).

Per-entity comparison, every row, every field (scratch script; the before file is
`git show origin/main:data/incidents.json`, byte-identical to the pre-build working copy):

```
ids before 16040 after 16040 same set True same order True
rows carrying label_method: 16031
changed fields other than label_method: NONE
envelope differences: NONE
```

"changed fields" compares each existing field's value and presence per row and the key order
of the existing fields; the envelope (`version`, `generated`, counts, `description`) is
identical. `updated` and `last_seen` changed on 0 rows, and `generated` is still `2026-11-29`:
`label_method` is outside `_CONTENT_FIELDS`, so `_apply_history` never sees it.

`python scripts/check_field_delta.py --base-ref origin/main`, before the declaration was
added (it fails, as it should):

```
rows added 0 / removed 0; fields changed on existing rows: label_method x16031
- UNDECLARED: field 'label_method' changed on 16031 row(s), e.g. INC-00001, INC-00002, ...
[field-delta] added=0 removed=0 fields_changed={'label_method': 16031} errors=1
```

After `{"field": "label_method", "count": 16031, ...}` was added to
`.github/field-delta-declarations.json`: see section 6 for the passing run. The declaration
expires when this branch merges (the next PR's baseline already holds the field) and must be
deleted then.

**Derived surfaces that moved (not row data).** The rows now differ from the v2.14.0 release
rows, so the D132 version label reads `2.14.0+main` instead of `2.14.0` in
`data/stats.json`, `README.md` (`stats:version`), `INCIDENTS.md` and the three
`incidents.min.json` copies (`version_label`). This is the label's designed behaviour for any
data change between releases; no slim row changed (`check_slim_projection.py`).

**One code change that keeps a value but changes its method.** `_normalise_severity` now
renames GHSA's `Moderate` to `Medium` explicitly. Before, `Moderate` reached `Medium` only
through the invalid-value fallback, so 2,810 GHSA ingest rows would have read `default`
although GHSA rated them. The value is unchanged (the delta above shows 0 `severity`
changes); the method is `source-provided`.

## 2. Method counts per field (the consumer-facing figures)

Scalars count rows; list fields count values (one method per value). Over the 16,031 rows
that carry the field.

| field | counts | `source-provided` | `rule` | `mapping-table` | `default` | `override` | `assisted` | total |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `severity` | rows | 9,480 | 2,975 | 85 | 3,466 | 25 | 0 | 16,031 |
| `attack_vector` | rows | 449 | 9,722 | 1,255 | 4,598 | 7 | 0 | 16,031 |
| `category` | rows | 650 | 15,380 | 0 | 0 | 1 | 0 | 16,031 |
| `corpus` | rows | 0 | 10,837 | 0 | 5,192 | 2 | 0 | 16,031 |
| `quality_tier` | rows | 0 | 15,868 | 0 | 0 | 163 | 0 | 16,031 |
| `owasp_llm` | values | 1,026 | 4,431 | 7,734 | 7,878 | 0 | 0 | 21,069 |
| `owasp_asi` | values | 1,097 | 5,779 | 6,867 | 7,866 | 3 | 0 | 21,612 |
| `owasp_dsgai` | values | 149 | 0 | 0 | 0 | 13 | 0 | 162 |
| `nist_ai_rmf` | values | 1,052 | 0 | 27,739 | 0 | 8 | 0 | 28,799 |
| `mitre_atlas` | values | 870 | 831 | 29,633 | 0 | 7 | 0 | 31,341 |
| `mitre_atlas_tactics` | values | 0 | 0 | 33,346 | 0 | 0 | 0 | 33,346 |
| `maestro_layers` | values | 269 | 0 | 0 | 0 | 6 | 0 | 275 |

`severity` by value:

| severity | `source-provided` | `rule` | `mapping-table` | `default` | `override` | `assisted` | total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Critical | 1,641 | 998 | 85 | 0 | 0 | 0 | 2,724 |
| High | 3,976 | 1,976 | 0 | 15 | 25 | 0 | 5,992 |
| Medium | 3,387 | 1 | 0 | 3,451 | 0 | 0 | 6,839 |
| Low | 476 | 0 | 0 | 0 | 0 | 0 | 476 |

- **The default Medium (R41).** R41 measured "4,002 of 9,155 non-CVSS rows are default
  Medium". `label_method` splits those 4,002 non-CVSS Medium rows into **3,451 `default`**,
  **550 `source-provided`** and **1 `rule`**. All 6,877 rows with a CVSS score that carry
  the field read `source-provided`. Over the standing rows (the `incident_count`
  population), 3,450 Medium rows are `default` and 3,376 are `source-provided`.
- **`attack_vector: other`.** 4,557 of the 4,560 `other` rows read `default`; the other 3 are
  the 2 override rows plus one retained row (no field).
- **The CVE defaults (R34).** `owasp_llm` 7,878 and `owasp_asi` 7,866 values are `default`:
  the CVE ingest's unconditional `LLM04` and `ASI04`. 4,005 rows carry only defaulted
  `owasp_llm` values and 3,023 only defaulted `owasp_asi` values. `AML.T0010`, mapped from
  `LLM04` by `fill_taxonomy`, reads `mapping-table` (DATA_DICTIONARY, "cannot learn").
- **`quality_tier` (R35).** 163 rows are `override`; the other 15,868 are `rule`. No
  `quality_tier` is source-provided: the D43 `auto` that wave-12/13 ingests declare is that
  ingest's own rule.
- **`assisted`**: 0 values anywhere.

## 3. Code paths, file:line -> method

At this commit (line numbers of `scripts/merge_and_dedupe.py` unless named):

| Where | What it assigns | Method |
|---|---|---|
| `normalize_entry` :1054-1068 (`vec_origin`), `_severity_and_origin` :827 | an ingest row's own vector / severity / category, kept | per-source attribution (`label_provenance.init_from_ingest`, called at :1197) |
| `_severity_and_origin` :827-838 | `Medium` because the input had no valid severity | `default` |
| `_SEVERITY_ALIASES` :824 | GHSA `Moderate` renamed `Medium` | `source-provided` (via the GHSA attribution) |
| `normalize_entry` (`raw.get("category") or "real-world"`) | category fallback | `default` |
| `normalize_entry` :1064 / :1067 | attack_vector classified from text / still `other` | `rule` / `default` |
| `seed_frameworks_from_vector` :363, :367, :371 | OWASP/NIST/ATLAS seeded from the vector | `mapping-table` |
| `fill_taxonomy` :935-951 | ATLAS id translation (keeps the method); OWASP to ATLAS/NIST; technique to tactic | rename / `mapping-table` |
| `refresh_atlas_codes` :974, :978 | retained-row ATLAS translation and tactics | rename / `mapping-table` |
| `apply_curation_overrides` :1862-1881 | any labelled field an override sets; tactics re-derived after a translated override | `override`; tactics `mapping-table` |
| main() legacy loop :3372 | legacy rows (methods recorded by `parse_existing.py` :214, :346-355, :399-405) | as recorded per line |
| main() step 4b :3432, :3440 | vector reclassified from text / from unanimous CWEs / left `other` | `rule` / `mapping-table` / `default` |
| main() step 5 :3527, :3529-3530 | `quality_tier` classifier; `corpus` classifier | `rule`; `rule` or `default` (fall-through) |
| main() step 6c :3652 | a retained prior's published methods re-adopted | as published |
| main() :3777 | publication: `label_method` built from the tracker, restricted to final values; fails closed | - |
| `merge_into` :4283 | union of two rows' values; severity follows the kept value | stronger method |
| `scripts/label_provenance.py::INGEST_ATTRIBUTION` | values that arrive already labelled in `ingest/*.json` | per file: DATA_DICTIONARY "Per-source attribution" |

## 4. Ambiguity: where the committed inputs cannot separate two paths

In every case but the last row the weaker method is recorded (counts are of ingest rows,
before merge). The last row is the one exception, added at gate bounce 1 (advisory A3):

| Case | Paths it could be | Recorded | Ingest rows |
|---|---|---|---|
| AIRI `severity: Medium` | AIRI severity 1, or the fallback for a missing one | `default` | 454 |
| AIAAIC `severity: Medium` | a consequence-table cell (Litigation, Defamation, System termination), or the fallback | `default` | 1,422 |
| OECD `corpus: security`, no security keyword in the committed title or tags | keyword hit in the (uncommitted) narrative, or the fall-through | `default` | 3,247 of 4,012 |
| AIAAIC OWASP code produced by both the ethical-issue table and a headline keyword | table or rule | `mapping-table` | 33 values |
| legacy-tracker LLM code whose condition includes an ASI-column test | table or keyword | `mapping-table` | (per row, computed at the line) |
| NVD severity on a row with a CVSS score | NVD's `baseSeverity`, or (when NVD gave none) the ingest's own CVSS band, `ingest_cve_nvd_expanded.py:493-502` | `source-provided` (the stronger: the exception) | 3,205 NVD rows with a score; 18 differ from the v3 band, so they are NVD's own rating; the other 3,187 could be either |

**What `default` on a Medium severity covers (measured at bounce 1).** Of the 3,451 rows
whose `severity` is `Medium` and recorded `default`, 1,320 have an AIAAIC source id and
340 have an AIRI member whose own severity is `Medium`, so on those rows the value may be
a real rating. 7 hold a member whose own severity is `Low`, which merge's
take-the-higher-severity rule lost to another member's defaulted `Medium`: `INC-04528`,
`INC-04258`, `INC-07256` (AIAAIC slug rows), `INC-05180`, `INC-03631`, `INC-05036`
(`aiid_incidents.json`) and `INC-03148` (a GHSA record in `cve_nvd_expanded.json`).

**Hand-curated seed files (user ruling D186).** `source-provided` on the eight
hand-curated files describes the code path, not an upstream authority. Of the 134 rows of
`ingest/cve_incidents.json`, 126 have their CVE id as a record in
`ingest/cve_nvd_expanded.json` (116 created from NVD, 10 from GHSA); of those 126, 68 carry a
different CVSS score and 35 a different severity, reading GHSA's `Moderate` as `Medium`
(38 if it is not). Correction at foreman string-check: the figures first written here,
116/61/31, counted only the NVD-created records and left out the 10 GHSA-created ones. `CVE-2024-31462` is
curated `High` 7.5, NVD `Medium` 6.3; merge keeps the higher, so `INC-04223` ships `High`,
`source-provided`.

## 5. Findings and premises checked

1. **"Every path is already mapped" (plan C1) holds only in part.** The audit's
   `A0_rule_inventory.py` maps 227 keyword/regex rule SITES across 15 scripts. It is not a
   map of assignment paths: it does not list the fallbacks (`_normalise_severity`,
   `raw.get("category") or "real-world"`, the `other` fall-through, the corpus fall-through),
   the merge-time paths (`fill_taxonomy`, `seed_frameworks_from_vector`, `merge_into`,
   overrides, the retained-row ATLAS refresh), or the eight hand-curated input files, which
   have no producing script. The attribution here was built from the code, path by path.
2. **GHSA `Moderate` reached `Medium` through the default branch** (section 1). Fixed as a
   rename with no value change.
3. **Retained rows.** The 9 retained rows cannot be attributed: carried verbatim, inputs gone.
   One example of why a value-based guess would be wrong: `INC-08463` has `severity: Medium`
   with `cvss_score: 9.1`, so its severity is not the CVSS band. They carry no
   `label_method`; `validate.py` exempts exactly `source_status: retained` rows.
4. **"No assisted labels exist" is unverified for the hand-curated files.**
   `merge_and_dedupe.py` step 2's comment says `ingest/*.json` came "from subagents", and
   all eight hand-curated files were first committed on 2026-05-12 or 2026-05-13 (the
   initial-dataset commit and the next two expansion commits); this pass found no record of
   how their labels were authored. If any were model-written, their labels are assisted in
   substance. They are recorded `source-provided` ("as written in the committed file"), which
   is true of the code path and silent about authorship. Not measured; flagged for the user.
5. **A heuristic label's method is not its accuracy.** `rule` covers both the measured-bad
   OECD `rce`/`supply chain` substrings (R37, H3-A1) and sound regexes. C3 and C4 change
   values; `label_method` lets their deltas be read by route.

## 6. Verification recipe

```
# rebuild (the Makefile's merge step) and check
python scripts/parse_existing.py && python scripts/merge_and_dedupe.py
python scripts/validate.py                      # schema + check_label_method
python scripts/check_field_delta.py --base-ref origin/main
python -m pytest tests/test_label_method.py -q  # code paths, fire proof, independent derivation

# per-field counts (section 2), from the committed file
python - <<'PY'
import json, collections
rows = [r for r in json.load(open("data/incidents.json", encoding="utf-8"))["incidents"] if "label_method" in r]
for f in ("severity", "attack_vector", "category", "corpus", "quality_tier"):
    print(f, dict(collections.Counter(r["label_method"][f] for r in rows if f in r["label_method"])))
for f in ("owasp_llm", "owasp_asi", "owasp_dsgai", "nist_ai_rmf", "mitre_atlas", "mitre_atlas_tactics", "maestro_layers"):
    print(f, dict(collections.Counter(m for r in rows for m in r["label_method"].get(f, []))))
PY
```

The per-entity "no other field changed" comparison: for every id in
`git show origin/main:data/incidents.json`, compare every field except `label_method`
(value, presence, key order) with the working tree; expect zero differences and the same id
list in the same order.
