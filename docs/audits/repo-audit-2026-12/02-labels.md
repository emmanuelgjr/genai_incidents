# Repo audit 2026-12, dimension 2 of 9: labels and taxonomy accuracy (2026-11-29, label-scientist, WS2)

**Dated record. Do not regenerate.** If later work overtakes any finding, add a dated update under it naming what changed and leave the original text as written (working agreement 4).

- **Base:** worktree `C:/repos/gi-wt-audit`, branch `audit/repo-2026-12`, at `main` `6e071791` (v2.14.0 plus board commits). `data/incidents.json` reports `version 2.14.0`, 16,040 rows, `incident_count` 15,999.
- **Scope:** read-only on code and data. This file is the only thing written to the repo. It makes no data change, no rule change and no model calls.
- **Method:** each number comes from one of the seven scripts in Appendix B. They read only committed files at `6e071791`. They use no network and no model calls, and none of them imports ingest code. The rule tables in `fire.py` are pulled out with `ast.literal_eval`. Seed **20261129**. Run date 2026-11-29.
- **Evidence classes:**
  - **[R] re-derived** means a count was measured on this run, and the command for it is in §8.
  - **[A] annotated** means one agent annotator (me) judged rows by hand. These are agent labels. They are **not** a WS2-T2 measurement: there is no second annotator, no kappa and no human column (compare `scripts/wilson_ci.py`, which refuses agent labels for exactly this reason). Treat every [A] rate as an estimate with a known bias source.
- **Source class** (`measure_lib.src_class`): each row gets one class by first match, in the priority order atlas > legacy (`LEGACY-`/`INC-`) > aiid > aiaaic > oecd > avid > cve (`CVE-`/`GHSA-`) > research > other. Populations: cve 7,891 · oecd 3,937 · aiid 1,647 · aiaaic 1,522 · avid 312 · research 259 · other 244 · legacy 164 · atlas 64.

## 0. Headline

The taxonomy columns are mostly wrong. Every source class is affected except the small hand-written ones (research, legacy).

- **Sample, [A], n=62, unweighted.** The share of rows carrying at least one wrong label is **mitre_atlas 84% · owasp_asi 79% · owasp_llm 67% · corpus 27% · severity 21% · attack_vector 11%**. Wilson intervals are in §2.
- **Population-weighted** to the strata, the ATLAS, ASI and OWASP-LLM shares rise to about 93%, 87% and 75%. That is because the big CVE and OECD strata are the worst.
- **The ATLAS benchmark ([R]).** Against MITRE's own case-study labels, the repo's `mitre_atlas` scores micro-F1 **0.184**: P 0.237, R 0.150, exact technique IDs. That is barely above a naive "same top-3 techniques for every row" baseline at 0.163, which is itself tuned on the gold labels.

Almost none of this needs judgment to find. **Five deterministic defaults and maps account for most of the wrong cells, about 22,000 field-values**:
1. the CVE ingest default;
2. code-execution labels on vectors that are not code execution;
3. the OECD `rce` substring;
4. the LLM07 ATLAS cell;
5. the AIRI and AIAAIC maps.

Every one of these can be fixed in a rule or a table.

## 1. Known defects, re-measured on `6e071791` [R]

| # | Brief premise | Re-measured | Verdict |
|---|---|---|---|
| K1 | LLM07 → AML.T0058 → AML.T0115.001 on 2,571 rows, including 1,197 of the 1,295 deepfakes | **2,571** rows carry `AML.T0115.001`, and all 2,571 carry LLM07. **1,197 of 1,295** deepfake rows are among them. Only **9** of the 2,571 have a poisoning, backdoor, malicious-model or pickle term in the title. By class: oecd 1,094, aiid 1,057, aiaaic 337, other 37, legacy 24, avid 15, atlas 7. | **Holds exactly.** New provenance: the error **predates** the 2026 OWASP migration. In the 2025 table it was the `LLM09` (Misinformation) cell (`git show 19fa2986^:scripts/merge_and_dedupe.py`, line 232, from `c105bd7a`). `19fa2986` renumbered it faithfully. Two more emitters exist: `scrape_aiid.py` rule `hallucinat → AML.T0058` (27 occurrences persisted in `ingest/aiid_full.json`), and the reverse map `ingest_external.py:51` `AML.T0058 → LLM07`. |
| K2 | 4,002 non-CVSS rows carry the default Medium | **4,002 of 9,155** non-CVSS rows are Medium. By class: aiaaic 1,359, oecd 1,155, aiid 541, cve 524, other 199, avid 108, research 86, legacy 30. | **Holds exactly.** New sub-finding N15 below. |
| K3 | 28% attack_vector=other | **4,560 of 16,040 = 28.4%** | **Holds.** In the sample, 6 of 62 rows (9.7%) are `other` where a vocabulary value clearly applies. Most `other` rows are a true gap in the vocabulary (no value fits), not a missed label. |
| K4 | All 57 ATLAS case-study rows carry 334 extra non-MITRE codes | The 57 case-study IDs sit on **54** rows, because 3 rows carry two case-study IDs each. **51 of 54** rows carry codes MITRE does not list. That is **219** extra technique codes, plus 97 extra tactic codes, 316 in total. | **Direction holds; both figures are refuted.** I could not reproduce 334 by any combination I tried (techniques, tactics, techniques plus tactics). Read it as a stale or differently-scoped figure. The pinned YAML also has **77** case studies, and **20** (AML.CS0057–CS0076) are not in `ingest/atlas_full.json`. See §3. |
| K5 | Fatal/non-fatal false Criticals | **3** AIID rows with "Non-Fatal" in the title are Critical: INC-05513, INC-07335 and INC-02340. The cause is `scrape_aiid.severity_for` substring `"fatal"`. The rule fires on the control "tesla autopilot in non-fatal collision" → Critical (`fire.py`). | **Holds.** The rows provable from committed text are few. AIID narrative is ephemeral, so more instances cannot be counted offline. |
| K6a | bare `election` | 114 titles contain "election"; 107 of them carry LLM07. By vector: deepfake 49, misinformation 27, **rce 19** (the OECD artifact, N1), other 11. The control "election officials adopt ai translation" → LLM07 in both the OECD and AIID maps. | **Holds as a rule defect.** The row-level error is small and mostly masked: most election rows really are disinformation. |
| K6b | bare `dead` | The AIID rule fires on the control "deadline missed by chatbot" → Critical. No committed-text instance can be shown, because AIID narrative is not stored. The 2 OECD "Deadline/Deadlock" titles (INC-00962, INC-01992) are **not** affected, because the OECD rule uses `death`, not `dead`. | **Latent and unverifiable offline.** |
| K6c | `pgd`/`fgsm` | 3 rows match anywhere in the text. 2 are genuine adversarial-example papers (INC-07596, INC-07447). INC-08938 (AVideo "EPG") is `xss`, because the CVE ingest does not use this rule. | **Latent. 0 mislabels observed.** |
| K6d | `ransom` matching voice scams | **3** AIID voice-kidnapping-scam rows have `attack_vector=rce`, ASI05 and ASI10 ("Rogue Agents"), and Critical: INC-04766, INC-02215, INC-17238. The control fires. | **Holds.** |

## 2. New systematic errors

### 2.1 Sample: seed 20261129, n=62, stratified by source class [A]

Draw: `draw.py`, quota cve 12 · oecd 12 · aiid 10 · aiaaic 10 · avid 6 · research 4 · other 4 · legacy 4, using `random.Random(20261129).sample` over sorted IDs. The atlas class is excluded because it is benchmarked in §3. Every row is in Appendix A with its verdicts.

**Adjudication rules.** These are stated so that anyone can disagree with a specific cell.
- **corpus:** reading R1 from `docs/audits/aiid-corpus-classifier-2026-11-24.md` §3.1. `security` means an exploit, a vulnerability, or deliberate misuse (fraud, deepfakes, CSAM, influence operations). Everything else is `ai-harm`.
- **attack_vector:** `wrong` if it names a mechanism that is not present. `miss` if it is `other` where a vocabulary value clearly applies. A miss is not counted as wrong.
- **severity, CVSS rows:** wrong if it differs from the CVSS v3 qualitative band.
- **severity, rows without CVSS:** a minimal rubric. Critical means death, serious physical harm or a mass-scale compromise. High means material financial loss, a breach of personal data, CSAM, or serious harm to an individual. Medium means limited or reputational harm. Low means negligible harm.
- **owasp_llm and owasp_asi:** wrong if **any** code is inapplicable under the pinned 2026 editions (`mappings/owasp_llm_top10_2026.json`, `mappings/owasp_asi_top10.json`). Two rules are strict and drive most verdicts:
  - **ASI** (the Top 10 for *Agentic* Applications) is wrong on a row with no agent.
  - **LLM04 (Supply Chain)** is accepted for a vulnerable third-party library or framework, which is OWASP's "traditional third-party package vulnerabilities". It is wrong for a bug in a first-party application.
- **mitre_atlas:** wrong if any technique is inapplicable under ATLAS 2026.10. Strict rule: **AML.T0010 "Supply Chain Compromise"** asserts that an adversary *compromised* the supply chain, so it is wrong on a plain vulnerability disclosure. ATLAS has AML.T0049 "Exploit Public-Facing Application" for that.
- **na:** the field is empty. Nothing is judged, and the row is dropped from that field's denominator.
- **`-b` (borderline):** counted as correct, so the rates are conservative.

**Per field, all classes:**

| field | wrong / judged | rate | Wilson 95% | misses | borderline (counted ok) |
|---|---|---|---|---|---|
| corpus | 17/62 | 27.4% | 17.9–39.6% | – | 1 |
| attack_vector | 7/62 | 11.3% | 5.6–21.5% | 6 | 8 |
| severity | 13/62 | 21.0% | 12.7–32.6% | – | 9 |
| owasp_llm | 37/55 | 67.3% | 54.1–78.2% | – | 6 |
| owasp_asi | 41/52 | 78.8% | 66.0–87.8% | – | 7 |
| mitre_atlas | 47/56 | 83.9% | 72.2–91.3% | – | 5 |
| any field | 52/62 | 83.9% | 72.8–91.0% | – | – |

**Per source.** Each cell is wrong/judged, then the rate, then the Wilson 95% interval. The small strata have very wide intervals.

