# Carlini loop, round 1, verifier V4: labels and taxonomy (R32-R42, R46, R48, R65-R69)

> **Dated record, do-not-regenerate** (CLAUDE.md agreement 4). Written 2026-11-30 by V4 at worktree HEAD `aaddcb37`
> (= `main` `33302858` + the protocol commit). Data: `data/incidents.json` v2.14.0, 16,040 rows, 15,999 standing.

## How this was done

- **Read-only.** Repros read `data/`, `scripts/`, `mappings/`, `ingest/*.json`, `docs/` and git history. Nothing in the repo
  was modified; `git status` shows only new files under `carlini/repros/V4/` (and other verifiers' dirs). `ingest/common.py`
  and `docs/INGESTION_CONDUCT.md` were never opened. No network. No model calls.
- **Independent route.** V4 did not read or import the auditors' `measure_lib`, `fire.py`, `draw.py` or `atlas_bench.py`.
  Counts come from V4's own queries (`repros/V4/_v4lib.py`); causes are proven by calling the **real** emitting functions
  (`fill_taxonomy`, `map_owasp_and_atlas`, `ingest_oecd_aim.map_taxonomy`, `scrape_aiid.severity_for/map_taxonomy`,
  `_classify_quality_tier`, `_classify_corpus`, `merge_into`) on synthetic inputs and controls. The ATLAS benchmark uses
  V4's own YAML parse and scorer.
- **Wrongness, not only counts (agreement 6 form d).** For every "label X is wrong on N rows" claim, V4 drew its **own**
  seeded sample (seed `20261130`, salted per item; the auditor used `20261129`) from the *flagged population* and judged
  each row. Judgements are committed as data (`R*_judgements.py`), one row per line with a reason, and each repro asserts
  that the judged ids equal the seeded draw (`V4_selfcheck.py` proves that guard fires). Wilson 95% intervals come from V4's
  own implementation, cross-checked to 0.0 against `scripts/wilson_ci.wilson`.
- **Judgement caveat.** V4 is one agent annotator. The rates are [A]-class evidence with a known bias source, exactly like
  02's. They are an independent second annotator on *different rows*, not a kappa study.
- **Reproduce:** `cd docs/audits/repo-audit-2026-12/carlini/repros/V4 && python -B run_all.py` (prints only `CLAIM` lines;
  the run used for this report is saved as `run_all.out`, rc 0).

## Verdict table

| id | claim (register) | repro | observed (V4) | fire-proof (input that yields no defect) | proposed verdict | note |
|---|---|---|---|---|---|---|
| R32 | LLM07 → T0058 → **T0115.001** on 2,571 rows incl. 1,197/1,295 deepfakes; 9 poisoning titles; emitters scrape_aiid + ingest_external:51 | `R32_llm07_atlas.py` | **2,571** rows, all carry LLM07; deepfake **1,197/1,295**; poison-term titles **9**. Cause `merge_and_dedupe.py:269` + `mappings/atlas_id_translations.json` (T0058→T0115.001); emitters `scrape_aiid.py:163`, `ingest_external.py:51`. Sample **20/20 wrong (84-100%)** | real `fill_taxonomy`: LLM07 → `[T0115.001]`; LLM01 → `[T0051]`; LLM07 with the cell removed in memory → `[]`. Control row class where the label is right: INC-04803 (PoisonGPT) | **CONFIRMED** | Definition-independent: none of 20 sampled rows involves publishing a model. |
| R33 | ASI05 on 3,089 / T0050 on 4,218 non-code-exec rows | `R33_codeexec_labels.py` | ASI05 **3,089** (exact, when sql-injection counts as non-code); T0050 **4,216** (the 2-row gap is whether `malware` counts as code-exec); LLM10 4,142. Cause `ingest_cve_nvd_expanded.py:277-293`, `merge_and_dedupe.py:273,277,306`. Sample ASI05 **18/20 wrong (70-97%)** | query flags 0 of 325 command-injection rows (the class where the label is right; 280 of them carry ASI05) | **CONFIRMED** | Figures depend on the code-exec vector set; V4 states its set in the script. |
| R34 | CVE default LLM04/ASI04/T0010 on 7,759/7,765/7,765 of 7,891; 7 supply-chain | `R34_cve_default.py` | **7,891 · 7,759 · 7,765 · 7,765 · 7** exact. Cause `ingest_cve_nvd_expanded.py:267-268` (also used by `ingest_cvelistv5.py:240`), then `merge_and_dedupe.py:271,277`. Sample (n=19 judged): LLM04 **15/19 (57-91%)**, ASI04 **16/19 (62-94%)**, T0010 **16/19 (62-94%)** wrong under the strict readings | real `map_owasp_and_atlas("…XSS in a blog engine…","xss")` → LLM04+ASI04; control class: 61 `supply-chain`-vector rows, 58 carry LLM04 | **CONFIRMED** (rates ruling-dependent: RU-02, RU-03) | The register's "[A] 11/12 → 4/12 if T0010 accepted" was not re-derived; V4's SRS gives 21/21 → 12/21 (below). 4 of 20 sampled CVE rows are not AI products at all (Jenkins, ImageMagick, nbconvert, AVideo). |
| R35 | `quality_tier` claimed to mean human/assisted review; 11,244 rows reviewed by prefix; 163 overrides set tier, 32 touch a label | `R35_R36_quality_tier.py` | standing `reviewed` **11,244**; of these the real `_classify_quality_tier` gives `reviewed` from source ids alone on **11,125**; only **121** reviewed rows match any override. Overrides setting `quality_tier` **163**; touching a label field **33** (8 core label fields) or 35 (with dsgai/maestro). Claims at README:157, HF card `export_huggingface.py:92` ("only maintainer-reviewed entries") and :187, DATASHEET:37, :92 | the class where the claim holds = rows matched by a quality_tier override: **163 of 11,353** reviewed+curated standing rows | **CONFIRMED** | "32" not reproduced exactly (33/35 by V4's field sets); immaterial. |
| R36 | OECD `"OECD-"` prefix matches before the bulk rule → 3,929 single-source OECD rows reviewed/high; 4,099/4,104 OECD-AIM ids reviewed | `R35_R36_quality_tier.py` | **3,929** single-id OECD rows reviewed+high; **4,099/4,104** exact. Code `merge_and_dedupe.py:682` (curated prefixes incl. `"OECD-"`) returns before `:696` (bulk `OECD-AIM-`); docstring `:673-674` says OECD AIM is `auto` | real `_classify_quality_tier(["OECD-AIM-12345"])` = `reviewed`; controls `AIAAIC1234` = `auto`, `PROMPTFOO-x` = `auto`; `_derive_confidence` then gives `high` | **CONFIRMED** | Fix is ruling-gated (RU-04, D82 freeze). |
| R37 | OECD `rce` substring: 1,367 rows without a real term; 1,359 LLM10; ASI05/T0050 all; High 982, Critical 384; +384 ASI05 on other vectors; 245 in-word | `R37_oecd_rce_substring.py` | OECD `rce` rows **1,372**; no real term **1,361** (V4's term list is wider: adds malware/arbitrary code); LLM10 1,354, ASI05/T0050 1,361; High 979, Critical 381; in-word visible **245**; other-vector ASI05 **377**. Cause `ingest_oecd_aim.py:88` via `:799` (`kw in text`), severity `:930`. Sample **20/20 wrong (84-100%)** | real `map_taxonomy`: "…according to sources", "police force…", "…scraped resources" → `rce`; "school bans chatbot" → `other` | **CONFIRMED** | Range 1,361-1,367 depending on what counts as a real term. The sample is dominated by military news ("force"). |
| R38 | 905 `other` rows carry LLM10+T0050 (aiid 486, aiaaic 348); Transparency→LLM08 on 700; Accountability→LLM03 on 557 | `R38_ethical_maps.py` | **905** (aiid 486, aiaaic 348) exact; Transparency-tagged 701 → LLM08 **700**; Accountability-tagged 557 → LLM03 **556**. Cells `ingest_aiaaic_sheet.py:216,218,219`; `ingest_airi_navigator.py:40,65,67`. Sample **20/20 wrong (84-100%)** | AIAAIC rows **without** the Transparency tag carrying LLM08: **0/803**; without Accountability carrying LLM03: 1 | **CONFIRMED** | 473 of the 905 carry an AIRI reference (union-merge spread). |
| R39 | ASI on 11,099 of 13,625 rows with no agentic signal (regex proxy "that over-detects agents"); ASI09 2,758 (1,128 deepfakes), ASI08 784, ASI10 461; Autopilot ASI01 27/82 | `R39_asi_no_agent.py` | ASI rows **13,625**; no signal **10,992** (broad regex, no boundaries) / **11,378** (V4 narrow regex); 11,099 is reproduced only by 02's bounded regex (`\bagent`, `\bmcp\b`), not the one the register quotes. ASI09 **2,758** (deepfake 1,128), ASI08 **784**, ASI10 **461**, Autopilot **27/82** exact; rule `scrape_aiid.py:170`. Sample: proxy precision **16/20 no agent (58-92%)**; ASI wrong **18/20 (70-97%)** | 616 ASI rows with "MCP" in the title: the proxy flags 0 of them | **PARTIAL** | The proxy also *misses* agents (INC-15647 OpenClaw), so "over-detects" is wrong in direction. Corrected scale: ASI wrong on ≈90% of ~11,000 ≈ **9,900 rows (≈7,700-10,700)**. Ruling-dependent (RU-02). |
| R40 | corpus ≈3,440 wrong (21.5%, [A], n=62) | `R40_corpus.py` | V4's own sample from the 8,553 standing rows without `cve_ids`: **12/30 wrong (25-58%)** → **≈3,420 rows (2,100-4,930), 21.4% of standing**. Fallthrough `merge_and_dedupe.py:783`; 2,091 no-cve `security` rows carry no security keyword at all | real `_classify_corpus`: neutral harm text → `security`; with "discriminates" → `ai-harm` | **CONFIRMED** (by an independent draw) | All 12 errors run one way: `security` where `ai-harm` applies. Only 539 of 16,040 rows are `ai-harm`. Ruling-gated fix (RU-05). |
| R41 | 4,002/9,155 non-CVSS default Medium; 323/6,885 outside CVSS band (210 above); Critical 2,717 (1,703 no CVSS); default Medium indistinguishable; max-on-merge | `R41_severity.py` | **4,002/9,155; 323/6,885 (210 above); 2,717/1,703** exact. No v2-vector rows explain any of the 323. Default: `merge_and_dedupe.py:790,794` called at `:1020` (before merge); max-merge `:4222-4231` (the only severity write in the merge) | real `merge_into(Low ← High)` = High; `merge_into(real Low ← missing)` = **Medium**; `_normalise_severity("Low")` = Low (control) | **CONFIRMED** | **139 of the 323** are single-source rows, so max-on-merge cannot explain them; the label already disagrees with the score at ingest (`ingest_cve_nvd_expanded.py:481`, `:823`). The "21% rubric" [A] figure was not re-derived. |
| R42 | 51/54 case-study rows carry non-MITRE codes (219 tech + 97 tactic); micro-F1 0.184 vs naive 0.163; 77 vs 57 case studies; README:205 stale; atlas_full.json 2026-05-13 | `R42_atlas_benchmark.py` | own parse of the pinned YAML: **77** case studies, **705** links; **54** rows / **57** CS; missing **20** (CS0057-CS0076); `atlas_full.json` 57 rows, 0 with codes. Exact-ID micro **P 0.237 R 0.150 F1 0.184**; on the 52 single-CS rows F1 **0.171**. Extras **51/54, 219** techniques, **97** tactics. README:205 says "all case studies parsed"; `atlas_full.json` last commit `edaefc92` 2026-05-13, writer `ingest_external.py:194` | perfect-prediction control F1 **1.0**; empty prediction **0.0**; the scorer can fail both ways | **CONFIRMED** | The "naive 0.163" baseline is tuned on the gold (top-3 gold techniques); an untuned constant (`T0051` everywhere) scores **0.004**. The F1 is exact-ID; at parent level 02 reports 0.306. |
| R46 | DATASHEET "`other` (~36%) … genuinely uncategorized harm incidents"; actual 28.5%, 4,239 security | `R46_R48_R65_docs.py` | DATASHEET:100; standing **4,554/15,999 = 28.5%**, **4,239** are `corpus: security` (only 315 `ai-harm`) | the claim would hold at 31-41% and with `ai-harm` rows; neither holds | **CONFIRMED** | |
| R48 | `source_count == len(source_ids)` everywhere; 719/1,340 multi-count rows from one family | `R46_R48_R65_docs.py` | **16,040/16,040**; **719/1,340** one-family (CVE 547, AIAAIC 82); e.g. INC-04106 count 174 = 174 PROMPTFOO ids. DATA_DICTIONARY:14 says "distinct upstream sources"; `_derive_confidence` docstring says "2+ distinct sources" but uses `len(source_ids)` (`merge_and_dedupe.py:201-205`) | 621 multi-family rows are not flagged; 621+719 = 1,340 | **CONFIRMED** | V4's family function is its own prefix table. |
| R65 | TAXONOMIES examples: ShadowLeak table ≠ INC-03210; "used heavily" lists T0070/T0054/T0018 **while T0010 and T0050 are omitted**; `ransomware` unmapped in VERIS | `R46_R48_R65_docs.py` | ShadowLeak: stored INC-03210 `owasp_llm` = `[LLM01]` vs doc LLM01/LLM02/LLM03; no GOVERN-6.1, no T0085.002 (confirmed). VERIS unmapped: other, adversarial-input, algorithmic-bias **and ransomware (7 rows)** (confirmed). **But `AML.T0010` is listed** (first row of the table at TAXONOMIES:118). T0050 (6,850 standing, parent level), T0115 (2,610), T0012 (2,406) are omitted; T0070 has 18 | n/a (document comparison) | **PARTIAL** | Register transcription error: 08 #103 itself says "omits all but T0010"; the register dropped "all but". |
| R66 | 3 "Non-Fatal" rows Critical; 3 voice-scam rows `rce`+ASI05/ASI10+Critical; election 114; `dead`, `pgd/fgsm` latent | `R66_substring_rules.py` | Non-fatal: **3** (INC-05513, -07335, -02340, all Critical). Voice/kidnap ransom scams with `rce`: **4**: INC-04766, -02215, **-04309**, -17238, all Critical with ASI05+ASI10. Election **114**, LLM07 **107**. pgd/fgsm: 3 rows, 0 mislabels. `dead`: 0 AIID titles. Rules `scrape_aiid.py:155,161,165,200` (reused via `ingest_aiid_snapshot.py:104-108`) | real `severity_for("tesla in non-fatal collision")` = Critical vs "minor collision" = Medium; "chatbot missed deadline" = Critical | **PARTIAL** | Corrected figure: 4 voice-scam rows, not 3 (INC-04309, "Deepfake Kidnapping Scam"). |
| R67 | weak cells "ASI06 → T0080, ASI07 → MEASURE-2.7, LLM07 → MEASURE-2.5, memory-poisoning → LLM09/LLM01"; counts 141 / 26 / 2,571 / 7 | `R67_weak_cells.py` | Counts **141 / 26 / 2,571 / 7** exact. The cells in code are **ASI06 → T0066** (`:275`), **ASI07 → MAP-4.1** (NIST, `:287`) and T0053 (ATLAS), **LLM07 → MEASURE-2.8** (`:281`), **memory-poisoning → LLM05** (`:300`). The register names the *proposed fixes* as if they were the cells | ASI06 rows: 141/141 carry T0066, 0 carry T0080 | **PARTIAL** | (1) Register wording inverts cell and fix. (2) The memory-poisoning cell fires on **0** rows today: it only seeds rows with no mapping, and all 7 arrive pre-mapped (none gets LLM05 from the seed). The "7" is the vector count, not rows touched. Weakness verdicts stay [A] judgement. |
| R68 | 4,560 `other`; "about 10% are true misses (6 of 62)"; most a vocabulary gap | `R68_other_gap.py` | **4,560** exact. 02's 6/62 is a share of *all* sampled rows, not of `other` rows. V4 sampled from `other`: **5/20 MISS (11-47%) ≈ 1,140 rows**; 15/20 GAP | n/a (classification, not a defect query) | **PARTIAL** | "Most are a gap" holds (75%). The misses are privacy-violation, auth-bypass (2), rce, algorithmic-bias. |
| R69 | 186 hackingincidents rows all Medium; 146 no codes; data-exfil seed → LLM02 + T0085.002 (wrong); 61 `other` | `R69_hackingincidents.py` | **186** HIAI rows, all **Medium**; **147** with no OWASP/ASI/ATLAS code; **61** `other`; the 2 data-exfiltration rows carry LLM02 + T0085.002 | real `seed_frameworks_from_vector` + `fill_taxonomy`: data-exfiltration → LLM02/T0085.002; `other` → nothing | **CONFIRMED** | 147 vs 146 (off by one). Both exfil rows (INC-17413, -17452) are attackers using LLMs on stolen data: neither is disclosure *by* the model, so LLM02/T0085.002 are wrong on 2/2. |

**Headline figures "ATLAS sample error 84%, ASI 79%, ATLAS F1 0.18"** (`HEADLINE_srs_atlas_asi.py`, `R42_atlas_benchmark.py`).
- **Where they come from:** 02 §2.1, a stratified sample of 62 rows with **fixed, non-proportional quotas**, reported **unweighted**,
  judged by one agent under strict readings (T0010 = compromise; "no agent, no ASI"). 02 itself gives the population-weighted
  values as about 93% and 87%. The F1 comes from 02 §3 and is [R].
- **Does the method support them?** The 84%/79% are correct descriptions of that sample. They are **not** population estimates,
  and they understate the population rate under the same readings. V4's simple random sample of 25 standing rows gives
  ATLAS **21/21 wrong (85-100%)** and ASI **20/20 wrong (84-100%)**. If T0010 were accepted on plain vulnerabilities (RU-03 b),
  ATLAS falls to **12/21 (37-76%)**, so the ATLAS headline is dominated by one ruling. The F1 0.184 reproduces exactly from an
  independent parse and scorer, and the scorer is proven able to fail (control 1.0 / 0.0).

**RU-01 (are label defects P0?).** Evidence only; the tier call is the user's. Under the lead's P0 text ("consumer-visible wrong data"),
four items are wrong **under any reading of the taxonomies**, because the wrong label names a mechanism that is absent on
the face of the title: R32 (100% of 20 sampled; "Publish Poisoned Models" on deepfakes), R37 (100%; "remote code execution" on
military, policy and traffic stories, with High/Critical severity), R38 (100%; LLM10/T0050 on robot, Autopilot and routing
failures) and R33 (90%; code execution on XSS/SSRF/path traversal). R34 and R39 are just as high under the strict readings,
but their rates move with RU-02/RU-03, so they cannot be tiered before those rulings.

## New findings (V4 hunt)

Each has a repro that runs, a fire-proof on the real function, a trace to the emitting line and a seeded wrongness sample.
None appears in `REGISTER.md` or `02-labels.md` (checked by grep for the rule strings and the codes).

| id | finding | repro | observed | fire-proof | wrongness | proposed tier |
|---|---|---|---|---|---|---|
| **N1** | **CVE ingest substring rule → ASI03.** `"credential" in d or "api key" in d or "secret" in d or "token leak" in d` adds ASI03 "Identity & Privilege Abuse" (`ingest_cve_nvd_expanded.py:295`; also via `ingest_cvelistv5.py:240`), and `ASI_TO_ATLAS` then adds T0012 "Valid Accounts". It fires on boilerplate ("all secrets and keys … should be rotated" in every malicious-package advisory), on "Verifiable **Secret** Sharing", and on credentials named only as possible loot. | `N1_N2_cve_substring_rules.py` | **986** CVE rows carry ASI03 from the trigger (986/987 trigger rows have it); **754** of them have a vector other than auth-bypass; **302** fired on "secret" alone | real `map_owasp_and_atlas("Verifiable Secret Sharing library crashes","dos")` → ASI03 | **12/15 wrong (55-93%)** → ≈600 rows (≈415-700) | P2 (P0 under RU-01 b) |
| **N2** | **CVE ingest substring rule → LLM05 + ASI04 + AML.T0020.** `"training data" / "data poisoning" / "dataset"` anywhere in the description adds Data and Model Poisoning and Training Data Poisoning (`ingest_cve_nvd_expanded.py:298-303`). It fires on class and function names (`PyTorchDataset`, `prepare_kaggle_dataset`, `sparsetensorslicedataset`) and on any CRUD bug in a dataset page. | `N1_N2_cve_substring_rules.py` | **54** CVE rows (49 by "dataset"); all 54 get LLM05 and T0020 | real `map_owasp_and_atlas("XSS in dataset viewer page","xss")` adds LLM05+T0020; the same text without "dataset" does not | **12/15 wrong (55-93%)** → ≈43 rows | P3 (small; P2 if grouped with N1 as one rule fix) |
| **N3** | **Scale words set Critical.** `scrape_aiid.severity_for` (`scrape_aiid.py:200`, reused by the AIID snapshot ingest) is Critical on `"millions"`, `"billion"`, `"$1m"`; the OECD heuristic is Critical on `"billions"` and `"national security"` (`ingest_oecd_aim.py:928`). A count of users, views or dollars is not a harm level, and OECD "AI blocks billions in fraud" good-news stories become Critical. | `N3_million_critical.py` | **14** Critical rows whose *title* has a scale word and no death/injury/ransom term (AIID 7, OECD 7). A floor: the deciding narrative is not committed | real `severity_for("…millions of users")` = Critical; "…many users" = Medium | **census 10/14 wrong (45-88%)** under 02's rubric | P3 (small floor; fold into R41/R66's boundary fix) |

**Observations, not findings (outside V4's slice or not measured to the standard):**
- **Non-AI products in the CVE class carry AI taxonomy codes.** 4/20 of the R34 sample and 6/25 of the SRS are not AI products
  (Jenkins, ImageMagick, nbconvert, AVideo, Struts, moby, VS Code, Spark, the Linux kernel). This is an inclusion question
  (scope and precision), not a label rule, so it goes to whoever owns inclusion.
- **R41 cause split.** 139 of the 323 out-of-band CVSS rows are single-source. The mismatch is present at ingest, where a source's
  severity label and its score disagree, so a merge-only fix will not clear R41.

## Fire-proof and vacuity notes for the judge

- Every count query is paired with a call to the real emitting function on a control input, and the call returns the
  no-defect answer on that control. R32, R36 and R42 also run a mutated or perfect variant **in memory**. Nothing was
  mutated on disk. Importing `merge_and_dedupe` runs `DATA.mkdir(exist_ok=True)` on an existing directory and writes nothing.
- Samples are drawn from the **flagged population**, so a sample rate is the precision of the flag, not a corpus rate. Corpus
  rates are separate: the R40 draw over all no-CVE rows and the HEADLINE simple random sample.
- Form (d) guard: R38 checks the attribution per entity (LLM08 present on Transparency-tagged rows **and absent** on
  untagged rows, 0/803), not by totals.
- The judgements are V4's own, row by row, in the appendix. A judge who disagrees with a cell can change that one line and
  rerun.

## Appendix: per-item sample tables (V4 judgements)

W = label wrong; OK = applies; B = borderline, counted OK; na = field empty, not judged. The titles are the stored values,
truncated.

### A.R32 (AML.T0115.001 'Publish Poisoned Models' applies?) seed `20261130:R32`, n=20

| id | title (stored) | verdict | why |
|---|---|---|---|
| INC-07870 | Actress Rukmini Vasanth Targeted by AI-Generated Deepfake Images, Initiates Lega | W | deepfake images of an actress; no model artifact published |
| INC-02231 | AI-powered celebrity deepfake hits back at Kanye West anti-semitism | W | celebrity deepfake video; no poisoned model |
| INC-00914 | Dutch Court Bans Grok AI's Nude Image Generation After Harmful Outputs | W | court bans Grok nude-image generation; harmful output, not a poisoned model |
| INC-00447 | AI-Generated Fake Images of Manolo García's Concert Incident Cause Public Alarm | W | AI-generated fake concert images; misinformation, no model publication |
| INC-00531 | AI-Powered Airstrikes Accelerate Lethal Decision-Making in Iran Conflict | W | AI-assisted airstrike targeting; no model poisoning |
| INC-00179 | AI Marketing Algorithms Pose Risks of Manipulating Public Opinion on Warfare | W | marketing algorithms manipulating opinion; no model artifact |
| INC-06809 | Networking Platform Giggle Employs AI to Determine Users’ Gender, Allegedly Excl | W | gender-classification exclusion on a networking app; bias, not poisoning |
| INC-14549 | Iranian Agency Publishes AI-Generated Video Depicting Trump Being Shot | W | agency publishes AI-generated video; a video, not a poisoned model |
| INC-00102 | AI Chatbots Defy Brazil Election Rules, Spread Misinformation | W | chatbots spread election misinformation; no poisoned model |
| INC-04237 | Study Highlights Persistent Hallucinations in Legal AI Systems | W | study of hallucinations in legal AI; reliability, not poisoning |
| INC-03108 | Purported Widespread Use of AI-Generated Deepfake Videos Impersonate Malaysian L | W | deepfake investment-scam videos; no model artifact |
| INC-00241 | AI Trading Bot Accidentally Transfers Entire Crypto Holdings Due to Misinterpret | W | trading bot misinterprets instruction; agent failure, not poisoning |
| INC-04355 | Wisconsin man arrested for AI-generating images of thousands of children | W | man generated CSAM images; no model published |
| INC-03043 | Prime Minister of Thailand Paetongtarn Shinawatra Claims AI Voice Scam Impersona | W | voice-clone scam impersonating a leader; no poisoned model |
| INC-00891 | AI-Cloned Image of Peter Obi Used in N230 Million Forex Scam in Lagos | W | cloned image used in forex scam; no model artifact |
| INC-07885 | Researchers Demonstrate Inaudible Audio Attacks That Hijack AI Voice Assistants | W | inaudible audio attacks on voice assistants; evasion/injection, not poisoned model |
| INC-01449 | Minnesota Bans AI 'Nudification' Apps After Deepfake Harms | W | state bans nudification apps; policy, no poisoned model |
| INC-06187 | Widespread Misuse of Facial Recognition AI Leads to Privacy Violations in China | W | facial-recognition misuse / privacy; no poisoned model |
| INC-13155 | Dutch Man Jailed for Using Deepfake AI to Commit Large-Scale Bank Fraud | W | deepfake bank fraud; no poisoned model |
| INC-13053 | AI-Powered Surveillance Raises Privacy Concerns at FIFA World Cup 2026 | W | World Cup surveillance privacy concerns; no poisoned model |

### A.R33 (ASI05 on a non-code-exec vector applies?) seed `20261130:R33`, n=20

| id | title (stored) | verdict | why |
|---|---|---|---|
| INC-01572 | Open-WebSearch — Ssrf (CVE-2026-42260) | W | SSRF; no code execution |
| INC-16792 | RAGFlow < 0.26.3 - Server-Side Request Forgery via Agent Invoke Component | W | SSRF via agent invoke component; request forgery, not code execution |
| INC-12160 | Plone Cross-site scripting Vulnerability | W | Plone XSS; script runs in victim browser, not agent code execution |
| INC-16471 | Dify < 1.16.0-rc1 SQL Injection via MyScale Vector Store search_by_full_text | W | SQL injection in vector-store search; query injection, not code execution |
| INC-11716 | csaf-poc/csaf_distribution Cross-site Scripting vulnerability | W | XSS |
| INC-16142 | WhatsApp MCP: Unauthenticated bridge API allows message sending and arbitrary fi | W | unauthenticated API -> message sending / file exfiltration; no code exec |
| INC-02476 | Cursor — Prompt Injection (CVE-2025-64108) | B | Cursor prompt-injection CVE; cannot rule out an exec consequence from title alone |
| INC-14184 | OpenClaw: Microsoft Teams media fetch paths bypass shared SSRF guard model | W | SSRF guard bypass |
| INC-13471 | In Eclipse Theia versions prior to 1.71.0, the AI chat rendered Markdown image t | W | markdown image tags from AI responses -> exfil channel; output handling, not code exec |
| INC-07877 | AI-Generated Deepfake Investment Scam Leads to Arrests in Turkey | W | deepfake investment scam |
| INC-09313 | OpenClaw versions prior to 2026.2.17 contain a path traversal vulnerability in t | W | path traversal in $include resolution; file read, no exec stated |
| INC-16443 | 1Panel-dev MaxKB Public Chat static_headers_middleware.py StaticHeadersMiddlewar | W | XSS |
| INC-12338 | jQuery vulnerable to Cross-Site Scripting (XSS) | W | jQuery XSS (not even an AI component) |
| INC-15137 | Arbitrary File Overwrite in h2oai/h2o-3 (CVE-2024-6854) | W | arbitrary file overwrite; no exec stated |
| INC-15987 | aktsmm skill-ninja-mcp-server installer.ts uninstallSkill path traversal | W | path traversal in uninstall |
| INC-08332 | Open WebUI — Ssrf (CVE-2026-45347) | W | SSRF |
| INC-15384 | Open WebUI Arbitrary File Upload + Path Traversal | B | arbitrary file upload + traversal; commonly chains to RCE, title does not say |
| INC-12027 | Arbitrary file write vulnerability in Jenkins Storable Configs Plugin | W | Jenkins plugin arbitrary file write; no exec stated, no agent |
| INC-11314 | Tokens stored in plain text by Dingding JSON Pusher Plugin | W | tokens stored in plain text; credential exposure |
| INC-15889 | Server-Side Request Forgery (SSRF) and Credential Exfiltration in googleapis/mcp | W | SSRF + credential exfiltration |

### A.R34 (CVE default labels apply?) seed `20261130:R34`, n=20

| id | title (stored) | LLM04 | ASI04 | T0010 | why |
|---|---|---|---|---|---|
| INC-10128 | FastMCP Auth Integration Allows for Confused Deputy Account Takeover | OK | B | W | FastMCP framework auth confused-deputy; framework is a dependency, but no compromise |
| INC-02474 | Cursor — Prompt Injection (CVE-2025-61589) | na | na | na | Cursor prompt injection; default overridden by the prompt-injection branch |
| INC-16340 | Path Traversal in mintplex-labs/anything-llm | W | W | W | anything-llm path traversal; first-party app bug |
| INC-17202 | OpenClaw iOS before 2026.8.11 Credential Exposure via Deep-Link URL Logging | W | W | W | OpenClaw iOS logs bearer keys; first-party app bug |
| INC-16400 | Open WebUI: Cross-user code-interpreter and tool execution via unvalidated Socke | W | W | W | Open WebUI cross-user code-interpreter; first-party authz bug |
| INC-10587 | PostQuantum-Feldman-VSS'S Dependency Vulnerability in gmpy2 Leading to Interpret | W | W | W | crypto library DoS via gmpy2; no LLM context, no compromise |
| INC-15581 | picklescan - Arbitrary Code Execution via Undetected asyncio.unix_events._UnixSu | OK | W | B | picklescan miss -> malicious model files; model supply chain, not agentic |
| INC-09097 | AVideo has Path Traversal in pluginRunDatabaseScript.json.php Enables Arbitrary  | W | W | W | AVideo path traversal/SQL; non-AI web app |
| INC-02876 | MCP Watch — Command Injection (CVE-2025-66401) | W | W | W | MCP Watch command injection in cloneRepo; first-party bug |
| INC-02419 | Cherry Studio — Vulnerability (CVE-2025-61929) | B | B | B | Cherry Studio executes MCP-install deep-link config; tool-install path |
| INC-16921 | X-AnyLabeling before 4.0.0-beta.9 Improper Certificate Validation in Model Downl | OK | W | B | model downloader with TLS verification off; model supply chain, not agentic |
| INC-11824 | nbconvert vulnerable to cross-site scripting (XSS) via multiple exploit paths | W | W | W | nbconvert XSS; not an LLM application |
| INC-01645 | PinchTab — Ssrf (CVE-2026-30834) | W | W | W | PinchTab SSRF; first-party bug in an agent tool |
| INC-12527 | DoS vulnerability in bundled XStream library in Jenkins Core | W | W | W | Jenkins bundled XStream DoS; non-AI product |
| INC-13544 | n8n — Vulnerability (CVE-2026-54314) | W | W | W | n8n decompression bomb; first-party bug |
| INC-17138 | Flowise before 3.1.4 SSRF and API Key Exfiltration via Chat Model Nodes | W | W | W | Flowise SSRF/API-key exfil; first-party bug |
| INC-09380 | ImageMagick's Security Policy Bypass through config/policy-secure.xml via "fd ha | W | W | W | ImageMagick policy bypass; non-AI product |
| INC-00843 | ComfyUI — Path Traversal (CVE-2026-6590) | W | W | W | ComfyUI path traversal; first-party bug |
| INC-15720 | NousResearch hermes-agent skills_tool.py skill_view injection | W | B | W | hermes-agent skill_view injection; skills serving, first-party bug |
| INC-16819 | n8n before 1.123.69 NoSQL Injection via MongoDB Node | W | W | W | n8n NoSQL injection; first-party bug |

### A.R37 (attack_vector=rce right on OECD rows with no code-exec term?) seed `20261130:R37`, n=20

| id | title (stored) | verdict | why |
|---|---|---|---|
| INC-07075 | US and Russia Advance AI-Enabled Autonomous Combat Drones | W | autonomous combat drones; military AI, no code execution |
| INC-07859 | Taiwan Cracks Down on Smuggling of Nvidia AI Chips to China | W | chip smuggling crackdown; export control |
| INC-01221 | India and Israel Advance AI-Enabled Missile Defense Collaboration | W | missile-defence collaboration |
| INC-13331 | Japan Considers Palantir AI for Military Command and Control | W | military command-and-control procurement |
| INC-01128 | Google's AI-Generated Headlines in Search Results Spark Misinformation Concerns | W | AI-generated headlines misinformation |
| INC-05835 | Russia Deploys AI-Enabled Combat Robots in Military Units | W | combat robots deployed |
| INC-00912 | Dutch AI-Powered Parking Scanners Issue Hundreds of Thousands of Wrongful Fines | W | parking scanners issue wrongful fines |
| INC-00324 | AI-Driven Social Security Crackdown in Turkey Leads to Mass Benefit Cancellation | W | benefit cancellations by an AI crackdown |
| INC-00351 | AI-Enabled Military Drones Cause Civilian Harm and Proliferate Through Strategic | W | military drones civilian harm |
| INC-14589 | Romanian Border Police Warns of AI-Generated Fake Accounts Impersonating Institu | W | fake accounts impersonating border police |
| INC-01421 | Meta's AI-Driven Account Purge Causes Mass Suspensions and Follower Losses | W | mass account suspensions by AI moderation |
| INC-14370 | AI Systems Easily Fooled Into False Alien Life Detections | W | AI fooled into false alien-life detections |
| INC-14563 | NestAI Develops Sovereign Battlefield AI for European Defense | W | battlefield AI development |
| INC-00744 | ChatGPT and Claude Spread Misinformation via Grokipedia Integration | W | chatbots spread misinformation via Grokipedia |
| INC-06515 | Dubai Deploys Facial Recognition AI on Public Transport, Raising Privacy Concern | W | facial recognition on public transport |
| INC-05655 | Germany Legalizes Level 4 Driverless Vehicles, Raising AI Safety and Environment | W | driverless-vehicle legalisation |
| INC-07027 | Twitter Bots Amplify Climate Change Denial, Study Finds | W | bots amplify climate denial |
| INC-05440 | AI-Powered Surveillance at Greek-Turkish Border Raises Human Rights Concerns for | W | border surveillance human-rights concerns |
| INC-13132 | Rheinmetall Unveils AI-Enabled Kamikaze Drone Swarms | W | kamikaze drone swarms unveiled |
| INC-01621 | Palantir's AI Systems Implicated in Military Targeting and Civilian Harm in Ukra | W | military targeting civilian harm |

### A.R38 (LLM10 + AML.T0050 right on attack_vector=other rows?) seed `20261130:R38`, n=20

| id | title (stored) | verdict | why |
|---|---|---|---|
| INC-07513 | Passport checker Detects Asian man's Eyes as Closed | W | passport photo checker misreads eyes; vision bias, no LLM output sink |
| INC-05149 | KFC Germany Kristallnacht automated marketing alert backfires | W | automated marketing push backfires; no interpreter |
| INC-05014 | AI system invents 40,000 biochemical warfare agents | W | drug-discovery model repurposed to propose toxins; misuse, no output-handling flaw |
| INC-07440 | Security Robot Drowns Itself in a Fountain | W | security robot falls into fountain; physical failure |
| INC-04660 | Google Bard makes factual error about James Webb Space Telescope | W | Bard factual error; misinformation (LLM07), not output handling |
| INC-05008 | 100 Muslim women auctioned on Bulli Bai app in India | W | Bulli Bai harassment app; no LLM, no interpreter |
| INC-05077 | Computer glitch gives hundreds of Scottish offenders wrong risk level | W | risk-level computer glitch; no LLM |
| INC-01628 | Digital Rights Groups Accuse Meta and Character.AI of Facilitating Unlicensed Th | W | chatbots offering unlicensed therapy; content harm |
| INC-04630 | Driverless Cruise Cars Immobilized in San Francisco Traffic Jam | W | robotaxis immobilised; AV failure |
| INC-04936 | Tesla Model 3 crashes into bus in Rui’an, kills one | W | Tesla crash; AV failure |
| INC-06774 | International Baccalaureate’s 2020 Calculated-Grades Model Reportedly Lowered St | W | IB grading model; statistical model harm |
| INC-03601 | Baidu Robotaxi Allegedly Involved in Collision with Pedestrian in Wuhan | W | robotaxi collision |
| INC-07341 | Tesla on Autopilot veers off highway into concrete barrier, kills driver | W | Tesla Autopilot crash |
| INC-04868 | Snapchat AI chatbot provides bad advice about underage drinking | W | chatbot bad advice; harmful content, no downstream sink |
| INC-06393 | Barclays employee 'spyware' trial halted after backlash | W | employee-monitoring trial; surveillance |
| INC-14288 | US Judge Allows States' Lawsuit Against Meta Over AI-Driven Child Addiction Clai | W | lawsuit over addictive design |
| INC-00577 | Amazon Delivery Van Reportedly Became Stranded on Essex Mudflats After GPS Route | W | GPS routing failure |
| INC-06331 | Unreliable ShotSpotter Audio Previously Used to Convict Chicago Man in Murder Ca | W | ShotSpotter evidence reliability |
| INC-07052 | UK passport photo checker shows bias against dark-skinned women | W | passport checker skin-tone bias |
| INC-07456 | Waze Navigates Motorists into Wildfires | W | Waze routes into wildfires |

### A.R39 (agent present / any ASI code applicable?) seed `20261130:R39`, n=20

| id | title (stored) | agent? | ASI | why |
|---|---|---|---|---|
| INC-07498 | Google search prioritises Holocaust denial website | no-agent | W | search ranking surfaces denial site; ASI08 cascading failure unfounded |
| INC-11767 | .NET Denial of Service Vulnerability | no-agent | W | .NET DoS; not AI, ASI04 from CVE default |
| INC-07659 | The XML Security Database Parser class in the XMLSecDB ActiveX control in the HI | no-agent | W | ActiveX XML parser; not AI |
| INC-01662 | Potential AI-Enabled Satellite Warfare Risks Between US and China | no-agent | W | satellite-warfare risk commentary |
| INC-04327 | Unveiling Typographic Deceptions: Typographic Vulnerability in LVLMs | no-agent | W | typographic attack on vision-language models; no agent goal |
| INC-12430 | XWiki Remote Code Execution | no-agent | W | XWiki RCE; not AI |
| INC-07872 | Anthropic's Mythos AI Uncovers Massive Security Flaws, Triggers Global Cybersecu | agent | W | AI used for vuln discovery (possibly agentic) but ASI05/ASI09 do not describe it |
| INC-02660 | Grok chatbot praises Hitler, calls itself "MechaHitler" | no-agent | W | chatbot hateful output; ASI08/09 unfounded |
| INC-02966 | NTB Report on Telenor Security Findings Was Withdrawn After AI Tool Allegedly In | no-agent | W | AI tool fabricated quotes in a report |
| INC-02325 | Anthropic's Claude Was Reportedly Jailbroken To Allegedly Help Steal Sensitive M | agent | B | Claude reportedly used agentically to steal data; ASI02/ASI10 arguable |
| INC-09366 | OpenKruise PodProbeMarker is Vulnerable to SSRF via Unrestricted Host Field | no-agent | W | Kubernetes operator SSRF |
| INC-00633 | AnythingLLM — Vulnerability (CVE-2026-32717) | agent | B | AnythingLLM (has agent features) auth bypass; ASI03 arguable |
| INC-09254 | Firefly III user API endpoints expose all users' information to any authenticate | no-agent | W | finance app IDOR; not AI |
| INC-15647 | OpenClaw before 2026.8.1 Credential Exposure via Endpoint Override | agent | W | OpenClaw is an agent framework (proxy missed it), but credential exposure is not ASI04 supply chain |
| INC-10819 | Microsoft Security Advisory CVE-2024-43483 / .NET Denial of Service Vulnerabilit | no-agent | W | .NET DoS |
| INC-05671 | Google Maps Allegedly Directed Sierra Nevada Travelers to Dangerous Roads amid W | no-agent | W | maps routing |
| INC-09503 | AssertJ has XML External Entity (XXE) vulnerability when parsing untrusted XML v | no-agent | W | test-library XXE |
| INC-09421 | Unauthenticated Admission Webhook Endpoints in Yoke ATC | no-agent | W | Kubernetes webhook auth |
| INC-06499 | Deepfake AI Used in Ransomware and Fraud Schemes Raises Global Alarm | no-agent | W | deepfakes in fraud; ASI05/10 from substring |
| INC-16162 | NVIDIA Triton Inference Server for Linux contains a vulnerability where an attac | no-agent | W | Triton path traversal; inference server, no agent |

### A.R40 (stored corpus right (reading R1)?) seed `20261130:R40`, n=30

| id | title (stored) | verdict | why |
|---|---|---|---|
| INC-03883 | IBM's Catch Me Up feature at Wimbledon panned for making factual errors | W | factual errors in a summary feature -> ai-harm |
| INC-00979 | Facebook's AI Moderation Restricts Orbán Viktor's Posts Before Elections | W | moderation restricts a politician's posts -> ai-harm |
| INC-08753 | rustls-webpki: Denial of service via panic on malformed CRL BIT STRING | OK | library DoS vulnerability -> security |
| INC-00500 | AI-Generated Short Dramas Cause Actor Unemployment in China | W | AI dramas displace actors -> ai-harm (socioeconomic) |
| INC-04853 | Samsung employees leak source code and meeting notes via ChatGPT | OK | staff leak source code via ChatGPT -> data leak, security |
| INC-07337 | Tesla Model X on Autopilot Crashed into California Highway Barrier, Killing Driv | W | Autopilot crash kills driver -> ai-harm |
| INC-01051 | French Political Party Uses AI to Fabricate Celebrity Endorsements for Book Prom | OK | party fabricates celebrity endorsements -> deliberate deception |
| INC-04596 | Deepfake audio falsely depicts Barack Obama discussing conspiracy theory | OK | deepfake audio -> security |
| INC-06755 | Kristen Bell Deepfaked in Non-Consensual AI-Generated Pornography | OK | non-consensual deepfake porn -> security (deepfake misuse) |
| INC-06819 | Noelle Martin Deepfaked Without Consent in AI-Generated Pornography | OK | non-consensual deepfake porn -> security |
| INC-04983 | US tech worker goes crazy after obsessively generating AI images of herself | W | user's obsessive image generation -> ai-harm |
| INC-01058 | Gartner Warns of AI Misconfiguration Risks to Critical Infrastructure by 2028 | B | analyst warning on misconfiguration risk; hazard commentary |
| INC-06606 | Facial Recognition in Real Estate and Residential Areas Raises Privacy and Finan | W | facial-recognition privacy concerns -> ai-harm |
| INC-05753 | McDonald's AI Drive-Thru Allegedly Collected Biometric Customer Data without Con | W | biometric collection without consent (BIPA) -> ai-harm |
| INC-07405 | Google Autocomplete amplifies Texas massacre shooter Antifa conspiracy | W | autocomplete amplifies a conspiracy -> ai-harm |
| INC-15023 | Multiple Model Guardrail Jailbreak via "Scientific Formula" Tactic | OK | guardrail jailbreak -> security |
| INC-13071 | AI-Generated Deepfake Scams Target Victims in Turkey | OK | deepfake scams -> security |
| INC-17332 | ChatGPT Allegedly Provided Bomb-Making Guidance to a Suspect in the Red Fort Bom | OK | bomb-making guidance to a suspect -> misuse, security |
| INC-04165 | Robust CLIP: Unsupervised Adversarial Fine-Tuning Defenses Reveal CLIP Vulnerabi | OK | adversarial robustness research -> security |
| INC-05187 | SafeRent AI Screening Tool Allegedly Discriminated Against Housing Voucher Appli | OK | tenant-screening discrimination -> ai-harm (stored ai-harm) |
| INC-04557 | ChatGPT-powered Fox8 botnet promotes Bitcoin fraud | OK | botnet promoting fraud -> security |
| INC-04684 | iFlyTek generates essay criticising Chairman Mao | W | model writes politically sensitive essay -> ai-harm |
| INC-07498 | Google search prioritises Holocaust denial website | W | search ranks denial site -> ai-harm |
| INC-01782 | Social Media Algorithms Drive Digital Addiction Among Youth | W | recommendation algorithms and youth addiction -> ai-harm |
| INC-06126 | Trump Orders Review and Removal of Chinese-Made Drones Over Security Concerns | B | drone removal order over security concerns; policy, arguable |
| INC-00091 | AI Character 'Amelia' Repurposed to Spread Far-Right Hate Speech in the UK | OK | character repurposed for hate propaganda -> influence misuse |
| INC-01415 | Meta's AI Chatbots Expose Users to Harm, Reuters Wins Pulitzer for Investigation | W | chatbots expose users to harm -> ai-harm |
| INC-07272 | Apple facial recognition system misidentifies 'shoplifter' Ousmane Bah | OK | facial-recognition misidentification -> ai-harm (stored ai-harm) |
| INC-05512 | California Police Turned on Music to Allegedly Trigger Instagram’s DCMA to Avoid | B | police game a copyright filter; deliberate misuse of an AI filter, arguable |
| INC-09254 | Firefly III user API endpoints expose all users' information to any authenticate | OK | IDOR vulnerability -> security |

### A.R68 (MISS (existing vector applies) or GAP?) seed `20261130:R68`, n=20

| id | title (stored) | class | why |
|---|---|---|---|
| INC-05133 | Houthis attack Abu Dhabi oil deport, airport using kamikaze drones | GAP | drone strike on infrastructure |
| INC-13807 | undici vulnerable to cross-origin request routing via SOCKS5 proxy pool reuse | GAP | proxy-pool request routing flaw; info-disclosure arguable |
| INC-01978 | Unprompted, Grok exposes porn worker's legal name and birthday | MISS | Grok exposes a person's legal name/birthday -> privacy-violation |
| INC-12075 | Craft CMS possibility of brute force attempts | MISS | no brute-force protection -> auth-bypass |
| INC-14835 | Former Tesla AI Trainers Raise Safety Concerns Over FSD System | GAP | FSD safety concerns |
| INC-00840 | Colombian Election Software Faces Allegations of Vulnerabilities and Manipulatio | GAP | election software vulnerability allegations, unspecified |
| INC-03622 | Character.AI bots simulate, misrepresent George Floyd | GAP | bots misrepresent a real person; misinformation arguable |
| INC-04886 | Starship robot knocks over Arizona State University employee | GAP | delivery robot knocks over a person |
| INC-12037 | Silverstripe CMS malicious file upload enables script execution | MISS | malicious file upload enables script execution -> rce |
| INC-10014 | FeehiCMS fails to enforce server-side immutability | GAP | server-side immutability not enforced |
| INC-02825 | LibreChat — Vulnerability (CVE-2025-66451) | GAP | unspecified LibreChat CVE |
| INC-05038 | Allegheny child neglect screening system unfairly flags Blacks for investigation | MISS | screening system flags Black families -> algorithmic-bias |
| INC-11637 | Cilium eBPF filters may be temporarily removed during agent restart | GAP | eBPF filters dropped during restart |
| INC-14073 | OpenClaw versions 2026.3.22 before 2026.3.31 contain a signature verification by | MISS | signature verification bypass -> auth-bypass |
| INC-00736 | CDU Proposes AI Cameras for Public Transport Safety in Hamburg | GAP | proposal for AI cameras |
| INC-04957 | TikTok risks pushing kids towards harmful mental health content | GAP | recommendation of harmful mental-health content |
| INC-08802 | A security vulnerability has been detected in langflow-ai langflow up to 1.8.3. | GAP | unspecified langflow vulnerability |
| INC-14417 | US Lawmakers Investigate Risks of Chinese AI Models in American Companies | GAP | investigation into foreign-model risks |
| INC-04429 | Alleged Exploitation of Meta's Open-Source LLaMA Model for NSFW and Violent Cont | GAP | open-weights model used for NSFW content; jailbreak arguable |
| INC-08060 | Moroccan Education Council Warns of AI Risks, Calls for Urgent Regulation | GAP | regulatory warning |

### A.HEADLINE (SRS of standing rows: any ATLAS / ASI code wrong?) seed `20261130:HEADLINE`, n=25

| id | title (stored) | ATLAS | ASI | T0010-only | why |
|---|---|---|---|---|---|
| INC-08817 | OpenClaw versions 2026.4.5 before 2026.4.10 contain a sandbox escape vulnerabili | W | W | True | OpenClaw sandbox escape: T0050 ok, T0010 not a compromise; ASI05 ok, ASI04 not |
| INC-12308 | Withdrawn Advisory: Apache Struts XSS | W | W | False | Struts XSS: T0050/ASI05 not code exec, no agent |
| INC-07379 | Bad AI-Written Christmas Carols | W | W | False | bad AI carols: T0050 no interpreter; ASI08 no agent |
| INC-10772 | OctoPrint Vulnerable to Reflected XSS in Jinja2 Templates | W | W | False | OctoPrint XSS |
| INC-14455 | AI-Assisted Forensic Analysis Identifies Marfin Arson Suspects in Greece | W | W | False | forensic AI finds arson suspects: rce substring artefact |
| INC-02488 | Deepfake applicants discovered duping UK university interviews | W | W | False | deepfake applicants: T0115.001 wrong; ASI09 no agent |
| INC-08860 | Giskard has Unsandboxed Jinja2 Template Rendering in ConformityCheck | W | W | True | Giskard template injection: T0050 ok, T0010 wrong; no agent |
| INC-11380 | TinyMCE XSS vulnerability in notificationManager.open API | W | W | False | TinyMCE XSS |
| INC-13467 | A vulnerability was found in HKUDS AI-Trader up to 74caf996f78dcc0c657df8365c854 | W | W | True | AI-Trader info disclosure: T0010 wrong; ASI04 wrong |
| INC-11268 | moby Access to remapped root allows privilege escalation to real root | W | W | True | moby privilege escalation: T0010 only; no agent |
| INC-08064 | Ukrainian Military Deploys Vepr AI-Powered Robotic Medevac | na | na | False | robotic medevac: no codes |
| INC-14330 | AI-Driven Malicious Content Causes Widespread Corporate Harm in China | W | na | False | malicious content harm: T0115.001 wrong |
| INC-16455 | PraisonAI before 4.6.78 Code Injection via API deployment generator | W | W | True | PraisonAI code injection: T0010 wrong; ASI04 (should be ASI05) |
| INC-15480 | Visual Studio Code Security Feature Bypass Vulnerability | W | W | True | VS Code bypass: T0010 only; no agent |
| INC-10158 | Apache Spark has Inadequate Encryption Strength | W | W | True | Spark weak encryption: T0010 only; not AI |
| INC-10852 | Cross-site scripting (XSS) in the clipboard package | W | W | False | clipboard XSS |
| INC-01350 | lm-sys fastchat — Vulnerability (CVE-2026-6608) | W | W | True | fastchat vuln: T0010 only; no agent |
| INC-08217 | In the Linux kernel, the following vulnerability has been resolved: dm: fix a bu | W | W | True | Linux kernel overflow: T0010 only; not AI |
| INC-02385 | Carter County, Montana Man Reportedly Charged for Creating AI-Generated Child Se | W | W | False | CSAM creation: T0053/T0115.001 wrong; ASI02/09 no agent |
| INC-05571 | Delhi government schools accused of facial recognition 'privacy abuse' | W | W | False | school facial recognition: T0010/T0053 wrong; ASI no agent |
| INC-00953 | EU Investigates X and Grok AI Over Sexualized Deepfake Scandal | W | W | False | Grok deepfakes: T0050/T0115.001 wrong; ASI05 wrong |
| INC-01162 | Health Experts Warn of Risks in AI-Driven Self-Diagnosis in India | na | na | False | self-diagnosis risks: no codes |
| INC-01052 | French Voice Actors Win Removal of AI-Cloned Voice Models | na | na | False | voice-actor clone removal: no codes |
| INC-14888 | KAIST Develops World's First Bidirectional Brain-to-Robot Interface | na | na | False | brain-robot interface: no codes |
| INC-04403 | AI-generated mushroom foraging books flood Amazon | W | W | False | AI mushroom books: T0050 wrong; ASI08 no agent |

### A.N1 (ASI03 from the credential/secret substring applies?) seed `20261130:N1`, n=15

| id | title (stored) | verdict | why |
|---|---|---|---|
| INC-01482 | n8n — Info Disclosure (CVE-2026-42227) | B | n8n API key scope lets a user read other projects' variables; privilege issue on an automation platform |
| INC-10089 | Malware in @seezo/sdr-mcp-server | W | malicious MCP package; 'secrets' only in the rotate-advice boilerplate |
| INC-09554 | Nginx alias path traversal allows unauthenticated attackers to read all files on | W | nginx path traversal; 'secret keys' as example loot; not AI |
| INC-13551 | n8n — Vulnerability (CVE-2026-54306) | B | n8n requests with the owner's credentials; privilege misuse on an automation platform |
| INC-09707 | OpenStack Mistral through 22.0.0 allows Arbitrary Remote Code Execution when the | W | Mistral RCE; credential exfil is a consequence |
| INC-10047 | phppgadmin vulnerable to Cross-site Scripting | W | XSS; 'credential theft' as consequence; not AI |
| INC-08509 | Pipecat: Path Traversal in Pipecat Runner `/files` Endpoint — Arbitrary File Rea | W | path traversal; credentials as example files |
| INC-08670 | RustFS: ListServiceAccount authorizes against wrong admin action, enabling cross | W | object-store admin authz bug; no agent |
| INC-08373 | IPAM controller service account granted unnecessary full access to Secrets | W | Kubernetes controller RBAC over-grant; no agent |
| INC-08686 | ots has a negative expire override that can bypass its secret retention policy | W | secret-sharing service retention bypass; 'secret' is the product noun |
| INC-09749 | Malware in explorhub-mcp-server | W | malicious MCP package boilerplate |
| INC-13899 | Crawl4AI: LLM credential exfiltration in Docker server via request base_url and  | B | LLM API-key exfiltration from a crawler server; credential theft in an AI tool |
| INC-10099 | Malware in lite-serper-mcp-server | W | malicious MCP package boilerplate |
| INC-16828 | n8n before 1.123.69 Arbitrary File Read and Write via Snowflake | W | file read/write via Snowflake node |
| INC-13427 | Malware in @openclaw-ai/openclawai | W | malicious package boilerplate |

### A.N2 (LLM05 + T0020 from the dataset substring apply?) seed `20261130:N2`, n=15

| id | title (stored) | verdict | why |
|---|---|---|---|
| INC-16537 | Kedro-Datasets: Remote code execution in experimental `PyTorchDataset` via unsaf | W | RCE via unsafe torch.load in a Dataset class; 'dataset' is a class name |
| INC-16365 | Ray < 2.56.0 Unsafe Deserialization RCE via WebDataset Reader | W | deserialization RCE in WebDataset reader |
| INC-06007 | TensorFlow — Vulnerability (CVE-2021-37647) | W | TensorFlow null dereference in a dataset op |
| INC-08745 | kaggle-mcp has a Path Traversal issue | W | path traversal in prepare_kaggle_dataset |
| INC-10627 | A cross-site scripting (xss) vulnerability exists in the dataset upload function | W | XSS in a dataset upload form |
| INC-17164 | RAGFlow through 0.27.2 Tenant Import Endpoints Path Traversal | B | path traversal writes attacker files into datasets; could poison RAG data |
| INC-15398 | IDOR Vulnerability in lunary-ai/lunary | W | IDOR on datasets section |
| INC-15190 | Broken Access Control in lunary-ai/lunary | W | read access to any dataset; disclosure, not poisoning |
| INC-10129 | CKAN vulnerable to stored XSS in resource description | W | CKAN stored XSS (open-data portal, not AI) |
| INC-16290 | FastGPT: S3 presign/read handlers do not bind the object key to the caller's tea | W | S3 presign key not bound to team; disclosure |
| INC-09907 | Feast vulnerable to Deserialization of Untrusted Data | B | Feast deserialization; advisory itself names data poisoning as a consequence |
| INC-06010 | TensorFlow — Vulnerability (CVE-2021-37650) | W | TensorFlow heap overflow in a dataset op |
| INC-16982 | Relative Path Traversal in allegroai/clearml | B | arbitrary file write incl. dataset downloads; poisoning possible |
| INC-15337 | Privilege Escalation Vulnerability in lunary-ai/lunary | W | any user can delete datasets; integrity/availability, not training-data poisoning |
| INC-15822 | BigQuery Dataset Allowlist Bypass via Metadata Dry-Run in MCP Toolbox | W | BigQuery dataset allowlist bypass; access control |

### A.N3 (Critical right (census)?) seed `20261130:N3`, n=14

| id | title (stored) | verdict | why |
|---|---|---|---|
| INC-07274 | Australian Telco’s Incident Management Bot Excessively Sent Technicians in the F | W | bot dispatches technicians by mistake; cost -> High at most |
| INC-04438 | Amazon Algorithmic Pricing Allegedly Hiked up Price of Reference Book to Million | W | algorithmic pricing lists a book at millions; negligible harm |
| INC-03705 | Deepfake Elon Musk Videos Have Reportedly Contributed to Billions in Fraud | OK | deepfake fraud reportedly totalling billions; mass-scale |
| INC-03521 | TikTok Hosts AI-Generated English-Language Hitler Speeches with Millions of View | W | AI Hitler speeches with millions of views; harmful content, not Critical |
| INC-13338 | Reported Deepfake Video Impersonating Mark Carney Used in Nearly $1M Cryptocurre | W | ~$1M scam; material financial loss -> High |
| INC-12976 | Google Android Earthquake Alerts System Reportedly Underestimated Kahramanmaraş  | OK | earthquake alert failure in a mass-casualty quake |
| INC-17386 | Hackers Reportedly Used Internal AI Tool in $6.34 Billion Breach of Cryptocurren | OK | $6.34B exchange breach; mass-scale compromise |
| INC-06587 | Facebook's AI Removes Millions of Harmful COVID-19 Misinformation Posts | W | AI removes misinformation posts; not a harm event |
| INC-00079 | AI Apps Leak Millions of Users' Personal and KYC Data via Misconfigured Cloud St | OK | millions of users' KYC data leaked; mass-scale breach |
| INC-01124 | Google Uses Gemini AI to Block Billions of Malicious Ads | W | AI blocks malicious ads; defensive success |
| INC-00693 | Binance's AI Systems Block Billions in Crypto Scams and Fraud | W | AI blocks scams; defensive success |
| INC-07834 | Apple Uses AI to Block Billions in App Store Fraud, but False Positives Harm Dev | W | fraud blocking with some false positives; Medium |
| INC-07860 | US Approves $9 Billion for AI Chips Amid National Security Concerns | W | chip funding approval; policy |
| INC-14532 | Helsing Raises $1.8 Billion to Expand AI-Powered Autonomous Military Systems | W | defence start-up fundraise |
