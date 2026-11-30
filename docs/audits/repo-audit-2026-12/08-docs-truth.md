# Repo audit 2026-12, dimension 8: truth of live documentation

> **Dated record, do not regenerate.** Measured 2026-11-29 on branch
> `audit/repo-2026-12` at `main` 6e071791 (v2.14.0 + board), by the audit-8
> agent. Every verdict below was measured on this tree on that date. When a
> surface is corrected later, add a dated note here naming what changed. Do not
> rewrite these rows to match the new text, and do not re-derive them from a
> newer tree.

## Scope and method

**Surfaces judged as current (live):** `README.md`, `docs/DATASHEET.md`,
`docs/DATA_DICTIONARY.md`, `docs/TAXONOMIES.md`, `docs/ID_POLICY.md` (its §4
and its header; §§1-3, 5, 6 are declared dated records and were not judged),
`docs/VERSIONING.md`, `docs/SOURCE_LICENSES.md`, `NOTICE-DATA`, the site
(`docs/index.html`, `docs/app.js`), `CITATION.cff`, the Hugging Face card
template (`scripts/export_huggingface.py` `CARD`) and `CONTRIBUTING.md`. There is
no `GOVERNANCE.md`. Release paragraphs, CHANGELOG sections and audits were not
judged as current. The exception is the v2.14.0 paragraph, which I checked for
release-tense accuracy.

**Method.** I measured every verdict myself, directly against `data/*.json`,
`ingest/*.json`, the code, the workflows or a build artifact. I did not take any
figure from the board, a release note or another audit. The data scripts ran
under `python -I` and are kept at
`C:/Users/emman/AppData/Local/Temp/claude/e05d0f5ce3dc99fe/5322e17f-1c5b-48a2-a789-90c5ee179498/scratchpad/audit-8/`
(`m1.py`, `m2.py`, `m3.py`, `links.py`). `ingest/common.py` and
`docs/INGESTION_CONDUCT.md` were not opened. Below, "standing" means
`status` not in {`retracted`, `unverified`} (15,999 rows). "All rows" means the
16,040 rows of `data/incidents.json`.

**Verdicts:** **T** true · **F** false · **S** stale (true once, not now, or a
dated figure that has moved) · **U** unverifiable from the repository · **M**
misleading (literally defensible, but a reader would draw a false conclusion).

## Headline findings (false, stale and misleading claims)