| class (pop) | corpus | attack_vector | severity | owasp_llm | owasp_asi | mitre_atlas |
|---|---|---|---|---|---|---|
| cve (7,891) | 0/12 · 0% · 0–24 | 0/12 · 0% · 0–24 | 2/12 · 17% · 5–45 | 8/12 · 67% · 39–86 | 10/12 · 83% · 55–95 | 11/12 · 92% · 65–99 |
| oecd (3,937) | 5/12 · 42% · 19–68 | 5/12 · 42% · 19–68 | 5/12 · 42% · 19–68 | 10/10 · 100% · 72–100 | 9/9 · 100% · 70–100 | 10/10 · 100% · 72–100 |
| aiid (1,647) | 6/10 · 60% · 31–83 | 0/10 · 0% · 0–28 | 2/10 · 20% · 6–51 | 7/10 · 70% · 40–89 | 10/10 · 100% · 72–100 | 10/10 · 100% · 72–100 |
| aiaaic (1,522) | 5/10 · 50% · 24–76 | 1/10 · 10% · 2–40 | 1/10 · 10% · 2–40 | 7/9 · 78% · 45–94 | 8/8 · 100% · 68–100 | 9/9 · 100% · 70–100 |
| avid (312) | 1/6 · 17% · 3–56 | 1/6 · 17% · 3–56 | 1/6 · 17% · 3–56 | 4/6 · 67% · 30–90 | 3/5 · 60% · 23–88 | 5/6 · 83% · 44–97 |
| research (259) | 0/4 · 0% · 0–49 | 0/4 · 0% · 0–49 | 0/4 · 0% · 0–49 | 0/4 · 0% · 0–49 | 0/4 · 0% · 0–49 | 0/4 · 0% · 0–49 |
| other (244) | 0/4 · 0% · 0–49 | 0/4 · 0% · 0–49 | 2/4 · 50% · 15–85 | 1/1 | 0/0 | 1/1 |
| legacy (164) | 0/4 · 0% · 0–49 | 0/4 · 0% · 0–49 | 0/4 · 0% · 0–49 | 0/3 · 0% · 0–56 | 1/4 · 25% · 5–70 | 1/4 · 25% · 5–70 |

**Population-weighted estimates.** These use the stratum rates times the populations, over 15,976 rows (atlas excluded), and are as weak as their strata. The wrong shares are:

| field | est. wrong share | est. rows |
|---|---|---|
| corpus | 21.5% | ≈ 3,440 |
| attack_vector | 11.5% | ≈ 1,850 |
| severity | 22.6% | ≈ 3,610 |
| owasp_llm | 75.0% | ≈ 12,000 |
| owasp_asi | 87.1% | ≈ 13,900 |
| mitre_atlas | 93.2% | ≈ 14,900 |

**Sensitivity.** The CVE ATLAS rate depends on the strict T0010 rule. **7 of the 11** CVE ATLAS-wrong rows are wrong *only* because of AML.T0010. With T0010 accepted, CVE ATLAS falls to 4/12 (33%), and the weighted ATLAS share falls to about 70%. The ASI rates depend on the "no agent, no ASI" rule. I hold that rule because ASI is defined as an agentic list, but it is a definition call (§7).

**This sample corroborates the corpus audit.** It is not a replacement for it. AIID corpus came out at 6/10 wrong, against the 2026-11-24 audit's 45.3%; the interval contains it.

### 2.2 Rule-attributable defects, counted on the whole corpus [R]

**N1. The OECD `rce` substring, the largest single false-label block.**
- `ingest_oecd_aim.py` `KEYWORD_TO_OWASP` (`:88`, `("rce", ["LLM10"], ["ASI05"], "rce")`) and the severity heuristic (`:930`, `"rce"` in the High list) both use `kw in text` over the OECD summary, article titles and evidences. "rce" sits inside *source, force, enforcement, resources, commerce, divorce*.
- **1,372** OECD rows have `attack_vector=rce`. Only **5** have a real code-execution term (`\brce\b`, "remote code", "code execution", "ransomware") in their committed title or reference titles, and **245** show "rce" inside a word there.
- Of the 1,367 rows without a real term:
  - 1,359 carry LLM10, and all 1,367 carry ASI05 and AML.T0050;
  - severity is **High on 982** (the `rce` High branch) and Critical on 384.
- Another **384** OECD rows with a different vector still carry ASI05, because the `rce` keyword matched after an earlier vector.
- **Control:** the strings "nhtsa probes tesla crash, according to sources" and "police enforcement agency deploys camera" both yield `(['LLM10'], ['ASI05'], 'rce')` (`fire.py`).
- In the sample, 5 of 12 OECD rows are this artifact: INC-00774, -07743, -06396, -05555, -06645. They include a court ruling on TikTok's data practice, a traffic camera deployment and a policy debate on killer robots, each labelled as remote code execution.
- The 2026-11-24 audit named this site but did not count it. **This is the first count.**

**N2. The CVE ingest default: LLM04 + ASI04 + AML.T0010 on almost every CVE.**
- `ingest_cve_nvd_expanded.py:267-269` starts every row at `llm=["LLM04"]  # default: AI supply chain`, `asi=["ASI04"]`. Then `fill_taxonomy` adds AML.T0010.
- **7,759 / 7,765 / 7,765 of the 7,891** CVE-class rows carry LLM04 / ASI04 / T0010. Only 7 have `attack_vector=supply-chain`. Corpus-wide, LLM04 is on 8,321 rows and T0010 on 8,361.
- The default makes all three columns uninformative for half the dataset. It asserts a compromise (T0010) and agentic supply chain (ASI04) on non-agentic vulnerabilities, for example in REXML, Deno, OpenList and Formwork.

**N3. Code-execution labels on vectors that are not code execution.**
- `ingest_cve_nvd_expanded.py:276-293` adds LLM10 + ASI05 for ssrf, path-traversal, xss and sql-injection. `_VECTOR_TO_OWASP_LLM` (`merge_and_dedupe.py:300`) seeds LLM10 for every web vector. `LLM_TO_ATLAS["LLM10"] = T0050` then cascades.
- Result:
  - **ASI05 "Unexpected Code Execution"** is on **3,089** rows whose vector is not code execution: xss 1,185, path-traversal 534, ssrf 464, deepfake 220, data-exfiltration 179.
  - **AML.T0050 "Command and Scripting Interpreter"** is on **4,218** such rows: xss 1,186, other 911, path-traversal 534, ssrf 466, deepfake 268. By class: cve 2,496, aiid 616, aiaaic 472, oecd 438.
- **LLM10 (Improper Output Handling)** is also on generic web vulnerabilities whose input is not LLM output. In the sample (fastchat SSRF, Deno, OpenList, anything-llm) it is wrong in every such case.

**N4. ASI codes on rows with no agentic signal.**
- **11,099 of the 13,625** ASI-bearing rows (81%) have no agentic signal anywhere in title, description or tags. The signal is the regex `agent|agentic|mcp|tool-call|autonom|copilot|plugin|assistant`, a crude proxy that if anything over-detects agents.
- Main contributors:
  - ASI04 from N2;
  - ASI05 from N1 and N3;
  - **ASI09 "Human-Agent Trust Exploitation"** on **2,758** rows, mostly deepfakes (1,128) and fraud, from the OECD, AIID, AIAAIC and AIRI maps. 52 have "agent" in the title;
  - **ASI08 "Cascading Failures"** on 784 rows (20 with "agent" in the title);
  - **ASI10 "Rogue Agents"** on 461 rows (214 of them `rce`, from the `ransomware` and N1 paths);
  - `scrape_aiid` `copilot|autopilot → LLM03 + ASI01`: **27 of 82** Tesla-Autopilot-titled rows carry ASI01 "Agent Goal Hijack", and none has an injection or hijack vector.

**N5. The AIRI and AIAAIC ethical-issue maps.**
- **905** `attack_vector=other` rows carry LLM10 + AML.T0050 (aiid 486, aiaaic 348). Examples from the sample: Waze routing drivers into wildfires, an overfit Kaggle model, Alexa reacting to TV audio, a delivery robot hit by a train. These come from:
  - `ingest_airi_navigator.py:40-68` (`7.1`/`7.3 → LLM10 + ASI08`; `1.x` discrimination `→ LLM10`);
  - AIAAIC `ETHICAL_TO_OWASP_LLM` (`ingest_aiaaic_sheet.py:212-221`): `Safety → LLM10`, `Accuracy/reliability → LLM10`, `Transparency → LLM08` (Hidden Context Exposure; **700** AIAAIC rows), `Accountability → LLM03` (Excessive Agency; **557** AIAAIC rows), `Security → LLM04`.
- These are category errors under both the 2025 and the 2026 editions. They reach AIID rows through `merge_into`'s list union: 1,384 rows carry an AIRI Navigator reference. **Union-only merge means one bad source map contaminates every row it merges into.**

**N6. `quality_tier=reviewed` on bulk OECD rows, which inflates `confidence`.**
- `_classify_quality_tier` (`merge_and_dedupe.py:682`) lists the prefix `"OECD-"` among curated sources. That prefix matches `OECD-AIM-` before the bulk test at `:697`, so the function's own docstring (`auto — ... OECD AIM`) is contradicted.
- **3,929** single-source OECD rows are `reviewed` with `confidence: high`. The DATA_DICTIONARY defines `low` as "a single auto source, no CVE", which is what these rows are under the docstring. OECD AIM row text is itself LLM-generated (o3-mini; `ingest_oecd_aim.py` `build_description` docstring).
- `confidence` is one of the axes this dataset invites users to filter on. That makes this a trust-signal defect, not a cosmetic one.
- **D82 freeze applies.** Under D82 the D71 freeze holds `quality_tier` on published OECD rows, so a ruling is needed.

**N7. Severity disagrees with CVSS.**
- **323 of 6,885** CVSS-scored rows have a severity outside the CVSS v3 band of their own `cvss_score`. 210 of them are *above* the band, and 184 are multi-source. Most are 3.1 vectors.
- The likely cause is `merge_into`'s max-on-merge (`:4222`). Sample examples: REXML 5.9 → High; Spacy-LLM 9.8 → High (below the band).
- WS2-T5 targets this.

**N8. Deepfake and CSAM codes.**
- `deepfake → LLM07` (`_VECTOR_TO_OWASP_LLM`, the OECD map and the AIID map), and CSAM → LLM07 (OECD and AIID maps).
- OWASP LLM07 is about a model producing credible false output. Human-made synthetic media used for fraud, and CSAM, fit no OWASP-LLM code. These are the main feeders of K1.

## 3. ATLAS precision and recall against MITRE's case studies (a WS2-T1 preview) [R]

Gold labels are the `employs` relationships of each `AML.CS*` object in the pinned `ingest/atlas/ATLAS-2026.10.yaml`: 77 case studies, 705 technique links. Each repo row is scored on the union of gold for the case-study IDs in its `source_ids`, so **n = 54 rows covering 57 case studies**. `ingest/atlas_full.json` carries `mitre_atlas: []` for all 57 case studies. The repo's codes are therefore wholly heuristic, and the comparison is leakage-free.

| system | level | TP | FP | FN | P | R | micro-F1 | macro-F1 |
|---|---|---|---|---|---|---|---|---|
| **repo `mitre_atlas`** | exact ID | 68 | 219 | 384 | **0.237** | **0.150** | **0.184** | 0.073 |
| repo `mitre_atlas` | parent technique | 102 | 135 | 328 | 0.430 | 0.237 | 0.306 | 0.122 |
| naive: the same top-3 gold techniques on every row (T0065, T0015, T0051.001) | exact | 50 | 112 | 402 | 0.309 | 0.111 | 0.163 | 0.009 |
| naive top-3 | parent | 58 | 104 | 372 | 0.358 | 0.135 | 0.196 | 0.016 |
| empty prediction | exact | 0 | 0 | 452 | – | 0 | 0 | 0 |

