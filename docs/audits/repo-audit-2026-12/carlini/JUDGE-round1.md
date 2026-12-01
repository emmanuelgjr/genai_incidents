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