1. **`quality_tier` does not measure review, but four surfaces say it does.**
   `reviewed` is assigned by a source-id prefix rule
   (`scripts/merge_and_dedupe.py::_classify_quality_tier`, lines 665-700). It
   covers 11,244 standing rows, among them 4,099 of the 4,104 bulk-crawled OECD
   AIM rows, 1,650 AIID snapshot rows and every NVD-scored CVE. Only 163
   curation overrides set `quality_tier` at all, and only 32 overrides touch any
   label. The surfaces that say otherwise: README:157 ("filter to only
   human/assisted-reviewed entries"), the HF card ("only maintainer-reviewed
   entries"), DATASHEET:36-38 ("human/assisted review (see `quality_tier`)") and
   DATASHEET:92.
2. **OECD AIM rows are `reviewed`, against both the doc and the code's own
   docstring.** DATA_DICTIONARY:11 defines `auto` as bulk-ingested, and the
   `_classify_quality_tier` docstring lists OECD AIM under `auto`. But the prefix
   `"OECD-"` in the curated-source tuple matches `OECD-AIM-*` first, so 4,099 of
   4,104 OECD rows come out `reviewed`. This is a code-vs-doc contradiction and
   should be routed to dimension 2 (labels).
3. **The attack_vector `other` figure is wrong, and so is the explanation.**
   DATASHEET:99-100 says "`other` (~36%) reflects genuinely uncategorized harm
   incidents". Measured: 4,554 of 15,999 standing rows, **28.5%**. Of those
   4,554, 4,239 (93%) are `corpus: security`: 1,209 are CVE-family, 1,280 OECD,
   931 AIID and 871 AIAAIC. They are mostly not harm incidents.
4. **garak and promptfoo each collapse into one row.** README:210-211 says "one
   entry per probe" and "one entry per plugin". Measured: all 41 garak probes are
   a single row (INC-03798, `source_count` 41) and all 174 promptfoo plugins are
   a single row (INC-04106, `source_count` 174). `ingest/garak_probes.json` has
   41 entries and `ingest/promptfoo_plugins.json` has 174. This is also a
   possible over-merge data defect, to route to dimension 1.
5. **`source_count` does not count distinct sources.** DATA_DICTIONARY:14 says
   "Number of distinct upstream sources corroborating the entry". Measured:
   `source_count == len(source_ids)` on 16,040 of 16,040 rows. 719 of the 1,340
   rows with `source_count >= 2` have every id from one family (547 are
   multi-CVE). The "2+ sources" arm of `confidence` (DATA_DICTIONARY:13)
   inherits the same reading.
6. **The site says "Every entry is cross-mapped to four core taxonomies".**
   Measured: 2,697 standing rows lack at least one of the four, and 1,368 carry
   none of them. CITATION.cff and the HF card hedge correctly ("Every
   applicable").
7. **The ID-width decision is shown as pending, but it was decided.** README:394
   says "ID-width decision still pending", and the ID_POLICY.md:3 header still
   reads "STATUS: DRAFT — decision pending (E4)". E4 was decided as D13 on
   2026-07-27 (Option B; PROGRESS.md board row WS3-T5).
8. **README:205 claims "all case studies parsed" from MITRE ATLAS.** The pinned
   `ingest/atlas/ATLAS-2026.10.yaml` has 77 `AML.CS` case studies. The corpus
   carries 57 (CS0001-CS0056); `ingest/atlas_full.json` was last written on
   2026-05-13.
9. **The ShadowLeak example in TAXONOMIES.md (lines 263-271) does not match the
   ShadowLeak row (INC-03210).** The row has `owasp_llm` `[LLM01]` only, not
   LLM01/02/03. It has no `GOVERN-6.1`, no `AML.T0085.002`, and MAESTRO L3, L7
   and L2, not L3, L5 and L6.
10. **The drift gate is narrower than the "invariant 6" framing suggests.**
    `scripts/check_stats_drift.py` scans only 5 surfaces (README, DATASHEET,
    index.html, `_config.yml`, CITATION.cff). Its unmarked-total regex
    (`[0-9]{1,3}(?:,[0-9]{3})+`) catches only comma-grouped numbers of 1,000 and
    up. So every figure under 1,000 (81, 186, 374, 43, nine, 163, 22, "~36%") is
    unchecked, and so are DATA_DICTIONARY, TAXONOMIES, NOTICE-DATA and
    SOURCE_LICENSES. Proof that it misses something: DATA_DICTIONARY:76 carries
    an unmarked, stale `3,767` and the gate reports `clean`.
11. **Stale dated figures still sit in live licence prose.**
    - NOTICE-DATA:478-479 says "3,937 of 4,104 … the other 167"; now it is
      3,935 and 169.
    - SOURCE_LICENSES.md:634 and :651 say "now reaching all 1,517 AIAAIC-citing
      rows"; now it is 1,522.
    - SOURCE_LICENSES.md:145-146 say "3,829/3,829 OECD-AIM-sourced rows"; now it
      is 4,104 of 4,104 (the claim itself still holds).
    - DATA_DICTIONARY:76 says "3,767 rows … from three sources"; now it is 3,958
      rows from four sources (`hackingincidents` 186 is missing).
12. **CITATION.cff's source list is out of step with the other surfaces.** It
    omits the hackingincidents.ai ledger, the only new source in v2.14.0, which
    README:25, DATASHEET:47 and the HF card all list.

## Claims table

Evidence keys: `m1`, `m2`, `m3` and `links` name the scratch scripts above.
"code" means read in place at the cited line.

### README.md

| # | Surface:line | Claim (quoted) | Verdict | Evidence (command → result) | Fix |
|---|---|---|---|---|---|
| 1 | README:25 | headline count `15,999` | T | m1: standing rows = 15,999; stats `incident_count` 15999 | — |
| 2 | README:25 | `29` retracted, `12` unverified | T | m1: status Counter retracted 29, unverified 12 | — |
| 3 | README:25 | `incident_count + retracted_count + unverified_count` = rows in incidents.json and incidents.min.json | T | m1/m2: 15,999+29+12 = 16,040; min rows 16,040 | — |
| 4 | README:25 | `disputed` rows are counted | T | m1: 22 disputed, inside the 15,999 | — |
| 5 | README:25 | `load_incidents()` drops retracted+unverified; `query()`, `by_id()`, `by_cve()` search every row | T | code `src/genai_incidents/__init__.py`:117-140, 262, 307, 318 | — |
| 6 | README:40 | "Most taxonomy and severity labels are assigned by deterministic heuristics, not human review" | T | `data/curation_overrides.json`: 32 of 230 overrides touch attack_vector/severity/owasp/nist/atlas, against 16,040 rows | — |
| 7 | README:48 | `22` CVE-disputed | T | m1 | — |
| 8 | README:49 | `2,089` landmark | T | m1: landmark standing 2,089; `_derive_tier` re-derivation gives 0 mismatches | — |
| 9 | README:50 | coverage `1983–2026` | T | m1: year min/max 1983/2026 | — |
| 10 | README:51 | `6` taxonomies (4 core) | T | consistent with TAXONOMIES:3 | — |
| 11 | README:52 | built `2026-11-29` | T | stats `generated` 2026-11-29 | — |
| 12 | README:56 | landmark = curated, or AIID-catalogued, or AI-harm; feed "mainly the CVE/GHSA/OSV advisory stream plus OECD-sourced rows" | T | m1: tier mismatches 0; feed 13,910 = 7,973 CVE-family + 3,810 OECD + other | — |
| 13 | README:65 | "Charts are regenerated on every build" | T | `render_markdown.py` writes `docs/charts/*.svg`; `docs/charts` is in the validate.yml drift paths | — |
| 14 | README:72 | site filters by year, severity, OWASP, vector, corpus, quality tier | T | `docs/index.html` filter controls present | — |
| 15 | README:90 | `by_cve("CVE-2026-21520")` lists incidents with that CVE | T | m2: INC-01434 | — |
| 16 | README:111-115 | website/STIX/TAXII/MISP "rebuilt when a push to main touches the corpus or an exporter" | T | `.github/workflows/pages.yml` push paths include data/*.json, exporters | — |
| 17 | README:116-117, 130-132 | PyPI and HF publish per release (or manual dispatch) | T | `publish.yml`, `huggingface.yml`: `release: published` + `workflow_dispatch` | — |
| 18 | README:130 | PyPI bundles `incidents.min.json` + `id_deprecations.json` | T | `ls src/genai_incidents/data` → both present | — |
| 19 | README:130 | `data_version`/`fetch_latest()` "planned but not shipped" | T | `grep -rn fetch_latest src/` → none | — |
| 20 | README:144 | v2.14.0 "released 2026-11-30" | T | tag v2.14.0 at 2026-11-29 22:16 -0500 = 2026-11-30 03:16 UTC; stats `last_release.released` 2026-11-30; CITATION `date-released` 2026-11-30 | (optional) say "UTC", because README:52 shows a build date one day earlier |
| 21 | README:144 | "+374 rows (INC-17216 to INC-17589; 186 from … hackingincidents.ai, the rest AIAAIC and AIID…; none removed)" | T | diff of v2.13.0 tag vs tree: added 374, removed 0; range composition HIAI 186, AIID 183, AIAAIC 5 | — |
| 22 | README:144 | "43 rows are demoted to `quality_tier: auto` and nine rows leave the landmark tier" | T | v2.13.0→tree diff: to-auto 43, from-auto 0; left landmark 9, joined 0 | — |
| 23 | README:144 | "163 AIID rows lose attack-vector and framework labels" | U | my independent count (AIID rows losing any label, v2.13.0→tree) is 249, but it mixes in the ATLAS 2026.10 migration (1,811 rows changed `mitre_atlas`), so it is not the same definition | none required; the release notes carry the recipe |
| 24 | README:144 | "the headline counts at the top of this page are the release's" | T | stats `last_release` counts equal the live counts; rows digest equals `last_release.rows_sha256` (`release_label.rows_digest` → 463c1c4a…) | — |
| 25 | README:144 | package licence expression `MIT AND CC-BY-4.0` | T | `pyproject.toml`:10 | — |
| 26 | README:150 | "A full side-by-side positioning comparison is planned but not yet written" | T | no RELATED_WORK file in the tree | — |
| 27 | README:154 | tombstones: merged/withdrawn IDs are never dropped, so any published ID resolves | T | `validate.py`: "all deprecations resolve"; 0 `from` ids are live | — |
| 28 | README:155 | `content_license` is carried in full JSON, HF and STIX (`x_content_license`) | T (JSON/HF), U (STIX not built here) | m1: 3,958 rows; `export_stix.py`:91 `_content_license` | — |
| 29 | README:156 | `source_freshness` published at `data/source_freshness.json` | T | file present; 1,382 rows marked | — |
| 30 | README:157 | `quality_tier` lets you "filter to only human/assisted-reviewed entries" | **F** | `_classify_quality_tier` assigns `reviewed` by source-id prefix (ATLAS-, AIID-, OECD-, CVE-with-CVSS…); 11,244 standing `reviewed`, incl. 4,099 bulk OECD and 1,650 AIID snapshot rows; 163 overrides set qt | "a vetting-level proxy derived from the source (`reviewed` = a maintained catalogue or NVD-scored CVE, not individual human review)" |
| 31 | README:157 | `confidence` is "rule-derived" | T | m1: re-deriving DATA_DICTIONARY:13's rule gives 0 mismatches on 16,040 rows | — |
| 32 | README:166-169 | LLM01–LLM10, ASI01–ASI10 code spaces | T | m1: codes present exactly LLM01–10, ASI01–10 | — |
| 33 | README:170 | MAESTRO "carried on entries whose upstream source already provides a MAESTRO mapping" | T | m2: 95 rows, all from the legacy seed (`INC-*` source ids) | — |
| 34 | README:171 | VERIS is export-only, not a stored field | T | m2: 0 rows with any `veris*` key; `mappings/veris.json` crosswalk of 35 vectors | — |
| 35 | README:196 | headline sources include garak and promptfoo | M | each contributes exactly one row (INC-03798, INC-04106) | say "garak and promptfoo (one aggregate row each)" or fix the merge |
| 36 | README:202 | AIID: "title + structured facts only, no verbatim narrative retained" | T | m2: AIID descriptions are the template "AI Incident Database (AIID) entry #N: <title>. Alleged deployer…"; `ingest_aiid_snapshot.py`:272 marks AIID's description "EPHEMERAL… never persisted" | — |
| 37 | README:203 | OECD description reduced to facts + link with a per-entry OECD attribution | T | m3: 4,104/4,104 OECD-AIM rows carry `OECD (yyyy), AI Incidents and Hazards Monitor` (in `references`); description_source `oecd-aim` 3,935 | — |
| 38 | README:203 | OECD `title`/`summary` are o3-mini generated | U | an upstream fact; nothing in the repo can show it | — |
| 39 | README:205 | MITRE ATLAS: "all case studies parsed from the YAML corpus" | **S** | pinned `ATLAS-2026.10.yaml`: 77 `AML.CS` ids; corpus `ATLAS-AML.CS*` source ids: 57 (to CS0056); `ingest/atlas_full.json` 57 rows, last commit 2026-05-13 | "case studies AML.CS0001–CS0056 (ingested 2026-05-13; later case studies not yet ingested)" |
| 40 | README:207 | hackingincidents.ai: facts + link only, manual re-pin, not in weekly refresh | T | Makefile `ingest-hackingincidents` offline; not in `ingest-all` | — |
| 41 | README:209 | CISA KEV among sources | T (enrichment only) | 19 rows `exploited_in_wild` | — |
| 42 | README:210 | garak: "one entry per LLM vulnerability scanner probe" | **F** | 41 probes, 1 row (INC-03798, `source_count` 41) | correct the text, and route the merge to dim 1 |
| 43 | README:211 | promptfoo: "one entry per red-team plugin/strategy" | **F** | 174 plugins, 1 row (INC-04106, `source_count` 174) | as #42 |
| 44 | README:212 | ModelOriented/CVE-AI "XAI-based AI model validation findings" is a source | U/M | 0 rows reference `ModelOriented`; the only trace is a mention in `scripts/ingest_external.py` | drop it from the source list or show where its rows are |
| 45 | README:219 | one tracked source retired (AIRI, D108, 2026-10-13); rows kept and marked stale | T | registry `airi_navigator` stale; 1,382 rows `source_freshness` | — |
| 46 | README:219 | registry gives "the reviewed, published status of every source this project actively monitors" | M | `data/source_freshness.json` `observed_at` 2026-07-12; AIAAIC/OECD/KEV `ok` as of 2026-07-12; the DATA_DICTIONARY says this staleness is by design, but README does not | add "(as observed `observed_at`; not reconciled weekly yet)" |
| 47 | README:245 | `category` enum shown as "real-world \| research \| red-team \| vulnerability-disclosure \| threat-report \| policy" | M | data uses `research-demonstrated` (40 rows); no `policy` rows | use the DATA_DICTIONARY:33 list |
| 48 | README:248 | severity includes `Info` | T (enum) | 0 rows are `Info`; it is a schema value | — |
| 49 | README:274-294 | repository layout lists data/ and mappings/ files | S | layout omits `data/curation_overrides.json`, `data/last_release.json`, `mappings/owasp_dsgai_2026.json`; `legacy_consolidated.json` is gitignored (build output) | add the missing files; mark legacy_consolidated as a build output |
| 50 | README:311, 346 | `check_stats_drift.py` fails on stats/corpus mismatch, doc-count drift, unmarked hardcoded total, stale version literal (Latest-release, pyproject, .zenodo.json, CITATION.cff, USER_AGENT, INCIDENTS.md, HF card) | T, but narrow | code `check_stats_drift.py`:21-25, 138-240; run → `clean: 5 doc surfaces`. "Unmarked hardcoded total" means only comma-grouped numbers of 1,000 and up on 5 surfaces (`stats_docs_lib.py`:65, :81-87) | state the scope: "on README, DATASHEET, site, `_config.yml`, CITATION; numbers ≥1,000 only" |
| 51 | README:334 | `make build` = parse legacy, merge, render, doc stats, validate, lint-atlas | T | Makefile:6, :11-13 | — |
| 52 | README:350 | dedupe key order CVE > source_id > URL > fuzzy title ±1 year; weak keys refuse disjoint CVE sets | T | `merge_and_dedupe.py`:2227-2249, :2381 | — |
| 53 | README:361 | manual path: "append … to `data/incidents.json` and run `render_markdown.py`" | M | conflicts with the standing rule "never hand-edit data/*.json" (CLAUDE.md) and DATASHEET:58 (curation overrides). A hand-added row survives only as `source_status: retained` | point manual edits at `data/curation_overrides.json` / an `ingest/` drop-in |
| 54 | README:394 | "ID-width decision still pending" | **S** | E4 decided as D13 on 2026-07-27 (PROGRESS.md row WS3-T5, row D13) | "ID width: Option B decided (D13); schema widening scheduled for v3.0" |
| 55 | README:424 | HIAI rows carry `content_license` source `hackingincidents`; "the 81 existing rows that gained ledger references (references only, no row-level marker)" | T | m1: 186/186 HIAI rows marked; 81 non-HIAI rows cite hackingincidents.ai, 0 with a hackingincidents marker (6 carry an unrelated AIAAIC marker) | — |
| 56 | README:426 | five mapping files are `CC-BY-SA-4.0 AND CC-BY-4.0`; DSGAI has 21 codes | T | `.reuse/dep5`:136-171; `owasp_dsgai_2026.json` 21 entries | — |
| 57 | README:428 | no `ingest/` snapshot in wheel/sdist/HF; "the sdist picks up only `ingest/README.md`" | T | built sdist (`python -m build --sdist`): 27 members, only `ingest/README.md` from ingest/ | — |
| 58 | README:429 | AIAAIC-derived rows carry a row-level marker | T | m3: 1,522 rows with any AIAAIC source id, 1,522 marked; 0 aiaaic.org-citing rows unmarked | — |
| 59 | README:431 | AIID: no row-level marker owed, and none emitted | T | m3: AIID union (tag/aiid_id/AIID- id/URL) 1,655 rows, 0 AIID markers | — |

### docs/DATASHEET.md

| # | Surface:line | Claim (quoted) | Verdict | Evidence | Fix |
|---|---|---|---|---|---|
| 60 | DATASHEET:20-31 | 15,999 / 22 / 29 / 12 and the count identity | T | m1 | — |
| 61 | DATASHEET:34 | `corpus` = security vs ai-harm | T | m1: security 15,460, ai-harm 539 | — |
| 62 | DATASHEET:36-38 | labels "assigned by deterministic heuristics and, for a growing subset, human/assisted review (see `quality_tier`)" | **M** | "growing" is true: label-touching overrides went 26 (v2.12.0, v2.13.0) → 32 (tree). But `quality_tier` does not identify those rows: 32 label overrides against 11,244 `reviewed` rows | "…and, for 32 rows, a recorded human/assisted decision in `data/curation_overrides.json` (`quality_tier` does not identify them)" |
| 63 | DATASHEET:38-41 | `reversibility_class`/`discovery_method` are landmark-only, via overrides | T | m1: 13 and 52 rows, all landmark; overrides carry 13 and 52 keys; enforced in `validate.py`:165-204 | — |
| 64 | DATASHEET:45-49 | source list incl. hackingincidents.ai, AIRI retired | T | — | — |
| 65 | DATASHEET:51 | "deduplicated by CVE / canonical URL / fuzzy title" | M | omits the `source_id` key (2nd in order, README:350) | add source_id |
| 66 | DATASHEET:56-57 | `quality_tier` "records vetting level" | M | see #30; it records source class | as #30 |
| 67 | DATASHEET:58-59 | human/assisted decisions in `curation_overrides.json`, survive rebuilds | T | 230 overrides, re-applied each build (merge step 5/6c) | — |
| 68 | DATASHEET:60-61 | "the full build is deterministic and idempotent across calendar days (CI re-derives all outputs and fails on any drift)" | M | validate.yml:96-111 drift-checks committed outputs only; STIX/TAXII/MISP/HF/core.json are not committed and are not drift-checked. Day-idempotence not tested here (dimension 1) | "CI re-derives the committed outputs (data/, INCIDENTS.md, docs/incidents, docs/data, charts, doc stats) and fails on drift" |
| 69 | DATASHEET:68-75 | precision block generated and checked; "No human labels have been recorded yet" | T | `python scripts/wilson_ci.py --check` → "no human labels: measurement pending… match a fresh computation"; validate.py:777 N9 gate | — |
| 70 | DATASHEET:86-88 | "Most taxonomy and severity labels … heuristics, not human review (`auto`-tier: unreviewed …)" | M | the first sentence is true (#6). The parenthesis implies non-`auto` = reviewed, which is false (#30) | delete the parenthesis, or say every tier is heuristically labelled |
| 71 | DATASHEET:92 | "See `quality_tier` for which entries carry human/assisted review" | **F** | as #30/#62 | point to `curation_overrides.json` |
| 72 | DATASHEET:99-100 | "`attack_vector` `other` (~36%) reflects genuinely uncategorized harm incidents" | **F** | m1: 4,554/15,999 = 28.46% standing (4,560/16,040 = 28.4% all); 4,239 of the 4,554 are `corpus: security`; by family OECD 1,280, CVE 1,209, AIID 931, AIAAIC 871, GHSA 107 | "`other` (28.5% of standing rows as of 2026-11-29; mostly security-corpus rows the keyword classifier did not match, incl. ~1,300 CVE/GHSA rows)" and marker-wrap it |
| 73 | DATASHEET:127 | very recent CVEs may lack CVSS | T | m1: 7,443 CVE rows, 6,885 with cvss_score | — |
| 74 | DATASHEET:155-158 | every OECD AIM-sourced row carries the per-entry citation | T | m3: 4,104/4,104 (+368 bridge rows) | — |
| 75 | DATASHEET:166-168 | HIAI marker; 81 reference-only rows | T | as #55 | — |
| 76 | DATASHEET:204-205 | `taxonomy_versions` covers ATLAS, OWASP LLM, ASI, DSGAI, CAPEC, VERIS, MAESTRO, NIST | T | stats.json `taxonomy_versions` keys (8; `capec` null) | — |
| 77 | DATASHEET:211-212 | "a weekly workflow refreshes external sources via PR" | T | `auto-refresh.yml` cron `0 4 * * 0`; PR branch `auto-refresh/data` | — |

### docs/DATA_DICTIONARY.md

| # | Surface:line | Claim (quoted) | Verdict | Evidence | Fix |
|---|---|---|---|---|---|
| 78 | DD:9 | 9 pre-tombstone ids now carry `unrecorded-drop-v2.1.0` | T | `id_deprecations.json` reasons: `unrecorded-drop-v2.1.0` 9 | — |
| 79 | DD:11 | `auto` = "bulk-ingested"; `reviewed` = "maintained catalogue, NVD-scored CVE, hand-picked, or human/assisted review" | **F** (for OECD) | OECD AIM is a bulk crawl (Makefile: "10k+ pages") yet 4,099/4,104 rows are `reviewed`: the `"OECD-"` prefix in the curated tuple (`merge_and_dedupe.py`:686) matches before the `OECD-AIM-` bulk rule (:696). The function's own docstring (:674) lists OECD AIM as `auto` | fix the code (dim 2) or the doc; at minimum state the actual rule |
| 80 | DD:12 | tier rule; "most landmark rows qualify only via `aiid_id`"; "most feed rows are `reviewed`" | T | m1: 0 mismatches; 1,441/2,089 landmark via aiid only; feed 9,452/13,910 reviewed | — |
| 81 | DD:13 | confidence rule incl. disputed lowering | T | m1: 0 mismatches; 0 disputed rows `high` | — |
| 82 | DD:14 | `source_count`: "Number of distinct upstream sources corroborating the entry" | **F** | m1: `source_count == len(source_ids)` on 16,040/16,040; 719 of 1,340 rows with count ≥2 come from one id family; INC-04106 = 174 from promptfoo alone | "number of upstream record ids (`len(source_ids)`), not distinct sources" |
| 83 | DD:16 | AIRI is the only stale source; its rows keep `review_by: 2027-01-07` | T | m1: 1,382 rows, sources `(airi_navigator,)`, review_by 2027-01-07 | — |
| 84 | DD:17 | retracted/unverified excluded from site/feeds; disputed stay | T | `gen_docs_core_data.py`:54, :102; exporters filter (`export_stix.py`:334, `export_misp.py`:352, `export_huggingface.py`:258) | — |
| 85 | DD:17 | slim file carries `status` and no `confidence` | T | m2: min keys have no `confidence`; status present on 63 rows | — |
| 86 | DD:18 | `status_reason` present exactly when `status`; codes paired | T | m1: 0 mismatches; (retracted, cve-rejected) 29, (disputed, cve-disputed) 22, (unverified, no-confirmed-source) 12 | — |
| 87 | DD:18 | slim omits `status_reason`, carries `rejected_cve_ids` | T | m2: 0 / 35 | — |
| 88 | DD:19 | on a retracted entry `rejected_cve_ids` equals `cve_ids` | T | m1: 0 violations | — |
| 89 | DD:22 | `first_seen`/`last_seen` alias `added`/`updated` | T | m2: 16,040/16,040 equal | — |
| 90 | DD:27-32 | title ≥5, description ≥20, year 1980–2030 | T | m1: 0 violations each | — |
| 91 | DD:49 | `mitre_atlas_tactics` derived from techniques | T (presence) | m2: 0 rows with techniques but no tactics | — |
| 92 | DD:58 | purl: only official purl types | T | m2 types: composer, npm, maven, pypi, golang, nuget, cargo, gem, hex, swift, pub | — |
| 93 | DD:63-64 | `exploited_in_wild` only when true; never without a CVE; `kev_date_added` only alongside it | T | m1: 19 true, 0 false-valued, 0 without CVE, 0 orphan kev dates | — |
| 94 | DD:71 | "on any entry carrying [`eu-ai-act-*` tags] their as-of date is that entry's `source_freshness.as_of`" | F (1 row) | m2: 1,383 rows carry an `eu-ai-act*` tag, 1,382 carry `source_freshness`; INC-02549 (legacy seed `INC-071`, tag `eu-ai-act`) has none | "AIRI-derived (one legacy-seed row, INC-02549, carries a hand-set `eu-ai-act` tag)" |
| 95 | DD:76 | `content_license` "Present on 3,767 rows as measured 2026-10-12, from three sources: `cve` 2,171, `aiaaic` 1,517, `avid` 79" | **S** | m1: 3,958 rows, four sources: cve 2,171, aiaaic 1,522, hackingincidents 186, avid 79 | update the dated figure and add the fourth source; it is unmarked and DATA_DICTIONARY is not a drift-gated surface (#50) |
| 96 | DD:76 | slim carries the marker only on marked rows, never `null` | T | m2: 3,958 present, 0 null | — |
| 97 | DD:126 | registry tracks four sources | T | `data/source_freshness.json` sources: aiaaic_sheet, airi_navigator, cisa_kev, oecd_aim | — |
| 98 | DD:120, 154-157 | weekly registry reconciliation "planned, not yet implemented" | T | no reconciliation step in `.github/workflows/*.yml` (`grep -i reconcil`) | — |
| 99 | DD:212 | site CSV export does not carry `tier` yet | T | `docs/app.js`:865-883 `CSV_COLUMNS` has no `tier` | — |
| 100 | DD:254 | `retired_source_ids` "feeds the coverage check" | M | `validate.py` output: "[deprecation-coverage] 2 checked, 1063 unverifiable": the check can fire on 2 of 1,065 records | add "covers only records written after WS4-T15 (2 today)" |

### docs/TAXONOMIES.md

| # | Surface:line | Claim (quoted) | Verdict | Evidence | Fix |
|---|---|---|---|---|---|
| 101 | TAX:3 | six taxonomies (4 core + MAESTRO + VERIS), DSGAI carried but not counted | T | — | — |
| 102 | TAX:132 | ATLAS pinned at v2026.10 | T | stats `taxonomy_versions.atlas` 2026.10; `ingest/atlas/ATLAS-2026.10.yaml` | — |
| 103 | TAX:114-128 | "Key LLM-era techniques used heavily in this dataset" | M | m2 row counts: T0070 20, T0054 75, T0018 102; the most-used techniques are T0010 8,361, T0050 6,871, T0048.003 2,758, T0115.001 2,571 and T0012 2,412, and the table omits all but T0010 | rename to "Key LLM-era techniques", or list by measured use |
| 104 | TAX:128 | `AML.T0057`/`AML.T0056` retired in 2026.10 | T | m2: 0 rows carry either | — |
| 105 | TAX:140 | MAESTRO "Used by the legacy `incidents.json` source and preserved on those entries" | T | m2: 95/95 rows legacy-sourced | — |
| 106 | TAX:154 | MAESTRO roles `origin`, `impact`, `blind-spot`, `control`, `amplifier`, `propagation` | T (vocabulary) | data uses origin 95, impact 67, blind-spot 60, propagation 53 | — |
| 107 | TAX:168-198 | DSGAI: 75 rows, 162 assignments, 69 standing, 6 unverified, per-code table | T | m2: exact match on all 21 codes | — |
| 108 | TAX:218, 245 | landmark-only rule enforced in `validate.py` | T | `validate.py`:165-204; m1 all labelled rows landmark | — |
| 109 | TAX:255 | VERIS leaves `algorithmic-bias`, `adversarial-input`, `other` unmapped | T (incomplete) | `veris.json`: those 3 plus `ransomware` absent | add `ransomware` |
| 110 | TAX:263-271 | ShadowLeak mapping table | **F** vs data | m2 INC-03210: `owasp_llm` [LLM01]; `nist` GOVERN-3.2, MANAGE-2.3, MAP-2.1, MAP-3.5, MEASURE-2.7, MEASURE-2.8 (no GOVERN-6.1); ATLAS has no AML.T0085.002; MAESTRO L3 origin, L7 propagation, L2 impact | label it "illustrative mapping (not the stored row)" or copy the stored row |

### docs/ID_POLICY.md, docs/VERSIONING.md

| # | Surface:line | Claim (quoted) | Verdict | Evidence | Fix |
|---|---|---|---|---|---|
| 111 | ID_POLICY:3 | "STATUS: DRAFT — decision pending (E4)" | **S** | D13 decided E4 on 2026-07-27 | add a dated update to the header: "E4 decided (D13, Option B)", and keep the original |
| 112 | ID_POLICY §4 r.1 | allocator never issues a retired number | T | m1: id range INC-00001..INC-17589; 0 deprecation `from` ids are live | — |
| 113 | ID_POLICY §4 r.3 | "the surviving entry keeps the lower-numbered ID" | T with 1 exception | `id_deprecations.json`: 288 of 289 `merged` records point to a lower id; INC-07738 → INC-14757 (D28 47-split) does not | note the D28 exception |
| 114 | ID_POLICY §4 r.3 | "every ID published in any release tag has a live entry or a record; 0 unrecorded" | T (as gated) | `validate.py`: "all deprecations resolve" | — |
| 115 | VERSIONING:62-92 | `+main` label rule: plain version iff rows equal last release | T | `release_label.rows_digest(rows)` = stats `last_release.rows_sha256`; version and `version_label` are plain `2.14.0` | — |

### NOTICE-DATA, docs/SOURCE_LICENSES.md

| # | Surface:line | Claim (quoted) | Verdict | Evidence | Fix |
|---|---|---|---|---|---|
| 116 | NOTICE:389-395 | "0 of 1,585 [AIID rows carry a marker] (re-measured 2026-10-13)" | S (figure), T (claim) | m3: 0 of 1,655 today | update the dated count or leave it explicitly dated |
| 117 | NOTICE:398-399 | 63 hand-curated AIID rows in `ingest/aiid_incidents.json`; 1,457 AIRI rows using AIID's source-id convention | T | m3: 63 `AIID-` rows (+48 EXT-) in that file; AIRI ingest 1,457 rows, `source_id` `AIID-<n>` | — |
| 118 | NOTICE:472-474 | per-entry OECD attribution reaches every OECD-AIM row plus bridge rows | T | m3: 4,104/4,104 + 368 | — |
| 119 | NOTICE:478-480 | title "still ships the same LLM-generated text verbatim on 3,937 of 4,104 … the other 167" | **S** | m3: titles equal to the ingest title 3,935 of 4,104; 169 differ (D119 moved two) | 3,935 / 169, with a re-measure date |
| 120 | NOTICE:126-128 | GHSA advisory description truncated to 1,500 characters | U (code not re-read here, dimension 3) | — | — |
| 121 | SOURCE_LICENSES:634, 651 | marker "now reaching all 1,517 AIAAIC-citing rows" | **S** | m3: 1,522 AIAAIC-citing rows, 1,522 marked | 1,522 (or drop the figure and point to the recount) |
| 122 | SOURCE_LICENSES:53 | 1,422 sheet-derived marked rows + 95 hand-curated = 1,517 | S | m3: `description_source == "aiaaic"` 1,427; marked 1,522; the gap is still 95 | update both figures |
| 123 | SOURCE_LICENSES:145-146 | citation "on every one of the 3,829/3,829 OECD-AIM-sourced rows, plus 368" | S (figure), T (claim) | m3: 4,104/4,104 + 368 | update the figure |
| 124 | SOURCE_LICENSES:248 | hackingincidents: "186 new rows (`quality_tier: auto`, `corpus: security`…)" | T | m1: HIAI 186, all auto, all security, all feed | — |

### Site, CITATION.cff, HF card, CONTRIBUTING.md

| # | Surface:line | Claim (quoted) | Verdict | Evidence | Fix |
|---|---|---|---|---|---|
| 125 | index.html:86-91 | "Every entry is cross-mapped to four core taxonomies" | **F** | m-inline: standing rows empty `owasp_llm` 1,910, `owasp_asi` 2,410, `nist_ai_rmf` 1,383, `mitre_atlas` 1,571; all four present on 13,302/15,999; none on 1,368 | "Entries are mapped, where applicable, to…" (match CITATION/HF) |
| 126 | index.html:85 | "Curated index" | M | `quality_tier` curated 109 rows; auto 4,646 (29%) | "Consolidated index" (the README:25 wording) |
| 127 | index.html:94-95 | "every entry carries a source reference" | T | m1: 0 rows with empty `references` | — |
| 128 | index.html:79, 92 | `data/SHA256SUMS`, `NOTICE-DATA` links | T (deploy-time) | absent from `docs/` in git, written into `_site` by `pages.yml`:45-110 | — |
| 129 | index.html:113 | "15,999 incidents (of which 22 CVE-disputed…)" | T | marker-rendered, matches stats | — |
| 130 | app.js:42-55 | LLM/ASI code names | T | consistent with TAXONOMIES:28-79 (abbreviated) | — |
| 131 | CITATION:36 | "Every applicable entry is mapped to four core taxonomies" | T (hedged) | — | — |
| 132 | CITATION:41-43 | "Aggregated from AIID, OECD AIM, AIAAIC, MITRE ATLAS, AVID, MIT FutureTech AI Risk Navigator, NVD/GHSA/OSV, garak, promptfoo…" | **S** | omits hackingincidents.ai (186 rows, the v2.14.0 source; listed in README:25, DATASHEET:47, HF card); names AIRI without "retired"; garak/promptfoo one row each | add hackingincidents.ai; "(retired 2026-10-13)" for AIRI |
| 133 | CITATION:51-52 | version 2.14.0, date-released 2026-11-30 | T | stats `last_release` | — |
| 134 | HF CARD | "vulnerability disclosures (the largest category)" | T | category `vulnerability-disclosure` 8,006 of 15,999 standing | — |
| 135 | HF CARD | "# only maintainer-reviewed entries: `quality_tier in ("reviewed","curated")`" | **F** | as #30: 11,353 rows, overwhelmingly prefix-assigned | "# entries from a maintained catalogue or NVD-scored (not individually reviewed)" |
| 136 | HF CARD | "the full corpus (which is mostly CVE/advisory bulk)" | T (marginal) | standing rows with any CVE/GHSA/OSV/PYSEC id: 8,002/15,999 = 50.02% | "about half" is safer |
| 137 | HF CARD | DSGAI "populated on well under 1% of rows" | T | 75/16,040 = 0.47% | — |
| 138 | HF CARD | "`auto`-tier rows are bulk-ingested without individual review — filter on `quality_tier` for higher-confidence subsets" | M | implies the other tiers were individually reviewed; OECD bulk rows are `reviewed` (#79) | as #30 |
| 139 | HF CARD | retracted/unverified omitted from this export | T | `export_huggingface.py`:258 | — |
| 140 | CONTRIBUTING:34 | "Use `Critical` only for CVSS ≥9.0 or evidence of in-the-wild exploitation…" | M (as a description of the corpus) | Critical standing 2,717: CVSS ≥9 938, CVSS <9 76, no CVSS 1,703 (OECD 885, AIID 391), `exploited_in_wild` 10. Severity semantics are documented nowhere else | state that ingested severities follow source heuristics and the merge takes the highest; keep the rule for contributors only |
| 141 | CONTRIBUTING:21 | "Edit `data/incidents.json` directly" | M | as #53 | as #53 |

## Cross-surface consistency (e)

| Fact | Statements | Verdict |
|---|---|---|
| What `quality_tier: reviewed` means | DD:11 "maintained catalogue, NVD-scored CVE, hand-picked, or human/assisted review"; README:157 "human/assisted-reviewed"; HF "maintainer-reviewed"; DATASHEET:92 "carry human/assisted review"; the code's docstring lists OECD AIM as `auto` while the code makes it `reviewed` | inconsistent across five places; only DD:11 is close to the code, and even it is wrong for OECD |
| Taxonomy coverage | site "Every entry"; CITATION and HF "Every applicable" | site is the outlier (#125) |
| Source list | README:25/196, DATASHEET:45-49, HF and CITATION:41-43 | CITATION lacks hackingincidents.ai (#132) |
| ID-width decision | README:394 and ID_POLICY:3 say pending; PROGRESS.md D13 says decided | both live surfaces are stale |
| Feed composition | README:56 "mainly CVE … plus OECD"; HF "mostly CVE/advisory bulk" (whole corpus) | consistent (50.0%) |
| `content_license` population | DD:76 three sources/3,767; README:424/DATASHEET:166 add `hackingincidents` | DD:76 stale |
| Build date vs release date | README:52 "built 2026-11-29"; README:144 and CITATION "2026-11-30" | both true (local vs UTC day); reads as a contradiction (#20) |

## Dead links (g)

`links.py` checked **205** relative links, repo `blob/main` URLs and in-page
anchors on the 14 surfaces (the live set plus INCLUSION.md and CORRECTIONS.md).
**0 dead.** It reported 7 hits, none of them a real dead link:
- 3 in VERSIONING.md:34-49 are illustrative examples inside prose (`<path>`,
  `#verification`, `mappings/x.json`).
- 4 in `docs/index.html` (`data/incidents.core.json`, `data/SHA256SUMS`,
  `NOTICE-DATA` ×2) are written into the served site by `pages.yml` at deploy
  time.

External URLs were not fetched.

## Summary

**By verdict (141 claims in the main tables):**

| Verdict | Count |
|---|---|
| True (T, incl. "T, narrow", "T (marginal)" and the T/U row #28) | 100 |
| False (F) | 11 |
| Stale (S, incl. the two "S (figure), T (claim)" rows) | 11 |
| Misleading (M, incl. the "U/M" row #44) | 16 |
| Unverifiable (U) | 3 |

False: #30, 42, 43, 71, 72, 79, 82, 94, 110, 125, 135. Stale: #39, 49, 54, 95,
111, 116, 119, 121, 122, 123, 132. Misleading: #35, 44, 46, 47, 53, 62, 65, 66, 68,
70, 100, 103, 126, 138, 140, 141. Unverifiable: #23, 38, 120.

**By surface:**

| Surface | Checked | F | S | M | U |
|---|---|---|---|---|---|
| README.md | 59 | 3 | 3 | 5 | 2 |
| DATASHEET.md | 18 | 2 | 0 | 5 | 0 |
| DATA_DICTIONARY.md | 23 | 3 | 1 | 1 | 0 |
| TAXONOMIES.md | 10 | 1 | 0 | 1 | 0 |
| ID_POLICY.md / VERSIONING.md | 5 | 0 | 1 | 0 | 0 |
| NOTICE-DATA / SOURCE_LICENSES.md | 9 | 0 | 5 | 0 | 1 |
| Site (index.html, app.js) | 6 | 1 | 0 | 1 | 0 |
| CITATION.cff | 3 | 0 | 1 | 0 | 0 |
| HF card | 6 | 1 | 0 | 1 | 0 |
| CONTRIBUTING.md | 2 | 0 | 0 | 2 | 0 |

(Row #44 is counted once, as M. Rows #116 and #123, "S (figure), T (claim)", are
counted as S.)

**Answers to the brief's priority questions:**

- **(a) Numbers outside stats markers.**
  - Wrong: "~36%" (28.5%), DD:76 "3,767 / three sources", NOTICE "3,937/167",
    SOURCE_LICENSES "1,517", "1,422" and "3,829".
  - Correct: 81, 186, 374, 43, nine, 22 and the DSGAI table.
  - The gate checks none of them, because of its scope (#50).
- **(b) "Deterministic heuristics, not human review"** (README:40,
  DATASHEET:86) is true. DATASHEET:36-37's "growing subset, human/assisted
  review" is true in substance: 32 label overrides, up from 26. But its pointer
  is false: `quality_tier` measures source class, not review.
- **(c) Other label semantics.**
  - `other` is 28.5%, not ~36%, and mostly security rows.
  - Confidence semantics match the code exactly, but the "2+ sources" arm counts
    ids, not sources (#82).
  - Severity semantics are documented nowhere except CONTRIBUTING's contributor
    rule, which the corpus does not follow (#140).
- **(d) Pipeline checks.** The drift gate is real but scoped to 5 surfaces and
  numbers of 1,000 and up. "CI re-derives all outputs" overstates (#68). The
  deprecation-coverage check can fire on 2 of 1,065 records (#100).
- **(f) Release tense.** The v2.14.0 paragraph's 374, 186, 43 and nine are all
  re-derived as true. The 163 could not be reproduced by an independent
  definition (U).