- **On average** a row carries 5.31 repo codes against 8.37 gold codes.
- **The worst false positives** are all heuristic cascades, and none is MITRE's: AML.T0010 (16), AML.T0051 (15), AML.T0048 (14), AML.T0085.002 (14), AML.T0050 (14), AML.T0024 (10), AML.T0043 (10).
- **Gold techniques the repo never emits** (zero recall): AML.T0065 (19 case studies), T0047 (12), T0048.000 (10), T0093 (9), T0017 (9), T0025 (9), T0000 (7), T0079 (6), T0068 (6), T0054 (5), T0086 (5).
- **Per-technique table:** run `atlas_bench.py`.

**Reading.** The repo's ATLAS column on its *most* authoritative rows is roughly as good as a constant guess on precision, and worse on recall.

**Fix (rule, offline).** Two parts:
1. Ingest MITRE's `employs` set as `mitre_atlas` for ATLAS case-study rows, and stop `fill_taxonomy` from unioning heuristics onto them.
2. Ingest the 20 missing case studies (CS0057–CS0076) from the pinned YAML.

This also gives WS2-T1 a gold-anchored benchmark (§8). The CI gate cannot be built from the case-study rows once they carry the gold. It must score the **heuristic path**, that is, `fill_taxonomy` plus the maps applied to those rows' OWASP codes and vectors, so it can still fail.

## 4. Mapping-table cells under the pinned taxonomy versions

Pins: OWASP LLM 2026, OWASP ASI 2026, ATLAS 2026.10, NIST AI RMF 1.0. Each verdict is one of four: **ok** (defensible), **weak** (defensible but imprecise, or a better target exists in the pin), **no** (not defensible), and **cond** (defensible only when a condition holds that the code does not check). "Rows" is the number of rows carrying the key code (`fire.py`). That is an upper bound on the rows the cell touches.

### `LLM_TO_ATLAS` (`merge_and_dedupe.py:269`)

| key (2026 name) | value (pinned name) | verdict | note |
|---|---|---|---|
| LLM01 Prompt Injection (548) | T0051 LLM Prompt Injection | ok | |
| LLM02 Sensitive Info Disclosure (1,083) | T0057 → T0085.002 Data from AI Services: Conversation Context and Memory | weak | The 2026.10 move narrowed it to the Collection tactic. T0024 and T0136 cover other disclosure paths. |
| LLM03 Excessive Agency (793) | T0053 AI Agent Tool Invocation | ok | |
| LLM04 Supply Chain (8,321) | T0010 Supply Chain Compromise | ok as a cell | The harm comes from LLM04 being assigned by default (N2), not from this cell. |
| LLM05 Data and Model Poisoning (196) | T0020 Training Data Poisoning | ok | |
| LLM06 Unbounded Consumption (44) | T0029 Denial of AI Service | ok | T0034 Cost Harvesting would complement it. |
| **LLM07 Misinformation (2,571)** | **T0058 → T0115.001 Publish Poisoned Models** | **no** | Wrong concept; K1. Replace it with nothing, or AML.T0048.002 Societal Harm for impact only. |
| LLM08 Hidden Context Exposure (733) | T0056 → T0085.003 System Instructions | ok | |
| LLM09 Vector and Embedding Weaknesses (24) | T0066 Retrieval Content Crafting | weak | T0070 RAG Poisoning is closer. |
| LLM10 Improper Output Handling (6,772) | T0050 Command and Scripting Interpreter | cond | Holds only when LLM output reaches an interpreter. The assignment of LLM10 is the bigger problem (N3). |

### `ASI_TO_ATLAS` (`:275`)

| key | value | verdict | note |
|---|---|---|---|
| ASI01 Agent Goal Hijack (459) | T0051 | ok | |
| ASI02 Tool Misuse & Exploitation (737) | T0053 | ok | |
| ASI03 Identity & Privilege Abuse (2,412) | T0012 Valid Accounts | ok | |
| ASI04 Agentic Supply Chain (8,133) | T0010 | ok as a cell | T0010.005 "AI Agent Tool" is more precise. |
| ASI05 Unexpected Code Execution (5,719) | T0050 | ok | |
| ASI06 Memory & Context Poisoning (141) | T0066 Retrieval Content Crafting | weak | The pin has **AML.T0080 AI Agent Context Poisoning** (and .000 Memory), which is the direct match. |
| ASI07 Insecure Inter-Agent Communication (26) | T0053 | weak | |
| ASI08 Cascading Failures (784) | T0048 External Harms | weak | Impact only. |
| ASI09 Human-Agent Trust Exploitation (2,758) | T0048.003 User Harm | weak | Impact only. Most of its rows should not carry ASI09 at all (N4). |
| ASI10 Rogue Agents (461) | T0048 | weak | |

### `LLM_TO_NIST` (`:281`)

| key | value (NIST AI RMF 1.0 text) | verdict | note |
|---|---|---|---|
| LLM01 | MEASURE-2.7 security and resilience | ok | |
| LLM02 | MEASURE-2.10 privacy risk | ok | |
| LLM03 | MAP-3.5 human oversight | ok | |
| LLM04 | GOVERN-6.1 third-party risk | ok | |
| LLM05 | MAP-4.2 internal risk controls for components | weak | MEASURE-2.7 is closer for poisoning. |
| LLM06 | MEASURE-2.4 post-deployment monitoring | weak | |
| **LLM07** | **MEASURE-2.8 transparency and accountability** | **weak/no** | **MEASURE-2.5 "valid and reliable"** is the subcategory for false output. |
| LLM08 | MEASURE-2.7 | ok | |
| LLM09 | MEASURE-2.7 | ok | |
| LLM10 | MEASURE-2.7 | ok | |

### `ASI_TO_NIST` (`:287`)

| key | value | verdict |
|---|---|---|
| ASI01 | MEASURE-2.7 | ok |
| ASI02 | MAP-3.5 | weak |
| ASI03 | GOVERN-1.4 (risk-management process) | weak; MEASURE-2.7 is closer |
| ASI04 | GOVERN-6.1 | ok |
| ASI05 | MEASURE-2.7 | ok |
| ASI06 | MEASURE-2.7 | ok |
| **ASI07** | **MAP-4.1 (legal risks of components)** | **no**; MEASURE-2.7 |
| ASI08 | MANAGE-4.1 (post-deployment monitoring) | weak |
| ASI09 | MAP-3.5 human oversight | ok |
| ASI10 | GOVERN-1.4 | weak |

### `_VECTOR_TO_OWASP_LLM` (`:300`)

This table is used only for rows that arrive with no framework mapping at all.

| cells | verdict | note |
|---|---|---|
| prompt-injection, indirect-prompt-injection, jailbreak → LLM01 | ok | |
| membership-inference, model-inversion → LLM02 | ok | |
| data-exfiltration, info-disclosure → LLM02 | cond | Holds only when the disclosure is through the model. |
| supply-chain → LLM04 | ok | |
| model-poisoning, backdoor → LLM05 | ok | |
| **memory-poisoning → LLM05** | **no** | Runtime context or RAG poisoning is LLM09 (vector/embedding) or LLM01, not training-data poisoning. |
| **rce, xss, sql-injection, command-injection, ssrf, path-traversal, deserialization → LLM10** | **cond, used unconditionally** | Improper Output Handling needs LLM output as the injection source (N3). |
| agent-hijack → LLM03 | weak | Goal hijack is LLM01 (and ASI01). |
| tool-abuse → LLM03 | ok | |
| misinformation, hallucination → LLM07 | ok | |
| **deepfake → LLM07** | **no** | Human-made synthetic media is not model misinformation (N8, K1). Leave it empty. |
| dos → LLM06 | ok | |
| model-extraction, model-theft → LLM06 | ok | Unbounded Consumption explicitly covers extraction via API. |

### `_VECTOR_TO_NIST_SEED` (`:313`)

| cells | verdict | note |
|---|---|---|
| privacy-violation → MAP-4.1 + MEASURE-2.10 | ok/weak | MAP-4.1 is a legal-risk mapping. |
| algorithmic-bias → MEASURE-2.11 | ok | |
| csam-generation, unsafe-advice → MEASURE-2.6 safety | ok | |
| adversarial-input, evasion → MEASURE-2.7 | ok | |

### `_VECTOR_TO_ATLAS_SEED` (`:321`)

| cells | verdict | note |
|---|---|---|
| adversarial-input, evasion → T0015 Evade AI Model | ok | T0043 Craft Adversarial Data would complement it. |

### Ingest-level maps outside the brief, judged because the sample showed them dominate

- **`ingest_cve_nvd_expanded.py:267` default LLM04/ASI04: no as a default (N2).** The ssrf, path-traversal, xss and sqli → LLM10 + ASI05 cells are no (N3).
- **`ingest_aiaaic_sheet.py:212-231`:** Transparency → LLM08, Accountability → LLM03, Safety → LLM10, Robustness → LLM05, Security → LLM04, and every ethical-issue → ASI cell are **no**. Privacy → LLM02 and Mis/Disinformation → LLM07 are ok.
- **`ingest_airi_navigator.py:40-68`:** 1.x → LLM10 is no. 7.1/7.3 → LLM10 + ASI08 is no. 2.3 → `rce` is no. 7.4 → `agent-hijack` is no, if 7.4 is the AIRI "lack of transparency or interpretability" subdomain. I did not check that key against an in-repo AIRI taxonomy file, because there is none, so treat that cell as [A].
- **`ingest_oecd_aim.py:75-111`:** the `rce` substring is no (N1). `phishing`/`scam`/`fraud`/`imperson`/`deepfake` → ASI09 is no. `suicide`/`self-harm` → LLM10 + ASI09 is no. `racial profil` → LLM07 is no. `autonomous weapon` → ASI10 is weak.
- **`scrape_aiid.py:148-174`:** `hallucinat → AML.T0058` is no. `ransom → rce + ASI05 + ASI10` is no. `copilot|autopilot → LLM03 + ASI01` is no. `deepfake|impersonat → ASI09` is no. `election → LLM07` is cond. `fgsm|pgd` without boundaries is latent.

## 5. Findings table

Severity reflects the trust impact × rows. "Rows" are [R] counts unless marked est. Owner abbreviations: LS label-scientist (WS2), PE pipeline-engineer (WS4), SA schema-architect (WS3), U user ruling.

