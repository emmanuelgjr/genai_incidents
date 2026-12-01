# Carlini loop round 3: H4 (leads L1 GHSA vectors, L2 capec restamp)

> **Dated record, do-not-regenerate** (CLAUDE.md agreement 4). Written 2026-11-30/12-01 (UTC build date 2026-12-01) by hunter H4 on tree `972c1efd` (branch `audit/carlini-2026-12`).
> All mutations ran in scratch clones `scratchpad/h4-*` (guarded in `_h4lib.py`). I did not open, read, grep or print `ingest/common.py` or `docs/INGESTION_CONDUCT.md`, and I did not glob-grep `ingest/*.py`. I did not run `check_stats_drift.py`. python -B throughout, no exec/eval. Network: **24 anonymous GETs** to raw.githubusercontent.com (13 github/advisory-database GHSA JSON, 11 CVEProject/cvelistV5), UA `audit-script`, no `gh`. The fetched bytes are in `repros/H4/upstream/`. A judge should rerun with `--refetch` so it does not re-read my bytes (K3 defect 2).
> Harness: `_h4lib.py` makes a fresh clone and runs `make merge` (parse_existing then merge_and_dedupe). **Fire-proof of the harness:** an unmutated clone rebuild gives **0 changed rows** (`L2.out` S0, `L1b.out` control: 84 = 84, same set).

## Summary

| id | finding | verdict | tier (proposed) | novelty |
|---|---|---|---|---|
| H4-01 (L1) | The "placeholder vector" lead is **refuted**. The GHSA path copies GitHub's own published v3 vector verbatim. 12 of 12 GHSA records that still carry a v3 vector match the ingest vector byte for byte, and the 0.0 is the correct v3.1 base for that vector. Severity disagrees with the **CNA** on 4 of 9 CVE rows (3 under, 1 over), and with GHSA's current label on 1 of 13 (a stale row). | REFUTED as framed; the residue folds into R41 (authority) and I9-05/R57 (staleness) | none standalone | the placeholder claim was K3 A1, now refuted |
| H4-02 (L1, R07 isolation) | R07's 84 vector-without-score rows by cause, measured **causally**: **71** come from `merge_into` taking the vector but not the score, **12** are GHSA zero-impact vectors whose 0.0 is dropped as falsy, and **1** is a vector-only source copy. K3's 44/39/1 split was overlap-based. A "keep 0.0" fix would wrongly give **32** rows a placeholder 0.0. | CONFIRMED (corrects K3 adv. 2) | P2, fold into R07 (fix-scope) | refines R07 |
| H4-03 (L2) | Fields written **after** the restamp (step 6g) change while `updated` and `last_seen` stay put: `capec_ids` (5/5), `purl` (12/12), `source_status` (1/1), plus `source_ids`, `source_count` and `confidence` (1/1, not content fields). The same-clone controls restamp 16/16 and 1/1. A capec-only rebuild also leaves **`generated`** unchanged. | CONFIRMED | P2 | new for capec/purl/source_*/confidence. source_freshness, retained status, description_* and maestro are documented, so not new. `generated` folds into R80/B15 |

---

## H4-01: GHSA "placeholder" CVSS vectors (L1)

