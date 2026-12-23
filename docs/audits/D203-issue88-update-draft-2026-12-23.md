# D203 - draft update comment for issue #88

**DRAFT, not posted; the user posts.** Dated 2026-12-23. DO NOT REGENERATE: a later pass that overtakes a figure adds a dated note; it does not edit this text. All figures are copied from `docs/audits/D199-issue88-precision-audit-2026-12-20.md` (corrected values, notes of 2026-12-21 and 2026-12-23) and the D202 rulings in `PROGRESS.md`.

---

## Comment text (to post)

**Update on #88: measured precision of the grandfathered CVE-bridge merges (audit D199), and what we decided**

Audit: `docs/audits/D199-issue88-precision-audit-2026-12-20.md` (audit only; no data was changed).

**Corrected counts.** The counts in the earlier comment (28, 118, 400+) mixed CVE ids with GHSA ids and predate the July exclusions. On today's data, counting CVE ids only: INC-01015 (Flowise) holds 92 CVEs and INC-01291 (LangChain) holds 25. INC-00004 (708 CVEs, dexidp/dex) is no longer in the dataset: it was excluded on 2026-07-13 as out of scope (#95). The 18 rows with 10 or more CVEs are all still present with the same CVE sets as the July commit, and all 18 hold up as multi-advisory merges. Between them they hold 594 distinct CVEs.

**How many rows are affected.** 603 rows carry two or more distinct CVE ids (2 CVEs: 341; 3-4: 172; 5-9: 72; 10-24: 9; 25-99: 8; 100+: 1).

**Estimated wrong merges, strict reading** (a same-product vendor bulletin or write-up listing several CVEs counts as one incident, per the ruling below). These are estimates from hand-labelled, seeded samples (seed 20261220), not counts:

- 18 rows with 10 or more CVEs: all 18 hold.
- 3 to 9 CVEs: an estimated 189 of 244 rows (Wilson-sum range 144.5-217.0; sample n=54).
- 2 CVEs: an estimated 313 of 341 rows (range 253-333; sample n=24).
- None of the 78 sampled rows was a single flaw. A separate check for identical per-CVE text found at most a few same-flaw duplicates (about 1 to 5 of 603).

These rates come from selected strata and must not be read as the corpus-wide false-merge rate.

**Decisions (D202, 2026-12-23).**

1. A same-product bulletin stays one row. Carve-outs: a constituent CVE's own advisory is not a bulletin, and distributor errata and tracker pages count as aggregate pages. Adopting them changes none of the 78 sample verdicts.
2. The measured limit is documented now (the Limitations section of `docs/DATASHEET.md`). A separate, gated task then splits the 18 largest buckets (+575 rows before the AI-relevance filter), with a full field-level delta and a per-id authorization of the split list. Splitting the other 585 is not decided.
3. Each old id keeps the incident it has always named (the manifest primary CVE); only freed advisories get new ids. This needs a build change: in the measured trial, 9 of the 18 old ids ended up holding a different incident.
4. Follow-ups queued: fix the `split_applied` flag in `data/issue88_remediation.json` through a sanctioned, gated route; audit the 187 multi-advisory rows outside the 603 and 3 OWASP round-up over-merges; fix two data nits.

**What stays true now.** Since PR #87 the merge rule blocks new weak-key merges across disjoint CVE sets. Until the split lands, treat `cve_ids` on a multi-CVE row as possibly unrelated advisories and key on individual CVE ids.

This issue stays open until the split task lands.

---

## Factual sentences and sources (for the foreman's string check)

Audit = `docs/audits/D199-issue88-precision-audit-2026-12-20.md`.

| sentence | source |
|---|---|
| earlier counts 28, 118, 400+ mixed CVE and GHSA ids and predate the exclusions | Audit section 4 note (1); section 9 Q6 |
| INC-01015 92 CVEs; INC-01291 25 | Audit section 4 table (today n) |
| INC-00004: 708 CVEs, dexidp/dex, excluded 2026-07-13, out-of-scope, #95 | Audit section 4 note (2); section 11.7 (708 CVEs); section 6 (#95 is the commit `99cbcd0d`, 2026-07-12) |
| 18 rows present, same CVE sets as July, hold | Audit section 0 and section 4 |
| 594 distinct CVEs in the 18 | Audit section 5 option (a); section 4 ("all 594 CVE records") |
| 603 rows; bands 341/172/72/9/8/1 | Audit section 0 Population row |
| 189 of 244, 144.5-217.0, n=54 | Audit section 2 correction note; 11.2; section 5 option (a) note |
| 313 of 341, 253-333, n=24 | Audit section 3; section 5 option (a) |
| seed 20261220 | Audit section 1 |
| 0 of 78 single flaw | Audit section 0 (0 of 54, 0 of 24) |
| about 1 to 5 of 603 same-flaw by identical-text signal | Audit section 3 population check |
| not the corpus-wide rate | Audit section 8 |
| D202 ruling items 1-4 | PROGRESS.md "USER RULINGS D202" (Q1, Q2, Q3, housekeeping i-iv) |
| carve-outs change 0 of 78 verdicts | Audit 11.5; PROGRESS D202 Q1 |
| +575 rows before AI-relevance filter | Audit section 5 S1 row; PROGRESS D202 Q2 |
| other 585 not decided | PROGRESS D202 Q2 (603 minus 18) |
| 9 of 18 old ids re-pointed in the trial | Audit 11.1 |
| 187 multi-advisory rows outside the 603; 3 round-up rows | Audit 11.3; section 5 S4 |
| split_applied flag, `data/issue88_remediation.json` | Audit section 6 |
| PR #87 blocks new weak merges across disjoint CVE sets | README "Dedupe keys" paragraph ("refuse to fire across two entries with disjoint CVE sets"); the PR number #87 is from the brief and is NOT in the audit: foreman to verify |
| "two data nits" | PROGRESS D202 housekeeping (iv) lists INC-02805 missing cve_ids, INC-02434/02435 duplicate pair, and the md:45 note (now done in D203); the count of two is the foreman's to confirm |
