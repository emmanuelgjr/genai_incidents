# D199 - issue #88 precision audit of the grandfathered CVE-bridge merges

**Status: RECORD, dated 2026-12-20. DO NOT REGENERATE.** A later pass that overtakes a figure adds a dated update naming which half changed (working agreement 4); it does not edit this text. Machine-readable twin: `docs/audits/D199-issue88-precision-audit-2026-12-20.json` (per-row evidence for all 78 sampled rows). Sampler: `docs/audits/D199-issue88-sampler.py` (read-only, `python -I`).

> **Corrections 2026-12-21 (gate-d199 bounce #1).** Original text below is preserved as written. Each affected passage carries a dated correction note; section 11 (Update 2026-12-21) holds the new measurements, each re-run by the author. Superseded: the INC-14614 label (REVIEW SPLIT 41/54 becomes 42/54, extrapolation 183 becomes 189); "INC-10279 bridges 11 advisories" (10); "44 rows carry GHSA-only ids" (41 after alias removal); the "second normal rebuild is a fixed point" wording (true only with the curation refusal bypassed); option (c)'s blocker list (omitted old-ID continuity); the WS4-T19 delivery date.
>
> **Correction 2026-12-23, gate-d199 bounce #2 (applied by the foreman under user ruling D201).** The 2026-12-21 banner's claim that each affected passage carries a note was not yet true; the four passages it missed (option (a), option (c), section 7, Q7) now carry notes, the notes after Q7 name their question, and 11.1, 11.5 and 11.6 carry follow-up notes. Original text is preserved.

**Scope: AUDIT ONLY.** No `data/*.json` was edited, no committed output was rebuilt, the manifest's decisions are untouched. The un-grandfathering builds ran in a throwaway clone outside the repo. Measured at `7958fb38` (= main). Owner: pipeline-engineer (WS4). This document decides nothing; the questions are at the end.

## 0. Headline

| | finding |
|---|---|
| Population | 16,074 rows, 603 multi-CVE rows (re-derived with `python -I -X utf8 scripts/audit_cve_bridge.py`: bands 2=341, 3-4=172, 5-9=72, 10-24=9, 25-99=8, 100+=1; LIKELY_SPLIT 18, REVIEW 244, LIKELY_KEEP 341) |
| REVIEW band (3-9), n=54 seeded | **0 of 54 are one flaw.** 41 are SPLIT (distinct advisories joined only by a weak key), 12 are BULLETIN (distinct flaws, one same-product bulletin or write-up in every record), 1 AMBIGUOUS |
| LIKELY_KEEP band (2), n=24 seeded | **0 of 24 are one flaw.** 22 SPLIT, 2 BULLETIN. The "frequently a single advisory" assumption is not supported by this sample |
| LIKELY_SPLIT 18 | 18 of 18 hold on today's data; CVE sets are identical to the July commit (`99cbcd0d`) |
| Un-grandfathering, measured | 18 rows: 16,074 to 16,649 (+575), **0 unrelated rows move**. All 603: to 17,755 (+1,681), **0 unrelated rows move**. A second normal rebuild is a fixed point in both. July's 13011 to 13574 to 14812 cascade was **not reproduced** |
| `split_applied: true` | Set in the same commit that says "NOT EXECUTED", read by nothing, and false as a statement: no split from this manifest has been applied |

The two interpretive terms matter and are the user's call (Q1): whether a same-product BULLETIN counts as "one advisory, many CVEs".

> **Correction 2026-12-21, gate-d199 bounce #1:** Row 'REVIEW band': read 42 SPLIT / 11 BULLETIN / 1 AMBIGUOUS (INC-14614 is SPLIT under this record's own definition; section 11.2). Row 'Un-grandfathering': the fixed-point claim holds only with the curation refusal bypassed (11.4), and the measured un-grandfathering moves old ids onto different incidents (9 of 18 in S1, 19 of 603 in S3; 11.1), which the original option (c) text omitted.

## 1. Method, and what it cannot show

- Seed 20261220. `random.Random(seed).sample` over the sorted INC ids of each stratum: 3-4 (N=172) n=30, 5-9 (N=72) n=24, 2 (N=341) n=24. 78 rows. The ids are in the JSON `sample`.
- Evidence per row: the row, plus the per-CVE source record for each CVE id from the committed ingest files (`cve_nvd_expanded`, `wave12_cvelistv5`, `cve_incidents`, `wave12_avid`): title, affected product, date, description, reference URLs. Then which reference URLs are shared by every per-CVE record (the key that bridged them). All 78 rows had a per-CVE record for every CVE (across all 603 rows only INC-00739 lacks one); no network call was made.
- Verdicts, assigned by hand, not by the band label:
  - **SPLIT**: at least two CVEs are distinct flaws with their own advisory records, and only a weak key joins them (release tag, commit, tracker page, aggregate or index page, multi-product bulletin, or nothing shared by all).
  - **BULLETIN**: distinct flaws, but one same-product vendor bulletin or research write-up appears in every per-CVE record. Counts as SPLIT under the repo's own #36 principle and as KEEP under the literal "one advisory, many CVEs". The page content was not fetched (invariant 5), so BULLETIN rests on URL kind and is partly unverified.
  - **AMBIGUOUS**: the repo cannot separate the readings (INC-12336).
  - **KEEP_SAME_FLAW**: one flaw, duplicate CVE assignments. None in the sample.
- Limits, all real: one reviewer, no second-party re-derivation (red-reviewer should re-hand-call a subset); the per-CVE records are the same ingest files the rows were built from, not an upstream NVD/GHSA re-fetch; n of 24-30 per stratum gives wide intervals; no finite-population correction (conservative). About 31 of 78 sampled rows carry my "not GenAI" note; I only noted it where obvious, so that is a floor, and this is not a scope audit.

## 2. REVIEW band (3-9 CVEs)

| stratum | N | n | SPLIT | BULLETIN | AMBIG | SPLIT rate (Wilson 95%) | Clopper-Pearson 95% | est. SPLIT rows (Wilson range) |
|---|---|---|---|---|---|---|---|---|
| 3-4 | 172 | 30 | 22 | 7 | 1 | 73.3% (55.6-85.8) | 54.1-87.7 | 126 (96-148) |
| 5-9 | 72 | 24 | 19 | 5 | 0 | 79.2% (59.5-90.8) | 57.9-92.9 | 57 (43-65) |
| both | 244 | 54 | 41 | 12 | 1 | - | - | **183 (138-213)** |

Extrapolation method: stratum rate times stratum N, summed; the range sums the per-stratum Wilson bounds, so it is wider than a pooled interval. If BULLETIN is counted as wrong too, the rate is 54 of 54 (Wilson lower bound 88.7% for 3-4 and 86.2% for 5-9), i.e. an estimated 215-244 of the 244 rows carry more than one flaw.

> **Correction 2026-12-21, gate-d199 bounce #1:** INC-14614 was labelled BULLETIN although this record's own `same_product` field for it is N (Mulesoft Anypoint Code Builder plus Agentforce Vibes); under the BULLETIN definition (same product) it is SPLIT. Corrected: 3-4 stratum 23 SPLIT / 6 BULLETIN / 1 AMBIGUOUS (SPLIT 76.7%, Wilson 59.1-88.2, Clopper-Pearson 57.7-90.1, est. 132 rows, Wilson range 102-152); 5-9 unchanged; REVIEW total 42 of 54 SPLIT, est. **189** (range 145-217). *(Correction 2026-12-23, D203: the lower bound is 144.46, i.e. 144.5-217.0 at this document's precision; "145" was a rounding slip, gate-d199 advisory.)* The lenient reading (54 of 54, est. 215-244) is unchanged. The BULLETIN row list loses INC-14614. A mechanical check of every sampled row against `same_product` found 1 mismatch (INC-14614) and 0 after correction (11.2).

What the 12 BULLETIN rows look like: vendor bulletins (Adobe APSB23-50, APSB20-02; Plone hotfix 20121106; Jenkins core 2014-02; Crafter advisory page; Salesforce article) and research write-ups (SGLang "three RCEs", RANsacked, HiddenLayer ClearML, amossys TeamPass, oss-security Plone). INC-02737 (PyTorch, one reporter gist) is the weakest call and is flagged unverified. Rows: INC-09724, INC-12020, INC-12160, INC-12174, INC-12259, INC-12302, INC-14614 (3-4); INC-02150, INC-02737, INC-11217, INC-11393, INC-12058 (5-9).

The clearest SPLITs are the multi-plugin Jenkins bulletins: one Jenkins advisory lists many plugins, and the row is about one plugin (INC-12029, INC-12086, INC-12091, INC-12115, INC-12326, INC-12473, INC-12507). Others: INC-05096 (SAP BusinessObjects, SAP 3D Visual Enterprise and the SAP Cloud SDK for AI, 2019-2023) and INC-02134 (five different MCP servers).

**n_cve undercounts the bridge.** 44 of the 603 rows also carry GHSA-only ids in `source_ids` that `audit_cve_bridge.py` does not count (INC-01015 carries 24, INC-10279 carries 9 on top of 2 CVEs). INC-10279 is a "2-CVE LIKELY_KEEP" row that actually bridges 11 advisories.

> **Correction 2026-12-21, gate-d199 bounce #1:** After resolving GHSA ids that are the advisory of one of the row's own CVEs, 41 of the 603 rows (not 44) carry a GHSA that is not an alias of their own CVEs, and INC-10279 bridges **10** advisories (2 CVEs plus 8 foreign GHSA), not 11: GHSA-3GF5-CXQ9-W223 is CVE-2025-71340's own advisory (11.3).

**Residual bridging after the 2026-09 split.** INC-14612, INC-14910 and INC-14616 are successors of the WS4-T21 split of INC-01897 and are still multi-CVE rows. INC-14612 (5 CVEs: 3 SQL injections, 2 missing-authorization flaws) is in the sample and is a SPLIT.

## 3. LIKELY_KEEP band (2 CVEs): the assumption, tested

n=24: 22 SPLIT (92%, Wilson 74-98%, Clopper-Pearson 73-99%), 2 BULLETIN (INC-12172 Jetspeed, INC-12288 baserCMS), 0 KEEP_SAME_FLAW, 0 AMBIGUOUS. Estimated SPLIT rows 313 of 341 (Wilson range 253-333). Two of the 22 are incomplete-fix chains, which are related but have separate advisories: INC-01489 (n8n, CVE-2026-44791 bypasses the patch for CVE-2026-42232) and INC-08813 (PraisonAI, CVE-2026-41497 is an incomplete fix for CVE-2026-34935).

Population-wide check for the one signal that could mark a true duplicate (all per-CVE descriptions identical): 10 of the 603 rows qualify. By hand: 1 is the same flaw (INC-11713 FeehiCMS: identical text and the same upstream issue `liufee/cms/issues/45`), 4 are unverifiable templated text (INC-01186, INC-08210, INC-02894 Microsoft Copilot; INC-02763 WP Messiah), 5 are distinct (INC-11326, INC-11331, INC-11537, INC-11974, INC-11983; INC-11983 CoreNLP has identical text but separate bounties and commits, a false positive of the rule). So same-flaw duplicates are at most a few rows (about 1 to 5 of 603 by this signal); a duplicate with differently worded text would not be caught (unverified).

Against the audit script's own labels: LIKELY_SPLIT agrees 18 of 18. LIKELY_KEEP disagrees on its premise in 24 of 24 sampled rows (22 SPLIT plus 2 BULLETIN, none the same flaw). REVIEW carries no verdict to compare.

> **Correction 2026-12-21, gate-d199 bounce #1:** INC-01489's bridge class was recorded as "none" but GHSA-hqr4-h3xv-9m3r is shared by both records (it is one constituent's own advisory). The SPLIT verdict stands. INC-05268's evidence said "different TensorFlow ops": both CVEs are in `SparseCountSparseOutput` (integer overflow with allocation crash vs heap overflow); two distinct flaws in one op, SPLIT stands. 5 rows carry a bridge class although no URL is shared by every record (transitive chains): INC-00835, INC-01883, INC-07542, INC-08697, INC-01277 (11.6).

## 4. LIKELY_SPLIT 18: re-confirmation on today's data

All 18 present, none gained or lost a CVE since the July commit `99cbcd0d` (the CVE sets were compared, not just the counts). `today >=10 CVEs and not in manifest`: none. The manifest's 19th split id, INC-01897, was retired by WS4-T21 (D28) into 8 rows. My confirmation rests on per-row aggregates over the per-CVE records (distinct descriptions, affected products, years, GHSA references); I did not read all 594 CVE records individually.

| id | product | manifest n | today n | distinct descriptions | distinct affected | CVE years | GHSA refs | review | tier manifest to today |
|---|---|---|---|---|---|---|---|---|---|
| INC-04260 | TensorFlow | 137 | 137 | 136 | 1 | 21-23 | 143 | R | feed to feed |
| INC-01015 | Flowise | 92 | 92 | 92 | 8 | 24-26 | 95 | | landmark to feed |
| INC-08766 | OpenClaw | 46 | 46 | 46 | 1 | 26 | 61 | | feed to feed |
| INC-01602 | OpenClaw | 33 | 33 | 33 | 2 | 26 | 34 | | feed to feed |
| INC-08911 | OpenClaw | 31 | 31 | 31 | 1 | 26 | 43 | | feed to feed |
| INC-02984 | Open WebUI | 29 | 29 | 29 | 5 | 24-26 | 31 | | feed to feed |
| INC-02864 | Mattermost Agents | 26 | 26 | 26 | 16 | 16-26 | 24 | R | feed to feed |
| INC-01291 | LangChain | 25 | 25 | 25 | 13 | 23,24,26 | 24 | | landmark to feed |
| INC-06701 | TensorFlow | 25 | 25 | 25 | 2 | 20 | 25 | R | feed to feed |
| INC-01348 | LlamaIndex | 22 | 22 | 22 | 9 | 24,25 | 20 | | feed to feed |
| INC-01166 | HF Transformers | 21 | 21 | 21 | 8 | 23-26 | 21 | | feed to feed |
| INC-14052 | OpenClaw | 20 | 20 | 20 | 1 | 26 | 21 | | feed to feed |
| INC-13533 | Microsoft Copilot | 19 | 19 | 14 | 10 | 25,26 | 0 | | feed to feed |
| INC-01604 | OpenClaw | 17 | 17 | 17 | 1 | 26 | 20 | | feed to feed |
| INC-09028 | OpenClaw | 17 | 17 | 17 | 1 | 26 | 24 | | feed to feed |
| INC-01668 | PraisonAI | 14 | 14 | 14 | 5 | 26 | 16 | | feed to feed |
| INC-08888 | MetaGPT | 10 | 10 | 10 | 2 | 26 | 8 | | feed to feed |
| INC-09553 | Label Studio | 10 | 10 | 10 | 1 | 23-26 | 10 | R | feed to feed |

Notes. (1) The issue comment's counts were taken on 2026-07-03 and counted CVE and GHSA ids together: INC-01291 28, INC-01015 118, INC-00004 400+. Today's CVE counts are 25 and 92; why they differ is not established (hypothesis: the comment counted GHSA ids too, as it says; unverified). *(Correction 2026-12-23, D203 / gate-d203 advisory A8: the issue comment says "28 distinct CVE/GHSA ids" and "118 distinct CVE/GHSA ids" but "400+ CVE ids". So 28 and 118 mixed CVE and GHSA ids, while 400+ was a CVE-only count and a correct lower bound: section 11.7 measured 708 CVEs on INC-00004 at the parent of `99cbcd0d`.)* (2) INC-00004 is not a remaining LIKELY_SPLIT row: it is one of the 25 `exclude` decisions (708 CVEs, dexidp/dex), removed on 2026-07-13 with an `out-of-scope` deprecation (`into: null`), as is INC-02443 (Juju). None of the 25 excluded ids is in today's tree. (3) INC-01015 and INC-01291 are tier `landmark` in the manifest and `feed` today; the tier moved after July, and I did not trace why. (4) INC-13533 has 14 distinct descriptions for 19 CVEs (templated Microsoft text) and no GHSA references; it is still at least 14 distinct flaws.

## 5. Sizing the options

### What the throwaway clone measured

Control first: in a clone of this branch, `parse_existing.py` then `merge_and_dedupe.py` reproduced the committed `data/incidents.json` **byte-for-byte** (`cmp`), so the rebuild is deterministic and a diff means the scenario moved something. Each scenario then changed only the prior-id map the dedupe step uses (the grandfather clause, `_same_prior`); ID continuity still uses the real map. Per-row comparison by id, not aggregates.

| scenario | rows after | delta | unrelated rows compared | unrelated absent / changed | second normal rebuild |
|---|---|---|---|---|---|
| S1: un-grandfather the 18 LIKELY_SPLIT | 16,649 | +575 (18 rows become 593) | 16,056 | 0 / 0 | 16,649, 0 changed (fixed point) |
| S3: un-grandfather all 603 multi-CVE rows | 17,755 | +1,681 (603 rows become 2,284) | 15,471 | 0 / 0 | 17,755, 0 changed (fixed point) |
| S4: no prior map at all (control for the comparator) | 17,770 | +1,696 | 15,471 | 0 / **3** | not run |

- **The July cascade (13011 to 13574 to 14812) did not reproduce** on today's tree for the CVE-bridge rows. Why it cascaded in July is unverified; the manifest does not record the procedure. WS4-T10 to T21 (split-guard, ID minting) and D117 (aggregate-URL refusal) all post-date it, which is a hypothesis, not a finding.
- The comparator fires: S4 moves 3 unrelated rows (INC-00924 EchoLeak, INC-03233 Storm-2139, INC-02646 GPT-4.1 tool-poisoning; sources 11 to 6, 3 to 1, 12 to 3) which are OWASP-GenAI round-up rows bridged by an aggregate URL. They sit outside the #88 population (0 or 1 CVE) and are a separate over-merge class (15 further rows would be minted).
- Bands under S3 (rows, then rows after, net new): 2: 341 to 679 (+338); 3-4: 172 to 567 (+395); 5-9: 72 to 445 (+373); 10-24: 9 to 150 (+141); 25-99: 8 to 306 (+298); 100+: 1 to 137 (+136). Five curated rows plus INC-01769 keep their named CVE set (INC-00739, INC-00813, INC-02546, INC-00627, INC-01666; INC-01769 keeps 3 of 5): the legacy hand-curated sources hold them together.
- IDs: S1 mints INC-17624..INC-18198, S3 INC-17624..INC-19304 (high-water is INC-17623 today). The dedupe run wrote **no** deprecation records (`id_deprecations.json` stayed at 1,084 entries).
- The real build **refuses** these runs, which I bypassed in the clone only: (i) the WS4-T19 split-guard (18 splits in S1, 596 in S3; it needs an authorized list and a decision marker); (ii) the curation `references_remove` refusal, hit by CVE-2023-29374 and CVE-2024-12704 (S1) plus CVE-2025-5255 and CVE-2024-24426 (S3), because the override names a URL that stays on the primary row and is missing from the freed constituent. (S3: the guard counted 596 splits and my CVE-key count says 597 of the 603 move; the difference of 1 is unreconciled.)
- Not measured: the AI-relevance re-gate the manifest asks for. The +575 and +1,681 new rows include constituents that are not GenAI (about 40% of sampled rows have a non-GenAI primary product by my flags, a floor), so the net useful row count will be lower than the figures above. I did not run the predicate.

> **Correction 2026-12-21, gate-d199 bounce #1:** The statement in this section's table that a second normal rebuild is a "fixed point" was measured with the curation refusal still bypassed. With the unpatched `merge_and_dedupe.py` on the S1 output the build exits rc=1 at the `CVE-2023-29374` references_remove refusal and writes nothing (11.4).

### The options

- **(a) Leave everything grandfathered; document a known precision limit.** Zero data change. The limit to state: the 18 LIKELY_SPLIT rows hold 594 distinct CVEs; by the sample, an estimated 183 of 244 REVIEW rows (range 138-213) and 313 of 341 two-CVE rows (range 253-333) are SPLIT in the strict reading (BULLETIN rows count as KEEP). Estimates, not counts. *(Correction 2026-12-23, gate-d199 bounce #2 (applied by the foreman under user ruling D201): with INC-14614 relabelled SPLIT, the REVIEW figure is about 189 of 244, Wilson-sum range 144.5-217.0 (11.2); the 2-CVE figure, 313 of 341 (253-333), is unchanged.)*
- **(b) Trim to primary** for some buckets: keep the primary row, shed the other CVE records, mint no rows. For the manifest's four `review: true` rows still in the tree (INC-04260, INC-06701, INC-02864, INC-09553) that sheds 194 CVE records; the two TensorFlow rows alone shed 160; trimming all 18 sheds 576. Caveat, unverified: shedding needs a suppress or tombstone path for CVE records, and invariant 3 forbids deletion. The existing `exclude_suppress_source_ids` mechanism drops source records before dedupe and writes an `into: null` deprecation, which is a deletion in all but name.
- **(c) Un-grandfather and mint IDs** (rebuild, mint, deprecate). Measured above: +575 rows for the 18, +1,681 for all 603, 0 unrelated rows move, fixed point on the second pass. Blocked until: the user authorizes the split list (WS4-T19 mechanism, which already delivered an authorized 47-split byte-stably on 2026-09-18, 13,060 to 13,361 rows); the 2 to 4 curation overrides are re-keyed; deprecation records are written for retired ids (the dedupe run writes none); and the AI-relevance re-gate is run. This is a different premise from the manifest's `_split_status` ("not byte-stable ... needs the v3.0 one-way re-baseline"): at least for the CVE-bridge rows, the measured behaviour contradicts the "not byte-stable" half. The tag/release-notes consequence of a +575 or +1,681 row jump is not assessed here. *(Correction 2026-12-23, gate-d199 bounce #2 (applied by the foreman under user ruling D201): "fixed point on the second pass" holds only with the curation bypass still in place; the unpatched build exits rc=1 at the CVE-2023-29374 refusal (11.4). Old-ID continuity is a further blocker: see the note below and 11.1.)*

> **Correction 2026-12-21, gate-d199 bounce #1:** This passage omitted **old-ID continuity**, a measured blocker. S1 retires no id but RE-POINTS ids: 9 of the 18 retained ids end up holding a different incident (INC-01291 now holds CVE-2023-36258 while the manifest primary CVE-2023-29374 gets new id INC-17626; INC-01015 now holds CVE-2025-59528), because the build gives the old id to whichever constituent comes first. In S3, 19 of the 603 retained ids change title. The WS4-T21 precedent needed per-id keep/retire rulings (D28). The "deprecation records for retired ids" blocker misdescribes this: the need is a per-id keep, retire or re-point ruling under invariant 9 (11.1). The WS4-T19/T21 precedent was delivered by the WS4-T21 merge `8f74b035` on 2026-09-19 (authorization D28 dated 2026-09-18), not "2026-09-18".

## 6. The `split_applied` finding

`"split_applied": true` appears in `data/issue88_remediation.json`. History: one commit touches the file, `99cbcd0d` (2026-07-12, #95), which also adds `_split_status: "CHARACTERIZED, NOT EXECUTED"`; its commit message and the `merge_and_dedupe.py` comment say the split "is NOT executed here". Readers: none. `grep -rn split_applied` over the whole tree finds only the manifest; `input_guard.py` reads only `len(split)` (a shrink guard), `merge_and_dedupe.py` reads only `exclude` and `exclude_suppress_source_ids`. So the `split` section is inert.

Is it false? As a statement, yes. The manifest contradicts itself, and today's data agrees with `_split_status`: all 18 split ids still carry their full CVE sets (section 4). What it was meant to say is unverified (probably "decisions recorded"). I did not fix it: audit only, and data files are never hand-edited. It needs a ruling (Q5).

## 7. Did the classifier fire?

The only automated step was a pre-classifier over the per-CVE records (labels: identical text, cross-mention of another CVE, cross-product, distinct text). It never decided a verdict; it was cross-checked against the hand calls.

- Known SPLIT: INC-05096 (SAP) gives `SPLIT_cross_product`. Known KEEP: INC-11713 gives `KEEP_candidate_identical_text`.
- A false positive is shown, not hidden: INC-11983 also gives KEEP_candidate and is a hand SPLIT.
- Mutation: overwriting the per-CVE descriptions of INC-00835 with one text flips `SPLIT_distinct_text` to `KEEP_candidate_identical_text`; restoring flips it back.
- Agreement on the sample is **not informative**: the sample holds no KEEP row, so a rule that never says KEEP agrees 78 of 78 on "distinct flaws"; it also labels 14 BULLETIN rows `SPLIT_*` because it cannot tell the two apart. *(Correction 2026-12-23, gate-d199 bounce #2 (applied by the foreman under user ruling D201): 13, not 14, after the INC-14614 relabel (11.2).)* Its useful output is the population check in section 3.
- Disagreement with the audit script's band labels: see section 3 (LIKELY_SPLIT 18 of 18 agree, LIKELY_KEEP 0 of 24 agree, REVIEW undefined).

## 8. How far this advances WS4-T5

WS4-T5 asks for 100 hand-verified merge decisions plus 100 near-miss non-merges, publishing false-merge and missed-dup rates. This is the false-merge half, restricted to one grandfathered class (multi-CVE rows). It supplies 78 hand-verified merge decisions with a stated seed, strata and intervals. It does **not** satisfy the charter as written: the 78 are selected on n_cve of at least 2, so they are not a random sample of all merge decisions and their rates must not be published as the corpus false-merge rate. Remaining: (1) a random sample of 100 merge decisions across the whole corpus (URL, title and source-id merges for AIID, OECD, AIAAIC, OWASP round-ups; the S4 control suggests aggregate-URL round-up rows are a separate failure class); (2) all 100 near-miss non-merges and the missed-dup rate (nothing here measures it); (3) `data/merge_review_queue.json` routing and per-source title normalizers (untouched); (4) the open Mythos-pair and INC-00554 successor-pair questions already routed to WS4-T5 (untouched).

## 9. Questions for the user to rule on

1. **BULLETIN: keep or split?** Does a same-product vendor bulletin or research write-up listing several distinct CVEs count as "one advisory, many CVEs" (KEEP) or as distinct incidents (the #36 principle)? The strict SPLIT rows are 41 of 54 (REVIEW) and 22 of 24 (2-CVE); the lenient reading is 54 of 54 and 24 of 24.
2. **Which option, for which population?** (a) document a limit, (b) trim to primary, (c) un-grandfather and mint, and for (c) the 18 only (+575 rows), all 603 (+1,681), or only the strict-SPLIT subset. The sample does not identify individual REVIEW and 2-CVE rows to split beyond the 78 hand-labelled; selecting the rest needs a rule or another pass.
3. **Authorization.** If (c): authorize the split list under the WS4-T19 mechanism (it is the user's ruling, D25(b)), and rule whether the AI-relevance re-gate precedes or follows the split.
4. **Trim vs invariant 3.** Does trim-to-primary for the TensorFlow rows (INC-04260, INC-06701, 160 CVE records) count as deleting entries? If yes, (b) is out for those rows.
5. **`split_applied`.** Correct it to match `_split_status` (needs a sanctioned route to edit the manifest), or leave it, with this record as the note?
6. **Corrections to the issue and the manifest text.** Issue #88's comment counts (28, 118, 400+) mix CVE and GHSA ids and predate the exclusions; the manifest's "not byte-stable ... v3.0 re-baseline" no longer matches the measurement for CVE-bridge rows. Update the issue, or leave it as history?
7. **Scope of this audit's follow-up.** The 3 round-up rows in S4 and the 44 rows with GHSA-only bridged advisories are outside #88's CVE count. Open them as separate items? *(Correction 2026-12-23, gate-d199 bounce #2 (applied by the foreman under user ruling D201): 44 rows carry any GHSA; 41 carry a GHSA that is not an alias of their own CVEs (11.3).)*

> **Correction 2026-12-21, gate-d199 bounce #1:** *[Q7; question label added 2026-12-23]* Own count: 187 rows outside the 603 (n_cve of 0 or 1) carry 2 or more advisories after GHSA alias removal (e.g. INC-10291: 0 CVEs, 7 GHSA). Proposed as a separate follow-up item (11.3).

> **Correction 2026-12-21, gate-d199 bounce #1:** *[Q3; question label added 2026-12-23]* Add a per-id ruling for every retained id the un-grandfathering re-points (9 of 18 in S1, 19 of 603 in S3): keep the old id on the manifest primary, retire it with a `split` deprecation, or accept the re-point; ids are append-only (invariant 9).

> **Correction 2026-12-21, gate-d199 bounce #1:** *[Q1; question label added 2026-12-23]* Counts become 42 of 54 (REVIEW) strict and 22 of 24 (2-CVE); lenient unchanged. See 11.5 for a tightened, consistently applied definition and the carve-outs proposed for this ruling.

## 10. Verification recipe (for the reviewer)

- Population: `python -I -X utf8 scripts/audit_cve_bridge.py` (expect 603 suspects, 341/172/72/9/8/1, 18/244/341).
- Sample: `python -I -X utf8 docs/audits/D199-issue88-sampler.py <scratch>/ev.json` prints strata sizes `3-4 172 30`, `5-9 72 24`, `2 341 24`; the ids must equal the JSON `strata`.
- split_applied: `grep -rn split_applied scripts tests .github Makefile docs MASTER_IMPROVEMENT_PLAN.md` (only the manifest and this record); `git log --oneline -- data/issue88_remediation.json` (one commit, `99cbcd0d`).
- Cascade: clone the branch outside the repo, run `python -I -X utf8 scripts/parse_existing.py` and `scripts/merge_and_dedupe.py`, `cmp` against `data/incidents.json` (must be identical); then in the clone only, pass an empty or filtered prior map to `dedupe_entries` (merge_and_dedupe.py, the `dedupe_entries(all_entries, prev_id_by_key)` call) and downgrade the split-guard and the curation refusal to log lines. Expect 16,649 rows for the 18 and 17,755 for the 603, with a per-id comparison showing 0 unrelated changes (and 3 for no prior map).
- Re-hand-call: pick 10 sampled ids from the JSON and check `evidence` against `data/incidents.json` and the ingest records.
- Update 2026-12-21 items: continuity (11.1): compare title and the CVE whose per-CVE record title equals the row title, per retained id, between `data/incidents.json` and the S1/S3 outputs; alias resolution (11.3): map each GHSA to the CVEs whose ingest records reference it, then count GHSA source ids not mapped to the row's own CVEs (expect 41 rows, INC-10279 = 10, 187 outside the 603); pristine second pass (11.4): unpatched `merge_and_dedupe.py` on the S1 output exits 1.

## 11. Update 2026-12-21 (gate-d199 bounce #1)

Every figure here was re-run by the author on `052727a8` with the commands shown; the gate's values were used only as a prompt and are reported as matching or not. Clone and scratch outputs are outside the repo.

### 11.1 Old-ID continuity under un-grandfathering (new measurement; omitted from section 5)

Method: for each retained id in S1 (the 18) and S3 (the 603), compare the row after the rebuild with the row before: title, and whether the CVE whose own per-CVE record title equals the pre-build row title (the CVE the row "is about") is still in the row.

| scenario | retained ids | title changed | "about" CVE left the row |
|---|---|---|---|
| S1 (18) | 18 | **9** | 9 |
| S3 (603) | 603 | **19** | 21 |

*(Correction 2026-12-23, gate-d199 bounce #2 (applied by the foreman under user ruling D201), gate advisory A1: the "21" uses exact title matching. In 2 of those rows, INC-11119 and INC-12076, the CVE that stays has the same ingest title apart from a trailing space (CVE-2024-34392 vs CVE-2024-34391, libxmljs; CVE-2019-12415 vs CVE-2014-3529, Apache POI), so their title identity is preserved.)*

S1 ids that now hold a different incident: INC-01291 (now CVE-2023-36258, title "LangChain and LlamaIndex RCE ..."; the manifest primary CVE-2023-29374 moves to new id INC-17626), INC-01348, INC-01166, INC-02984, INC-08766, INC-01602, INC-01604, INC-09028, INC-01015 (now CVE-2025-59528). Unchanged: INC-01668, INC-02864, INC-13533, INC-08888, INC-08911, INC-14052, INC-09553, INC-04260, INC-06701. Of the 4 manifest `primary_cve` values, 3 keep their id (INC-04260, INC-08888, INC-09553) and 1 does not (INC-01291). S1 and S3 retire no id (all 18 and all 603 ids still exist), so no `split` deprecation is produced; the issue is that published ids change meaning. Consequence for (c): it needs a per-id ruling (keep id on the primary, retire with a `split` deprecation, or accept the re-point), the same shape as WS4-T21's keep_id/retire rulings. S3 changed ids: INC-01291, INC-01295, INC-01348, INC-01723, INC-01166, INC-04300, INC-02984, INC-09732, INC-08766, INC-09015, INC-01602, INC-01604, INC-09028, INC-09202, INC-02815, INC-01015, INC-10284, INC-11119, INC-12076, INC-12338, INC-12347 (21 whose "about" CVE left; 19 of them also changed title). The gate reported 9 and 19: matches.

### 11.2 INC-14614 and the mechanical label check

Rule applied to all 78 rows: BULLETIN if and only if `same_product` is Y, the bridge class is a vendor bulletin or research write-up, and one such URL is shared by every per-CVE record. Mismatches before correction: 1 (INC-14614, labelled BULLETIN with `same_product` N). After: 0. Recount with the corrected label: 3-4 stratum 23 SPLIT / 6 BULLETIN / 1 AMBIGUOUS; 5-9 19 / 5 / 0; 2-CVE 22 / 2 / 0. REVIEW SPLIT 42 of 54, est. 188.9 (Wilson-sum range 144.5-217.0). The audit-script label comparison is unchanged: LIKELY_KEEP 0 of 24 agree on its premise. The pre-classifier cross-tab changes by one cell (`SPLIT_cross_product|BULLETIN` 5 to 4, `SPLIT_cross_product|SPLIT` 18 to 19); it labels 13 BULLETIN rows `SPLIT_*`, not 14.

### 11.3 GHSA alias resolution

A GHSA in a row's `source_ids` is an alias if an ingest record of one of the row's CVEs references it; otherwise it is a separate advisory. Of the 603 rows, 44 carry any GHSA and **41** carry at least one that is not an alias. INC-10279: 2 CVEs, 9 GHSA of which 1 is an alias (GHSA-3GF5-CXQ9-W223), so 10 advisories. Outside the 603: **187** rows with 0 or 1 CVE carry 2 or more advisories after alias removal (largest: INC-10291 with 0 CVEs and 7 GHSA, INC-13765 and INC-11057 with 5). Caveat: 885 GHSA source ids across the corpus have no CVE alias found in the ingest and are counted as distinct advisories; two GHSA ids that alias each other, or a CVE absent from the ingest, would overstate this (unverified). The gate's 41 and 187 match.

### 11.4 Second pass without the bypass

In a clone with pristine scripts and the S1 output as `data/incidents.json`, `python -I -X utf8 scripts/merge_and_dedupe.py` exits **rc=1** at the `CVE-2023-29374` references_remove refusal, writes nothing, and leaves `data/incidents.json` byte-equal to the S1 output. The fixed point (16,649 rows, 0 changed) held only with the curation refusal downgraded to a log line; the S3 fixed point (17,755) likewise.

### 11.5 BULLETIN definition: tightened, with proposed carve-outs

Definition applied consistently (11.2 rule). Two cases fit the literal wording "one advisory, many CVEs" but were called SPLIT: incomplete-fix chains whose records share one constituent's own advisory (INC-01489 shares GHSA-hqr4-h3xv-9m3r; INC-08363 shares Admidio GHSA-rmpj-3x5m-9m5f) and rows bridged by distributor errata (the gate cites INC-09882 and INC-12145, Red Hat RHSA, both outside my sample). *(Correction 2026-12-23, gate-d199 bounce #2 (applied by the foreman under user ruling D201): this misattributes. The gate cited INC-09882, which shares one constituent's own GHSA-r7v6 and PR #108, and INC-12145, which shares Red Hat RHSA errata. So INC-09882 is a carve-out (a) case and only INC-12145 is a carve-out (b) case.)* Proposed carve-outs for the Q1 ruling: (a) a constituent CVE's own advisory page is not a bulletin; (b) distributor errata and security-tracker pages are aggregate pages. Effect on the 78-row sample: carve-outs (a) and (b) change 0 verdicts (INC-01489 and INC-08363 are already SPLIT; the only other rows sharing a distributor-type page, INC-12326 and INC-12101, are multi-plugin SPLITs; INC-10880 shares webpack's GHSA across two products). Without the carve-outs, INC-01489 and INC-08363 would become BULLETIN, making the 2-CVE stratum 20 SPLIT / 4 BULLETIN (83%). The user decides.

### 11.6 Evidence corrections

INC-05268 and INC-01489: see the notes in section 3. Transitive bridges: rows with a bridge class but no URL shared by every record, by my rule (non-NVD, non-CVE-record URLs): 5 (INC-00835, INC-01883, INC-07542, INC-08697, INC-01277). The gate reported 9; I could not reproduce 9 with this rule, so the gap is unexplained and I label only the 5. *(Correction 2026-12-23, gate-d199 bounce #2 (applied by the foreman under user ruling D201): the gate retracted its 9; 5 is correct (gate-d199 re-gate, 2026-12-21: its 9 was a mis-sum of these 5 plus INC-01489, INC-08363 and INC-10880, which do share a GHSA).)* The JSON `annotations_2026_12_21` carries `url_shared_by_all_records` for all 78 rows.

### 11.7 The July cascade, narrowed (gate-attributed, spot-verified)

Gate-attributed: the July 13,011 is the pre-exclusion tree; if 13,574 was pass 1, July's pass 1 was +563 against today's +575, so the divergence was in the second pass; a pre-WS4-T10 normalizer A/B is refused by today's guards. Verified by me: the parent of `99cbcd0d` has 13,011 rows and INC-00004 there carries 708 CVEs and 756 source ids. The cascade remains unexplained; the +563 inference is arithmetic on an unrecorded procedure and is a hypothesis.

### 11.8 Out-of-sample note

The gate hand-checked 5 out-of-sample REVIEW rows and found all distinct flaws; 4 of them are not GenAI (phpMyAdmin, Oracle DB, PhpSpreadsheet, Solr). INC-12145 (Apache Solr) has a probable same-flaw pair: CVE-2012-6612 and CVE-2013-6407 both cite SOLR-3895 (string-checked in the per-CVE records), which is the second observed KEEP_SAME_FLAW candidate after INC-11713.
