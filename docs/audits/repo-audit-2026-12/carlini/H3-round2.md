# Carlini loop round 2, hunter H3: labels and licence variants

> **Dated record, do-not-regenerate** (CLAUDE.md agreement 4). Written 2026-11-30 by H3 on branch `audit/carlini-2026-12`.
> Every audited input (data/, scripts/, ingest/, legacy/, NOTICE-DATA, docs/SOURCE_LICENSES.md) is byte-identical to `33302858` (`git diff --stat 33302858 HEAD` over those paths is empty). `data/incidents.json` sha256 starts `312964f68c79c45d`.
> These are hunter claims. None is judged yet.

## 0. Result

I found **9 new findings** (A1-A6, B1, C1, D1) and **1 no-variant result** (C2). All 9 are P2 or P3. **None is P0.**

| id | class | finding (one line) | figure | tier |
|---|---|---|---|---|
| H3-A1 | a | The OECD bare substring `"supply chain"` adds LLM04 + ASI04 (and AML.T0010 via `fill_taxonomy`) to stories about physical or geopolitical supply chains: chip smuggling, RAM shortages, delivery trucks, drone production. | 110 rows; judged 10/10 wrong, Wilson95 [0.72, 1.00] | P2 |
| H3-A2 | a | Two scrape_aiid rules with no word boundary and a greedy `.*`, reused by ingest_aiid_snapshot. (a) `tool.*misuse\|tool.*abuse` adds ASI02 + LLM03 + T0053 + tool-abuse to "screening **tool** for child **abuse**" stories. (b) `poisoning\|backdoor` adds model-poisoning + T0020/T0018 + LLM05 + ASI06 to drug-poisoning, murder-suicide and malware-backdoor stories. | (a) 10 rows, 7/10 wrong [0.40, 0.89]; (b) 4 rows, 3/4 wrong [0.30, 0.95] | P2 |
| H3-A3 | a | Two more OECD bare substrings. `"poisoning"` adds LLM05 + ASI06 + model-poisoning to food- and drug-poisoning stories. `"adversarial"` sets adversarial-input on "adversarial arms race", chip bills and drone stories. | poisoning: 43 rows, 5/10 wrong [0.24, 0.76]; adversarial: 9 rows, 6/9 wrong [0.35, 0.88] | P2 |
| H3-A4 | a | The merge-time `_ATTACK_VECTOR_RULES` (classify_attack_vector) runs on CVE advisory prose. `impersonat` makes **40 CVE rows `deepfake`** (SAML bypasses, token leaks). `phishing` labels 31 injection and redirect CVEs. `backdoor` labels 2 CVEs model-poisoning. The vector also reaches the rewritten title, e.g. "OpenClaw — Deepfake (CVE-2026-27003)" and "SillyTavern — Phishing (CVE-2025-59159)". | deepfake 10/10 wrong [0.72, 1.00]; phishing 6/10 [0.31, 0.83]; backdoor 2/2 | P2 |
| H3-A5 | a | The CVE rule `"model" in d and ("poison" in d or "backdoor" in d)` adds AML.T0018. It fires on "threat model", Juju's "controller model", cache poisoning, CI pipeline poisoning and container backdoors. | 16 shipped rows (rule-attributed); 5/10 wrong [0.24, 0.76] | P2 |
| H3-A6 | a/b | ATLAS case-study severity in `ingest_external.py:154` treats a bare `"rce"` as a Critical trigger. 7 of the 13 Critical case studies are Critical only because of "source" or "resources", and all 7 ship Critical. One single-source row (INC-07190, "GPT-2 Model Replication") owes its Critical to this rule alone. | 7 rows mechanism, 1 attributable, 1/1 wrong | P3 |
| H3-B1 | b | Severity contradicts the row's **own `cvss_vector`** on rows that have a vector but no `cvss_score`. That population is outside R41/N7's 6,885 scored rows. Example: INC-10802 and INC-10803 are High on an all-None-impact vector (base 0.0). | 37 of 77 v3 vector-only rows, all above the band; 9 hard contradictions on single-advisory rows | P2 |
| H3-C1 | c | 20 of the 108 hand-curated AVID descriptions I could compare are char-level copies (>= 0.80) of their avid-db record. All 20 ship and none carries `content_license`. By upstream class: CVE Entry 11 (CNA text), AIID Incident 5, LLM Evaluation 4. | 20/108; shuffled control 0/108 | P2 |
| H3-C2 | c | **No variant.** The 43 shipped curated `cve_incidents.json` descriptions are not copies of the cvelistV5 CNA text at the 0.80 threshold. The highest coverage is 0.78. | 0/43 at >= 0.80 | none |
| H3-D1 | d | Two live SOURCE_LICENSES sentences are false at HEAD. (1) :53 says "the filtered 1,504-row `ingest/aiaaic_sheet_incidents.json`"; it has 1,509 rows. (2) :146 says `classify_corpus_signal()` was "verified by direct code read, lines 188–209"; it sits at :807-828, and lines 188-209 hold unrelated code. Nine more sentences recomputed true. | 2 of 11 false | P3 |

