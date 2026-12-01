# Carlini loop round 2: H1 (build/ingest variant analysis)

> **Dated record, do-not-regenerate** (CLAUDE.md agreement 4). Written 2026-11-30 by hunter H1, on tree `d803ee9b` (branch `audit/carlini-2026-12`). The data and scripts are unchanged from `33302858`.
> Every mutation ran in a scratch clone under `scratchpad/h1-*`. The repo's data was never edited. I never opened, grepped or printed `ingest/common.py` or `docs/INGESTION_CONDUCT.md`. No live upstream fetch was made. Every Python run used `-B`. `check_stats_drift.py` was not run.
> **Repros:** `repros/H1/`. `_h1lib.py` holds the shared harness: a fresh clone, then the `make build` sequence (parse_existing, merge, render_markdown, render_docs_stats, validate, lint_atlas_ids), then a per-row, per-field delta against HEAD's `data/incidents.json`. Outputs are in `repros/H1/*.out`.
> **Harness fire-proof:** `C_control.out` and `D_control.out` re-serialise every touched input with identical content and give **0 changed rows**, with every step rc 0. The deltas below are therefore not produced by the harness or by the rebuild itself. (The base clone also rebuilt byte-identically before any mutation.)
> **Novelty:** `N_novelty.py` → `N.out` greps REGISTER.md, 01-09, JUDGE-round1.md and V1-V6-round1.md. Its fire term (R79d's "1-row KEV") hits, so the grep can find things.

## Summary

| id | finding | tier (proposed) | novelty |
|---|---|---|---|
| H1-C1 | A well-formed but short `ingest/*.attach.json` strips the D161 reference attachments from **80 rows**. All 6 build steps return rc 0. | P1 | new |
| H1-C2 | A short or absent `mappings/cwe_attack_vector.json` reverts **1,084** (short) or **1,142** (absent) rows to `attack_vector: other`. All steps rc 0. | P1 | new (B1 names the loader only for parse errors) |
| H1-C3 | A short or absent `ingest/cve_rejections.json` un-marks **29 retracted and 22 disputed** rows (57 rows changed). validate reads the same snapshot (form b), and when the file is absent it skips the snapshot checks entirely. | P1 | new trigger; adjacent to R16c |
| H1-C4 | A well-formed short `cwe_capec.json`, or one whose `cwe_to_capec` key is renamed, strips `capec_ids` from **6,805 rows** with every step rc 0. R08's truncated file at least made validate rc 1. | P1, fold into R08 | fix-scope extension of R08 |
| H1-C5 | A well-formed short `curation_overrides.json` regresses **228 rows**, all steps rc 0. | P1, fold into R08 | fix-scope extension of R08 |
| H1-D1 | `cisa_kev.json` with `vulnerabilities` renamed (valid JSON) drops all **19** KEV flags. The side-file loader returns [] and validate never checks KEV. | P1, fold into R79d | new trigger for R79d |
| H1-B1 | `merge_into` alphabetises `mitigations`. **40 of the 100 author-traceable lists ship alphabetised; all 40 are multi-source.** Every single-source list (57) keeps the author's order. | P3 | new |
| H1-B2 | Tag order depends on the merge path: **1,754** single-source rows ship unsorted tags, against **0** multi-source rows. | P3 | new |
| H1-E1 | The 6 U+FFFD in `cve_nvd_expanded.json` are in **one row** (GHSA-vvjh-f6p9-5vcf). They have been there since CI first wrote that row, and they **do not ship**: 0 U+FFFD in data/incidents.json. | P3 | resolves J6 advisory |
| H1-E2 | **113 mojibake fields in 53 shipped rows.** 111 are OECD reference titles (UTF-8 read as cp1252, plus 12 GBK read as Latin-1). The other 2 are INC-12565's **title and description** ("OpenVINOâ„¢"). All 113 are byte-identical in the committed ingest files, and no build step detects them. | P2 | new |

No variant was found for class (a). Five inputs in class (c)/(d) turned out to be guarded; they are listed so nobody re-hunts them.

---

## (a) N02 variants: lossy key normalisation. **No variant with effect found.**

Repro `A_key_lossiness.py` → `A.out`. It uses the real `normalize_url`, `normalize_entry` and `title_key` over all **22,964** rows of every `ingest/*.json`.

| key / function | lossy how (mechanism, by code read) | measured on the corpus | fire-proof (input that must trigger) | verdict |
|---|---|---|---|---|
| `normalize_url` (:431) | Lowercases the **path**, so case-distinct paths collapse to one key. | 82,499 keys. **7** collapse only through path case: github.com 5, nvd.nist.gov 1, aiaaic.org 1. All are the same resource in different case (GitHub owner/repo, an NVD CVE id, an AIAAIC slug). None is on a case-sensitive host such as youtu.be or bit.ly. | `youtu.be/AbCdEf` vs `youtu.be/abcdef` → flagged (a1=True) | latent only, 0 harmful instances |
| `normalize_entry` ref filter `url.startswith("http")` (:936) | Drops refs whose scheme is uppercase or has leading whitespace. A row whose only ref is dropped is itself dropped (returns None). | **0** refs | `HTTPS://…` and `" https://…"` → flagged; a 1-ref row with `HTTPS://` → `normalize_entry` returns None (a2_row_dropped=True) | latent only |
| CVE regex `^CVE-\d{4}-\d{4,9}$` (:977) | Case-sensitive, no strip: a `cve-…` id or one with trailing space is silently dropped, so it never becomes a key. | **0** values | `cve-2024-12345`, `"CVE-2024-12345 "` → flagged | latent only |
| source_id keys (:983-997) | No case or whitespace folding. | **0** with whitespace; **0** case-variant groups across sources | n/a (count over all ids) | clean |
| `title_key` beyond N02's empty key | Non-ASCII stripping can make non-empty keys collide. | 17 non-empty key groups whose titles differ only in non-ASCII characters. **0** of them pair records with disjoint source_id/CVE keys within ±1 year where the CVE guard is vacuous. All 17 are the same AIID id across aiid_full and airi_navigator (curly vs straight quotes, U+2011 vs U+2010), or the CVE-templated titles R18 already covers. | Cyrillic+ChatGPT vs Chinese+ChatGPT → same key (a5=True) | no new variant; N02 stays scoped to the empty key |
| ingester slugs | `slugify` in ingest_cve_nvd_expanded.py:310 is used only for cache **filenames**. All `source_id`s are built from upstream ids, not from slugified text. | n/a | n/a | no key built from a lossy slug |
| date window `abs(year - year) <= 1` (:2381) | `year` comes from raw `year`, while `merge_into` sets `year` from `date`, so the two could disagree. | **0** shipped rows with `year != date[:4]` | n/a | clean |

Novelty: none of these is reported as a finding, so there is nothing to check.

## (b) N03 variants: different normalisation on the merged and single-source paths

Repro `B_merge_path_order.py` → `B.out`. Author order is taken from `data/legacy_consolidated.json`, regenerated by `parse_existing.py` in scratch clone `h1-b`. Legacy is the only source that carries `mitigations`: 0 ingest rows have them.

| id | mechanism | evidence | fire-proof / control | novelty | tier |
|---|---|---|---|---|---|
| H1-B1 | `normalize_entry` keeps `mitigations` in source order (:1072). `merge_into` (:4200-4205) sets it to `sorted(set(target + src))`. A curated, author-ordered list is therefore **alphabetised whenever the row absorbs any other source**, even one that contributes no mitigations. | 106 shipped rows carry `mitigations`; 100 trace to a legacy author list. **alphabetised & multi-source: 40** (e.g. INC-04027, INC-04208, INC-03967). author-order & single-source: 57. author-order & multi: 3 (lists that were already alphabetical). other change & multi: 6 (union with another list, then sorted). **0 single-source rows are alphabetised.** Unit (B3): the real `merge_into` on INC-04853 with a dummy 1-reference source → `order_kept_after_merge_with_empty_source=False`. | Real `normalize_entry` on the same row with no merge → `order_kept_by_normalize_entry=True`. The single-source side of the cross-tab (57/57 kept) is the population control. | B7 (01:40) lists mitigations only as "Unioned". No hit for reorder, sort or alphabetise (`N.out`). | P3. It is consumer-visible but changes order only, not content. Raise it if mitigation order is meant to rank them. |
| H1-B2 | The same split for `tags`. `normalize_entry` uses `list(raw tags)` (:1026); `merge_into` sorts them. | tags unsorted: **single 1,754 / multi 0**. Sorted: single 12,946, multi 1,340. 0 rows carry duplicate tags. Unit: `tags_kept_after_merge=False`. | `tags_kept_by_normalize_entry=True` | No hit (`N.out`). | P3 |

Fields checked with **no** merge-path divergence: `cve_ids`, `cwe_ids`, `nist_ai_rmf`, `mitre_atlas`, `mitre_atlas_tactics` and `owasp_dsgai` are sorted on both paths (0 unsorted on either side). `year`/`date` are consistent (0 mismatches). `references_remove` uses an exact match where dedupe uses `normalize_url`, but **0 of 31** removed URLs survive under a normalised variant. A dangling one aborts the build, so this fails closed. Fields that `merge_into` omits altogether (maestro_layers, affected, corpus, cvss_score, content_license and others) are already B7/R07.

## (c) R79d variants: lookup inputs with no floor, demonstrated by real builds

Repro `C_lookup_no_floor.py <mode>` → `C_<mode>.out`. Each mode cuts one input to **1 row** and leaves its envelope well-formed, then runs a fresh clone through the full `make build` sequence.

| input (loader) | 1-row result | build rcs (parse merge render docs validate lint) | floor / guard | finding |
|---|---|---|---|---|
| `ingest/wave13_hackingincidents.attach.json` (`_load_reference_attachments`, :2406) | **80 rows** lose `references` (110 of 111 attachments gone). | 0 0 0 0 0 0 | None. The loader aborts only on a **malformed** file or a dangling target; nothing compares the count with the committed set. The ingester guards only "0 new rows" (ingest_hackingincidents.py:749). | **H1-C1, P1, new.** N.out: no hit on attach shrink. |
| `mappings/cwe_attack_vector.json` (`load_cwe_vector_map`, :1289) | **1,084 rows** go to `attack_vector: other` (4,560 → 5,616). | 0 0 0 0 0 0 | None | **H1-C2, P1, new.** B1 cites :1289-1300 only as "no try at all", i.e. the parse-error path. |
| `ingest/cve_rejections.json` (`_load_cve_rejections` / `_load_cve_disputes`, :1326/:1358) | **57 rows** change: retracted 29 → 0, plus 22 disputed rows lose `status`/`status_reason` and their confidence lowering (status 51, rejected_cve_ids 35, confidence 22). | 0 0 0 0 0 0 | None. validate's `check_status` takes its `rejected` set **from the same file** (validate.py:1000-1006), so it agrees with the shortened snapshot (form b). | **H1-C3, P1.** No hit for short or absent (`N.out`). Adjacent to R16c (a per-CVE 404 un-retracts); this is the snapshot-level trigger at the merge. |
| `mappings/cwe_capec.json` (`_load_cwe_capec`, :101) | **6,805 rows** lose `capec_ids` (6,814 → 9). | 0 0 0 0 0 0 | None. The R08 figure (6,805) is the same, but R08's truncated file gave validate rc 1, while the well-formed short file passes everything. | **H1-C4, P1, fold into R08.** R08's proposed fix (raise on JSONDecodeError) does not cover this trigger. |
| `data/curation_overrides.json` (`_load_curation_overrides`, :1939) | **228 rows** change (quality_tier 161, confidence 149, discovery_method 52, references 44, severity 25 …). | 0 0 0 0 0 0 | None | **H1-C5, P1, fold into R08** (R08 measured 229 with truncation; the fix scope is the same). |
| `mappings/mitre_atlas.json` (import-time tactic map) | 14,459 rows lose `mitre_atlas_tactics`. | 0 0 0 0 0 **1** | `lint_atlas_ids` fires: stale tactic, plus pin integrity against the committed snapshot. | guarded |
| `mappings/atlas_id_translations.json` | 4,113 rows keep deprecated ids (`mitre_atlas` 4,113, tactics 1,748). | 0 0 0 0 0 **1** | `lint_atlas_ids` fires: deprecated in pin (e.g. AML.T0056 ×733). | guarded |
| `data/source_freshness.json` | 1,382 rows lose `source_freshness`. | 0 0 0 0 **1** 0 | validate's registry provenance check against `ingest/_state/source_health.json` fires. | guarded |
| `data/issue88_remediation.json` | merge rc **1** | 0 1 | Guarded only incidentally. Lifting the suppression re-forms buckets, and the **WS4-T19 split guard** aborts ("would silently split 2 previously-single PUBLISHED id(s)"). This is not an issue88 guard: a short file whose re-formed buckets did not split a published id would pass. | guarded (incidental); no claim |
| `ingest/cisa_kev.json` | (J6 already measured this: 18 of 19 flags dropped) | | | R79d, not rerun |

Fire-proof for every row: `C_control.out` re-serialises all 9 inputs unchanged and gives `changed_rows=0`, with every rc 0.

## (d) Fail-open on unreadable, absent or wrong-envelope input, beyond R08

Inventory (code read of every `except`, `.exists()` and `return {}/[]/set()` in merge_and_dedupe.py and validate.py):

| site | trigger | covered by | status |
|---|---|---|---|
| curation :1939, freshness :1957, issue88 :67, cwe_capec :101, atlas maps :229/:242 | JSONDecodeError → {} | 01 B1 / R08 | known |
| prev_state :2022 (next_id=1), prev_incidents :1980, deprecated_ids :1992, prev_deprec :3838 | JSONDecodeError | 01 B2 / R06 / J1 advisory | known |
| cisa_kev :1312, cve_rejections :1326/:1358 | JSONDecodeError | 01:64: `load_source` parses side files first and aborts | unreachable (fail-closed) |
| `_aiid_snapshot_titles` :3120 | unreadable aiid_full.json → {} | `load_source` aborts first (the same file is in the ingest glob) | unreachable |
| `_disputed_emission_enabled` :1344 | unreadable schema → False | validate crashes on the same schema | unreachable |
| ruled appends :1839, refresh approvals :2728, split authorization :2553, D114 marker :3092, attachments :2406 | unreadable | raise, or treat as "nothing authorised" | fail-closed |
| validate.py :28 `except Exception: is_out_of_scope_malware = None` | import failure | the next line re-imports the same module with no guard (:40) | unreachable |
| **validate.py :1000-1002 and merge :1331** | **cve_rejections.json ABSENT** | none | **H1-C3 (absent form)** |
| **merge :1296** | **cwe_attack_vector.json ABSENT** | none | **H1-C2 (absent form)** |
| **merge :1323, :1954, :109** (`raw.get("vulnerabilities"/"overrides"/"cwe_to_capec", {})`) | **valid JSON, row key renamed** | none (`load_source` returns [] for side files; R08's fix is JSONDecodeError-only). Not `states` (:1337/:1369): validate.py:1003 indexes `["states"]` and would KeyError, so that one is fail-closed. | **H1-D1 (KEV), H1-C4 (capec)**; curation key rename not run |

Repro `D_fail_open_absent.py <mode>` → `D_<mode>.out`:

| mode | result | rcs (parse merge render docs validate lint) |
|---|---|---|
| control | 0 rows | 0 0 0 0 0 0 |
| rej_absent | **57 rows**, retracted 29 → 0 | 0 0 0 0 0 0 |
| cwevec_absent | **1,142 rows** to `other` (4,560 → 5,702) | 0 0 0 0 0 0 |
| capec_keydrift | **6,805 rows** lose `capec_ids` | 0 0 0 0 0 0 |
| kev_keydrift | **19 rows** lose `exploited_in_wild` and `kev_date_added` (19 → 0) | 0 0 0 0 0 0 |
| capec_absent | 6,805 rows lose capec, but **render rc 1 and validate rc 1** (FileNotFoundError) | 0 0 1 0 1 0, guarded downstream |

The J1 advisory (unparseable incidents.json → next_id=1) is already assigned to R06. I found no further unreadable-input path in merge or validate that is reachable and not already covered.

## (e) U+FFFD and mojibake

Repro `E_fffd_mojibake.py` → `E.out`. The detector is a round trip, not a character list. A run of U+0080-U+00FF or cp1252-special characters is re-encoded; if the bytes decode as strict UTF-8 to different text, it is UTF-8-as-cp1252. If a run of 4 or more Latin-1 characters decodes as strict GBK containing CJK, it is GBK-as-Latin-1.
**Fire-proof:** 7 correctly encoded controls (German, French, Spanish, Chinese, Portuguese, curly quotes) → **0** flagged. Their 5 mojibake twins → **5** flagged.

| id | evidence | novelty | tier |
|---|---|---|---|
| H1-E1 | `ingest/*.json` U+FFFD census: **only `cve_nvd_expanded.json`, 6**, all in **one row**, GHSA-vvjh-f6p9-5vcf `.description` (`"…single IP address ��� corporate NAT…"`, two runs of 3). In data the row is folded into **INC-09284** (via CVE-2026-3690), whose description comes from another record. The U+FFFD text **does not ship**: data/incidents.json has **0** U+FFFD fields. History: a binary-safe walk of every commit to the file shows 6 U+FFFD from the row's first appearance (917c6ba6, 2026-06-09, written by github-actions in CI), with no change since. The fetch path decodes `gh api` stdout with `encoding="utf-8", errors="replace"` (ingest_cve_nvd_expanded.py:671; also at 917c6ba6:579). A valid UTF-8 character cannot become 3 U+FFFD under that decode, so the upstream text already carried them or the bytes were not UTF-8. **Which one cannot be decided offline** (no live fetch; the local `_cache/ghsa` is empty). Either way, `errors="replace"` makes the two indistinguishable, which is R79e's point. | Resolves the J6 advisory. Not R79e itself, which names aiaaic/aiid. | P3: no consumer effect today |
| H1-E2 | **113 mojibake fields in 53 shipped rows** (101 UTF-8-as-cp1252, 12 GBK-as-Latin-1). By field: `references[].title` 111, `title` 1, `description` 1. **Origin: all 113 strings are byte-identical in committed ingest files**: `oecd_aim_full_incidents.json` 111, `cve_nvd_expanded.json` 2. Examples: INC-02671 "schrÃ¤nkt", INC-14701 "dâ€™utiliser", INC-14817 "GrÃ¼ne", and Chinese headlines in INC-06274/06605/06524 rendered as `ä¸­æ¶ˆå…`. The 2 non-reference fields are **INC-12565's title and description**, "OpenVINOâ„¢ Toolkit" (™ as cp1252). The OECD ingester decodes pages as UTF-8 (ingest_oecd_aim.py:693), so the mojibake is in the payload as fetched. Whether upstream serves it that way is not verifiable offline. No build or validate step detects mojibake: B7's FIXED check counts only U+FFFD. | No hit for mojibake, latin-1, cp1252, gbk or INC-12565 in any register or round-1 file (`N.out`). V2 N01 (non-ASCII IRIs) is unrelated. | P2: measured wrong display text on 53 rows. Under a literal reading of "consumer-visible wrong data", INC-12565's title would make it P0, as in ruling RU-01. |

## Limits

- (c)/(d) triggers are hand mutations. The reachable routes are a hand edit or bad commit of a mapping or curation file, an ingest code change that renames an envelope key, or a ledger update that re-derives fewer attachments. None was emulated through CI. The tier P1 rests on "silent-failure path that could ship wrong data" and on every gate staying green, not on a demonstrated CI route. J6's narrowing of R79d applies here too: a truncated file is not a trigger, because each of these files fails parse somewhere.
- No full pytest run was made on the mutated clones. "All gates rc 0" means the six `make build` steps only. Tests reading these files may notice: R08's note says 4 curation tests pass on a halved file.
- E1's origin and E2's upstream status are UNVERIFIABLE offline.