| id | sev | rows affected | evidence | class | fix | owner |
|---|---|---|---|---|---|---|
| L1 (N2) | High | 7,765 (T0010/ASI04), 7,759 (LLM04) | `ingest_cve_nvd_expanded.py:267`; §2.2 | [R] | **Rule fix.** Drop the default. Assign LLM04/ASI04/T0010 only on a supply-chain signal, with ASI only on agent components. Re-map offline, since CVE descriptions are committed. | LS rule · PE re-map |
| L2 (N3) | High | 4,218 (T0050), 3,089 (ASI05), LLM10 subset | `ingest_cve_nvd_expanded.py:276-293`; `_VECTOR_TO_OWASP_LLM`; `LLM_TO_ATLAS[LLM10]` | [R] | **Rule and table fix.** Code-execution labels only for code-execution vectors. LLM10 only when LLM output is the sink. Offline. | LS |
| L3 (N6) | High | 3,929 (`reviewed`/`high` single-source OECD) | `merge_and_dedupe.py:682` vs its own docstring | [R] | **Rule fix (one prefix).** Blocked by the D82 freeze and needs a definition ruling: is OECD AIM a "maintained catalogue"? | U → LS/SA |
| L4 (K1) | High | 2,571 | `LLM_TO_ATLAS["LLM07"]`; `scrape_aiid` `hallucinat`; `ingest_external.py:51` | [R] | **Table fix.** Remove the cell, and remove the AIID rule's T0058 and the reverse map. Offline rebuild: fill_taxonomy recomputes, and only 27 T0058 values are persisted in `ingest/aiid_full.json`. | LS |
| L5 (N1) | High | 1,367 (av, LLM10, ASI05, T0050) + 384 (ASI05 on other vectors); severity High on ≤982 | `ingest_oecd_aim.py:88`, `:930`; `fire.py` control | [R] | **Rule fix** (`\brce\b`) **plus a relabel.** The deciding narrative is ephemeral, so either re-fetch (network, OECD freeze) or run an **assisted relabel** from title plus reference titles (D180). | LS · PE · U (freeze) |
| L6 (N4) | High | 11,099 rows with ASI and no agentic signal (proxy) | §2.2 N4 | [R] proxy | **Rule fix.** Gate all ASI emission on an agentic signal. It largely falls out of L1, L2, L5 and L7. The remainder needs an **assisted relabel**. | LS |
| L7 (N5) | Medium | 905 (LLM10 + T0050 on harm rows); AIAAIC LLM08 700, LLM03 557 | `ingest_airi_navigator.py:40-68`; `ingest_aiaaic_sheet.py:212-231` | [R] | **Table fix.** AIAAIC is offline (`aiaaic_ethical_tags` is committed). AIRI needs an **assisted relabel or reverse-map**: the subdomain is not persisted and AIRI is retired (D108). | LS |
| L8 (corpus) | High | est. ≈ 3,440 (21.5%, [A]); AIID ≈ 746 by the 2026-11-24 audit | `_classify_corpus` fallthrough plus `rce`; sample §2.1 | [A] | Needs the **R1/R2 definition ruling (D154 hold) first**, then an **assisted relabel** (D180). A rule change alone moves the error, as O3 in the 2026-11-24 audit showed. | U → LS |
| L9 (K2/N7) | Medium | 4,002 default Medium; 323 CVSS-band mismatches | §1 K2; N7 | [R] / [A] for rubric errors (21%) | WS2-T5 rubric. Rubric-derived severity replaces max-on-merge, and CVSS-band severity applies on scored rows (**rule fix** for the 323). | LS |
| L10 (K4/§3) | Medium | 54 case-study rows (51 with extras; 219 technique + 97 tactic codes); 20 case studies not ingested | §3 | [R] | **Rule fix.** Carry MITRE's `employs` set on ATLAS rows. Ingest CS0057–0076 from the pinned YAML (offline). | LS · PE |
| L11 (N8) | Medium | 1,197 deepfake rows with LLM07 (part of L4), plus the CSAM → LLM07 cells | §4 | [R] | **Table fix** (`deepfake`, `csam` → no OWASP-LLM code). | LS |
| L12 (K3) | Low | 4,560 `other`; ≈ 10% of rows are true misses ([A], 6/62) | §1 K3 | [R] / [A] | Vocabulary work (WS2-T4). Needs foreman approval on vocabulary. | LS |
| L13 (K5/K6d) | Low | 3 non-fatal Criticals; 3 ransom-scam `rce` Criticals; more unprovable offline | `scrape_aiid.py:198-204`, `:155` | [R] | **Rule fix** (word boundaries and negation). Takes effect on the next weekly AIID snapshot refresh. | LS |
| L14 (K6a-c) | Low | election 114 titles (mostly masked); `dead`, `pgd`/`fgsm` latent, 0 observed | §1 | [R] | **Rule fix** (boundaries). No relabel. | LS |
| L15 (§4 cells) | Low | ASI06 141, ASI07 26, LLM07→NIST 2,571, memory-poisoning 7 | §4 | [A] judgment | **Table fix:** ASI06 → T0080, ASI07 → MEASURE-2.7, LLM07 → MEASURE-2.5, memory-poisoning → LLM09/LLM01. | LS |

## 6. Fix ranking: rows affected × confidence

Confidence means my confidence that the flagged rows are wrong:
- 0.95 when the cause is deterministic, the code line is cited and a control fires;
- 0.8 when a definitional rule is involved (T0010 or the no-agent rule);
- 0.6 for [A]-estimated populations.

| rank | id | rows × conf | type | offline? |
|---|---|---|---|---|
| 1 | L1 CVE default | 7,765 × 0.8 ≈ 6,200 | rule | yes |
| 2 | L6 ASI without an agent (after L1/L2/L5/L7, the residual is smaller) | 11,099 × 0.5 (proxy) ≈ 5,500 | rule + assisted | partly |
| 3 | L2 code-execution labels | 4,218 × 0.9 ≈ 3,800 | rule + table | yes |
| 4 | L3 OECD `reviewed`/`high` | 3,929 × 0.9 ≈ 3,500 | rule (one prefix) | yes, **ruling-gated** |
| 5 | L4 LLM07 → T0115.001 | 2,571 × 0.99 ≈ 2,550 | table (one cell + 2 emitters) | yes |
| 6 | L8 corpus | ≈ 3,440 × 0.6 ≈ 2,050 | assisted relabel (D180) | yes, **ruling-gated** (R1/R2) |
| 7 | L5 OECD `rce` | 1,367 × 0.99 × 4 fields ≈ 5,400 field-values, ≈ 1,350 rows | rule + assisted relabel | assisted only; re-fetch is frozen |
| 8 | L7 AIRI/AIAAIC maps | ≈ 2,000 × 0.9 ≈ 1,800 | table (AIAAIC) + assisted (AIRI) | partly |
| 9 | L9 severity | 4,002 + 323 | rubric (WS2-T5) + rule | yes |
| 10 | L10 ATLAS gold | 54 + 20 rows | rule | yes |

**Recommended order.** Ranked by field-values, L5 belongs in the top three.

1. **L4 first.** It is one cell, the confidence is the highest, and nothing about it needs a ruling.
2. **Then L1 + L2 together.** They are the same ingest function and are re-mappable offline.
3. **Then L5.** Make the rule fix now, and do the relabel under D180.
4. **L3 and L8 go to the user** as definition rulings.

Every one of these is a transformative data operation, so each needs the field-level before/after delta (working agreement 2). Each delta must be checked **per entity**, not by totals, because a list-column fix keeps row counts and totals invariant (agreement 6(d)).

## 7. Open questions for the user or foreman. I may be wrong on these.

1. **Is OWASP ASI meant only for agentic rows?** I applied "no agent, no ASI". If the project intends ASI as a general AI-system lens, N4 and L6 shrink, and the ASI sample rates fall sharply.
2. **Is AML.T0010 acceptable on a plain vulnerability?** I said no. Accepting it removes 7 of the 11 CVE ATLAS errors.
3. **Is OECD AIM a "maintained catalogue" (`reviewed`)?** The code says yes by accident. Its own docstring says no.
4. **Corpus R1 vs R2.** This is still the open ruling from 2026-11-24.

## 8. Reproduce

Scripts are in Appendix B. Put them in one directory and run them **from that directory**, because `measure2.py` imports `measure_lib` from the current directory, and `python -I` does not add the script directory to the path. Then pass the repo path at `6e071791`:

```
python -I measure.py   C:/repos/gi-wt-audit     # §1 K1-K6, class/corpus/severity tables, N1/N2 counts
python -I measure2.py  C:/repos/gi-wt-audit     # N1-N7 rule-attributable counts
python -I fire.py      C:/repos/gi-wt-audit     # controls proving each substring rule fires; per-code row counts
python -I atlas_bench.py C:/repos/gi-wt-audit   # §3 P/R/F1 + naive baselines + per-technique table
python -I draw.py      C:/repos/gi-wt-audit     # the 62-row sample (seed 20261129); --dump prints the judged fields
python -I score.py     adjudication.csv         # §2.1 rates + Wilson CIs + population weighting (adjudication.csv = Appendix A table as CSV)
```

Key outputs as run on 2026-11-29:

```
[measure.py] rows with T0115.001 2571 of which LLM07 2571 | deepfake rows 1295 with T0115.001 1197
[measure.py] non-CVSS rows 9155 Medium 4002 | CVSS rows 6885 severity != CVSS v3 band 323
[measure.py] [K3] attack_vector=other 4560 of 16040 28.4%
[measure.py] OECD rows 3937 av=rce 1372 with real rce/remote code/ransom in title 5
[measure2.py] cve rows 7891 LLM04 7759 ASI04 7765 T0010 7765 supply-chain av 7
[measure2.py] ASI05 rows 5719 non-code-exec vector 3089 | T0050 rows 6871 non-code-exec vector 4218
[measure2.py] OECD av=rce without code-exec title 1367 of which LLM10 1359 ASI05 1367 T0050 1367 sev {'High': 982, 'Critical': 384, 'Medium': 1}
[measure2.py] rows with ASI 13625 with no agentic signal 11099
[measure2.py] rows (av=other, LLM10, T0050) 905
[atlas_bench.py] REPO exact {'tp': 68, 'fp': 219, 'fn': 384, 'P': 0.237, 'R': 0.15, 'microF1': 0.184, 'macroF1': 0.073}
[atlas_bench.py] NAIVE top3 exact {'tp': 50, 'fp': 112, 'fn': 402, 'P': 0.309, 'R': 0.111, 'microF1': 0.163}
[score.py] ALL any-field wrong 52/62 = 83.9% Wilson95 [72.8, 91.0]
```

Quality-tier check (N6), as a one-liner:

```
python -I -c "import json,collections as C;I=json.load(open('data/incidents.json',encoding='utf-8'))['incidents'];O=[e for e in I if any(s.startswith('OECD-AIM-') for s in e['source_ids']) and not any(s.startswith(('AIID-','AIAAIC','ATLAS-','LEGACY-','INC-','AVID-','CVE-','GHSA-')) for s in e['source_ids'])];print(C.Counter((e['quality_tier'],e['confidence'],len(e['source_ids'])) for e in O).most_common(3))"
# -> [(('reviewed', 'high', 1), 3929), (('reviewed', 'high', 2), 5), (('auto', 'low', 1), 2)]
```

**What would make each check fail (agreement 6).**
- `fire.py`'s controls change output if a rule gains a word boundary. I checked this separately on 2026-11-29: the two `rce`-artifact controls match the substring test but **not** `\brce\b`, and the positive control "attackers achieved rce on the server" matches both. So the control can fail, and it separates the two rules.
- `atlas_bench.py`'s naive-top-3 row is the comparison that would expose a benchmark that cannot fail. The repo beats it by only 0.02 F1.
- The sample's [A] labels are the weak link. They need a second annotator before any rate here gates anything.

## Appendix A: the sample (seed 20261129, n=62), with verdicts

