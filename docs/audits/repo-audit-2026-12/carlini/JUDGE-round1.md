# Carlini loop round 1: judge verdicts

> **Dated record, do-not-regenerate.** Each judge is a fresh red-reviewer instance, read-only. It saw the verifier's claims and repros, and was told to refute each one by a different route. Verdict text below is pasted as received (agreement 5). The foreman's only additions are the section headers.

## J4 on V4 (labels), V4 at `ee66902f`

J4 verdicts on V4 (labels): 15 confirmed, 6 partial, 0 refuted of the 21 claims (18 register items plus N1-N3). Two of V4's own corrections need amending (R39, N3).

| id | judge verdict | evidence (own route) | disagreement with V4 |
|---|---|---|---|
| R32 | CONFIRMED | My own query: 2,571 T0115.001, all LLM07, deepfake 1,197/1,295, poison-in-title 9. LLM07→T0058 is at merge_and_dedupe.py:272 (V4 cites :269, which is where the dict starts). I re-judged 5 rows (07885, 00241, 04237, 06809, 00531): all W. | Cite line only. |
| R33 | CONFIRMED | My ASI05 vector histogram, 5,719 minus code vectors, gives 3,089, with the register's per-vector split exact. Rule at ingest_cve_nvd_expanded.py:270-293 checked. Re-judged 6 (16142, 02476 B, 15384 B, 11314, 13471, 07877): agree. | R33-fire is vacuous (see below). |
| R34 | CONFIRMED | Default at :267-268 checked. Using a different population (all ids CVE/GHSA): 7,889 rows, LLM04 7,757, ASI04 7,763, T0010 7,763, supply-chain 7. Re-judged 5 (10128, 15581, 16921, 15720, 02474 na): agree. | None. Rates depend on rulings RU-02/RU-03. |
| R35 | CONFIRMED | My count from curation_overrides.json: 163 overrides set quality_tier; 33 touch the core label fields, 35 with dsgai/maestro. 11,244 standing rows reviewed. | None (32 vs 33 is a field-set difference). |
| R36 | CONFIRMED | 4,099/4,104 and 3,929 single-id OECD rows reviewed and high, from my own count. Prefix tuple at :682 is checked before bulk at :696, against the docstring at :673-674. | None. |
| R37 | CONFIRMED | My count: 1,372 OECD rce rows. You must strip the boilerplate "Classified attack vector: rce." from the description first; otherwise every row matches \brce\b. With a wider real-term list (adds exploit) I get 1,354 no-term rows, so the range is 1,354-1,367. Severity at oecd:930 and kw-in-text at :799 checked. Re-judged 5 incl. reference titles (07859, 14370, 00744, 00912, 14589): all W. | None. |
| R38 | CONFIRMED | 905 rows, from my own count. Cells at aiaaic_sheet:216/218/219 and airi:40/65/67 checked. Re-judged 5 (05014, 04660, 04868, 05077, 06774): all W. | None. |
| R39 | PARTIAL, but V4's correction is itself partly wrong | My run of the regex as quoted gives 10,992; the bounded form at 02-labels.md:676 gives 11,099. So V4's figure point holds. But V4 says "over-detects is wrong in direction", and that is refuted. 754 of the 2,526 proxy-positive rows match only on plugin (362), autonom (167), assistant (101), copilot (91) or an agent prefix (33), e.g. Jenkins and WordPress plugins and autonomous vehicles. The proxy errs in BOTH directions. Re-judged 5: agree except INC-00633 (AnythingLLM auth bypass), which I would call no-agent. | Corrected text: the proxy errs both ways; the figure is 11,099 by the bounded regex, 10,992 as quoted. About 9,900 is a floor: it covers only proxy-negative rows, and ASI wrongness on the 2,526 proxy-positive rows was not measured. |
| R40 | CONFIRMED | Fallthrough at :783 checked. The independent draw of 12/30 overlaps the register's 21.5%. Re-judged 6 under R1 (03883, 04983, 04684 W; 05512 B, 00091 OK, 01058 B): agree. | None. |
| R41 | CONFIRMED | My band computation: 323 out-of-band, 210 above, 139 single-source; Critical 2,717, 1,703 of them without CVSS. Default at :790-794 and :1020, max-merge at :4222-4231 checked. | None. The 9,155 base is all rows, not standing (standing gives 9,139/3,999). |
| R42 | CONFIRMED | My own YAML scorer gives tp 68, fp 219, fn 384, F1 0.184, 51 rows with extras. Grep finds 77 unique CS ids; corpus has 54 rows/57 CS, max CS0056. README:205 and atlas_full.json at edaefc92 (2026-05-13) checked. | None. |
| R46 | CONFIRMED | 4,554/15,999 = 28.5%; security 4,239, ai-harm 315. | None. |
| R48 | CONFIRMED | My own alpha-prefix family function gives 16,040/16,040 equal, 1,340 multi-id rows, 719 from one family. | None. |
| R65 | PARTIAL, V4's correction right | TAXONOMIES.md:118 lists AML.T0010. 08 #103 (08-docs-truth.md:234) says "omits all but T0010". | None. |
| R66 | PARTIAL, V4's correction right (4, not 3) | Title-ransom gives 3. The ransom-rule signature (AIID, rce, ASI05+ASI10) also catches INC-04309 (AIID-947, "Deepfake Kidnapping Scam", synthetic-audio deployer, Critical). | None. 4 is a floor. |
| R67 | PARTIAL, V4's correction right | 02-labels.md:310 (L15) lists ASI06→T0080 etc. as the FIXES; the code cells are T0066, MAP-4.1, MEASURE-2.8, LLM05. The seed is gated at :331-333 (no mapping at all), and 6 of the 7 memory-poisoning rows lack LLM05. | "Fires on 0 rows" is inferred from the data, not proved by the repro. INC-04142 carries LLM05 among other codes, so it is not seed-only. |
| R68 | PARTIAL, V4's correction right | 02-labels.md:36 confirms 6/62 is a share of all sampled rows. Re-judged 6 (13807, 03622, 10014 GAP; 12075, 14073 MISS; 04429 GAP): agree. | None. |
| R69 | CONFIRMED | 186 rows, all Medium, 147 with no codes, 61 other, 2 exfil rows with LLM02 + T0085.002, from my own count. | Register's 146 should read 147. |
| N1 | CONFIRMED (new) | Rule at :295 checked. Using the all-CVE/GHSA population: 986 trigger rows, 985 with ASI03, 753 non-auth-bypass, 302 secret-only, 80 malware boilerplate. Not in REGISTER or 02. Re-judged 6: agree, with 3 B. | The 12/15 depends on ruling RU-02 and V4 does not say so. INC-08373 (RBAC over-grant) and INC-08670 are OK under the general-ASI reading. |
| N2 | CONFIRMED (new) | Rule at :298 checked; 54/54/54. Re-judged 5 (16537 W, 17164 B, 09907 B, 16982 B, 15190 W): agree. | None. |
| N3 | PARTIAL | The rules at scrape_aiid:200 and oecd:928 are real. But the OECD rule fires on "billions" (plural) and "national security" only, not on "millions" or "billion". 3 of V4's 7 OECD rows have no OECD trigger in the title: INC-06587 and INC-00079 (millions), INC-14532 ("$1.8 Billion"). Their Critical comes from uncommitted narrative text, cause unknown. Novelty is also overstated: 02-labels.md:691-692 ran this exact query (Critical, millions/billion, no death term), but 02 never promoted it to a finding. | Corrected figure: 11 attributable rows (AIID 7, OECD 4). Of those I judge 8 wrong, while V4 had 10/14. N3 is new to the register, not unseen by 02. |