## 1. Method and boundaries

- **Read-only.** I wrote only under `repros/H3/` and this file. I made no commit, push, checkout, reset or stash. HEAD stayed attached to `refs/heads/audit/carlini-2026-12`. The foreman committed H1 (`76eb73b6`) while I worked; it changed no audited input.
- **Excluded files.** I never opened, read or grepped `ingest/common.py` or `docs/INGESTION_CONDUCT.md`, and never grepped `ingest/*.py` as a glob.
  - I imported no script that imports the guarded helper. That rules out ingest_oecd_aim, ingest_cve_nvd_expanded, ingest_aiaaic_sheet, and merge_and_dedupe (which imports ingest_cve_nvd_expanded).
  - Rule tables are read from the committed source with `ast.literal_eval` (`_h3lib.literal`).
  - Where I replay a matching loop, each repro first asserts that the committed function's source contains that loop (A1, A3, A4). `wilson_ci.wilson` is the repo's own pure function.
- **Label judgements are mine.** I judged each row one by one, from the committed title plus reference titles. AIID and OECD narratives are not committed: E21 reduced the OECD descriptions, and AIID descriptions are templates.
  - W means wrong, OK means right, B means borderline. **B counts as not wrong** in every Wilson figure.
  - The seed is `20261201`, with a per-finding salt (`_h3lib.sample`).
  - Every judged population of 10 rows or fewer is judged in full.
- **Attribution is by exact signature, not by guesswork.** For each finding, the repro shows from the committed table that the label it counts is emitted by that one rule and no other:
  - A1: ASI04 is emitted only by `"supply chain"` in the OECD map.
  - A2: T0053 only by the tool rule; T0020 only by `poisoning|backdoor`.
  - A3: ASI06 only by `"poisoning"`; adversarial-input only by `"adversarial"`.
  - A4: the replay must reproduce the shipped vector, and every ingest copy of the row must carry `other`.
  - A5: rows whose committed description lacks the trigger are excluded (19 such T0018 rows have an emitter I could not identify).
- **Network.** All fetches were anonymous GETs (User-Agent `audit-script`, no auth, no contact details) to `raw.githubusercontent.com`:
  - 108 avid-db records and the avid-db LICENSE;
  - 43 cvelistV5 records.
  - The cache is in scratch (`.../scratchpad/h3-avid/`, `.../scratchpad/h3-cvelist/`), not in the repo. The repros refetch on a cache miss.
- **Process disclosure.** At the start I made **3 `gh api` calls**: repo metadata for avid-db, and the recursive tree, twice. `gh` sends the user's token, so those 3 calls were authenticated and not anonymous. The protocol README allows `gh api`, but the brief said "no identifying headers", so I am recording it. The repros do not use `gh`.
- **No export.arxiv.org contact. No model calls.** Every python run used `-B`.

Rerun everything with `python -B run_all.py` in `repros/H3/` (rc 0, about 1 minute; the `.out` files are rewritten). `run_all.out` holds every CLAIM line.

## 2. (a) Inventory of every keyword or substring rule

