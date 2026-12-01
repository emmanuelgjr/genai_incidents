# Carlini loop: verified result for the 2026-12 repo audit

> **Dated record, do-not-regenerate** (CLAUDE.md agreement 4). Written 2026-11-30 (UTC 2026-12-01) at `def9d0f9` on `audit/carlini-2026-12`.
> - **Compiled by:** the foreman, from the judges' verdicts only: `JUDGE-round1.md`, `JUDGE-round2.md`, `JUDGE-round3.md`.
> - **Where the judges' figures differ from the verifiers' or hunters', the judges' figures are used.** Nothing here was re-measured by the foreman.
> - **Not opened:** `ingest/common.py` and `docs/INGESTION_CONDUCT.md`.

## 1. Outcome

| | Round 1: verify the register | Round 2: variant hunt | Round 3: judge leads |
|---|---|---|---|
| Agents | 6 verifiers (V1-V6), then 6 judges (J1-J6) | 3 hunters (H1-H3), then 3 judges (K1-K3) | 1 hunter (H4), then 1 judge (K4) |
| Claims judged | 85 register items, plus 23 new | 23 | 3 |
| Refuted | **0 of 85 register items** | 0 | 1 lead refuted (L1: the GHSA vectors are GitHub's own) |
| New findings that survived a judge | §3 rows 2, 5, 7, 10-17 (plus parts of 13, 16) | §3 rows 1, 3, 4, 6, 9, 19, 20 | §3 row 8 |

- **Stop reason:** the 3-round cap, not a dry round. Round 3 still produced one new P2 (H4-03).
- **Not re-hunted in round 3:** round 2's two strongest new items, H2-E1 and H2-A1, have had no variant hunt. Round 3 took only the judges' explicit leads.
- **The register holds up.** No item is refuted. 64 items are CONFIRMED and 21 are PARTIAL, meaning the defect is real but a figure, scope or tier was wrong.
- **The corrections matter.** Several defects are larger than registered (R01, R04, R17, R30, R79d). Several proposed fixes would not have worked as written (R06(a), R21, R22, R25, N02's fix).

## 2. Register items: verdict and the correction that matters

C = CONFIRMED, P = PARTIAL. "rerun only" means the judge reran the verifier's repro without taking an independent route. Those rows are weaker evidence: agreement 6, form (b).

| Item | Verdict | What changed (judge's figure) |
|---|---|---|
| **R01** | P | **At least 92 rows** carry the OWASP tracker text (edit-tolerant char match), not "1, up to 108". The ASI tracker file is byte-identical (blob `f59c55e5`) to OWASP's repo, which is licensed CC BY-SA 4.0. The v2.14.0 wheel ships them. |
| R02 | P | The notes disclose the 12 omitted rows and name 5 retired ids. **Undisclosed:** no `revoked` objects, the removal of the 4 attack-pattern SDOs, and the removal of 1,967 relationships. Of those 1,967, 1,867 are withdrawals and 100 are ordinary relabels. |
| R03 | C | All 54 attack-patterns point at the same URL (`export_stix.py:201,208`). |
| **R04** | P | **15,993 of 15,999 incident SDOs fail the reference validator.** 2,289 still fail after the empty lists are stripped: 2,173 cve refs that lack `external_id` (the id has to be parsed from the URL) and 116 IRIs. The `capec: null` value raises **no** error. |
| R05 | C | `VERSION` is `"2.0.0"` in the installed 2.14.0 wheel. It is stale in 15 of 16 tags. |
| R06 | C | **Check (a) must cover every release tag:** that finds 886 published ids made unresolvable by truncation, where the last tag alone finds 0. A duplicate id passes the full `validate.py`. The file holds 1,084 records. If `data/incidents.json` is unparseable, `next_id` becomes 1. |
| R07 | P | Through `merge_into`, 1 row (INC-01980) has its marker dropped on byte-identical text. That row is covered by D171 3(b). The 84 vector-without-score rows break down as follows (H4-02): **71** lose the score in `merge_into`, **12** lose a 0.0 score as falsy, and **1** comes from a vector-only copy. The fix must move the score together with its vector. Keeping falsy zeros would put a false 0.0 on 32 rows. |
| R08 | P | **Only the curation file fails silently end to end**: 229 rows change and all 5 build steps return rc 0. CAPEC and freshness files fail validate when **truncated**. A **well-formed short** `cwe_capec.json`, or one with a renamed key, strips capec from 4,269 to 6,805 rows and passes every gate and the full suite (K1 C4). |
| R09 | P | 29 push failures on 2026-11-26, and 33 across all events. 48 failures; a red streak of 31. |
| R10 | C | A severity swap survives the full suite. `check_corpus_flips` runs only in auto-refresh. |
| R11 | C | DATA_DICTIONARY:76 says 3,767 rows from three sources. Live data has 3,958 rows from four. |
| R12 | C | 5 raw C0 bytes in 2 tracked files: 4 × 0x08 in `ingest_arxiv_oaipmh.py`, and 1 × 0x15 in a board archive. |
| R13 | C | Measured: in 36 job legs, a red unit-test step skipped all 7 later guards. |
| R14 | C | 6 silent skips. atlas-refresh's pytest is `continue-on-error`. |
| R15 | P | **The headline is refuted.** A renamed description column keeps all 1,735 rows. Labels still change silently: severity on 121 rows, owasp_llm on 182, mitre_atlas on 173. A corrupt `incidents.json` drops 743 rows. |
| R16 | C | All 3 "cannot fail" paths reproduce. A real build un-retracts INC-04061 with validate at rc 0. The OECD part affects only the health counter, under D114. |
| **R17** | C | Swapping the two AIAAIC files changes **77 rows** and **merges published INC-04572 into INC-04571**. Merge and validate both return rc 0. |
| R18 | C | Rerun plus a code read. |
| R19 | C | Rerun only. |
| R20 | C | Ids 17590 → 17592 → 17593. |
| R21 | P | **Needs 2 allowlist entries**: `exec` in `scripts/readme_assets/tax.py:2`, which is outside the build path, and `__import__` in `scrape_aiid.py:104`. |
| R22 | C | A **swap** that keeps every count passes verify after resealing. `stats.json` holds no distributions, so the proposed "compare with stats.json" would miss it too. The remedy is a per-entity digest or a rebuild-and-diff. |
| R23 | C | An empty HF token exits 0. The wheel smoke test never installs the wheel. |
| R24 | P | Dispatched runs exist from 11-15. Zero-job PR runs also hit validate (12). |
| **R25** | C | The ruleset's `update` and `creation` rules have **empty bypass**, so targeting `main` as written **would block every push and every branch creation**. |
| R26 | C (rerun only) | The enforcer misses 8 of 9 planted egress forms. urllib3, OpenerDirector and the alias form are caught incidentally (J3). |
| R27 | C | The D71 content check can never decide a build outcome: the precondition raises first (`merge_and_dedupe.py:3139`). |
| R28 | C (rerun only) | |
| R29 | C | 5 platform-conditional skip sites. |
| R30 | C | **17** Pages deploys on SHAs whose validate run failed (all-time; 8 within the repro's window). |
| R31 | C | The channels agree today: 0 mismatches over 493,225 HF values. Nothing is signed; the attestation API returns 404. |
| R32 | C | 2,571 rows with T0115.001; sample 0/20 right. The cell is at `merge_and_dedupe.py:272`. |
| R33 | C | AML.T0050 on 4,218 rows and ASI05 on 3,089 non-code-exec rows. |
| R34 | C | About 7,760 of 7,889 CVE rows. The rate depends on RU-02 and RU-03. |
| R35 | C | 11,244 standing rows are `reviewed`. 163 overrides set quality_tier. |
| R36 | C | 4,099 of 4,104 OECD rows are `reviewed`/high, because the prefix check runs before the bulk rule. |
| R37 | C | 1,372 OECD `rce` rows; 1,354 to 1,367 contain no real term. |
| R38 | C | 905 rows. |
| R39 | P | 11,099 (bounded regex). The proxy **errs both ways**. About 9,900 is a floor (proxy-negative rows only). |
| R40 | C | About 3,420 wrong corpus labels (range 2,100 to 4,930). |
| R41 | C | 323 out of band; 139 single-source, which a merge-only fix cannot clear. Also: 37 of 77 vector-only rows, 13 of them with a valid all-N GHSA vector (K3, H4-01). INC-13706 is stale against an upstream revision. |
| R42 | C | F1 0.184 reproduced by an independent scorer. Plus the ATLAS "rce"-substring Critical (K3 A6): 7 case studies. |
| R43 | C | `query()` returns 16,040 rows against 15,999. |
| R44 | C | 22 of 22 disputed rows are unmarked in STIX, TAXII and MISP. |
| R45 | C | garak 41 → 1, promptfoo 174 → 1. |
| R46 | C | 28.5% `other`. |
| R47 | C | 2,697 rows lack at least one of the four taxonomies. |
| R48 | C | 16,040 of 16,040 rows have `source_count == len(source_ids)`. |
| R49 | C | 6 of 6 stale. SOURCE_LICENSES:53 (1,504 → 1,509) and :146 (line cite) join it (K3 D1). |
| R50 | C | |
| R51 | C | `reuse lint` reports non-compliant. |
| R52 | C | 141 days stale. |
| R53 | P | 42 curated CVE rows; 113 AVID rows. **20 of 108 curated AVID descriptions are near-copies of avid-db** (MIT): 11 of them are CVE text (K3 C1). |
| R54 | P | 3,935 verbatim OECD titles. "Written twice" is refuted for shipped data. |
| R55 | P | 116 rows ship, out of 123 curated. In the sample, 0 of 30 copy their abstract. |
| R56 | C | The blob is still served by SHA (690,343 bytes). |
| R57 | C | 11 of 24 sections are more than 90 days old. These ages are floors. |
| R58 | C | Still unmeasured (0 to 49 titles). |
| R59, R60, R64, R71 | C | R71: 9 of 10 OWASP LLM 2026 descriptions share a verbatim 8-word span with the source. |
| R61 | P | The README contradicts the code. Across v2.13→v2.14 there are 0 label-only rows, so only a one-row rebuild could prove the behaviour. |
| R62 | C | Mutating the cache through `load_incidents()[0]` leaks into `by_id` and `query`. 41 non-standing ids report `live`. |
| R63 | C | Rerun only. |
| R65 | P | T0010 **is** listed. The defect is the "omits all but T0010" wording. |
| R66 | P | **4** voice-scam rows are `rce`/Critical, not 3. |
| R67 | P | The register quoted the proposed fixes as if they were the current cells. The cells in code are T0066, MAP-4.1, MEASURE-2.8 and LLM05. |
| R68 | P | About 1,140 missed labels within `other` (5 of 20 sampled). |
| R69 | C | 186 rows, all Medium; **147** with no codes. |
| R70 | C (rerun only) | 93 of 94 still open. |
| R72 | C | The rows are in the stated state. Whether each is an over-merge is still judgement [A]. |
| R73 | C | 7 of 12 sub-claims re-derived. |
| R74 | C | Mechanisms confirmed. Counts stay [A]. |
| R75 | C | Wording: finalize has write access but runs no ingest code. |
| R76 | C | The old a14 alerts are all closed: 15 of 15 fixed. |
| R77 | P | Inline `${{ }}` in 3 run blocks. |
| R78 | C (rerun only) | |
| **R79** | C | **R79d raised to P1**: a well-formed 1-row KEV feed drops **18 of 19** KEV flags, with validate at rc 0 and 220 tests passing. A **truncated** feed fails closed. |
| R80 | P | The "35 rows without `updated`" figure reproduces and **is by design**. A capec-only build also leaves `generated` stale (H4-03). |
| R81, R82, R83 | C | R82 adds a P3 sub-bullet: 31,238 MISP `mitre-atlas:technique` tags in an unregistered namespace (K2 B1). |
| R84 | P | 8 of 19 sub-items fixed and 8 open. b13 partial; b21 and B11 unverifiable (guarded files). |
| R85 | C | NOTICE-DATA is served as octet-stream. `C:/c` still exists. |

**Counts: 64 C + 21 P + 0 refuted = 85.**

## 3. New findings that survived a judge

Ranked by tier, then by the judges' consumer-impact notes. Folds into existing items are listed in §2, not here.

| # | Tier | Finding | Source → judge |
|---|---|---|---|
| 1 | **P1** | **The slim `incidents.min.json` projection is never checked against the full rows.** A severity swap in the slim file (any slim field, in fact) passes all 7 build steps and the full suite (1,745 passed). It reaches the data, wheel and site copies. The realistic trigger is a bug in `_slim_entry`, not a hand edit. | H2-E1 → K2 |
| 2 | P2 (P1 candidate) | **An empty title key merges unrelated non-Latin rows.** A Cyrillic row merged into **published INC-17567** and rewrote its date and confidence. A CVE-bearing Korean row merged too, attaching a foreign CVE. Merge and validate both returned rc 0. Exposure today: 1 live row. | V1-N02 → J1 |
| 3 | P2 | **validate.py never applies the schema's `format` rules.** No FormatChecker exists anywhere in the repo. `added="2026-02-30"` survives a full build through the carry-forward and spreads to `first_seen`. The full suite passes unless `datasets` is installed. STIX's `_ts` emits the bad date, or silently maps other lengths to 2024-01-01. | H2-A1 → K2 |
| 4 | P2 | **Five more bare-substring label rules**, each judged on a sample. **A1:** OECD "supply chain" puts LLM04/ASI04/T0010 on 110 rows; 12 of 18 sampled are wrong. **A2:** AIID `tool.*abuse` and `poisoning\|backdoor` (5/10 and 3/4 wrong). **A3:** OECD "poisoning" on 43 rows (8/16 wrong) and "adversarial" on 9 (6/9 wrong). **A4:** `impersonat` makes **40 to 45 CVEs "deepfake"** and rewrites their titles (6/6 wrong); `phishing` affects 31 to 33. **A5:** CVE "model"+"poison" yields T0018 (16 rows; 5/10 wrong). | H3 → K3 |
| 5 | P2 | **CVE ingest "secret/credential/api key" substring adds ASI03** to 985 rows, about 600 of them wrong (the rate depends on RU-02). | V4-N1 → J4 |
| 6 | P2 | **113 mojibake fields in 53 shipped rows**: 111 OECD reference titles, plus INC-12565's "OpenVINOâ„¢". They are byte-identical in the ingest files, and no check detects them. | H1-E2 → K1 (and H2-C0) |
| 7 | P2 | **`legacy/incidents.json` supplies 87 shipped descriptions verbatim.** All 114 of its descriptions appear in the GenAI-Security-Project crosswalk (CC BY-SA 4.0). At seed time that repo named emmanuelgjr as copyright holder. It has named the "OWASP GenAI Data Security Initiative" since 2026-08-28. 87 of 109 `curated` rows are near-copies of the tracker text. | V5-N01/N02 → J5 |
| 8 | P2 | **Six fields are written after the restamp** (`capec_ids`, `purl`, `source_ids`, `source_count`, `confidence`, `source_status`). They change while `updated`/`last_seen` stay the same. A CAPEC map refresh would change 1,308 rows silently. DATA_DICTIONARY:21 calls `updated` the "last-content-change date". The defect is latent: 0 occurrences at release granularity. | H4-03 → K4 |
| 9 | P2 | **A short `cwe_attack_vector.json` sends 459 to 1,142 rows to `other`.** Every gate and the full suite pass. The file is hand-maintained and changes only by PR. | H1-C2 → K1 |
| 10 | P2 | **The pinned-taxonomy declarations don't match the payloads.** MISP pins NIST AI RMF but carries 0 of its codes, across 14,616 rows. DSGAI and MAESTRO are carried 0 times in both STIX and MISP. | V2-N03 → J2 |
| 11 | P2 | The raw ledger blob `80217d42` is an **unreferenced object still served by SHA**. That contradicts SOURCE_LICENSES §1.9's "never stored". It is not in any branch, tag or PR history. Tied to the D163 purge. | V5-N04 → J5 |
| 12 | P2/P3 | The **arXiv relevance regex holds raw backspace bytes** where `\b` was meant, so CVE/RCE evidence never matches. The script is manual-only (`make ingest-arxiv`), and the number of papers lost can't be measured. | V3-N01 → J3 |
| 13 | P3 | The CVE "dataset" substring adds poisoning labels to 54 rows (12/15 wrong). Scale words such as "millions" set Critical on 11 attributable rows (8 wrong). | V4-N2/N3 → J4 |
| 14 | P3 | Id reuse: a vanished id that was the current maximum gets re-issued, because there is no high-water mark. It sits under R06. | V1-N01 → J1 |
| 15 | P3 | 90 rows carry references that `normalize_url` treats as duplicates (97 extra entries), inside single raw records. | V1-N03 → J1 |
| 16 | P3 | `test_actions_pinned` passes `docker://…:latest`, flow-style `{uses: …}` and a quoted `"uses":` key. The stored-XSS backstop allowlists tags by name only, so `<div onmouseover>` passes. | V3-N04/N05 → J3 |
| 17 | P3 | 18 test fixtures and 4 wheel files match no dep5 stanza (`reuse lint` agrees). | V5-N03 → J5 |
| 18 | P3 | Atomic writes: 13 ingesters write in place. An unreadable committed file disables the OECD accretion and the AIAAIC floor. The path is reachable only locally. | V6-N1 → J6 |
| 19 | P3 | Mitigations are alphabetised by merge. Tag order depends on the merge path (1,754 rows). By design; the order is not specified anywhere. | H1-B1/B2 → K1 |
| 20 | P3 | A short-but-non-empty `cve_rejections.json` makes 28 retracted rows live while the full suite passes. This folds into **R16**, whose fix must also refuse REJECTED→absent. The hackingincidents attach file and the KEV key rename are hand-edit-only P3s. | H1-C3/C1/D1 → K1 |

## 4. Opportunities for improvement, re-ranked by the verified evidence

The verified delta shows that a few **mechanisms** each close many items. Ranked by items closed per fix:

1. **Every input the merge consumes is compared against its previous committed version, and a shrink is refused without an explicit acknowledgement.** That covers every snapshot, lookup and mapping file, including curation, CAPEC, KEV, cve_rejections, cwe_attack_vector, attach and the AIID snapshot. This one guard closes R08, R79d, R15, R16(b, c), R28, the H1-C2/C3/C4/C5 variants, V6-N1 and V6-N2. **Round 1 shows the shape:** parse errors already fail closed. The silent class is the *well-formed short* file. A JSONDecodeError fix alone (R08 as written) would leave it open.
2. **A per-entity output guard in PR CI.** It compares each row with the PR base and checks that every slim row equals `_slim_entry(full_row)` across all three copies. It closes R10, R22 (value swaps), H2-E1 and R61's behavioural proof, and gives working agreement 2 a machine check. Count-based checks cannot do this: stats.json holds no distributions (J2).
3. **ID-contract guard.** It resolves every id in every release tag, rejects duplicate ids, and keeps a high-water mark. It closes R06, R20, V1-N01 and the J1 `next_id=1` path, and it prevents the R17 published-id merge from going unrecorded.
4. **STIX validity in CI.** Run the reference validator, parse the CVE id from the reference URL, percent-encode IRIs, drop the empty lists, emit `revoked` for withdrawn objects, and use per-technique URLs. That closes R02, R03, R04, V2-N01 and V2-N02. Add a `FormatChecker` and date patterns to validate.py at the same time (H2-A1, K2-A1 `_ts`).
5. **Label rules.** H3's `A0_rule_inventory.py` now lists **every** keyword or substring rule. The judge-confirmed defective rules are R32, R33, R34, R37, R38, R66, R67, V4-N1/N2/N3 and H3 A1-A5. Word boundaries alone fix fewer than half of them: A1, A2 and A4 are semantic co-occurrence errors (K3). That supports Track C's C2/C3 order: measure each rule's precision against a judged sample, then fix or retire rules one at a time with a field-level delta. **RU-01 evidence:** R32, R33, R37 and R38, plus A1 and A4, are wrong under any reading of the taxonomies.
6. **One licence ruling package (RU-10).** It would cover R01 (at least 92 tracker rows; upstream CC BY-SA 4.0), V5-N01/N02 (87 rows from the crosswalk, whose copyright holder has changed), K3-C1 (20 AVID near-copies, 11 of them CVE text), R71 and R54. These are factual inputs for the user's ruling; none is a legal conclusion.
7. **CI hardening:**
   - `if: always()` on the guard steps and `fail-fast: false` (R13);
   - Pages gated on validate (R30: 17 deploys);
   - the ruleset fixed **with** bypass actors before it is targeted (R25);
   - a recursive exec/eval scan with 2 allowlist entries (R21);
   - control-byte and mojibake checks (R12, H1-E2);
   - pin and XSS test bypasses closed (V3-N04/N05).

## 5. What the loop taught about our own checks (for Track A)

The judges found defects in **every** verifier's and hunter's repros. They fall into four recurring classes:

- **Vacuous fire-proofs (agreement 6, form a) in every round-1 slice.** Examples:
  - J4: 5 controls that held by construction;
  - J3: a hard-coded `vs_doc=3767` literal;
  - J5: a self-overlap that is always 1.0;
  - J2: a control that happened to be one of the 2 cases out of 2,173 that the proposed fix suits;
  - J6: a `file_written` flag that was always True.

  The claims survived only because the judges re-derived them by another route.
- **Tier inflation from untested "all gates green" claims.** H1 claimed 6 P1s; after K1 ran the **full pytest suite**, 0 remained standalone. V6-N1 (P1 → P3), V3-N01 (P1 → P2/P3) and H2-A1 (P1 → P2) went the same way. Trigger reachability was rarely considered: a hand-maintained file changes only through a reviewed PR.
- **Repros that write into the tracked tree or read another agent's scratch cache** (K3 and K4 defect 1; J5, K3 and K4 form-(b) caches). One repro would put third-party CVE and GHSA records back into the repo on rerun. The foreman moved that cache out (`repros/H4/UPSTREAM-NOT-COMMITTED.txt`).
- **Foreman brief errors.** The V5 brief named a robots-Disallowed endpoint: 3 calls, nothing committed. The H3 brief's header rule contradicted the protocol. The V3 brief's `scripts/*.py` scope was too narrow, which left the recursive `exec` unseen.

**Proposed Track A additions**, for governance-scribe's A1 checklist:
- "Run the full suite before claiming a gate is green."
- "State the trigger's CI reachability before proposing P1."
- "Repros write only to scratch, and read only caches they built themselves."
- "Novelty checks search by mechanism and line, not by literal figure" (K3 defect 4).

## 6. Limits

- **Rerun-only items.** R18, R19, R26, R28, R63, R70 and R78 were judged by rerun only, as was much of R85 (form-(b) risk). Mutation-suite items R10, R11, R14, R23 and R81 were judged by reading the repro, not by rerun.
- **Wrongness rates come from single-agent judgement.** These are [A]-class evidence, not human or kappa measurements. Several depend on rulings RU-02 and RU-03.
- **Unmeasured:**
  - arXiv papers lost to V3-N01;
  - the provenance of OSV titles (R58);
  - the HF date32 catch in H2-A1 (H2's testimony only);
  - 19 T0018 rows with an unidentified emitter (H3).
- **The loop stopped on the cap.** H2-E1 and H2-A1 were never variant-hunted, so a fourth round could still find more.
