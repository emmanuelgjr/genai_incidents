# D203 - draft update comment for issue #88

**DRAFT, not posted; the user posts.** Dated 2026-12-23. DO NOT REGENERATE: a later pass that overtakes a figure adds a dated note; it does not edit this text. All figures are copied from `docs/audits/D199-issue88-precision-audit-2026-12-20.md` (corrected values, notes of 2026-12-21 and 2026-12-23) and the D202 rulings in `PROGRESS.md`.

Posting notes: (1) post only after PR #160 merges, because decision 2 says the limit is documented in `docs/DATASHEET.md`, which is true only then. (2) Whether and when to close #88 is the user's choice; no ruling set a closure condition, so the comment states none.

---

## Comment text (to post)

**Update on #88: measured correctness of the grandfathered CVE-bridge merges (audit D199), and what we decided**

Audit: `docs/audits/D199-issue88-precision-audit-2026-12-20.md` (audit only; no data was changed).

**Corrected counts.** The earlier comment said "28 distinct CVE/GHSA ids" (INC-01291), "118 distinct CVE/GHSA ids" (INC-01015) and "400+ CVE ids" (INC-00004). The first two mixed CVE and GHSA ids; the third was a CVE-only count and a correct lower bound (the audit measured 708 CVEs on INC-00004 just before the July commit). Counting CVE ids only on today's data, INC-01015 (Flowise) holds 92 CVEs and INC-01291 (LangChain) holds 25. INC-00004 (dexidp/dex) is no longer in the dataset: it was excluded on 2026-07-13 as out of scope (#95). The 18 rows with 10 or more CVEs are all still present with the same CVE sets as the July commit. Between them they hold 594 distinct CVEs.

**How many rows are affected.** 603 rows carry two or more distinct CVE ids (a count: 2 CVEs: 341; 3-4: 172; 5-9: 72; 10-24: 9; 25-99: 8; 100+: 1).

**The 18 largest.** All 18 were re-confirmed on today's data as multi-advisory merges. This rests on per-row aggregates over the per-CVE records (distinct descriptions, products, years, GHSA references); the audit did not read all 594 CVE records, and these 18 were not part of the seeded samples.

**Estimated wrong merges in the rest** (hand-labelled seeded samples, seed 20261220; strict reading, where a same-product vendor bulletin or write-up listing several CVEs counts as one incident, per the ruling below). These are estimates, not counts:

- 3 to 9 CVEs: an estimated 189 of 244 rows (Wilson-sum range 144.5-217.0; sample n=54).
- 2 CVEs: an estimated 313 of 341 rows (range 253-333; sample n=24).
- None of the 78 sampled rows was a single flaw. A separate check for identical per-CVE text found about 1 to 5 of the 603 rows to be same-flaw duplicates by this signal; a duplicate with differently worded text would not be caught (unverified). One such probable pair was seen outside the sample: INC-12145 (CVE-2012-6612 and CVE-2013-6407, both citing SOLR-3895).

These rates come from selected strata and must not be read as the corpus-wide wrong-merge rate.

**Decisions (D202, 2026-12-23).**

1. A same-product bulletin stays one row. Carve-outs: a constituent CVE's own advisory is not a bulletin, and distributor errata and tracker pages count as aggregate pages. Adopting them changes none of the 78 sample verdicts.
2. The measured limit is documented now (the Limitations section of `docs/DATASHEET.md`). A separate, gated task then splits the 18 largest buckets (+575 rows before the AI-relevance filter), with a full field-level delta and a per-id authorization of the split list. Splitting the other 585 is not decided.
3. Each old id keeps the incident it has always named; only freed advisories get new ids. This needs a build change: in the measured trial, 9 of the 18 old ids ended up holding a different incident.
4. Follow-ups queued: fix the `split_applied` flag in `data/issue88_remediation.json` through a sanctioned, gated route; audit the 187 multi-advisory rows outside the 603 and 3 OWASP round-up over-merges; fix two data nits (INC-02805 missing `cve_ids`; the INC-02434/INC-02435 duplicate pair).

**What stays true now.** Since PR #87 the merge rule blocks new weak-key merges across disjoint CVE sets. Until the split lands, treat `cve_ids` on a multi-CVE row as possibly unrelated advisories and key on individual CVE ids.

---

## Factual sentences and sources (for the foreman's string check)

Audit = `docs/audits/D199-issue88-precision-audit-2026-12-20.md`.

| sentence | source |
|---|---|
| earlier comment: "28 distinct CVE/GHSA ids", "118 distinct CVE/GHSA ids", "400+ CVE ids"; 28 for INC-01291, 118 for INC-01015, 400+ for INC-00004 | issue #88 comment text as re-checked by the foreman (`gh issue view 88 --comments`); audit section 4 note (1) with its 2026-12-23 correction |
| 708 CVEs on INC-00004 before the July commit | Audit section 11.7; section 4 note (2) |
| INC-01015 92 CVEs; INC-01291 25 | Audit section 4 table (today n) |
| INC-00004 dexidp/dex excluded 2026-07-13, out-of-scope, #95 | Audit section 4 note (2); section 6 (#95 = commit `99cbcd0d`, 2026-07-12 22:33 -0400, i.e. 2026-07-13 UTC); `data/id_deprecations.json` records INC-00004 `into: null`, `out-of-scope`, dated 2026-07-13 (foreman [R], 2026-12-23) |
| 18 rows present, same CVE sets as July | Audit section 4 |
| 594 distinct CVEs in the 18 | Audit section 5 option (a); section 4 |
| 18 re-confirmed from per-row aggregates, not all 594 records read; not in the seeded samples | Audit section 4 (md:71); section 1 (strata are 3-4, 5-9, 2) |
| 603 rows; bands 341/172/72/9/8/1 | Audit section 0 Population row |
| 189 of 244, 144.5-217.0, n=54 | Audit section 2 correction note (with 2026-12-23 note); 11.2 |
| 313 of 341, 253-333, n=24 | Audit section 3; section 5 option (a) |
| seed 20261220 | Audit section 1 |
| 0 of 78 single flaw | Audit section 0 (0 of 54, 0 of 24) |
| about 1 to 5 of 603 same-flaw by this signal; differently worded duplicate not caught (unverified) | Audit section 3 (md:63) |
| INC-12145, CVE-2012-6612, CVE-2013-6407, SOLR-3895, out of sample | Audit 11.8 |
| not the corpus-wide rate | Audit section 8 |
| D202 decisions 1-4 | PROGRESS.md "USER RULINGS D202" (Q1, Q2, Q3, housekeeping i-iv) |
| carve-outs change 0 of 78 verdicts | Audit 11.5; PROGRESS D202 Q1 |
| +575 rows before AI-relevance filter | Audit section 5 S1 row; PROGRESS D202 Q2 |
| other 585 not decided | PROGRESS D202 Q2 (603 minus 18) |
| 9 of 18 old ids re-pointed in the trial | Audit 11.1 |
| 187 multi-advisory rows outside the 603; 3 round-up rows | Audit 11.3; section 5 S4 |
| split_applied flag, `data/issue88_remediation.json` | Audit section 6 |
| two remaining data nits: INC-02805 missing cve_ids; INC-02434/02435 duplicate pair | PROGRESS D202 housekeeping (iv); foreman-confirmed count of two |
| PR #87 blocks new weak merges across disjoint CVE sets | README "Dedupe keys" paragraph; `gh pr view 87`: "fix: block new weak-key merges across disjoint-CVE incidents (#36)", merged 2026-07-03 (foreman [R], 2026-12-23) |