**Code path.** `scripts/ingest_cve_nvd_expanded.py` GHSA_QUERY `:627` selects the deprecated GraphQL `cvss { score vectorString }`, never `cvssSeverities` and never a v4 vector. `ghsa_to_record` `:823-825` copies `node.severity` (GHSA's label), `cvss.score` and `cvss.vectorString` unchanged. Nothing is synthesised. The NVD phase runs first, and the GHSA phase only adds ids that NVD did not return (`:1186-1196`). The merge's `normalize_entry` (`merge_and_dedupe.py:1046`) drops a score of 0.0 as falsy and keeps the vector (`:1051`).

**Repro:** `L1_ghsa_placeholder_vector.py` produces `L1.out`.
```
CLAIM H4-L1-census ingest/cve_nvd_expanded.json rows=9263 with_ghsa_id=5950; cvss_score==0: 1432 (of which ghsa_id set: 1432); score==0 AND a vector: 13, all C:N/I:N/A:N: 13; all-None-impact vectors overall: 15 (13 GHSA path)
  control: GHSA-path rows with score>0: 4518, of which all-None-impact vector: 0
CLAIM H4-L1-shipped rows with an all-None-impact vector: 13; with a cvss_score: 0; shipped severities ['High', 'Low', 'Medium']
CLAIM H4-L1-upstream population=13 GHSA-path placeholder rows: shipped severity right=9 under=3 over=1 unknown=0; GETs this run=24
```
- **Counts.** The ingest has **13** GHSA-path rows with score 0.0 and a C:N/I:N/A:N vector (K3 said 12). The other **1,419** score-0.0 GHSA rows have no vector. For those, 0.0 is GitHub's "no CVSS" value, and the falsy drop handles it correctly. **13 shipped rows** carry an all-None-impact vector: 12 from the GHSA path plus INC-13461 (CVE-2026-55611, NVD path, a genuine 0.0). None of the 13 has a score. GHSA-3jp4-mhh4-gcgr merges into INC-08880, which ships the other copy's 2.0 vector.
- **Upstream (all 13, a census rather than a sample).** 12 of the GHSA records carry a `CVSS_V3` vector byte-identical to the ingest vector, with the same `database_specific.severity` as shipped. The 13th, GHSA-4c3c-r6p8-c863 (INC-13706), was **modified upstream on 2026-08-11**: its v3 vector was gone, there was a v4 vector with VI:H, and the label was HIGH. The last real re-pull of this file was `24eec45f` on 2026-07-02, and `cve-enrich.yml` is workflow_dispatch-only.
- **Shipped severity against the CNA (cvelistV5; 9 of 13 rows have a CNA metric):** 5 agree, **3 are under** and **1 is over**:
  - INC-13706: Low vs CNA v4 8.7 HIGH (GHSA itself now says HIGH).
  - INC-08854: Low vs CNA v3.1 7.5 HIGH, C:H. GHSA says LOW with an all-N vector.
  - INC-11317: Low vs CNA 4.3 MEDIUM.
  - INC-09366: Low vs CNA 0.0 NONE (this one is over).
- **Shipped severity against the cited source (GHSA, current):** 12 of 13 agree, and 1 is under (INC-13706, stale).
- **The two non-GHSA controls are genuine 0.0 CNA vectors:** INC-13461 ships Medium (the default; R41) and CVE-2026-27167 does not ship.

**Fire-proof.** If the code stamped a fixed placeholder, the all-N vector would appear independently of the score. It appears on **0 of 4,518** GHSA rows with a score above 0, and on all 13 GHSA rows that have score 0 and a vector. The upstream comparison is the decisive control: a fabricated vector would differ from GitHub's record, and these match on 12 of 12.

**Verdict.** The lead as framed (pipeline-written placeholder vectors) is **REFUTED**. What remains:
- (a) GHSA's and the CNA's assessments disagree, and the pipeline uses GHSA for NVD-missed CVEs. That is a source-authority question, already covered by R41's severity item.
- (b) One row is stale after an upstream revision (I9-05/R57 freshness, plus the manual-only re-pull).
- (c) Reading only the deprecated v3 field loses GHSA v4 vectors. It is measurable on 4 rows (INC-10802/10803/10467, where GHSA has both, and INC-13706), but shipped severity is right on 3 of those 4 because the label comes from `severity`, not from the vector.

None of these is a new consumer-visible defect beyond R41. **No new finding.**

**Novelty** (`N.out`): "deprecated cvss / cvssSeverities" has 0 hits and "GHSA vs CNA" has 0 hits. "all-None/C:N/I:N/A:N" hits only H3-round2:19 and JUDGE-round2:17 and :30 (the lead itself).

## H4-02: R07's 84 vector-without-score rows, isolated by cause

**Repro:** `L1b_vector_without_score_causes.py` produces `L1b.out`. It uses two routes: attribution against every raw input copy, including the scratch `legacy_consolidated.json`, and **causal one-mechanism patches** in real scratch builds.
```
CLAIM H4-L1b-control HEAD vector-without-score rows=84; unpatched scratch rebuild gives 84 (same set: True)
CLAIM H4-L1b-route1 A vector copy has score 0.0 (dropped as falsy): 12; B vector copy has score>0 but is not the merge target (merge_into takes vector, not score): 71; C vector copy carries NO score (source path never parses one): 1
CLAIM H4-L1b-route2-falsy rc=0: of 84 rows, 44 gain a cvss_score (44 of them 0.0), 40 still vector-only; gained rows by route-1 class {'B': 32, 'A': 12}; corpus vector-without-score after patch = 40
CLAIM H4-L1b-route2-merge rc=0: of 84 rows, 71 gain a cvss_score (0 of them 0.0), 13 still vector-only; gained rows by route-1 class {'B': 71}; corpus vector-without-score after patch = 13
```
- **Cause split:** 71 `merge_into` (`:4207` copies `cvss_vector` but has no `cvss_score` rule), 12 GHSA zero-impact vectors with score 0.0 dropped as falsy (`:1046`), and 1 vector-only source copy (cve_nvd_expanded). The two routes agree exactly: the merge patch fixes exactly the 71 B rows, and the 13 that remain are the 12 A rows plus the 1 C row.
- **K3's 44/39/1 is an overlap count, not a cause count.** 32 of the 71 merge-drop rows *also* have a 0.0 copy: the GitHub "no CVSS" placeholder on the scoreless target copy. A "keep 0.0" fix would stamp **32 rows with a false 0.0** next to a real nonzero vector. R07's fix must carry the score with its vector (the merge patch). It must not keep falsy zeros.
- **Fire-proof:** the unpatched control reproduces 84 exactly with the same set. Each patch moves only its own class: B rows never gain a score under the falsy patch except through the false 0.0, and the merge patch gives 0 rows a 0.0.
- **Tier:** P2. It is consumer-visible (a missing score), but it is already ranked as R07, and this is a fix-scope correction to R07. Fold into R07.

## H4-03: fields written after the `updated` restamp (L2)

**Code path** (`scripts/merge_and_dedupe.py`). Step 5 (`:3476-3487`) finalises tier, quality_tier and corpus, then calls `_apply_history` (`:2200-2220`). That function snapshots `_CONTENT_FIELDS` (`:2089-2105`) and sets `updated`. Everything below is written **after** that, in step 6c (`:3564-3620`) and step 6g (`:3729-3804`):

| field | written at | input that moves it | in `_CONTENT_FIELDS` | proven by build | `updated` moved | documented as non-bumping? |
|---|---|---|---|---|---|---|
| `capec_ids` | 6g `:3761` | `mappings/cwe_capec.json` (build_cwe_capec.py, manual) | no | **5/5 rows** | **0/5** | **no** (DATA_DICTIONARY:57 is silent) |
| `purl` | 6g `:3765` | `affected` (content) or the `_ECO_TO_PURL` code map | no | **12/12** (code map) | **0/12** | **no** (:58 silent) |
| `source_count`, `confidence` | 6g `:3742-3743` | `source_ids` (not content), quality_tier, cve_ids, cvss | no | **1/1** (dup source, medium→high) | **0/1** | **no** (:13-14 silent) |
| `source_status` | 6c `:3606`, 6g `:3744` | upstream drops the row (retain-on-drop), which auto-refresh can do | no | **1/1** active→retained | **0/1** | no (:15 silent on `updated`) |
| `status`, `status_reason`, `rejected_cve_ids` on retained rows | 6g `:3745-3750` | cve_rejections snapshot (weekly sweep) or curation | status: **yes** | **1/1** (retracted) | 0/1 | **yes**, DATA_DICTIONARY:17, so not new |
| `source_freshness` | 6g `:3779-3802` | `data/source_freshness.json` | no | 4104/4104 | 0 | **yes**, :16 and VERSIONING, so not new |
| `tier` (retained only) | 6g `:3741` | code only (retained rows are carried verbatim) | yes | not run (no data input) | n/a | n/a |
| `first_seen`, `last_seen` | 6g `:3753-3756` | aliases of added/updated | n/a | n/a | n/a | aliases |

Also outside `_CONTENT_FIELDS`, though written before the restamp: `source_ids`, `maestro_layers` (documented, DATA_DICTIONARY:194), and `description_provenance`/`description_source` (documented, CHANGELOG:428).

**Repro:** `L2_post_restamp_fields.py` produces `L2.out` (real parse+merge in h4-l2-s0/s1/s1b/s2/s3).
```
CLAIM H4-L2-S0 control_rebuild rc=0 rows_changed=0
CLAIM H4-L2-capec rc=0 dropped=CAPEC-580 from CWE-204: capec_ids changed on 5 rows, updated moved on 0, not on 5; last_seen moved on 0
CLAIM H4-L2-capec-control attack_vector changed on 16 rows, updated moved on 16, not on 0
CLAIM H4-L2-capec-generated rc=0 rows_changed=5 fields={'capec_ids': 5} generated 2026-11-29 -> 2026-11-29
CLAIM H4-L2-dup INC-00015 changed=['confidence', 'source_count', 'source_ids'] updated 2026-06-10 -> 2026-06-10 ... confidence: 'medium'->'high'
CLAIM H4-L2-dup-control(+ref) INC-00021 changed=['confidence', 'last_seen', 'references', 'source_count', 'source_ids', 'updated'] updated 2026-11-11 -> 2026-12-01
CLAIM H4-L2-drop->retained INC-00022 changed=['source_status'] updated 2026-06-10 -> 2026-06-10
CLAIM H4-L2-drop+REJECTED INC-00988 changed=['rejected_cve_ids', 'source_status', 'status', 'status_reason'] updated 2026-06-10 -> 2026-06-10
CLAIM H4-L2-freshness source_freshness changed on 4104 rows, updated moved on 0, not on 4104
CLAIM H4-L2-purl rc=0 purl changed on 12 rows (erlang->hex removed from code map), updated moved on 0, not on 12
CLAIM H4-L2-purl-control INC-13445 (CVE-2026-49986) affected edited: changed=['affected', 'last_seen', 'purl', 'updated'] updated 2026-10-06 -> 2026-12-01
```
**Fire-proofs, in the same clone and of the same class:**
- capec (mapping-derived): the cwe→vector mapping control restamps **16/16**.
- dup source: the same dup plus one new reference restamps **1/1**.
- purl: an `affected` edit restamps **1/1**.

`generated` does not move on a capec-only build because `any_change` (`:3816`) counts only `updated == today`. That is a new trigger for R80/B15 (stale `generated`).

**Real-world prevalence** (`L2b_history_census.py` produces `L2b.out`; a different route, the published data across v2.10.0→v2.14.0→HEAD). Non-content changes without an `updated` move:
- `description_provenance`/`description_source`: 2,555 (documented WS4-T12 backfill).
- `source_freshness`: 276 (documented).
- `status_reason`: 63 (documented, R80).
- **capec_ids, purl, confidence, source_* : 0.**

Content-field control on non-retained rows: **0** in every step. So the undocumented part is **latent**. `cwe_capec.json` has not changed since `f72738fa` (2026-06-11), and the next MITRE CAPEC refresh is the trigger. `taxonomy_versions.capec` is null (CHANGELOG:639), so not even a revision bump would signal it.

**Doc promises.**
- README:261 ("only bumped when content actually changes") and :352, plus DATA_DICTIONARY:21 ("last-content-change dates"), describe `updated` as tracking content. A CAPEC or confidence change is a label change to a consumer.
- VERSIONING:502 defines it precisely as `_CONTENT_FIELDS`. That is accurate, but it is not where a JSON/HF consumer reads.
- DATA_DICTIONARY discloses the non-bump for source_freshness (:16), retained status (:17), status_reason (:18) and maestro (:194). It does **not** for capec_ids (:57), purl (:58), confidence/source_count (:13-14) or source_status (:15).
- The CHANGELOG states non-bumps only for specific changes.
- The TAXII README (`export_taxii.py:165-170`) is about STIX `modified`, which is already R61. STIX and MISP export none of these fields (`test_export_modified.py:129` guards STIX). The exposure is `data/incidents.json` and the HF export, which carries every key (D182).

**Tier: P2** (measured docs/labels gap). It is consumer-visible on JSON/HF sync keyed on `updated`/`last_seen`/`generated`, but:
- (i) the code is deliberate and commented ("kept OUT of the content snapshot", `:3730-3735`, `:3768-3770`);
- (ii) the triggers are a manual mapping refresh (capec), a code change (purl), or a new corroborating source with no new reference (confidence/source_count, rare: 0 in history);
- (iii) `source_status` active→retained *is* CI-reachable (an upstream drop in auto-refresh), but it describes emission, not content, and :15 frames it that way.

The fix is either to add the derived fields to the snapshot (the D73 precedent for tier/corpus) or to disclose the non-bump in DATA_DICTIONARY:13-15/:57-58 the way :16 does.

**Novelty** (`N.out`). "capec … updated" hits only R08/01-B1 (truncation, all stamped) and JUDGE-round2:64 (the lead). "purl … updated" has 0 hits. "confidence/source_* … content" has 0 relevant hits (REGISTER:88 is about STIX confidence). "generated stale" hits R80/B15 (the removal-only trigger), so the capec-only trigger folds there. **New:** capec_ids/purl/confidence/source_count/source_ids/source_status not restamped, and undisclosed.

## Limits
- GHSA's pre-2026-08-11 state of GHSA-4c3c cannot be fetched without the API, so the "stale" reading rests on the upstream `modified` date and the last re-pull commit.
- `tier` on retained rows has no data input and was not run.
- The full `make build` (render/validate/lint) and pytest were not run for L2, because the findings are about `updated` semantics, not gate escapes.