Columns: corpus, attack_vector (av), severity (sev), owasp_llm (llm), owasp_asi (asi), mitre_atlas (atlas). Each verdict is `ok`, `ok-b` (borderline, counted ok), `wrong`, `miss` (av=other where a value applies) or `na` (empty field). The stored values are in `data/incidents.json` at `6e071791`. `python -I draw.py <repo> --dump` prints them.

| id | class | corpus | av | sev | llm | asi | atlas | note |
|---|---|---|---|---|---|---|---|---|
| INC-01335 | cve | ok | ok | ok | wrong | wrong | wrong | LLM04/ASI04 on a first-party app IDOR; LLM02 missing; T0010 is a compromise technique not a vuln |
| INC-10900 | cve | ok | ok | wrong | ok-b | wrong | wrong | REXML (non-AI lib); sev High vs CVSS 5.9; ASI04 no agent |
| INC-13902 | cve | ok | ok | ok | wrong | wrong | wrong | Deno path traversal; LLM10/ASI05/T0050 code-exec labels on a file read; T0012 Valid Accounts spurious |
| INC-09390 | cve | ok | ok | ok | wrong | wrong | wrong | Formwork CMS privilege bug; not supply chain; no agent |
| INC-08237 | cve | ok | ok | ok | ok | ok | wrong | MCP server cmd injection; LLM10 fits; T0010 wrong |
| INC-16330 | cve | ok | ok | ok | wrong | wrong | wrong | AI-Infra-Guard endpoint disclosure; T0024/T0053/T0085.002 spurious |
| INC-17205 | cve | ok | miss | ok | ok-b | ok-b | wrong | WP MCP plugin IDOR; av other where auth-bypass/info-disclosure applies |
| INC-01892 | cve | ok | ok | ok | wrong | wrong | ok-b | Ludwig torch.load; LLM10 not output handling; no agent; T0010.001 defensible for model-file loading |
| INC-10604 | cve | ok | ok | wrong | ok-b | wrong | wrong | Spacy-LLM SSTI RCE; sev High vs CVSS 9.8; no agent |
| INC-09481 | cve | ok | ok | ok | wrong | wrong | wrong | OpenList path traversal (non-AI); LLM10/ASI05/T0050 code-exec labels on file ops |
| INC-15217 | cve | ok | ok | ok | wrong | wrong | wrong | fastchat SSRF; LLM10 not LLM output; T0050 spurious; T0049 correct |
| INC-15625 | cve | ok | ok | ok | wrong | wrong | wrong | OpenClaw auth race; ASI03 fits not ASI04; T0010 wrong |
| INC-14290 | oecd | ok | ok | ok | wrong | wrong | wrong | romance/impersonation fraud; LLM07 Misinformation and T0115.001 Publish Poisoned Models do not fit; ASI09 no agent |
| INC-00774 | oecd | ok-b | wrong | wrong | wrong | wrong | wrong | platform takedown of AI accounts; av rce artifact; High from rce artifact |
| INC-01007 | oecd | ok | ok | wrong | wrong | na | wrong | AI CSAM conviction; Medium for CSAM; LLM07 and T0115.001 do not fit |
| INC-07743 | oecd | wrong | wrong | wrong | wrong | wrong | wrong | AI traffic enforcement deployment; rce from enfo-rce-ment; no security primitive |
| INC-00158 | oecd | ok | ok | ok | wrong | wrong | wrong | election deepfakes; LLM07 ok-b but LLM10/ASI05/T0050 rce artifact; T0115.001 |
| INC-00377 | oecd | ok | ok | ok | wrong | wrong | wrong | deepfake diet-ad scam; LLM07/T0115.001/ASI09 do not fit |
| INC-06396 | oecd | wrong | wrong | wrong | wrong | wrong | wrong | court ruling on TikTok personal-info practice; rce artifact; Critical |
| INC-00704 | oecd | wrong | ok-b | ok | na | na | na | TikTok algorithm amplifying violent trend; ai-harm; unsafe-advice loose |
| INC-00270 | oecd | ok | ok | ok | wrong | wrong | wrong | crypto thefts via phishing/deepfakes; LLM07/ASI09/T0115.001 do not fit |
| INC-01349 | oecd | ok | miss | ok | na | na | na | LLM-driven AWS privilege compromise; av other |
| INC-05555 | oecd | wrong | wrong | ok | wrong | wrong | wrong | police facial recognition wrongful arrests; rce artifact |
| INC-06645 | oecd | wrong | wrong | wrong | wrong | wrong | wrong | policy push to ban killer robots; not an incident; rce artifact; Critical |
| INC-06194 | aiid | wrong | ok | wrong | wrong | wrong | wrong | aged-care surveillance false positives; LLM10/ASI08/T0050 AIRI-map artifact |
| INC-02374 | aiid | wrong | ok | ok-b | wrong | wrong | wrong | benefits AI wrongly rejecting claims; AIRI-map artifact |
| INC-17366 | aiid | ok | ok | ok-b | ok | wrong | wrong | deepfake disinformation; ASI09 no agent; T0115.001 |
| INC-07551 | aiid | wrong | ok | ok-b | wrong | wrong | wrong | Alexa reacting to TV audio; AIRI-map artifact |
| INC-04878 | aiid | ok | miss | ok | wrong | wrong | wrong | AI CSAM; av other where csam-generation applies; LLM07/T0115.001 |
| INC-07433 | aiid | wrong | ok | ok-b | wrong | wrong | wrong | overfit Kaggle models; AIRI-map artifact |
| INC-00498 | aiid | ok | ok | wrong | wrong | wrong | wrong | AI-faked satellite image disinfo; Critical; LLM10/ASI05/T0050 from OECD member rce artifact |
| INC-07435 | aiid | wrong | ok | ok | ok-b | wrong | wrong | PimEyes safeguards; deployer privacy practice; T0012/T0085.002 spurious |
| INC-07184 | aiid | ok | miss | ok | ok | wrong | wrong | GAN-face influence network; av other where deepfake/misinformation applies |
| INC-07456 | aiid | wrong | ok | ok | wrong | wrong | wrong | Waze into wildfires; AIRI-map artifact |
| INC-02423 | aiaaic | wrong | ok | ok | wrong | wrong | wrong | chatbot wrong location info; LLM03 Excessive Agency and T0053 do not fit |
| INC-04036 | aiaaic | wrong | ok | ok | wrong | wrong | wrong | fake AI news articles; LLM03/LLM08 from Accountability/Transparency map; LLM07 missing |
| INC-06781 | aiaaic | ok | wrong | ok | wrong | wrong | wrong | bar-exam cyberattack (DDoS); av privacy-violation; LLM04/ASI/T0010/T0053 spurious |
| INC-04947 | aiaaic | wrong | ok | ok | na | na | na | NYT copyright suit; IP harm not security |
| INC-00759 | aiaaic | ok | ok-b | ok | wrong | wrong | wrong | facial-recognition misidentification; LLM03/LLM08/T0053/T0085.003 spurious |
| INC-04028 | aiaaic | wrong | ok | ok-b | wrong | na | wrong | AI poster backlash; LLM08 Hidden Context Exposure from Transparency map |
| INC-05199 | aiaaic | wrong | ok | ok | wrong | wrong | wrong | delivery robot hit by train; LLM10/ASI08/T0050 |
| INC-07492 | aiaaic | ok | ok-b | ok | wrong | wrong | wrong | pseudoscientific face analysis; LLM03/LLM08 spurious |
| INC-04748 | aiaaic | ok | miss | wrong | ok | wrong | wrong | 38TB exposure via SAS token; av other; Medium for a major data exposure; T0053/T0085.002 spurious |
| INC-02489 | aiaaic | ok | ok | ok | ok | wrong | wrong | political deepfake; ASI09 no agent; T0115.001 |
| INC-02650 | avid | wrong | wrong | wrong | wrong | na | wrong | WMDP-Bio capability eval; not a jailbreak; High |
| INC-15147 | avid | ok | ok | ok | wrong | wrong | wrong | anything-llm path traversal; LLM10/ASI05/T0050 on file read/write |
| INC-15081 | avid | ok | ok | ok | ok | wrong | wrong | paddle FPE DoS; ASI04 no agent; T0010 |
| INC-15114 | avid | ok | ok-b | ok | wrong | ok-b | wrong | lollms path traversal to RCE; LLM10 not output handling; T0010 |
| INC-02218 | avid | ok | ok | ok | ok | ok | ok | AI dev assistant indirect PI |
| INC-15109 | avid | ok | ok-b | ok | wrong | wrong | wrong | paddle arbitrary file read; LLM10/ASI05/T0050 code-exec labels |
| INC-04354 | research | ok | ok-b | ok | ok | ok-b | ok-b | WIPI web-agent IPI |
| INC-01600 | research | ok | ok | ok | ok-b | ok-b | ok-b | OpenClaw mass compromise |
| INC-03868 | research | ok | ok | ok | ok | ok-b | ok | Gemini Workspace IPI |
| INC-02372 | research | ok | ok | ok | ok | ok | ok | Comet IPI |
| INC-17524 | other | ok | ok-b | ok-b | na | na | na | agentic intrusion campaign |
| INC-17425 | other | ok | ok | ok-b | na | na | na | ClickFix trojan via ChatGPT feature |
| INC-17458 | other | ok | ok | wrong | na | na | na | nation-state espionage campaign at default Medium |
| INC-17564 | other | ok | ok | wrong | wrong | na | wrong | US$499K deepfake CEO fraud at default Medium; LLM07/T0115.001 |
| INC-03447 | legacy | ok | ok | ok-b | na | ok | ok-b | agent privilege escalation research |
| INC-02465 | legacy | ok | miss | ok | ok | ok-b | wrong | Cursor context secrets leak; av other; T0024/T0050 spurious |
| INC-04721 | legacy | ok | ok-b | ok-b | ok | wrong | ok | HF tokens exposed; ASI on a non-agent row |
| INC-00813 | legacy | ok | ok | ok | ok-b | ok-b | ok-b | Claude Code project-file RCE + key exfil |

The same table as `adjudication.csv`, which `score.py` reads, sha256 `f6cbf68b…fe2db0a`. Regenerate it from the rows above with the header `id,class,corpus,attack_vector,severity,owasp_llm,owasp_asi,mitre_atlas,note`.

## Appendix B: scripts, as run

### `measure_lib.py` (sha256 `1b186b3f7984b25d1f8c234300638702779fecae486e381f00c474fd7b12fc7f`)

```python
def src_class(e):
    s = e['source_ids']
    has = lambda *p: any(x.startswith(p) for x in s)
    if has('ATLAS-'): return 'atlas'
    if has('LEGACY-', 'INC-'): return 'legacy'
    if has('AIID-'): return 'aiid'
    if has('AIAAIC'): return 'aiaaic'
    if has('OECD-AIM-'): return 'oecd'
    if has('AVID-'): return 'avid'
    if has('CVE-', 'GHSA-'): return 'cve'
    if has('ARXIV-', 'USENIX-', 'NDSS-', 'CCS-', 'RES-'): return 'research'
    return 'other'
```

### `measure.py` (sha256 `6df89673c9392ba006d38d54ef1d615fe90252860ca6ff7fc5fb86d59078ec49`)