DEFECTS IN V4'S REPROS
1. Vacuous fire-proofs (agreement 6, form a). These checks cannot fail:
   - R33-fire: command-injection is in CODE, so the query flags 0 by construction.
   - R39-fire: BROAD contains "mcp", so MCP-titled rows are flagged 0 by construction. The script's own comment says so.
   - R48-fire: "flagged + unflagged == multi" is an arithmetic identity.
   - R46-fire and R35-fire print a criterion or a count; they test nothing.
   The claims still stand, because the counts are re-derived above and real-function controls exist elsewhere (R34-fire covers R33's emitter).
2. N3 mixes causes. The OECD half is counted with the AIID trigger regex, not the OECD rule's actual terms.
3. R67 states "none gets LLM05 from the seed" with no provenance check in the script.
4. Not a defect: run_all.py reran with rc 0 in about 21s, and the output is byte-identical to the committed run_all.out. The V4 tree is unchanged since ee66902f.

ADVISORIES
- Any OECD text query must strip the boilerplate "Classified attack vector: X." from descriptions, or every row self-matches its own vector. V4's R37 avoids this by using titles and reference titles; any future repro should too.
- Small line-cite drift: R32's cite is :269 where the cell is at :272.
- The wrongness rates for N1, R34 and R39 should all carry the RU-02 dependency explicitly.
- The HEADLINE SRS uses an "any code wrong" metric. It is consistent with 02, but one wrong code among correct ones counts the row as wrong.

My verification was read-only: no repo files written, HEAD still on refs/heads/audit/carlini-2026-12, and scratch work only under scratchpad/j4.

Summary: 15 confirmed, 6 partial, 0 refuted. V4's corrections to R39 and N3 need amending; the corrections to R65, R66, R67 and R68 stand.

## J6 on V6 (ingest), V6 at `5a153709`

J6 verdict on V6 (ingest): all 9 register items stand (8 CONFIRMED, R84 PARTIAL as V6 proposed). New findings: N1 PARTIAL (tier P1 to P3), N2 PARTIAL (fold into R16), N3 CONFIRMED (fold into R83-A6). 0 refuted.

Tree: /c/repos/gi-wt-carlini, branch attached (git symbolic-ref gives refs/heads/audit/carlini-2026-12). HEAD moved 5a153709 to cdcfdd8d while I worked (J4/V2/V5 commits). `git diff --stat 5a153709..cdcfdd8d` on repros/V6, V6-round1.md, scripts/ and .github/ is empty, so my inputs did not change. Mutations were made only in a scratch clone, scratchpad/j6-kev. I never opened common.py or INGESTION_CONDUCT.md.

VERDICTS
| id | judge verdict | evidence (route and observation) | disagreement with V6 |
|---|---|---|---|
| R16 | CONFIRMED | Rerun: defect 3/3, control 0/3, same figures as V6. Different routes. (a) Read ingest_oecd_aim.main() at 1030-1217: nothing in it returns non-zero, so ok=0 exits 0. Real fetch_page() returns None on RuntimeError (694-696), so V6's stub is faithful. check_source_health.py:201 sets last_success on "success". (b) Read ingest_cve_rejections.main(): a feeder exception counts as 1 attempt, and the step only goes red above 10% failures (408-414). (c) A real full build in the scratch clone: I flipped CVE-2024-7959 to NOT_IN_CVELIST, then ran parse_existing + merge (rc 0). INC-04061 went from retracted to status None and rejected_cve_ids None. validate.py rc 0. | None. Scope note: under D114 the OECD bytes never reach the merge, so R16a's damage is the health counter (last_success), not shipped rows. |
| R26 | CONFIRMED (rerun only) | Rerun gives 4 sites, enforcer blind 8/9, control fires True, 400 gh calls. Same as V6. No independent route taken. | None |
| R28 | CONFIRMED (rerun only) | Defect 4/4 and control 0/4, same figures. | None |
| R70 | CONFIRMED (rerun only) | 93/94 open, [32,30,31]. Fire-proof 3/38. | None |
| R78 | CONFIRMED (rerun only) | 0 output sha256, 2 verifiable, 4 unretained, 21/26 with no provenance. Fire-proof matched. | None |
| R79 | CONFIRMED; R79d P1 raise SUPPORTED, with a narrower trigger | Rerun a-g match. Different route on d: a real build in the scratch clone with a 1-row KEV snapshot. The baseline build flags 19 rows. After the 1-row snapshot, `[cisa-kev] flagged 1`, with only INC-03300 left, so 18 of 19 exploited_in_wild/kev_date_added flags were dropped. merge rc 0, validate rc 0, and 220 tests pass (test_merge_and_dedupe, test_validate, test_d131). Cause: merge 3435-3447 only sets flags from the snapshot, never carries them forward, and _load_cisa_kev has no floor. | Correction: a TRUNCATED feed cannot trigger this. Truncated JSON makes json.loads raise in ingest_cisa_kev.py, so the exit is non-zero. Only a well-formed short feed reaches it. The PR diff would show about 7,200 deleted lines in cisa_kev.json, so a human could see it, but no automated guard fires. That still fits P1 ("silent-failure path that could ship wrong data"). |
| R83 | CONFIRMED | Rerun matches. A6 checked by reading aiid_change_report.py:101-153. | None |
| R84 | PARTIAL (agree) | Rerun matches all 19 lines. My 8 spot-checks all agree with V6. FIXED: b22 (`_NUMERIC_SLUG_RE = [0-9]+` at ingest_oecd_aim.py:152); b29 (no "currently -2026" literal in export_taxii.py, and merge 337117fc exists); B7 (0 U+FFFD in the 3 old-scope files); b25 (test_persist_refresh_state.py:389 tests --force, and persist_refresh_state.sh:91 has it). OPEN: b15 (render_markdown.py:679-688 and app.js:52 "Unexpected RCE" are hard-coded); b24 (discover_selects regex has no re.I); b28 (test_export_stix.py:123 and export_stix.py:87 read the same crosswalk file, form b); b31 (stats.json keys have no high_water). | None |
| N1 | PARTIAL: mechanism real, tier P1 to P3 (latent hardening) | Code confirmed: OECD 1119-1126 sets existing=[] on ValueError or a non-list; AIAAIC 703-709 sets committed=0. The rerun matches. But the stated trigger, "a killed run leaves such a committed file", is not reachable in CI. (1) Every job is a fresh checkout. (2) Under D114 the oecd-fetch job's bytes never reach merge or a PR; they go only to the held artifact. (3) A truncated AIAAIC write in the refresh job is continue-on-error, so the next step, merge, loads it through load_source and D129 aborts before the PR. (4) A committed unparseable file fails D129 on every build, so it cannot sit on main silently. The reachable path is local only: a killed local run, then a rerun, then a manual commit of the valid but shrunken file. The N1c count of 13 is correct: all 13 ingest_*.py, none with os.replace or rename. | V6's P1 rests on an unexercised premise. The repro writes half a file directly; it does not emulate the CI path. |
| N2 | PARTIAL: mechanism real, recommend folding into R16 (not a standalone P1) | Read main(): it reads only OUT_FILE and today's log, with no feeder watermark. The 4-day gap is correct: run0's window ends at day -7 and run2's starts at day -3. 7.6 weeks is derivable as 9,169/1,200 = 7.64, but that is the FULL-CYCLE upper bound (the workflow comment says ceil 8). It is not the typical wait: the rotation goes stalest first, never-checked ids sort first and can lengthen it, and --max-seconds can cut the budget. Mitigation V6 missed: cve-enrich.yml:49 runs the sweep with --nvd-modified-days 120, but only on manual dispatch. | The outcome is a delayed retraction (up to about 8 weeks), not a permanent loss. It depends on R16b's green feeder failure, and the fix belongs with R16 (fatal feeder + watermark). |
| N3 | CONFIRMED (P2), but a scope extension of R83-A6, not an independent new finding | Read main() 148-153: --out-full-md gets the same render_md output, which render_md caps at 150 rows (119-121). Different route, which strengthens it: the "Upload full AIID change report" artifact (auto-refresh.yml 581-591) uploads only -full.md. The uncapped JSON sidecar is never given to the reviewer. | Same root cause as R83-A6 (render_md's cap). Counting it as "new" would wrongly extend the loop's stop rule. |

DEFECTS IN V6's REPROS
1. R16_ingest_success_cannot_fail.py:77 prints `file_written`, but the file is pre-seeded at :67, so it is always True (form a). It is not used in the defect decision, but it is reported as evidence.
2. R83_pr118_carryovers.py:52 prints "same md feeds --out-md AND --out-full-md" as a string literal, not a measurement (form a). That is N3's only cited evidence. The claim is true by my read of the source, not by the repro.
3. N1 emulates the "killed run" by writing half a file directly. Nothing exercises the CI path, and the P1 tier rests on that path.
4. N2's watermark check is a regex, `feeder.*(last_success|watermark|since)`, over the source: an absence-of-a-word test. It happens to be right (confirmed by reading main()).
5. The R79d note says "truncated or partial KEV feed". The truncated case exits non-zero.
6. N2 and R79 accept a `control` argv but print identical output in both modes. Their fire-proofs are inline, so this is harmless, but it contradicts the report's statement that control modes print no-defect.

ADVISORY
- ingest/cve_nvd_expanded.json holds 6 U+FFFD. That is outside B7's old scope (3 named files), so B7 FIXED stands. It may be R79e's errors="replace" in action; worth a hunt in round 2.
- R26, R28, R70, R78 and R85 were rerun only; I did not take a different route on them. R85 was rerun as-is (it sends 2 public HEAD requests).
- Untracked V1/V3 repro files in the worktree belong to other verifiers, not to this review.

SUMMARY: register items 8 CONFIRMED, 1 PARTIAL (R84), 0 REFUTED, 0 UNVERIFIABLE. New findings: N1 PARTIAL (P1 to P3), N2 PARTIAL (fold into R16), N3 CONFIRMED (fold into R83-A6). R79d's raise to P1 is upheld, with the trigger narrowed to a well-formed short feed.