`A0_rule_inventory.py` walks the AST of all 13 `scripts/ingest_*.py` files plus `merge_and_dedupe.py` and `scrape_aiid.py` (scrape_aiid's `TAXONOMY_RULES` and `severity_for` are imported by `ingest_aiid_snapshot.py:104-108`).

It collects four kinds of rule site:
- `"lit" in X` comparisons;
- `any(k in X for k in <literal>)` generators;
- `re.*` calls with a constant pattern;
- module-level rule tables.

It finds **227 rule sites across 15 scripts**; the full list with file:line and a boundary flag is in `A0_rule_inventory.out`. For the label-assigning tables, it also gives each rule's firing count on the committed signal. Those counts are FLOORS for AIID and OECD, because the narrative is not committed (J4 advisory: OECD text has its "Classified attack vector" boilerplate stripped first).

Disposition of every label-assigning rule family:

| rule (file:line) | boundary | fires (committed signal) | disposition |
|---|---|---|---|
| merge `_ATTACK_VECTOR_RULES` `impersonat`, `phishing`, `backdoor` (:583, :609, :599) | none | CVE rows: 40 / 31 / 2 (attributed) | **H3-A4** |
| merge `_ATTACK_VECTOR_RULES`, other cells (:578-650) | mixed | per-cell counts in A0 | Not reported. On CVE rows, `exfiltrat`/`data leak` → data-exfiltration (70) and `malware` (83, mostly malicious-package advisories) were not sampled. |
| merge `_SECURITY_KEYWORDS_FOR_CORPUS` / `_AI_HARM_KEYWORDS` (:707, :714) | none | corpus | covered: **R40** (L8 names `_classify_corpus` + `rce`) |
| merge `_classify_quality_tier` prefixes (:665) | prefix | | covered: **R36** |
| scrape_aiid `ransom`, `election`, `fgsm\|pgd`; severity_for `fatal`/`dead`/`millions`/`billion` | none | 7 / 39 / 0 (titles) | covered: **R66, N3** |
| scrape_aiid `hallucinat`; `copilot\|autopilot`; `deepfake\|impersonat` | none | 13 / 37 / 523 (titles) | covered: **R32**, 02 §4, **R39** |
| scrape_aiid `tool.*misuse\|tool.*abuse` (:167); `poisoning\|backdoor` (:162) | none, greedy | ingest signature: 10 / 4 | **H3-A2** |
| scrape_aiid `data\s+(leak\|breach)\|leaked.*data\|exposed.*data\|api\s+key` | none, greedy | ASI03 signature: 24 | Checked, **not reported**. Most rows are real data exposures; wrongness depends on RU-02 (ASI03) and on whether accidental exposure counts as "exfiltration". 3 of 24 titles look wrong (AIID-513, -1257, -1365), which is too thin to claim. |
| scrape_aiid `supply chain` | none | T0010 signature: 2 | Checked: both rows (AIID-731, AIID-1210) are real software supply chains. **No defect.** |
| scrape_aiid `scam\|fraud\|phishing`, `surveillance\|facial`, `csam` → T0048 / LLM07 | none | 290 / 84 / 13 | Mapping cells, not substring misfires. CSAM → LLM07 is **N8/R67**. |
| OECD `KEYWORD_TO_OWASP` `rce` (:88); severity lists (:928/:930) | none | 303 (299 only inside another word) | covered: **R37, N3** |
| OECD `"supply chain"` (:90) | none | ingest signature: 110 | **H3-A1** |
| OECD `"poisoning"` (:91), `"adversarial"` (:94) | none | 43 / 9 | **H3-A3** |
| OECD `"election"` (:105) | none | 71 on committed text, 5 only inside another word ("selection") | Checked, **not reported**. LLM07 cannot be pinned to this keyword: 11 other OECD keywords also emit LLM07, and the narrative is ephemeral. 4 LLM07 rows have "selection" in committed text (e.g. "Pronoun Selection", "Target Selection"), but they are not attributable. |
| OECD `imperson`/`phishing`/`scam`/`fraud` → ASI09; `suicide`/`self-harm` → LLM10+ASI09; `autonomous weapon` → ASI10 | none | 33 / 31 / 155 / 183 / 45 / 6 / 14 | Mapping cells already judged in **02 §4** and counted under **R39**. `scam`: 3 rows only inside another word; `fraud`: 10 (mostly "defraud", a legitimate match). Not reported. |
| CVE `ATTACK_VECTOR_PATTERNS` (ingest_cve_nvd_expanded.py:203-254, reused by avid and cvelistv5) | phrase-level, 1 unbounded (`\.\./\.\.`) | per-pattern in A0 | Not reported; no wrong sample drawn. `unmarshal` (11) and `access control` (220) are the plausible misfire candidates; not measured further. |
| CVE default LLM04/ASI04 (:267); vector cells (:276-293); `credential\|api key\|secret` (:296); `training data\|dataset` (:299) | none | | covered: **R34, R33, N1, N2** |
| CVE `"model" in d and ("poison"\|"backdoor")` → T0018 (:304) | none | 18 nvd_expanded descriptions; 28 attributed ingest rows | **H3-A5** |
| AIAAIC `detect_attack_vector` inline substrings (ingest_aiaaic_sheet.py:433-450); ethical maps | none (`rce` bounded) | `ransom` → rce: 1 row (AIAAIC1614) | Ethical maps: **R38**. `ransom`: 1 row, not worth a finding. |
| `ingest_external.py:154` ATLAS severity list | none | 7 Critical via `rce` inside a word | **H3-A6** |
| `ingest_external.py:517` CVE-AI severity `"9" in severity` → Critical | substring on a score string | 0: `ingest/cve_ai_curated.json` is empty (03 L-15) | **Latent.** "4.9" would become Critical. 0 rows, so not reported. |
| `ingest_external.py` garak/promptfoo name rules (`"dan" in n`, `"agent" in n`, ...) | none | GARAK 41 → 1 shipped, PROMPTFOO 174 → 1 (**R45**) | Not measured further. |
| AIRI `SUBDOMAIN_MAP`; hackingincidents `ROLE_VECTOR`; redteam hand table | structured keys | | Not substring rules. Covered: **R38, R69**. |
| cvelistv5 `_WEAK_RES`; arxiv `CONCRETE_RE` etc. | bounded | scope filters | Scope, not labels. The arxiv backspace bug is V3 **N01**. |
| inclusion lists (OECD `SECURITY_KEYWORDS`, AIAAIC `SECURITY_HEADLINE_KEYWORDS`/`GENAI_TECH_KEYWORDS`, CVE `NVD_KEYWORDS`/`AI_CONTEXT_TOKENS`) | none | scope | Scope filters, not labels. Out of class (a). |

## 3. Findings

Each finding's repro is `repros/H3/<id>_*.py`, with its output in the matching `.out`. The novelty evidence for all findings is `N_novelty.py` / `.out`, which greps REGISTER.md, 01-09, JUDGE-round1.md and V1-V6-round1.md.

### H3-A1: OECD `"supply chain"` → LLM04 + ASI04 (+ T0010) on physical supply chains (P2)

- **Rule.** `scripts/ingest_oecd_aim.py:90` `("supply chain", ["LLM04"], ["ASI04"], "supply-chain")`. `map_taxonomy` (:795) applies it with bare `if kw in text:` and no word boundary. The repro confirms it is the table's only LLM04/ASI04 emitter.
- **Count.** It fires on 110 of 4,160 OECD ingest rows. All 110 ship. Every shipped row carries LLM04, ASI04 and AML.T0010 (T0010 arrives via `fill_taxonomy`); 20 also have `attack_vector=supply-chain`. 93 of the 110 have no software-supply-chain word in their committed title or reference titles.
- **Sample.** Judged 10/10 wrong, Wilson95 [0.72, 1.00]:
  - INC-02027: Nvidia chip smuggling;
  - INC-07741: RAM shortage;
  - INC-07115: Walmart driverless trucks;
  - INC-01966: Ukrainian drone production;
  - INC-07124: WeRide testing;
  - INC-00780: Taiwan semiconductor espionage;
  - plus 4 cyber-risk commentary rows.
  - The wrongness does not depend on RU-02 or RU-03: none of these rows involves a software or model supply chain at all.
- **Fire-proof.** The committed loop gives `(['LLM04'], ['ASI04'], 'supply-chain')` for "us probes nvidia chip smuggling amid supply chain concerns", and `([], [], 'other')` for the same sentence without "supply chain".
- **Novelty.** The only hit is V4-round1:181: INC-07859 (chip smuggling) judged W under **R37**, the `rce` rule. That is a different rule and population.

### H3-A2: AIID greedy co-occurrence rules (P2)

- **Rules.** `scripts/scrape_aiid.py:167` `tool.*misuse|tool.*abuse|plugin.*compromise` → LLM03, ASI02, AML.T0053, tool-abuse. `:162` `poisoning|backdoor` → LLM05, ASI06, AML.T0020, AML.T0018, model-poisoning. `ingest_aiid_snapshot.py:105-107, :293` reuses both. Neither has a boundary, and `.*` spans the whole title plus narrative.
- **(a) Tool rule.** It fires on 10 of 1,735 AIID ingest rows (exact T0053 signature). All 10 ship with T0053, ASI02 and LLM03; 8 also have `tool-abuse`.
  - Whole population judged: **7/10 wrong**, Wilson95 [0.40, 0.89].
  - Wrong rows include INC-07323 "Oregon's Screening **Tool** for Child **Abuse** Cases ...", INC-02385 (CSAM creation) and INC-17365 / INC-17390 (patient data put into AI tools).
  - Only INC-02850 (Nx npm packages weaponising coding agents) is OK.
- **(b) Poisoning rule.** It fires on 4 rows, all shipped. Severities: Critical, Critical, Medium, High.
  - Judged **3/4 wrong**, Wilson95 [0.30, 0.95]: INC-02395 (murder-suicide, Critical), INC-01789 (drug mixtures, Critical), INC-17367 (espionage "backdoor").
  - INC-17285 (Cline) is judged B.
- **Fire-proof.** The tool regex fires on "screening tool for child abuse cases" and not on "... child welfare cases". The poisoning regex fires on "drug poisonings" and not on "drug overdoses".
- **Novelty.**
  - 02 §4 judged six scrape_aiid rules, and neither of these is among them.
  - V4's HEADLINE sample (V4-round1:333) marked T0053 wrong on one row, INC-02385, without attributing it to a rule.
  - 02's T0053 hits concern AIAAIC or table rows. **The rule and its population are new.**

### H3-A3: OECD `"poisoning"` and `"adversarial"` (P2)

- **Rules.** `scripts/ingest_oecd_aim.py:91` `("poisoning", ["LLM05"], ["ASI06"], "model-poisoning")` and `:94` `("adversarial", [], [], "adversarial-input")`. Both are bare substrings. The repro confirms each is the sole emitter of ASI06 and of adversarial-input.
- **`poisoning`.** 43 ingest rows, 43 shipped, all with LLM05 and ASI06; 11 have the model-poisoning vector. Sample **5/10 wrong**, Wilson95 [0.24, 0.76]:
  - INC-08115: mushroom misidentification leads to user poisoning;
  - INC-01790: "Fatal Drug Poisonings";
  - INC-02021: Grok in the US military;
  - INC-14301: Tripadvisor AI summaries;
  - INC-00107: inaccurate medical advice.
  - 3 rows are real data poisoning (OK) and 2 are B.
- **`adversarial`.** 9 rows, all shipped and all still adversarial-input. Whole population **6/9 wrong**, Wilson95 [0.35, 0.88]: an "adversarial arms race" commentary, a chip-security bill, underwater drones, military robots, a benchmark answer-key decryption, and frontier-model fears. TextFooler and CLIP are OK.
- **Fire-proof.** "... user suffers food poisoning" gives `(['LLM05'], ['ASI06'], 'model-poisoning')`, and "... user falls ill" gives `other`. "warns of adversarial arms race" gives adversarial-input, and the control without "adversarial" gives `other`.
- **Novelty.** The only hit is V4-round1:339, a different mushroom row judged on T0050. **New.**

### H3-A4: merge-time `_ATTACK_VECTOR_RULES` on CVE prose → deepfake / phishing / model-poisoning (P2)

- **Rule.** `scripts/merge_and_dedupe.py:583` `(r"impersonat|fake (?:ceo|...)|vishing", "deepfake")`, `:609` phishing, `:599` `data poisoning|backdoor|model poisoning`. `classify_attack_vector` (:797) applies them in order to title + description wherever the vector is missing or `other`. The callers are :1004 and :3389, plus the title rewrite at :836.
- **Attribution.** Only rows where every ingest copy of every source_id carries `other`, and where replaying the committed rule list on the shipped text returns exactly the shipped vector.
- **Counts on 7,890 CVE/GHSA/MAL-only rows.**
  - deepfake via `impersonat`: 40;
  - phishing via `phishing`: 31;
  - model-poisoning via `backdoor`: 2 (plus 3 via real "data/model poisoning" text, not counted as defects).
  - Rewritten titles that carry the vector (`A4_merge_vector_rules_on_cve.out`): "— Deepfake (CVE..)" on INC-09399 and INC-03672; "— Phishing (CVE..)" on INC-01504 (n8n), INC-02810 (Langfuse) and INC-03214 (SillyTavern).
- **Samples.**
  - **deepfake: 10/10 wrong**, Wilson95 [0.72, 1.00]. All are identity or authentication flaws where "impersonate" means spoofing a user, service or signature: SAML signature bypasses, a sigstore timestamp flaw, a KubeVirt pod impersonation, OAuth token capture. None involves synthetic media.
  - **phishing: 6/10 wrong**, Wilson95 [0.31, 0.83]. The vector is HTML injection, access control, DNS rebinding (INC-03214, whose title now reads "SillyTavern — Phishing") or info disclosure; phishing is only a named consequence. The 4 open-redirect or email-injection rows are B.
  - **backdoor: 2/2 wrong** (Gogs, Filebrowser).
- **Fire-proof.** "SAML signature bypass allows an attacker to impersonate any user" gives deepfake. "... to log in as any user" gives None.
- **Novelty.** There are 0 hits for `_ATTACK_VECTOR_RULES` or `classify_attack_vector` in the register, 01-09 and JUDGE. The 3 hits on `impersonat` concern scrape_aiid (02 §4) or deepfake scam rows. **New.**
- **Note.** This is the merge-level twin of R37: the vocabulary is tuned for harm text and is applied to vulnerability text.

### H3-A5: CVE `"model"` + `"poison"`/`"backdoor"` co-occurrence → AML.T0018 (P2)

- **Rule.** `scripts/ingest_cve_nvd_expanded.py:304` `if "model" in d and ("poison" in d or "backdoor" in d): atlas.append("AML.T0018")`. It is reused by `ingest_avid.py:73` and `ingest_cvelistv5.py:62`. Three bare substrings, with no proximity requirement.
- **Count.** 28 ingest rows are rule-attributed (the committed description satisfies the condition and the row carries T0018). 19 further nvd_expanded rows carry T0018 without the trigger in their committed description; I **excluded** them as unattributed. 16 attributed rows ship, all with T0018.
- **Sample.** **5/10 wrong**, Wilson95 [0.24, 0.76]:
  - INC-08786: PHPUnit "Poisoned Pipeline Execution" plus a "Threat Model" heading;
  - INC-08971 and INC-08970: Juju "controller model" / "model uuid" plus poison binaries or cache;
  - INC-16226: "backdoor deployment" meaning host persistence;
  - INC-13466: vLLM Docker build "backdoor every container image".
  - 5 rows are B (malicious model files, data poisoning).
- **Fire-proof.** The rule fires on "cache poisoning in the threat model section" and not on "cache poisoning in the threat section".
- **Novelty.** The T0018 hits are R65's TAXONOMIES list count, a different claim. **New.** N2 is the neighbouring `dataset` rule at :299.

### H3-A6: ATLAS case-study severity `"rce"` substring (P3)

- **Rule.** `scripts/ingest_external.py:154` `if any(k in s_lower for k in ["critical", "ransomware", "rce", ...]): severity = "Critical"`. `ingest/atlas_full.json` is still an `ingest/*.json` input to the merge, and `merge_into` keeps the max severity.
- **Count.** 13 of 57 case studies are Critical. **7** of them are Critical only through `rce` inside "source", "sources", "resources" or "enforcement": CS0006, CS0007, CS0019, CS0023, CS0037, CS0040 and CS0047. All 7 ship Critical.
- **Attribution.** Only INC-07190, "GPT-2 Model Replication", is single-source, so its severity comes from this rule alone. I judge it W (a research replication). The other 6 are multi-source, and their Critical may also come from another source.
- **Fire-proof.** The committed list gives Critical for "... open-source model" and High for "... model".
- **Novelty.** D155 fixed the same `rce` bug in scrape_aiid only. There is no hit for `ingest_external.py:15x` or CS0007. **New.** It is P3 because only 1 row is attributable.

### H3-B1: severity contradicts the row's own `cvss_vector` (vector present, no score) (P2)

- **Route.** My own CVSS v3.x base-score calculator (`_h3lib.cvss3_base`, following the FIRST spec 7.1).
  - **Calibration.** It reproduces the shipped `cvss_score` on 5,762 of the 5,788 rows that carry both. The 26 mismatches are not investigated here.
- **Count.** 84 rows have `cvss_vector` but no `cvss_score` (77 v3, 7 v4; the v4 rows are not scored). On **37 of the 77**, the shipped severity is outside the band of the row's own vector, and **all 37 are above it**:
  - Critical on a High vector: 15;
  - Low on a 0.0 vector: 10;
  - High on a Medium vector: 4;
  - Critical on a Medium vector: 3;
  - other: 5.
- **Strict subset.** 18 are single-advisory rows (one CVE/GHSA id, so no other advisory can justify the higher value). 9 of those are Low on a 0.0 vector (soft: the schema has no "None"). **9 are hard contradictions:**
  - INC-03211 Critical@6.3;
  - INC-01429 Critical@7.1;
  - INC-02468 Critical@8.0;
  - INC-01391 Critical@8.8;
  - INC-02646 Critical@8.8;
  - INC-07224 High@3.7;
  - INC-13461 Medium@0.0;
  - **INC-10802 and INC-10803 High@0.0.**
- **Likely mechanism, not proved.** R07 (`merge_into` drops `cvss_score`), plus max-on-merge from LEGACY, INC or ATLAS rows. But R41/N7's 323-of-6,885 count is over scored rows only, so these 37 rows are outside it.
- **Fire-proof.** INC-00924 (Critical, base 9.3) is not flagged. The same row with severity Low is flagged.
- **Novelty.** The hits are R07 / B7 (the mechanism that drops the score) and J4's unrelated "own vector" advisory. The severity contradiction on this population is **new**.

### H3-C1: curated AVID descriptions copied from avid-db (P2, measured gap in R53)

- **Route.** J5's character route: difflib blocks of 20 or more characters, coverage of the shipped description, threshold 0.80. Each curated description is compared with all text in its own avid-db record. Upstream records are fetched anonymously from `raw.githubusercontent.com/avidml/avid-db/main/{reports|vulnerabilities}/<year>/<id>.json`; 108 of 109 were found, and `AVID-2023-V025` is absent upstream, as §6.1 already says. sha256 over the fetched bytes: `fd6bde219b08e35a…`.
- **Result.** **20 of 108 are copies at 0.80 or more** (9 at 0.95 or more, 11 at 0.80-0.95; 41 more at 0.50-0.80). All 20 ship verbatim in `data/incidents.json`, and **0 carry `content_license`**. By upstream `classof`:
  - **CVE Entry: 11** (INC-03991, -02355, -02218 at 1.00, and others). These are CNA text; §6.1 says the CVE ToU governs it, not MIT.
  - **AIID Incident: 5** (INC-07350 at 1.00, "Uber AV Killed Pedestrian ...", and others).
  - **LLM Evaluation: 4** (INC-05117, -05119, -05176, -05177, all at 0.98 or more).
- **Upstream licence text.** avid-db `LICENSE`, fetched now, begins "MIT License / Copyright (c) 2022 AI Vulnerability Database (AVID)". SOURCE_LICENSES §6.1 states that the MIT grant does not reach third-party text inside records.
- **Fire-proof.** Pairing each description with a different record's text: 0/108 reach 0.80. An edited copy (articles dropped) still scores 1.00.
- **Novelty.** R53 (REGISTER:97) lists "text-compare the 109 AVID rows against avid-db" as owed (D173, not started), and §6.1 says "Not compared". **This is the first count.** It is partly new: R53 named the gap, and this measures it.
- **No legal conclusion.** The facts for RU-10 / D173 are: which rows reproduce which class of upstream text, and that none of them is marked.

### H3-C2: curated `cve_incidents.json` vs cvelistV5 (no variant)

- 43 curated rows ship their curated description, matching J5's R53 figure of 42/43. All 43 were compared with the CNA plus ADP descriptions in `CVEProject/cvelistV5` on GitHub.
- **Bands:** 30 below 0.30, 7 at 0.30-0.50, 6 at 0.50-0.80, **0 at 0.80 or more**. The maximum is 0.78 (INC-01328).
- **Controls.** An articles-dropped copy of CNA text scores 0.86, so the method can detect an edited copy. A mismatched record scores 0.10. (The identity line printed alongside is tautological and is not counted as a control.)
- These rows look like partial paraphrase, not copies. R53's licence-row gap stands, but **no copy variant was found.**

### H3-D1: false live sentences in SOURCE_LICENSES (P3)

- 11 sentences were recomputed from the tree; 9 are true and serve as controls:
  - 95 curated AIAAIC rows;
  - 135 RES rows and 82 VTR rows;
  - 1,457 AIRI rows;
  - 63 AIID-id rows in `aiid_incidents.json` (the file also holds 48 `EXT-` rows);
  - AIID persisted descriptions "always" templated (0 of 1,735 non-template);
  - the NVD title rule (177 characters plus "..." when over 180);
  - GHSA truncation at 1,500 characters;
  - 3 s hackingincidents spacing.
- **False 1.** SOURCE_LICENSES:53: "the filtered 1,504-row `ingest/aiaaic_sheet_incidents.json`". The file has **1,509** rows. The sentence was written on 2026-07-29 (`9f2668ee`), and the file last changed on 2026-10-13. R49 lists :53's 1,517 and 1,422, not 1,504.
- **False 2.** SOURCE_LICENSES:146: "`classify_corpus_signal()` in `scripts/ingest_oecd_aim.py` (verified by direct code read, lines 188–209)". The function is at **:807-828**, and lines 188-209 hold unrelated code. This is the only code-line citation on either surface.
- **Fire-proof.** The same comparison flips when the stated value is deliberately wrong (82 for RES gives FALSE; 1,509 for the sheet gives TRUE).
- **Novelty.** 0 hits for "1,504" or "188-209".
- **Checked, true or already covered:** NOTICE-DATA's "never persisted" (OECD narrative; `ingest/_cache/oecd_aim` exists locally but is untracked), "never from summary or evidences" (`build_description`), and the hackingincidents stripped-snapshot statement. The INC-02646 / INC-03233 "own wording" claim shows 0.00 coverage against both legacy md files. Raw-blob "never stored" is **N04**.

## 4. Tiers and open points

- **Tiers.** All label findings are P2 (measured wrong labels). Under RU-01 (b), A1 and A4-deepfake are the strongest candidates for promotion: their wrongness does not depend on RU-02 or RU-03, and the samples are 10/10.
- **RU-02 dependencies.** A2(a)'s ASI02 and A3's ASI06 verdicts would partly survive RU-02 (b), because the vector and ATLAS codes (tool-abuse/T0053, model-poisoning) are wrong independently of the ASI lens. A1's ASI04 likewise.
- **Unexplained emitter.** 19 CVE rows carry AML.T0018 without the A5 trigger in their committed text. I did not identify that emitter, so I make no claim.
- **What I did not do.**
  - I did not compare `research_incidents.json` or `threat_reports_incidents.json` with their upstreams, which are vendor blogs, not GitHub.
  - I did not check `legacy/additional-exploits-incidents.md` beyond J5's finding that the GASI tree has no such file.
  - I did not sample the remaining `ATTACK_VECTOR_PATTERNS` cells (`unmarshal`, `access control`) or the merge `exfiltrat` / `malware` cells on CVE rows.