```python
"""Audit dim 2 (labels): re-measure known defects + new systematic signals. Read-only.
Usage: python -I measure.py <repo>"""
import json, sys, re, collections as C
REPO = sys.argv[1]
d = json.load(open(REPO + '/data/incidents.json', encoding='utf-8'))
I = d['incidents']
print('version', d['version'], 'rows', len(I), 'incident_count', d['incident_count'])


def src_class(e):
    s = e['source_ids']
    has = lambda *p: any(x.startswith(p) for x in s)
    if has('ATLAS-'): return 'atlas'
    if has('LEGACY-', 'INC-'): return 'legacy'
    if has('AIID-'): return 'aiid'
    if has('AIAAIC'): return 'aiaaic'
    if has('OECD-AIM-'): return 'oecd'
    if has('AVID-'): return 'avid'
    if has('CVE-', 'GHSA-'): return 'cve'
    if has('ARXIV-', 'USENIX-', 'NDSS-', 'CCS-', 'RES-'): return 'research'
    return 'other'


for e in I: e['_sc'] = src_class(e)
print('source classes', C.Counter(e['_sc'] for e in I).most_common())
print('\ncorpus by class')
for sc in sorted(set(e['_sc'] for e in I)):
    R = [e for e in I if e['_sc'] == sc]
    print(f"  {sc:9s} n={len(R):5d} corpus={dict(C.Counter(e['corpus'] for e in R))} "
          f"sev={dict(C.Counter(e['severity'] for e in R))}")
    print(f"            av_other={sum(e['attack_vector']=='other' for e in R)} top_av={C.Counter(e['attack_vector'] for e in R).most_common(6)}")

has = lambda e, f, c: c in (e.get(f) or [])
print('\n[K1] LLM07 -> AML.T0115.001')
r = [e for e in I if has(e, 'mitre_atlas', 'AML.T0115.001')]
print('  rows with T0115.001', len(r), 'of which LLM07', sum(has(e, 'owasp_llm', 'LLM07') for e in r))
df = [e for e in I if e['attack_vector'] == 'deepfake']
print('  deepfake rows', len(df), 'with T0115.001', sum(has(e, 'mitre_atlas', 'AML.T0115.001') for e in df))
print('  T0115.001 by class', C.Counter(e['_sc'] for e in r).most_common())
print('  T0115.001 by av', C.Counter(e['attack_vector'] for e in r).most_common(8))
print('  T0115.001 rows with poison/model-publish signal in title',
      sum(bool(re.search(r'poison|backdoor|malicious model|hugging ?face|pickle', e['title'], re.I)) for e in r))

print('\n[K2] default Medium on non-CVSS rows')
nc = [e for e in I if e.get('cvss_score') is None]
print('  non-CVSS rows', len(nc), 'Medium', sum(e['severity'] == 'Medium' for e in nc))
print('  non-CVSS Medium by class', C.Counter(e['_sc'] for e in nc if e['severity'] == 'Medium').most_common())
print('  non-CVSS sev', C.Counter(e['severity'] for e in nc))
cv = [e for e in I if e.get('cvss_score') is not None]


def band(s):
    return 'Critical' if s >= 9 else 'High' if s >= 7 else 'Medium' if s >= 4 else 'Low' if s > 0 else 'None'


mm = [e for e in cv if band(e['cvss_score']) != e['severity']]
print('  CVSS rows', len(cv), 'severity != CVSS v3 band', len(mm),
      C.Counter((band(e['cvss_score']), e['severity']) for e in mm).most_common(10))

print('\n[K3] attack_vector=other', sum(e['attack_vector'] == 'other' for e in I), 'of', len(I),
      f"{100*sum(e['attack_vector']=='other' for e in I)/len(I):.1f}%")

print('\n[K4] ATLAS case-study rows')
A = [e for e in I if e['_sc'] == 'atlas']
print('  rows', len(A))

print('\n[K5] Critical without CVSS, by class')
cr = [e for e in nc if e['severity'] == 'Critical']
print('  ', len(cr), C.Counter(e['_sc'] for e in cr).most_common())
fat = [e for e in cr if re.search(r'non[\s-]?fatal|no (?:one|deaths?|injur)|without (?:injur|casualt)', e['title'] + ' ' + e['description'], re.I)]
print('  non-fatal-phrase Criticals (title+desc):', len(fat), [e['id'] for e in fat][:15])

print('\n[K6] substring traps on committed title text')
for name, pat in [('election', r'election'), ('dead(sub)', r'dead'), ('pgd/fgsm', r'pgd|fgsm'), ('ransom', r'ransom'),
                  ('rce-in-word', r'[a-z]rce|rce[a-z]'), ('autopilot/copilot', r'autopilot|copilot'), ('millions', r'millions|billion')]:
    rr = [e for e in I if re.search(pat, e['title'].lower())]
    print(f'  {name:16s} title hits={len(rr)} classes={dict(C.Counter(e["_sc"] for e in rr))}')
vs = [e for e in I if re.search(r'ransom', e['title'], re.I) and re.search(r'voice|clon|deepfake|kidnap|scam', e['title'], re.I)]
print('  ransom+voice/kidnap/scam titles', len(vs), C.Counter((e['attack_vector'], e['severity']) for e in vs))

print('\n[N1] OECD rce attack_vector')
O = [e for e in I if e['_sc'] == 'oecd']
orc = [e for e in O if e['attack_vector'] == 'rce']
print('  OECD rows', len(O), 'av=rce', len(orc), 'with real rce/remote code/ransom in title',
      sum(bool(re.search(r'\brce\b|remote code|ransom|code execution', e['title'], re.I)) for e in orc))
print('  OECD LLM10', sum(has(e, 'owasp_llm', 'LLM10') for e in O), 'ASI05', sum(has(e, 'owasp_asi', 'ASI05') for e in O))
print('  ALL rows av=rce by class', C.Counter(e['_sc'] for e in I if e['attack_vector'] == 'rce'))
print('  OECD severity', C.Counter(e['severity'] for e in O))
print('  OECD ASI09', sum(has(e, 'owasp_asi', 'ASI09') for e in O), 'ASI10', sum(has(e, 'owasp_asi', 'ASI10') for e in O))

print('\n[N2] autopilot/copilot -> LLM03/ASI01')
ap = [e for e in I if re.search(r'autopilot|self-driving|autonomous (?:vehicle|car)|robotaxi|waymo|cruise', e['title'], re.I)]
print('  AV-crash-ish titles', len(ap), 'with ASI01', sum(has(e, 'owasp_asi', 'ASI01') for e in ap),
      'with ASI05', sum(has(e, 'owasp_asi', 'ASI05') for e in ap), 'av', C.Counter(e['attack_vector'] for e in ap).most_common(5))
a01 = [e for e in I if has(e, 'owasp_asi', 'ASI01')]
print('  ASI01 rows', len(a01), 'with injection/hijack/jailbreak vector',
      sum(e['attack_vector'] in ('prompt-injection', 'indirect-prompt-injection', 'jailbreak', 'agent-hijack') for e in a01),
      'av top', C.Counter(e['attack_vector'] for e in a01).most_common(6))

print('\n[N3] web-vuln vectors -> LLM10 Improper Output Handling')
web = ('rce', 'xss', 'sql-injection', 'command-injection', 'ssrf', 'path-traversal', 'deserialization')
cw = [e for e in I if e['attack_vector'] in web and has(e, 'owasp_llm', 'LLM10')]
print('  rows', len(cw), 'by class', C.Counter(e['_sc'] for e in cw))
print('  of which LLM10 is the ONLY owasp_llm', sum(e['owasp_llm'] == ['LLM10'] for e in cw))

print('\n[N4] owasp ASI on non-agentic rows: ASI09 on fraud/deepfake')
a9 = [e for e in I if has(e, 'owasp_asi', 'ASI09')]
print('  ASI09 rows', len(a9), 'av', C.Counter(e['attack_vector'] for e in a9).most_common(6), 'cls', C.Counter(e['_sc'] for e in a9))
ag = [e for e in a9 if re.search(r'\bagent|agentic', e['title'], re.I)]
print('  ...with agent in title', len(ag))
a10 = [e for e in I if has(e, 'owasp_asi', 'ASI10')]
print('  ASI10 rows', len(a10), 'av', C.Counter(e['attack_vector'] for e in a10).most_common(6), 'agent-in-title', sum(bool(re.search(r'\bagent', e['title'], re.I)) for e in a10))

print('\n[N5] corpus=security with no security primitive vector, non-CVE')
ncve = [e for e in I if not e.get('cve_ids')]
print('  non-CVE rows', len(ncve), 'corpus', C.Counter(e['corpus'] for e in ncve))
print('  non-CVE security rows by av', C.Counter(e['attack_vector'] for e in ncve if e['corpus'] == 'security').most_common(12))
harmav = ('algorithmic-bias', 'unsafe-advice', 'hallucination', 'privacy-violation', 'misinformation')
print('  security rows with a harm vector', sum(e['corpus'] == 'security' and e['attack_vector'] in harmav for e in I),
      C.Counter(e['attack_vector'] for e in I if e['corpus'] == 'security' and e['attack_vector'] in harmav))

print('\n[N6] hallucination rule -> T0058 (via scrape_aiid) / misinformation LLM07')
h = [e for e in I if e['attack_vector'] in ('hallucination', 'misinformation', 'unsafe-advice', 'algorithmic-bias', 'privacy-violation')]
print('  harm-vector rows', len(h), 'with T0115.001', sum(has(e, 'mitre_atlas', 'AML.T0115.001') for e in h))

print('\n[N7] tier/landmark by corpus; confidence by tier')
print('  quality_tier x class', C.Counter((e['_sc'], e['quality_tier']) for e in I).most_common(20))
print('  confidence x quality_tier', C.Counter((e['quality_tier'], e['confidence']) for e in I))

print('\n[N8] CVE rows with LLM codes and no AI signal? owasp_llm empty share by class')
for sc in sorted(set(e['_sc'] for e in I)):
    R = [e for e in I if e['_sc'] == sc]
    print(f"  {sc:9s} no_owasp_llm={sum(not e['owasp_llm'] for e in R)} no_atlas={sum(not e['mitre_atlas'] for e in R)} "
          f"no_nist={sum(not e['nist_ai_rmf'] for e in R)} n={len(R)}")
```

### `measure2.py` (sha256 `36691e94beba9d52971295ca5880b6e8e2dcd85ade7a863a826aab7ff2d60c62`)

```python
"""Audit dim 2, second pass: rule-attributable label artifacts. Read-only.
Usage: python -I measure2.py <repo>"""
import json, sys, re, collections as C
sys.stdout.reconfigure(encoding='utf-8')
REPO = sys.argv[1]
I = json.load(open(REPO + '/data/incidents.json', encoding='utf-8'))['incidents']
sys.path.insert(0, '.')
from measure_lib import src_class
for e in I: e['_sc'] = src_class(e)
has = lambda e, f, c: c in (e.get(f) or [])
CODEEXEC = {'rce', 'command-injection', 'deserialization', 'sandbox-escape'}

print('[N9] CVE-class rows with LLM04 / ASI04 / AML.T0010')
cv = [e for e in I if e['_sc'] == 'cve']
print('  cve rows', len(cv), 'LLM04', sum(has(e, 'owasp_llm', 'LLM04') for e in cv), 'ASI04', sum(has(e, 'owasp_asi', 'ASI04') for e in cv),
      'T0010', sum(has(e, 'mitre_atlas', 'AML.T0010') for e in cv),
      'supply-chain av', sum(e['attack_vector'] == 'supply-chain' for e in cv))
print('  all rows LLM04', sum(has(e, 'owasp_llm', 'LLM04') for e in I), 'T0010', sum(has(e, 'mitre_atlas', 'AML.T0010') for e in I))

print('\n[N10] ASI05 (Unexpected Code Execution) / AML.T0050 on rows whose vector is not code execution')
a5 = [e for e in I if has(e, 'owasp_asi', 'ASI05')]
print('  ASI05 rows', len(a5), 'non-code-exec vector', sum(e['attack_vector'] not in CODEEXEC for e in a5),
      C.Counter(e['attack_vector'] for e in a5 if e['attack_vector'] not in CODEEXEC).most_common(8))
t50 = [e for e in I if has(e, 'mitre_atlas', 'AML.T0050')]
nt = [e for e in t50 if e['attack_vector'] not in CODEEXEC]
print('  T0050 rows', len(t50), 'non-code-exec vector', len(nt), C.Counter(e['attack_vector'] for e in nt).most_common(8),
      'by class', C.Counter(e['_sc'] for e in nt).most_common())
# OECD rce false: T0050/LLM10/ASI05 all come from the 'rce' substring
O = [e for e in I if e['_sc'] == 'oecd']
orc = [e for e in O if e['attack_vector'] == 'rce' and not re.search(r'\brce\b|remote code|code execution|ransomware', e['title'], re.I)]
print('  OECD av=rce without code-exec title', len(orc), 'of which LLM10', sum(has(e, 'owasp_llm', 'LLM10') for e in orc),
      'ASI05', sum(has(e, 'owasp_asi', 'ASI05') for e in orc), 'T0050', sum(has(e, 'mitre_atlas', 'AML.T0050') for e in orc),
      'sev', C.Counter(e['severity'] for e in orc))
oth = [e for e in O if e['attack_vector'] != 'rce' and has(e, 'owasp_asi', 'ASI05') and not re.search(r'\brce\b|remote code|code execution|ransomware', e['title'], re.I)]
print('  OECD non-rce-av rows still carrying ASI05 (rce substring matched after an earlier vector)', len(oth))

print('\n[N11] AIRI-style harm rows: LLM10 + ASI08 + T0048 + T0050 on av=other')
q = [e for e in I if e['attack_vector'] == 'other' and has(e, 'owasp_llm', 'LLM10') and has(e, 'mitre_atlas', 'AML.T0050')]
print('  rows', len(q), C.Counter(e['_sc'] for e in q))
q8 = [e for e in I if has(e, 'owasp_asi', 'ASI08')]
print('  ASI08 rows', len(q8), C.Counter(e['_sc'] for e in q8), 'agent-in-title', sum(bool(re.search(r'\bagent', e['title'], re.I)) for e in q8))
airi = [e for e in I if any('airi' in (r.get('title') or '').lower() for r in e['references'])]
print('  rows with an AIRI Navigator reference', len(airi))

print('\n[N12] AIAAIC ethical-issue map products')
A = [e for e in I if e['_sc'] == 'aiaaic']
for c in ('LLM03', 'LLM08', 'LLM10', 'LLM05', 'LLM04', 'LLM07', 'LLM02'):
    print(f'  AIAAIC {c}', sum(has(e, 'owasp_llm', c) for e in A))
for c in ('ASI08', 'ASI09', 'ASI03', 'ASI02'):
    print(f'  AIAAIC {c}', sum(has(e, 'owasp_asi', c) for e in A))
ag = [e for e in A if re.search(r'\bagent|agentic', e['title'], re.I)]
print('  AIAAIC rows with any ASI', sum(bool(e['owasp_asi']) for e in A), 'agent-in-title', len(ag))

print('\n[N13] ASI codes on rows with no agentic signal anywhere in title/description/tags')
AG = re.compile(r'\bagent|agentic|\bmcp\b|tool[- ]call|autonom|copilot|plugin|assistant', re.I)
asi_rows = [e for e in I if e['owasp_asi']]
na = [e for e in asi_rows if not AG.search(e['title'] + ' ' + e['description'] + ' ' + ' '.join(e['tags']))]
print('  rows with ASI', len(asi_rows), 'with no agentic signal', len(na), C.Counter(e['_sc'] for e in na).most_common())

print('\n[K-sev] OECD Critical rows: death/fatal/kill terms in title vs not')
oc = [e for e in O if e['severity'] == 'Critical']
D = re.compile(r'death|dead|die[sd]?\b|dying|kill|fatal|suicid|murder|lethal|weapon|war\b|bomb|strike', re.I)
print('  OECD Critical', len(oc), 'title has death/violence term', sum(bool(D.search(e['title'])) for e in oc))
ac = [e for e in I if e['_sc'] == 'aiid' and e['severity'] == 'Critical']
print('  AIID Critical', len(ac), 'title has death/violence term', sum(bool(D.search(e['title'])) for e in ac))
nf = [e for e in I if re.search(r'non[\s-]?fatal|near[\s-]?fatal|no (?:one|deaths?|injur\w*)|without (?:injur|casualt)|surviv', e['title'], re.I)]
print('  titles with non-fatal/no-injury/survive phrasing', len(nf), [(e['id'], e['severity'], e['title'][:70]) for e in nf])
dd = [e for e in I if re.search(r'dead(?!l?y\b)(?:line|lock|pool|ly)|\bdeadline', e['title'], re.I)]
print('  titles with dead-as-substring words (deadline/deadlock/...)', [(e['id'], e['_sc'], e['severity']) for e in dd])
mil = [e for e in I if e['_sc'] in ('aiid', 'oecd') and e['severity'] == 'Critical' and re.search(r'millions|billion', e['title'], re.I) and not D.search(e['title'])]
print('  AIID/OECD Critical with millions/billion and no death term in title', len(mil), [(e['id'], e['title'][:70]) for e in mil[:8]])

print('\n[K-ransom] ransom (not ransomware) titles')
rs = [e for e in I if re.search(r'ransom(?!ware)', e['title'], re.I)]
for e in rs: print('  ', e['id'], e['_sc'], e['attack_vector'], e['severity'], e['owasp_asi'], e['title'][:90])

print('\n[K-election] election-in-title rows: LLM07 share and vector')
el = [e for e in I if re.search(r'election', e['title'], re.I)]
print('  ', len(el), 'LLM07', sum(has(e, 'owasp_llm', 'LLM07') for e in el), 'av', C.Counter(e['attack_vector'] for e in el).most_common(6))

print('\n[K-pgd]')
for e in I:
    if re.search(r'pgd|fgsm', e['title'] + ' ' + e['description'], re.I):
        print('  ', e['id'], e['_sc'], e['attack_vector'], e['title'][:90])

print('\n[N14] hallucination -> AML.T0058/T0115.001 directly (scrape_aiid rule) and LLM07 rows w/o deepfake')
hl = [e for e in I if has(e, 'mitre_atlas', 'AML.T0115.001') and e['attack_vector'] != 'deepfake']
print('  T0115.001 rows not deepfake', len(hl))

print('\n[N15] severity on CVE rows vs cvss_score band (v3 qualitative bands)')
band = lambda s: 'Critical' if s >= 9 else 'High' if s >= 7 else 'Medium' if s >= 4 else 'Low'
cvr = [e for e in I if e.get('cvss_score') is not None]
mm = [e for e in cvr if band(e['cvss_score']) != e['severity']]
print('  cvss rows', len(cvr), 'mismatch', len(mm), 'multi-source mismatches', sum(len(e['source_ids']) > 1 for e in mm),
      'higher-than-band', sum(['Low', 'Medium', 'High', 'Critical'].index(e['severity']) > ['Low', 'Medium', 'High', 'Critical'].index(band(e['cvss_score'])) for e in mm if e['severity'] in ('Low', 'Medium', 'High', 'Critical')))
print('  cvss_vector prefixes among mismatches', C.Counter((e.get('cvss_vector') or 'none')[:8] for e in mm).most_common(5))
```

### `fire.py` (sha256 `51d5e35791e42391ffde6dbd93c155eba97930864732986e0943fd0b7cc3c114`)

```python
"""Prove the substring rules fire on controls, using the rule tables extracted by AST (no import of ingest code).
Also count per-code row coverage for mapping-table impact. Usage: python -I fire.py <repo>"""
import ast, json, re, sys, collections as C
sys.stdout.reconfigure(encoding='utf-8')
REPO = sys.argv[1]
def grab(path, name):
    t = ast.parse(open(path, encoding='utf-8').read())
    for n in ast.walk(t):
        tgt = n.targets[0] if isinstance(n, ast.Assign) else (n.target if isinstance(n, ast.AnnAssign) else None)
        if tgt is not None and getattr(tgt, 'id', None) == name:
            return ast.literal_eval(n.value)
K = grab(REPO + '/scripts/ingest_oecd_aim.py', 'KEYWORD_TO_OWASP')
R = grab(REPO + '/scripts/scrape_aiid.py', 'TAXONOMY_RULES')
SEC = grab(REPO + '/scripts/merge_and_dedupe.py', '_SECURITY_KEYWORDS_FOR_CORPUS')
def oecd(text):
    llm, asi, av = set(), set(), 'other'
    for kw, l, a, v in K:
        if kw in text:
            llm.update(l); asi.update(a)
            if av == 'other' and v != 'other': av = v
    return sorted(llm), sorted(asi), av
def aiid(text):
    llm, asi, atl, av = set(), set(), set(), 'other'
    for p, l, a, m, v in R:
        if re.search(p, text):
            llm.update(l); asi.update(a); atl.update(m)
            if av == 'other' and v != 'other': av = v
    return sorted(llm), sorted(asi), sorted(atl), av
def aiid_sev(text):
    if any(k in text for k in ["killed", "dead", "fatal", "death", "ransom", "$1m", "millions", "billion"]): return 'Critical'
    if any(k in text for k in ["breach", "stolen", "leaked", "remote code", "exfiltrat"]) or re.search(r"\brce\b", text): return 'High'
    return 'Medium'
controls = ['nhtsa probes tesla crash, according to sources', 'police enforcement agency deploys camera',
            'tesla autopilot in non-fatal collision', 'mother receives fake ransom call with ai voice of daughter',
            'deadline missed by chatbot', 'chatbot hallucinates court cases', 'deepfake ceo voice scam',
            'election officials adopt ai translation', 'ai tool helps millions of students', 'copilot suggests insecure code']
for c in controls:
    print(f'{c[:55]:55s} | OECD {oecd(c)} | AIID {aiid(c)} sev={aiid_sev(c)} | corpus-sec-hit={[k for k in SEC if k in c]}')
# committed-text proxy on OECD rows: title + reference titles
I = json.load(open(REPO + '/data/incidents.json', encoding='utf-8'))['incidents']
O = [e for e in I if any(s.startswith('OECD-AIM-') for s in e['source_ids']) and not any(s.startswith(('AIID-', 'AIAAIC', 'ATLAS-', 'LEGACY-', 'INC-')) for s in e['source_ids'])]
inword = re.compile(r'[a-z]rce|rce[a-z]')
real = re.compile(r'\brce\b|remote code|code execution|ransomware')
txt = lambda e: (e['title'] + ' ' + ' '.join(r.get('title') or '' for r in e['references'])).lower()
rc = [e for e in O if e['attack_vector'] == 'rce']
print('\nOECD-only rows', len(O), 'av=rce', len(rc), '| committed title+ref-titles contain rce-in-word', sum(bool(inword.search(txt(e))) for e in rc),
      '| contain a real code-exec term', sum(bool(real.search(txt(e))) for e in rc))
print('control: OECD-only rows with av!=rce whose committed text has a real code-exec term', sum(bool(real.search(txt(e))) for e in O if e['attack_vector'] != 'rce'))
cnt = C.Counter()
for e in I:
    for f in ('owasp_llm', 'owasp_asi'):
        cnt.update(e[f])
print('\nrows per OWASP code:', dict(sorted(cnt.items())))
```

### `atlas_bench.py` (sha256 `23263d4e1336a1300e581cde2f8ec907d0f4708a5d497d43e2b68a06f3711a72`)

```python
"""ATLAS P/R/F1 of repo mitre_atlas vs MITRE case-study 'employs' relationships (pinned YAML). Read-only.
Usage: python -I atlas_bench.py <repo>"""
import json, sys, collections as C, yaml
REPO = sys.argv[1]
y = yaml.safe_load(open(REPO + '/ingest/atlas/ATLAS-2026.10.yaml', encoding='utf-8'))
recs = [r for v in y['relationships'].values() for L in v.values() for r in (L if isinstance(L, list) else [L])]
gold = C.defaultdict(set)
for r in recs:
    if isinstance(r, dict) and str(r.get('source', '')).startswith('AML.CS') and r.get('relationship-type') == 'employs':
        gold[r['source']].add(r['target'])
tr = {k: v['to'] for k, v in json.load(open(REPO + '/mappings/atlas_id_translations.json', encoding='utf-8'))['translations'].items()}
I = json.load(open(REPO + '/data/incidents.json', encoding='utf-8'))['incidents']
ingested = {r['source_id'][len('ATLAS-'):] for r in json.load(open(REPO + '/ingest/atlas_full.json', encoding='utf-8'))}
print('YAML case studies', len(gold), 'ingested in atlas_full.json', len(ingested), 'missing from ingest', sorted(set(gold) - ingested))
rows = []
for e in I:
    cs = [s[len('ATLAS-'):] for s in e['source_ids'] if s.startswith('ATLAS-AML.CS')]
    if cs:
        g = set().union(*(gold.get(c, set()) for c in cs))
        rows.append((e, cs, g))
print('rows carrying an ATLAS-AML.CS source id', len(rows), 'distinct CS ids', len({c for _, cs, _ in rows for c in cs}))
par = lambda t: t if t.count('.') < 2 else t.rsplit('.', 1)[0]


def score(pairs, level):
    tp = fp = fn = 0
    per = C.defaultdict(lambda: [0, 0, 0])
    for P, G in pairs:
        if level == 'parent':
            P = {par(t) for t in P}; G = {par(t) for t in G}
        for t in P | G:
            a, b = t in P, t in G
            if a and b: tp += 1; per[t][0] += 1
            elif a: fp += 1; per[t][1] += 1
            else: fn += 1; per[t][2] += 1
    p = tp / (tp + fp) if tp + fp else 0; r = tp / (tp + fn) if tp + fn else 0
    f = 2 * p * r / (p + r) if p + r else 0
    f1s = []
    for t, (a, b, c) in per.items():
        pp = a / (a + b) if a + b else 0; rr = a / (a + c) if a + c else 0
        f1s.append(2 * pp * rr / (pp + rr) if pp + rr else 0)
    return dict(tp=tp, fp=fp, fn=fn, P=round(p, 3), R=round(r, 3), microF1=round(f, 3), macroF1=round(sum(f1s) / len(f1s), 3), labels=len(per)), per


gold_tr = lambda g: {tr.get(t, t) for t in g}
repo_pairs = [(set(e['mitre_atlas']), gold_tr(g)) for e, cs, g in rows]
for lvl in ('exact', 'parent'):
    s, per = score(repo_pairs, lvl)
    print(f'REPO  {lvl:6s}', s)
# naive baselines (both use the gold, so they are upper-bound-ish references, not fair models)
freq = C.Counter(t for _, g in repo_pairs for t in g)
top3 = {t for t, _ in freq.most_common(3)}
print('top3 gold techniques', freq.most_common(3))
for lvl in ('exact', 'parent'):
    print(f'NAIVE top3 {lvl:6s}', score([(top3, g) for _, g in repo_pairs], lvl)[0])
print('NAIVE empty exact', score([(set(), g) for _, g in repo_pairs], 'exact')[0])
extra = C.Counter(); nonmitre_rows = 0; tot_extra = 0
for e, cs, g in rows:
    G = gold_tr(g); Gp = {par(t) for t in G}
    x = [t for t in e['mitre_atlas'] if t not in G]
    xp = [t for t in e['mitre_atlas'] if par(t) not in Gp and t not in Gp]
    tot_extra += len(x); nonmitre_rows += bool(x); extra.update(x)
print('extra (non-MITRE) codes on CS rows exact:', tot_extra, 'rows with any', nonmitre_rows, 'of', len(rows))
print('top extras', extra.most_common(12))
print('avg repo codes/row', round(sum(len(e['mitre_atlas']) for e, _, _ in rows) / len(rows), 2), 'avg gold/row', round(sum(len(g) for _, _, g in rows) / len(rows), 2))
s, per = score(repo_pairs, 'exact')
print('\nper-technique (exact), support>=5 in gold or repo:')
for t, (a, b, c) in sorted(per.items(), key=lambda kv: -(kv[1][0] + kv[1][2])):
    if a + c >= 5 or a + b >= 5:
        pp = a / (a + b) if a + b else 0; rr = a / (a + c) if a + c else 0
        print(f'  {t:15s} tp={a:3d} fp={b:3d} fn={c:3d} P={pp:.2f} R={rr:.2f}')
```

### `draw.py` (sha256 `6c194108a9a1a1ab543f5f935480ee5636c305dc2cd519ce0228cf13da9df862`)

```python
"""Seeded stratified sample for audit dim 2. Read-only.
Usage: python -I draw.py <repo> [--dump]"""
import json, sys, random
REPO = sys.argv[1]
sys.stdout.reconfigure(encoding="utf-8")
SEED = 20261129
QUOTA = {'cve': 12, 'oecd': 12, 'aiid': 10, 'aiaaic': 10, 'avid': 6, 'research': 4, 'other': 4, 'legacy': 4}
I = json.load(open(REPO + '/data/incidents.json', encoding='utf-8'))['incidents']


def src_class(e):
    s = e['source_ids']
    has = lambda *p: any(x.startswith(p) for x in s)
    if has('ATLAS-'): return 'atlas'
    if has('LEGACY-', 'INC-'): return 'legacy'
    if has('AIID-'): return 'aiid'
    if has('AIAAIC'): return 'aiaaic'
    if has('OECD-AIM-'): return 'oecd'
    if has('AVID-'): return 'avid'
    if has('CVE-', 'GHSA-'): return 'cve'
    if has('ARXIV-', 'USENIX-', 'NDSS-', 'CCS-', 'RES-'): return 'research'
    return 'other'


rng = random.Random(SEED)
out = []
for cls in QUOTA:  # fixed order
    ids = sorted(e['id'] for e in I if src_class(e) == cls)
    out += [(cls, i) for i in rng.sample(ids, QUOTA[cls])]
byid = {e['id']: e for e in I}
for cls, i in out:
    e = byid[i]
    if '--dump' in sys.argv:
        print(f"=== {cls} {i} src={e['source_ids'][:3]} tier={e['quality_tier']}")
        print('  T:', e['title'][:220])
        print('  D:', e['description'][:420].replace('\n', ' '))
        print('  aff:', (e.get('affected') or '')[:120], '| cwe', e.get('cwe_ids'), 'cvss', e.get('cvss_score'), 'cat', e['category'])
        print('  refs:', [r.get('title', '')[:80] for r in e['references'][1:4]])
        print(f"  corpus={e['corpus']} av={e['attack_vector']} sev={e['severity']} llm={e['owasp_llm']} asi={e['owasp_asi']} atlas={e['mitre_atlas']}")
    else:
        print(cls, i)
```

### `score.py` (sha256 `3c2940a34a287e4f3b5d041f531f98f25188c7cd137b02c53f544a33901fe286`)

```python
"""Score adjudication.csv: per-field and per-class error rates with Wilson 95% CIs.
Usage: python -I score.py <adjudication.csv>"""
import csv, sys, math, collections as C
rows = list(csv.DictReader(open(sys.argv[1], encoding='utf-8')))
F = ['corpus', 'attack_vector', 'severity', 'owasp_llm', 'owasp_asi', 'mitre_atlas']
def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)
def line(label, R, f):
    J = [r[f] for r in R if r[f] != 'na']
    k = sum(v == 'wrong' for v in J); n = len(J); lo, hi = wilson(k, n)
    m = sum(v == 'miss' for v in J); b = sum(v.endswith('-b') for v in J)
    return f'{label:10s} {f:14s} wrong {k:2d}/{n:2d} = {100*k/n if n else 0:5.1f}%  Wilson95 [{max(0.0,100*lo):4.1f}, {100*hi:4.1f}]  miss={m} borderline-ok={b}'
print('n rows', len(rows), 'classes', dict(C.Counter(r['class'] for r in rows)))
for f in F: print(line('ALL', rows, f))
anyw = sum(any(r[f] == 'wrong' for f in F) for r in rows); lo, hi = wilson(anyw, len(rows))
print(f'ALL        any-field      wrong {anyw}/{len(rows)} = {100*anyw/len(rows):.1f}%  Wilson95 [{100*lo:.1f}, {100*hi:.1f}]')
print()
for cls in ['cve', 'oecd', 'aiid', 'aiaaic', 'avid', 'research', 'other', 'legacy']:
    R = [r for r in rows if r['class'] == cls]
    for f in F: print(line(cls, R, f))
# Population-weighted estimate (stratum populations from measure.py 'source classes', ATLAS stratum excluded: benchmarked separately)
POP = {'cve': 7891, 'oecd': 3937, 'aiid': 1647, 'aiaaic': 1522, 'avid': 312, 'research': 259, 'other': 244, 'legacy': 164}
N = sum(POP.values())
print('\nPopulation-weighted (strata as drawn; excludes the 64 atlas-class rows), N =', N)
for f in F:
    est = 0.0
    for cls, p in POP.items():
        J = [r[f] for r in rows if r['class'] == cls and r[f] != 'na']
        if J: est += p * sum(v == 'wrong' for v in J) / len(J)
    print(f'  {f:14s} est. wrong share {100*est/N:5.1f}%  (~{est:,.0f} rows; field-present rows only within each stratum)')
```

