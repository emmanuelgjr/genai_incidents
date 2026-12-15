# RU-10 licence ruling package (R01, V5-N01, V5-N02, K3-C1, R71, R54; RU-12 folded in)

> **Dated record, do-not-regenerate (CLAUDE.md agreement 4).** Drafted 2026-12-14 by the WS0 license-auditor on main `a3276272`
> (worktree `gi-wt-ru10`). It is a set of **factual inputs for the user's ruling. It draws no legal conclusion**, and it grants no right.
> The user reserves every licensing decision. No data, licence surface or board file changes in this task. Nothing was sent to anyone.
> Later work that overtakes a figure here gets a dated note under it, not a rewrite.
> **DO-NOT-REGENERATE.** This file is a record of the inputs as they stood on 2026-12-14. Gate bounce #1 corrections (2026-12-14) are applied in place and marked [R-gate]. The rulings received afterwards are in the "Update 2026-12-14: rulings received" section at the end; they do not rewrite the sections above.

## 0. How to read this

**Evidence marks (agreement 5).**
- **[R-me]** I read it myself in this task (file read, ripgrep on the local tree, or a WebFetch of the named URL). The route is stated.
- **[R-fm]** The foreman measured it today by running the carlini repro on main `a3276272` and passed me the printed line. I re-read the script to confirm what it counts, but I did not re-run it. It is the *same route* the V5 verifier used, so it confirms the figure and is **not an independent derivation** (agreement 6, form b).
- **[R-gate]** Measured by red-reviewer gate-ru10 on 2026-12-14, route named at the figure.
- **[A]** Attested. It sits in an audit record or verdict that I did not re-derive. Where a different route exists (J5's character-level count), the line says so.
- No criterion here claims a measurable property of the repo on [A] alone. Where a figure is [A], the options table says "to be re-measured before it is acted on".

**What I could not do.** I have no shell. No script was run, no wheel was opened, no raw HTML was grepped. WebFetch converts to markdown and can truncate, so every "no X found" in this file is **method-suspect** and is listed in section 8 for red-reviewer to re-check with curl and grep. Upstream licence text was read through `raw.githubusercontent.com` (plain text, not an HTML page) and GitHub API JSON where possible; the CC legal code was read through a converting fetch.

**The share-alike question (Q-SA), stated once, used throughout.** It is a question, not an answer.
> CC BY-SA 4.0 section 3(b) opens: *"if You Share Adapted Material You produce, the following conditions also apply."* 3(b)(1): *"The Adapter's License You apply must be a Creative Commons license with the same License Elements, this version or later"* or *"a BY-SA Compatible License."* 3(b)(2): *"You must include the text of, or the URI or hyperlink to, the Adapter's License You apply."* Section 1 defines *Adapted Material* as *"material subject to Copyright and Similar Rights"* that is *"derived from or based upon the Licensed Material."* (Quotes: WebFetch of `https://creativecommons.org/licenses/by-sa/4.0/legalcode.en`, 2026-12-14, a converting fetch, short excerpts as returned, not raw bytes.)
>
> The dataset's data licence is CC-BY-4.0 (`LICENSE-DATA`; `.reuse/dep5` stanza `data/* INCIDENTS.md mappings/*`). N rows of `data/incidents.json` carry text whose upstream offers it under CC BY-SA 4.0. **Q-SA: does carrying that text, as the rows are carried today, make those rows (or the dataset) Adapted Material that has to be shared under BY-SA or a BY-SA-compatible licence; or can the rows stay in a CC-BY-4.0 collection with a per-row BY-SA marking; or does neither apply because the text taken is not protected expression?** This package does not answer it. The project's own recorded positions are in section 1.2; none of them is a ruling on Q-SA itself.

---

## 1. Shared facts

### 1.1 Which surfaces carry a `description` string [R-me unless marked]

Route for all rows below: ripgrep and file reads on the worktree tree, plus the export scripts.

| Surface | Carries `description`? | Evidence |
|---|---|---|
| `data/incidents.json` | yes, in full | INC-01370 at lines 17911-17922 (the Marimo sentence set) |
| `data/incidents.min.json`, `docs/data/incidents.min.json`, `src/genai_incidents/data/incidents.min.json` | yes | the INC-01370 text is present in `data/` and `src/` min files (`Marimo Python reactive notebook` found once in each). Whether min.json caps the length: the R01c script says wheel descriptions are length-capped with a trailing ellipsis; I did not confirm the cap in the build code. |
| The published wheel (v2.14.0) | yes (min.json only; `legacy/` is not packaged) | `pyproject.toml` lines 46-60: wheel packages `src/genai_incidents` only, so `legacy/*` is not in it. That the *published* wheel carries the rows is **[R-gate 2026-12-14]**: the gate ran `R01c_wheel_carries_copy.py` on the PyPI v2.14.0 wheel (sha256 equals the PyPI digest): 70/70 carried (35 whole, 35 truncated), and all 157 union rows are in the wheel's min.json. (My earlier "[A], not run" is superseded.) |
| `INCIDENTS.md` | yes | `scripts/render_markdown.py:422` writes the description into the page |
| STIX bundle | yes, as `description` | `scripts/export_stix.py:373` |
| Hugging Face dataset | yes, `description` column | `scripts/export_huggingface.py:106` lists it in the card's field list |
| MISP export | **no**, the grep for `description` in `scripts/export_misp.py` found nothing; the comment is `"<INC-id> - <title>"` (line 173) | [R-me], absence finding by ripgrep over the local script (a `description` read through a variable name I did not grep would be missed). **Confirmed [R-gate 2026-12-14]: the published v2.14.0 `misp-feed.zip` has no `description` key anywhere (0 of 157).** |
| Site (`docs/`) | yes via `docs/data/incidents.min.json` | file present; the site's use of the field not read |
| Repo tree `legacy/*` and the Zenodo and GitHub source archives | yes, the whole source files | `README.md:295` calls `legacy/` "original source files (preserved verbatim)". These are separate from the dataset rows and are a second distribution of the tracker text. |

### 1.2 Precedents (read on PROGRESS.md and the cited audits; the rulings are the user's, summarised here)

| Precedent | What was ruled | Fit |
|---|---|---|
| **D80/D83** (2026-10-12) | ASI Top 10 codes and names: attribute plus a **file-level** carve-out (`.reuse/dep5` stanza `mappings/owasp_asi_top10.json`, `CC-BY-SA-4.0 AND CC-BY-4.0`). Descriptions kept as the project's own paraphrase. | Works for a whole *file*. Does not map onto rows inside the single file `data/incidents.json`. |
| **D96/D99** (2026-10-13), updated **D175** (2026-11-27) | The three LLM Top 10 mapping files: carve-out and attribution now, rewrite owed. D175: ship v2.14.0 with the rewrite not done and disclose. | The model for "attribute and disclose, rewrite later". |
| **D97/D98/D111** (2026-10-13) | Two shipped rows (INC-02646, INC-03233) whose text was verbatim or near-verbatim CC BY-SA round-up text: rewritten from primary sources (a data change with a field delta, a CORRECTIONS row, a NOTICE-DATA paragraph). Title kept (D111). Four research rows with real spans rewritten (D98). | The model for "rewrite from primary sources". 2 rows at the time; the scale here is 40 to 90 times larger. |
| **D2/D11/E13** (AIAAIC) | Reduce to title/headline + categorical facts + link (D2); row-level `content_license` marker with `obligations` (D11 (b)); 1,522 of 1,522 AIAAIC rows marked [R-fm via R01b control]. E13: the database-level section 4(b) question is closed (the maker is Canadian); AIAAIC's own right and row-level share-alike stay live. | The model for "mark each row". |
| **D116** (2026-10-13) | OECD: keep the existing OECD titles, add no new OECD rows until clarified, send the follow-up email (the user sends). | Governs R54. |
| **D173** (ruled with v2.14.0) | The 109 curated AVID rows: compare against the AVID text first and mark only those that reproduce it. | Governs K3-C1. The comparison now exists (section 4). |
| **E23** (2026-07-30) | AIID shipped population needs no row-level marker; tripwire if AIID's own text reaches shipped rows. | Bears on 5 K3-C1 rows (section 4). |

### 1.3 The licence surfaces any option would touch [R-me]

- `NOTICE-DATA`: has an OWASP ASI paragraph (lines 212-230), DSGAI (232-254), LLM Top 10 (256-288), OWASP round-ups (290-). It has **no paragraph for the OWASP agentic tracker, for the GenAI Security Crosswalk, or for the `legacy/` directory**.
- `docs/SOURCE_LICENSES.md`: no row for `legacy/` or the crosswalk; §3.6 (ASI), §3.7 (LLM), §1.6 (round-ups), §6.1 (AVID), §1.5 (OECD) exist.
- `.reuse/dep5`: stanzas for `data/* INCIDENTS.md mappings/*` (CC-BY-4.0) and three OWASP mapping carve-outs. **No `Files:` line matches `legacy`** (ripgrep on the file, 2026-12-14).
- `README.md:201`: reads *"OWASP GenAI Security Project — incident roundups + Top 10 references"*. It names no licence and neither the tracker nor the crosswalk. `README.md:295` calls `legacy/` "preserved verbatim".
- The absence counts (tracker terms on licence surfaces: NOTICE-DATA 0, LICENSE-DATA 0, SOURCE_LICENSES 0, dep5 0, DATASHEET 1, CITATION.cff 0, `.zenodo.json` 0) are **[R-fm]** (R01b run today, plain substring count on local files, with the control that AIAAIC rows can be found marked 1,522/1,522). My own grep of `README.md` for `crosswalk|tracker|legacy` found the two lines above and a VERIS "crosswalk" (a different thing) and no mention of the OWASP tracker.

### 1.4 The two upstreams, read now

| Upstream | What I read | Result |
|---|---|---|
| OWASP `www-project-top-10-for-large-language-model-applications` `LICENSE.md` (the repo that holds the ASI tracker file) | WebFetch of `raw.githubusercontent.com/.../main/LICENSE.md`, 2026-12-14. Plain-text file. The tool abridged its answer. | Quoted line: *"This work is licensed under a Creative Commons Attribution-ShareAlike 4.0 International License."* **[R-me]** |
| `GenAI-Security-Project/crosswalk` `LICENSE.md` | WebFetch of the raw file, 2026-12-14 (first 25 lines; the tool says the file continues). | Line 1 *"Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)"*; line 3 *"Copyright (c) 2026 OWASP GenAI Data Security Initiative"*. **[R-me]** |
| `emmanuelgjr/GenAI-Security-Crosswalk` `LICENSE.md`, current | WebFetch of the raw file. | Same licence name; *"Copyright (c) 2026 emmanuelgjr"*. **[R-me]** |
| `emmanuelgjr/GenAI-Security-Crosswalk` `LICENSE.md` at commit `ea4b424f` (the 2026-04-10 pre-seed commit) | WebFetch of `raw.githubusercontent.com/.../ea4b424f/LICENSE.md`. | Same licence name; *"Copyright (c) 2026 emmanuelgjr"*. **[R-me]** (agrees with J5, who found the same by a different tool.) |
| `avidml/avid-db` `LICENSE` | WebFetch of the raw file. | *"MIT License"*, *"Copyright (c) 2022 AI Vulnerability Database (AVID)"*. **[R-me]** |
| GitHub licence field, both crosswalk repos | WebFetch of `api.github.com/repos/...` (JSON, structured). | `license: {key: other, spdx_id: NOASSERTION}` for both. So the BY-SA identification rests on reading the LICENSE text, as J5 also said. **[R-me]** |

---

## 2. R01: tracker text from `legacy/` in shipped `description`

### 2.1 Finding
Shipped `description` strings are equal to, or edited copies of, the "Impact Summary" cells of two Markdown tracker files kept in `legacy/` (`ASI_Agentic_Exploits_Incidents.md` and `additional-exploits-incidents.md`). No licence surface names the tracker. The rows carry no `content_license`.

### 2.2 Measured scope

| Figure | Value | Mark | Route |
|---|---|---|---|
| Rows whose description exactly equals a legacy cell/string (8+ tokens) | **154** = ASI md 21 + additional md 46 + legacy json 87 (8+ tokens only; with the 3 short rows the ASI count is **24**, see the next two rows) | [R-fm] | R01_legacy_copy.py (description -> legacy, whitespace-normalised equality). The 21 is by subtraction (154 - 46 - 87) and the 67 md figure below agrees. |
| of which from the two md files | 67 | [R-fm] | same script |
| Same, counting rows under 8 tokens | **70** md rows | [R-fm] | R01b_legacy_coverage.py (`CLAIM R01 md_copied_rows=70`) |
| **Why 70 versus 67** | **Explained from the code:** R01 skips any description with fewer than 8 word tokens (`if not g: short += 1; continue`, `R01_legacy_copy.py:53`, and 8-grams need 8 tokens), R01b has no such filter (`R01b_legacy_coverage.py:29`). The 3-row gap is therefore the md-equal rows with under 8 tokens. V5-round1.md says the same in words ("21 from the ASI md, 46 from `additional-`, and 3 short ones under 8 tokens"). | [R-me] code read; the identity of the 3 rows is now **[R-gate 2026-12-14]**: INC-02191, INC-02300 and INC-03300, all three ASI-file rows | |
| Rows touched by exact equality, both files | **157** (154 + the 3 short ASI rows). The gate's union of R01 (character route) and N02 (exact) is also 157, so R01-A plus N02-B touch **157 rows, not 168**. (My earlier "154 to 157, not measured" is superseded by this.) | [R-gate 2026-12-14] | Gate's own run on a3276272: union of the character-route set (92) and the N02 exact set (87). |
| Json-exact rows whose text is *also* tracker text | **11 by 8-gram containment >= 0.80** [R-fm] (V5 reported 10 more at 0.30-0.80 [A]); **22 by the character route** [R-gate 2026-12-14]: the 92 = 70 md-exact (24 ASI + 46 additional) + 22 rows whose description equals a crosswalk string and is an edited copy of a tracker cell (3 ASI, 19 additional). **The overlap between R01 and N02 is 22 rows, not 11.** | [R-fm] (11); [R-gate] (22) | R01_legacy_copy.py (11); gate: difflib blocks of 20+ chars, tracker cell -> description, coverage >= 0.80 (22). The 8-gram figure undercounts for the reason in the next row. |
| Of the 114 `legacy/incidents.json` descriptions, how many are tracker copies at >= 0.80 | **27** (5 from the ASI file, 22 from `additional-`). A rights-holder statement covering "the 87 shipped rows" would therefore include **3 shipped rows carrying the OWASP ASI file's text** (the ASI-file share of the 22 overlapping shipped rows). | [R-gate 2026-12-14] | same route |
| "NEAR" and "PARTIAL" rows by 8-gram containment | 0 and 0 | [R-fm] | **This is a metric artifact, not a finding.** J5 showed word 8-grams do not survive light edits (INC-02186, the tracker cell minus its articles, scores 0.04), and the script has no lightly edited positive control. Do not cite "bimodal" or "0 near". |
| **Edited-copy-tolerant count** | **at least 92 rows** at character-level coverage >= 0.80 (91 + INC-02191); 8 more partial; 87 of the 91 are `curated`, 3 `auto`, 1 `reviewed`; all 91 lack `content_license` | [A], by a **different route** (difflib blocks of 20+ chars, tracker cell -> description; J5) | JUDGE-round1.md J5 section. **Now also re-derived by the gate on a3276272 [R-gate 2026-12-14]: 92 = 70 + 22 (above), and the split is 27 ASI + 65 `additional-`.** It is the independent route. |
| `source_status` of the 154 | all `active` | [R-fm] | Note this is a different field from `status` (`retracted/disputed/unverified`), which is where N02's "77 active + 10 unverified" comes from. Not a contradiction. |
| Probe and control | INC-01370 containment 1.00; INC-02646 (rewritten under D97) 0.00 | [R-fm] | R01 probes |
| The wheel carries them | 70/70 per V5; 18 further tracker-derived rows outside the exact set also carried (R01c's own control printed 18, "must be 0") | [R-gate 2026-12-14] | gate ran R01c on the PyPI v2.14.0 wheel (sha256 = PyPI digest): 70/70 (35 whole, 35 truncated); all 157 union rows are in the wheel's min.json. The 18 further rows are V5's figure ([A]). |

**Two things the headline "92 tracker rows; upstream CC BY-SA 4.0" does not say.**
1. **Only one of the two tracker files is shown to be OWASP's.** `legacy/ASI_Agentic_Exploits_Incidents.md` has git blob `f59c55e5`, equal to the blob the OWASP contents API reports (J5, [A]); its upstream repo's LICENSE.md reads CC BY-SA 4.0 (read by me above). `legacy/additional-exploits-incidents.md` has **no upstream match**: V5 found 0 of its 79 cells in the current GASI tracker, J5 found no such file in the GASI tree, and GitHub code search finds only this repository ([A]). Its own first lines call its contents *"proposed additions to the Exploits & Incidents Table, sourced from publicly disclosed vulnerabilities, CVEs, and researcher write-ups not already covered in the tracker"* ([R-me], file read). By the exact-equality route **46 shipped rows come from that second file and 24 from the ASI file** (21 if descriptions under 8 tokens are excluded; the 3 short rows are all ASI). By the character route the 92 split **27 ASI and 65 `additional-`** [R-gate 2026-12-14]. Whether the second file is anyone's licensed text, and whose, is a question only the user can answer (Q3).
2. **22 of the legacy-json rows carry tracker text too** (3 ASI, 19 `additional-`; [R-gate 2026-12-14]), so R01 and V5-N02 overlap. Recommendation (mine, not a ruling): rule on a row counted in both once.

### 2.3 Upstream licence
CC BY-SA 4.0, read raw from the hosting repo's LICENSE.md (section 1.4). The GitHub licence field says NOASSERTION. The OWASP site footer wording is quoted in SOURCE_LICENSES §1.6 (raw-HTML confirmed 2026-10-13 by red-reviewer, per that row). **The tracker file itself carries no licence line in its first 8 lines** ([R-me]); it inherits whatever the repository LICENSE.md says.

### 2.4 Options

| | Option | Data change | Licence-surface change | Q-SA | Effort and gate |
|---|---|---|---|---|---|
| R01-A | **Rewrite from primary sources** (D97 route) | `description` and `updated` on **at least 92 rows** (J5 floor; plus the edit-tolerant partials if the user wants them: 8 more). The 46 rows from the unidentified second file are a separable batch. | NOTICE-DATA: add a paragraph in past tense for the releases that carried the text (D97 shape); SOURCE_LICENSES: new row; CORRECTIONS row; README:201 gains a licence-neutral mention only if the user wants it. dep5 unchanged. `legacy/` itself still needs a licence line (below). | The rewritten rows would no longer carry the upstream text, so on the project's recorded positions (D97) the question would not attach to them going forward. Does not change it for releases already published (v2.14.0 wheel, HF, Zenodo, GitHub release) and does not touch `legacy/` or the source archives. | Large. 92+ rewrites, each from the row's own cited references (the tracker's "links" column suggests they exist; **not checked row by row**). Needs a field-level delta under agreement 2. **Known hazard:** a description change can move description-coupled fields (the WS0-T3 cascade relabelled 372 AIAAIC rows through description -> classifier coupling, `docs/audits/WS0-T3-cascade-2026-07-18.md`); the delta must show `corpus`, `attack_vector` and tags unchanged or each move justified. Gate: red-reviewer on the delta plus an overlap proof with a *character-level* check (the 8-gram check cannot see edited copies). |
| R01-B | **Reduce to facts + link** (D2/E21 route: a templated structural sentence, no tracker prose) | `description` on the same 92+ rows, replaced by a template built from id, date, CVE, affected product, vector | Same as A. | Same as A. | Smaller than A (a template, not 92 rewrites) but loses the descriptive text, and the 68-87 `curated` rows are the corpus's top tier. Same delta and cascade gate. |
| R01-C | **Attribute and mark under share-alike** (D80/AIAAIC-row route) | A row-level `content_license` object on the matched rows (92+), `source` set to a new slug (the schema says the slug comes from the `description_source` vocabulary, so a vocabulary change is needed: **a schema question for WS3**), `license: CC-BY-SA-4.0`, attribution to the OWASP Gen AI Security Project, `obligations`. No text change. | NOTICE-DATA paragraph; SOURCE_LICENSES row; dep5 cannot carve rows, so its comment must say the row-level marker governs; LICENSE-DATA wording on row-level exceptions; README:201 and the HF card list the exception (as they do for AIAAIC). | **This is where Q-SA bites hardest**: it leaves BY-SA text in the CC-BY-4.0 file and relies on the marker. The AIAAIC precedent (D11 (b)) did exactly this, but D11 was ruled for a source where only the headline question was live. | Medium: marker plus delta (one field on 92+ rows). Needs the per-row set fixed first (by the independent route). |
| R01-D | **Ask first** (outreach to the OWASP project, and for the `additional-` file to whoever the user says wrote it) | None until a reply. | An interim disclosure in NOTICE-DATA and a SOURCE_LICENSES row (D96 shape: carve out now, decide next). | Defers Q-SA. | A draft email is owed if chosen; the user sends it. OWASP's reply clock is unknown. |
| R01-E | **Disclose only** (D175 shape) | None. | NOTICE-DATA paragraph and SOURCE_LICENSES row stating the rows, the upstream and the licence, plus a CORRECTIONS row. | Leaves Q-SA open and says so. | Small. Note D175 accepted disclosure for a *time-limited* gap in a release, with the rewrite still owed; it was not a standing posture. |

**Whichever option is chosen:** `legacy/ASI_Agentic_Exploits_Incidents.md` is a byte-identical copy of an OWASP CC BY-SA file kept in the repository and its archives with no licence or attribution line (`reuse lint` lists both legacy md files as lacking copyright and licence information, [A] V5). That is separate from the dataset rows and needs its own ruling: keep with an attribution and BY-SA dep5 stanza, or remove from the tree (a file removal, which is not an entry deletion). It is a repository change, so it sits in the user's ruling too (Q4).

---

## 3. V5-N01 and V5-N02: the `curated` tier and the crosswalk-seeded rows

### 3.1 V5-N01 (a truthfulness defect with a licence consequence)
**Finding.** `docs/DATA_DICTIONARY.md:11` defines `quality_tier: curated` as "(hand-written/maintainer)" and `docs/DATASHEET.md:101-102` calls the legacy seed "hand-written" ([R-me], grep). **68 of 109 `curated` rows ship a description equal to tracker text** [R-fm: `CLAIM N01 curated_rows=109 with_verbatim_OWASP_tracker_description=68`; e.g. INC-02627, INC-02480]. J5's character route gives **87 of 109** at >= 0.80 [A, different route]. The other 2 of the 70 exact tracker rows are `auto` (V5: 68 + 2 = 70, which agrees with R01b's 70 [R-me arithmetic]). Control: auto-tier CVE/GHSA rows find 0 hits [A V5].

**Licence consequence.** The label tells a reader that the text is the maintainer's own. For 68 to 87 rows it is not shown to be. Recommendation (mine): treat this as a documentation fix whichever way R01 is ruled.

**Options.**
| | Option | Change |
|---|---|---|
| N01-A | Correct the two docs in place (DATA_DICTIONARY, DATASHEET) to say `curated` means selected and vetted, not that the text is the maintainer's own; no data change. | 2 live surfaces. WS0 can do it after the user approves the wording. |
| N01-B | Add per-row provenance (`description_provenance`; the field exists, the 79 AVID-marked rows carry `original` [R-me]) to the rows found. | Data and schema change on 68 to 87 rows; belongs with R01 option A/B/C so the delta is taken once. |
| N01-C | Rewrite the rows (R01-A/B): the label then becomes true for them. | As R01. |

### 3.2 V5-N02 (`legacy/incidents.json`, the crosswalk seed)
**Finding.** `legacy/incidents.json` describes itself as *"Maintained as part of the GenAI Security Crosswalk"* ([R-me], file read, line 4; "generated 2026-04-10"). **87 shipped rows** have a description equal to one of its description strings [R-fm: `CLAIM N02 ... =87`; per J5, 77 `status`-active plus 10 `unverified`]. All 114 of its descriptions appear verbatim in `GenAI-Security-Project/crosswalk` `data/incidents.json` [A, N02 script, which compares to upstream HEAD; J5 repeated it at the pre-seed commit `ea4b424f`, where `emmanuelgjr/GenAI-Security-Crosswalk` already held 114/114]. Licence-surface mentions of the crosswalk, 0 [R-fm]. `reuse lint`: copyright but no licence [A].

**Upstream licence, read raw (section 1.4).** Both repositories' LICENSE.md: CC BY-SA 4.0. Holder line:
| Where | Copyright line | Date |
|---|---|---|
| `emmanuelgjr/GenAI-Security-Crosswalk` at `ea4b424f` | *"Copyright (c) 2026 emmanuelgjr"* | read 2026-12-14 [R-me] |
| `emmanuelgjr/GenAI-Security-Crosswalk`, current | *"Copyright (c) 2026 emmanuelgjr"* | read 2026-12-14 [R-me] |
| `GenAI-Security-Project/crosswalk`, current | *"Copyright (c) 2026 OWASP GenAI Data Security Initiative"* | read 2026-12-14 [R-me] |

J5 puts the change in the organisation copy at 2026-08-28 [A]. My own read of that file's history (GitHub commits API through WebFetch, 2026-12-14, four commits on `LICENSE.md`): `bf889de0` 2026-03-27 "Add MIT License to the project"; `69020254` 2026-03-27 "Fix license file and add v1.1.1 changelog entry"; `f5d3dd49` 2026-08-28 "Fix all markdown lint errors"; `ba43c096` 2026-08-28 "fix(ATTR-01): confine personal attribution to the two sanctioned spots (#9)", **all four shown with author login `emmanuelgjr`**. I read commit messages only, **not the diffs**, so I do not know what each commit changed. It does show the licence file's text was MIT at some point on 2026-03-27 before it read CC BY-SA at `ea4b424f` on 2026-04-10. [R-me]; the tool said the list was a complete 4-commit page.

**Authorship, as a fact with its limits.**
- Per V5 and J5 [A], every commit to the crosswalk's `data/incidents.json` up to the seed date 2026-05-12 is by the account `emmanuelgjr` (V5: 8 commits; J5: all commits up to the seed date). `emmanuelgjr` is also the account that owns this repository (`Homepage` in `pyproject.toml:41`, [R-me]).
- My own attempt to tally the organisation copy's `data/incidents.json` history through WebFetch returned 12 commits (11 by the owner account, 1 by another account) between 2026-09-15 and 2026-11-26 and was **truncated by the tool**. It is **not a count and is method-suspect**; the N02 script's `gh api` route is the one to rely on. The gate's figure on that path: 23 commits, the only non-owner one being 1 commit by another account dated 2026-10-01, after the seed [R-gate 2026-12-14].
- **Limits.** Commit authorship is not proof of sole authorship and is not proof of who holds copyright. It cannot show whether text was written by others and merged, whether it was copied from third-party incident reports, whether the author's employer or another party holds rights, or whether anything was assigned or licensed to OWASP when the repository moved into the organisation. The organisation copy "imports the same SHAs" (J5, [A]), so the history was moved, not rewritten. Nothing here shows what terms the move was made on.
- **Not concluded.** Who holds the rights in these 87 descriptions today is a question for the user (Q1, Q2).

**Brief and record corrections that bear on this item.**
- The brief and V5 call `emmanuelgjr/GenAI-Security-Crosswalk` "archived". The API says `archived: false`, `pushed_at: 2026-12-07T22:14:39Z`, `owner.type: User`. The organisation copy is also `archived: false`, `pushed_at: 2026-12-14T19:01:37Z`. [R-me, GitHub API JSON via WebFetch.] J5 had already flagged this.
- RESULT's phrase "whose copyright holder has changed" is accurate only as to the line in the organisation's LICENSE.md. The personal repository's line is unchanged.

### 3.3 Options for N02

| | Option | Data change | Licence-surface change | Q-SA | Effort and gate |
|---|---|---|---|---|---|
| N02-A | **Rights-holder statement.** If the user confirms they wrote the 87 descriptions (note 3 of the 87 shipped rows carry the OWASP ASI file's text, so a statement covering "the 87" would reach OWASP's text; see Q1) and granted the organisation no exclusive or assigning terms, record that, together with their own CC BY 4.0 grant of the same text in this dataset. | None. | NOTICE-DATA and SOURCE_LICENSES row recording the origin ("prior work by the maintainer, also published as CC BY-SA 4.0 in the crosswalk"); a dep5 comment; the rights-holder name in one canonical spelling (RU-09, Q6). | Q-SA is posed about the *upstream licence's* effect on the maintainer's own text. Whether a holder who has offered text under BY-SA elsewhere may also license it CC BY here is a question of law I do not answer. | Smallest. Depends entirely on facts only the user has. A false statement here would be worse than the gap. |
| N02-B | **Rewrite from primary sources** (D97 route) | `description` and `updated` on 87 rows (the 22 that also match tracker text are counted once; R01-A plus N02-B touch **157 rows**, not 168, [R-gate 2026-12-14]). | As R01-A. | As R01-A. | Large; same cascade hazard and delta gate. |
| N02-C | **Mark as BY-SA** (row-level) | `content_license` on 87 rows. | As R01-C. | As R01-C. Note it would label the maintainer's own possible work as third-party BY-SA. | Medium. |
| N02-D | **Confirm with the named holder** (OWASP GenAI Data Security Initiative) | None until a reply. | Interim disclosure. | Defers Q-SA. | Draft email owed if chosen; the user sends it. Whether the user can speak for the named holder is Q2. |

---

## 4. K3-C1: curated AVID descriptions that copy `avid-db`

**Finding (H3-C1, confirmed by K3 per JUDGE-round2.md line 7).** 20 of 108 compared curated AVID descriptions are character-level copies (>= 0.80) of their `avid-db` record (9 at >= 0.95, 11 at 0.80-0.95); 41 more fall at 0.50-0.80; the shuffled control gives 0/108 reach 0.80; an articles-dropped copy still scores 1.00. All 20 ship in `data/incidents.json` and none carries `content_license`. [A] (hunter and judge figures; the judge refetched 5 AVID and 7 cvelistV5 records independently and the hunter's fetch cache was the hunter's own bytes for the rest, so the comparison text is partly testimony). `AVID-2023-V025` is absent upstream.

**By the upstream record's own class (H3's label; I did not verify the class of each record) [A]:**
| Class | Rows | Example ids | What the existing licence surfaces say |
|---|---|---|---|
| CVE Entry | 11 | INC-03991, INC-02355, INC-02218 (1.00) | SOURCE_LICENSES §6.1: CVE-class AVID records carry CNA text governed by the CVE ToU (§6.2), not by MIT. §6.2 quotes the ToU grant: *"MITRE hereby grants you a perpetual, worldwide, non-exclusive, no-charge, royalty-free, irrevocable copyright license to reproduce, prepare derivative works of, publicly display, publicly perform, sublicense, and distribute ... CVE"*, conditioned on reproducing MITRE's copyright designation and the licence. That notice is in NOTICE-DATA. [R-me, quoted from the live row.] |
| AIID Incident | 5 | INC-07350 (1.00; its description is one 16-word sentence, [R-me]) | AIID's snapshot `license.txt` reads *"Unless otherwise noted, the database is shared under (CC BY-SA 4.0)"* (SOURCE_LICENSES §1.2a, quoted). E23's resolution covers the sanctioned-snapshot population that ships (template description, no AIID narrative) and names a tripwire for AIID's own text reaching shipped rows. **These 5 are AIID-class text relayed through AVID records, a path §1.2a does not enumerate** (I read §1.2a as quoted; I did not re-read the E23 file). Whether the tripwire is met is a question for the user. |
| LLM Evaluation | 4 | INC-05117, INC-05119, INC-05176, INC-05177 (>= 0.98) | AVID-authored content: per NOTICE-DATA lines 132-164 these fall under the MIT grant, whose notice already travels with the data. The gap is only that the rows are unmarked. |

**Upstream licence.** `avidml/avid-db` LICENSE: MIT, Copyright (c) 2022 AVID, [R-me, raw fetch]. NOTICE-DATA lines 160-164 already say the MIT grant *"does not extend to third-party material (papers, news, other databases, CNA text) that an AVID record summarises"* [R-me]. So the existing text already discloses the limit; what is missing is the row-level comparison D173 asked for. The existing marker for AVID rows is `content_license {source: avid, license: MIT, obligations: [attribution]}` on 79 rows [R-me, sample at `data/incidents.json` ~1511981].

**Surfaces carrying the text:** `data/incidents.json`, the three min.json copies and the published wheel, INCIDENTS.md, STIX, HF, as in section 1.1.

**Short factual sentences.** Several matches are one short factual sentence (INC-07350, INC-03991). Whether a sentence that short is protected expression is a question of law and is one reason the threshold below is the user's to set.

| | Option | Data change | Licence-surface change | Share-alike | Effort and gate |
|---|---|---|---|---|---|
| K3-A | **Mark the copies (the D173 route)**, threshold >= 0.80 | `content_license` on **20 rows**; `source` avid (4), cve (11), and for the 5 AIID-class rows a slug that does not exist yet (or `aiid`, subject to E23 and a vocabulary decision). | the NOTICE-DATA and dep5 marker sentence adds avid/cve rows (they carry no per-source marker counts, so no count changes); SOURCE_LICENSES §6.1 "Not compared" sentence closes; README:206 unchanged. | Per the quoted MIT and CVE ToU wording, those two are notice-based (whether that suffices is the user's call); the **only** BY-SA element is the 5 AIID-class rows, if the text is AIID's. | Small. A delta of one field on 20 rows. |
| K3-B | Mark at a lower threshold (>= 0.50) | 61 rows (20 + 41 from H3), subject to a re-measure. | As K3-A. | As K3-A, wider. | Small, but the 41 are partial copies and the threshold needs a justification. |
| K3-C | **Rewrite** the 20 | `description` and `updated` on 20 rows from primary sources (the D97 route at a manageable scale). | Past-tense paragraph; the 11 CVE rows could simply cite the CVE record. | The rewritten rows no longer carry the AVID-relayed AIID text, including the 5 AIID-class rows. | Medium. Cascade-hazard check applies. |
| K3-D | Do nothing; keep the D173 wording ("mark only those that reproduce it") but defer | None. | None. | Open. | None. The comparison now exists, so deferral is a choice, not a missing input. |

---

## 5. R71: OWASP LLM Top 10 mapping descriptions

**Already ruled.** D96 (carve-out now, rewrite next release) and D99 (the crosswalk file included), 2026-10-13. D175 (2026-11-27): v2.14.0 shipped with the rewrite not done ("ship and disclose"); the carve-out stays and the rewrite remains owed. `NOTICE-DATA:282-288` and dep5 say so [R-me]. What is open is **whether and when to execute the rewrite**, and whether the carve-out narrows afterwards to codes and names (a further ruling, as for the ASI file).

**Measurements, two metrics that should not be cited against each other [R-me reading of both records].**
- D96/D99 (red-reviewer, raw text, 5-gram overlap plus longest run; "verbatim" = run >= 20 or >= 50% of 5-grams, "near" = run >= 8 or >= 10%; controls 100/0/0): 2026 file 4 verbatim, 6 near, 0 own; 2025 file 4 of 10 copied; crosswalk 20 names and 10 `scope_change` strings: 2 verbatim, 3 near or shared phrase, 5 own. Source: NOTICE-DATA lines 256-288 and SOURCE_LICENSES §3.7.
- R71 (V5, J5 rerun, 8-word-gram containment of the mapping description in OWASP's page): **9 of 10** 2026 entries share at least one verbatim 8-word span; **2 of 10** (LLM01 0.51, LLM05 0.57) reach >= 0.5; median 0.26; rotated and reversed controls 0.00 [A: J5 reran on 2026-11-30 at 496df0d9, not today. **[R-gate 2026-12-14]**: the gate reran R71 on a3276272 with the same values (2/10 at c8 >= 0.5, 9/10 with an 8-word span, median 0.26, controls 0.0). A rerun is the same route as V5 (form b); the controls are what makes it fire]. The CLAIM line's "verbatim(c8>=0.5)" is a **different definition of "verbatim"** from D96's. Citing "2 of 10 verbatim" against NOTICE-DATA's "4 verbatim" is a trap: they measure different things. The one entry without an 8-word span is consistent with D96's LLM10 (19%, run 7).
- Not measured by R71: the 2025 file, and the crosswalk (it counted 9 prose fields over 8 words; D99 counted 10 `scope_change` strings; a definition difference I did not reconcile).

**Upstream licence.** CC BY-SA 4.0, stated three ways in SOURCE_LICENSES §3.7 and confirmed on raw text by red-reviewer 2026-10-13 [A, per that row]. I did not re-fetch it.

**Surfaces.** The D96 measurement found the descriptions only in the mapping files and the repository and Zenodo archives, not in STIX, TAXONOMIES or the package ([A]; and `pyproject.toml` includes only `src/genai_incidents/**` in the wheel [R-me]).

| | Option | Data change | Licence-surface change | Share-alike | Effort and gate |
|---|---|---|---|---|---|
| R71-A | **Keep the carve-out and disclosure, defer the rewrite** (current state, D175) | None. | None now. The "has not been done" sentences stay true until the rewrite lands. | Handled at file level by the existing dep5 stanza; Q-SA is not asked of rows here because the files are carved out. | None. Risk: the wording hedges its own currency until the rewrite. |
| R71-B | **Rewrite as the project's own paraphrase** (the D96 plan) | `mappings/owasp_llm_top10_2026.json` 10 descriptions; `owasp_llm_top10_2025.json` the 4 copied (or all 10); `owasp_llm_2025_to_2026.json` the 10 `scope_change` strings (the 5 verbatim or near ones at least). These are hand-maintained mapping files, not `data/*.json`, so the hand-edit prohibition does not apply, but a field-level delta and the render cascade (INCIDENTS.md, TAXONOMIES.md, charts, site) do. | After it lands: narrow the dep5 stanza and NOTICE-DATA to codes and names (a further ruling); past-tense CORRECTIONS note; SOURCE_LICENSES §3.7 Action cell. | On the D96 position, after the rewrite the carve-out narrows to codes and names as for ASI (a further ruling). | Medium. Needs the overlap proof at a character level (the D96 5-gram check misses edited copies, as J5 showed). |
| R71-C | **Drop the description fields** (codes and names only) | Remove or empty the description and scope strings. | As B. | As B. | Medium; loses content the site may display. |

---

## 6. R54: OECD AIM `title`

**Finding.** The OECD AIM `title` is machine output. NOTICE-DATA and the AIM methodology page say the metadata is *"LLM-generated (OpenAI's o3-mini) from the top three articles of each event"* (SOURCE_LICENSES §1.5, quoted, raw-HTML confirmed twice on 2026-07-30 per that row). **3,935 of 4,104** shipped OECD rows carry a title equal to the ingest title [R-fm R54 run; J5 recount by a different route (title-set join) also 3,935]. D116/E21 recorded "3,937"; D119 moved two rows to AIID titles (INC-00437, INC-14682), so 3,935 is the current figure ([R-me], SOURCE_LICENSES §1.2a row).

**"Written twice per row" is refuted for shipped data** (0 rows with the title in a shipped reference title [R-fm]; J5 route: the string appears nowhere else in the wheel min.json; in `data/`, INC-08088 has it once at `references[6].title`, a third-party news link, a coincidence of headline and not the OECD attribution). The duplicate exists only in `ingest/oecd_aim_full_incidents.json`, which is in the repository and its source archives. [A/R-fm]

**Upstream terms.** OECD general terms (`oecd.org/en/about/terms-conditions.html`), **still unread from the primary page**: it returned HTTP 403 to every fetch tried, and the License cell says its quotes are corroborated by searches, not by a direct 200 read. That is an absence of a primary read, **method-suspect and carried from the live row (not re-fetched by me today)**; red-reviewer's raw-header check is the right route (section 8). The AIM methodology page (direct 200) says AIM use *"is subject to the terms and conditions found at www.oecd.org/termsandconditions"* and disclaims third-party copyrights. E21 left `title` as *"a separate, narrower open question"* and ruled `description` reduced.

**Not share-alike.** The OECD terms as quoted are an attribution regime, so on that reading Q-SA is not the question here (the project's recorded position, not a ruling). The question is **who, if anyone, owns machine output derived from copyrighted third-party news**, and whether OECD's grant reaches it. E21 found it genuinely ambiguous.

**Where D116 stands.** D116(d): keep the existing titles, add no new OECD rows until clarified, send the follow-up email (the user sends). My grep of `docs/outreach/README.md` found one OECD row, the 2026-07-31 send to `ai@oecd.org`, with no reply recorded and no row for a D116 follow-up [R-me, local text; this does not show a follow-up was not sent]. Whether the follow-up went out is Q7.

| | Option | Data change | Licence-surface change | Effort and gate |
|---|---|---|---|---|
| R54-A | **Keep and wait (D116 as ruled)**, with the follow-up sent | None | None; README:203 already says `title` is an open question | None. The OECD-held machinery keeps new OECD rows out. |
| R54-B | **Replace OECD titles** with a templated structural title, or with the AIID title where the row also has one (as D119 did for 2 rows) | `title` and `updated` on up to 3,935 rows. **Rows with an OECD title AND an AIID link: 0 of 3,935 [R-gate 2026-12-14]** (gate's own join), so the AIID-title branch covers no rows and only a templated title is available. | NOTICE-DATA and SOURCE_LICENSES §1.5 title paragraph; CORRECTIONS row | **Large and gated.** Titles feed dedupe identity; and SOURCE_LICENSES §1.2a says a retitle of a published row carrying an OECD-AIM id needs a signed approval record (`docs/audits/D42-approved-refresh-merges.json`, absent today). Downstream in INCIDENTS.md, STIX names, the site and HF. Field-level delta; cascade check on merge keys. |
| R54-C | **Keep, with a stronger disclosure** | None | Surface wording only (it is already disclosed) | Small |

---

## 7. Questions only the user can answer

1. **Authorship of the crosswalk descriptions (N02).** Did you write the 114 descriptions in `legacy/incidents.json` (the 87 shipped rows)? Did anyone else draft, edit or contribute any of them? Were any copied or closely adapted from third-party reports? Note: 27 of the 114 descriptions are tracker copies at >= 0.80 (5 from the ASI file, 22 from `additional-`) [R-gate 2026-12-14], so a statement covering "the 87" would include 3 shipped rows carrying the OWASP ASI file's text.
2. **Terms of the move into the organisation (N02).** When the crosswalk moved into `GenAI-Security-Project` and the licence line changed to "OWASP GenAI Data Security Initiative" (2026-08-28), did you assign, license or contribute the text on any terms, and are those terms written down? Can you act for the named holder? Recorded fact for this answer: in `GenAI-Security-Project/crosswalk`, `bf889de0` adds an MIT licence; `69020254` replaces it with CC BY-SA the same day (2026-03-27); `ba43c096` (2026-08-28) changes the holder line from `emmanuelgjr` to "OWASP GenAI Data Security Initiative" in a commit titled "confine personal attribution to the two sanctioned spots"; all four commits on the file are by `emmanuelgjr` [R-gate 2026-12-14 for the replace/holder-line readings; my own read was commit messages only].
3. **The second tracker file (R01).** Who wrote `legacy/additional-exploits-incidents.md` ("proposed additions to the Exploits & Incidents Table")? It matches 46 shipped rows by exact equality (65 by the character route, [R-gate 2026-12-14]) and has no upstream match. Was it submitted to OWASP, and on what terms?
4. **The `legacy/` directory itself.** Do you want `legacy/ASI_Agentic_Exploits_Incidents.md` kept in the tree (and so in every archive) with a BY-SA attribution and stanza, or removed from the tree?
5. **Q-SA.** Do you want this answered by counsel, or does the project keep operating on its recorded positions (D80/D96/D11 (b)) until a reply or ruling? That choice decides whether options marked "defers Q-SA" are acceptable.
6. **Rights-holder spelling (RU-09).** V5-R60 found four raw strings in six places (`Emmanuel G. Jr.` in LICENSE/NOTICE/dep5; `Emmanuel G. Junior Rodrigues` in pyproject; `Emmanuel Guilherme Junior` in CITATION; `Junior Rodrigues, Emmanuel G.` in `.zenodo.json`) [A]. Which spelling is canonical? Any N02-A statement or marker names the holder, so this blocks it.
7. **OECD follow-up (R54).** Was the D116(d) follow-up email sent, and was any reply received?
8. **Thresholds.** Edited-copy threshold for R01 and K3 (>= 0.80 char-level, or lower)? Whether the 8 partial R01 rows and the 41 partial K3 rows are in scope.
9. **AIID-class rows (K3).** Do the 5 AIID-class near-copies meet the E23 tripwire, or are they inside E23's scope?
10. **Releases already published.** The v2.14.0 wheel, the HF dataset and the Zenodo and GitHub archives carry the text and cannot be recalled. Do you want a CORRECTIONS entry naming them under any option (D96/D172 did)?

---

## 8. Checks for red-reviewer (and the foreman), by route

Absence findings in this package, each **method-suspect until re-checked on raw bytes**:
1. `.reuse/dep5` has no `Files:` line matching `legacy`; NOTICE-DATA, LICENSE-DATA, SOURCE_LICENSES, CITATION.cff and `.zenodo.json` carry no tracker or crosswalk mention (R01b, plain local substring counts). **The absence claim itself was confirmed by the gate [R-gate 2026-12-14]: R01b tracker terms 0 on every licence surface except DATASHEET (1); "legacy" and "tracker" 0 on NOTICE-DATA, SOURCE_LICENSES, dep5 and LICENSE-DATA.** My first suggested check was defective: the bare word "crosswalk" also matches the D99 OWASP LLM mapping and the VERIS sense (on today's correct tree it returns NOTICE-DATA 3, SOURCE_LICENSES 3, dep5 1, CITATION.cff 1, `.zenodo.json` 1, every hit one of those two senses), so it could not distinguish present from absent. The pattern also needed the prose alternatives `Agent(ic)? Security Initiative|Exploits (&|and) Incidents`: the gate's probe sentence "The OWASP Agentic Security Initiative exploits and incidents tracker." counted 0 under the earlier specific-terms pattern. Replacement, specific terms plus those prose alternatives: `grep -c -i -E "GenAI-Security-Crosswalk|GenAI-Security-Project/crosswalk|Security Crosswalk|legacy/|ASI_Agentic|additional-exploits|agent_security_initiative|Exploits & Incidents|Agent(ic)? Security Initiative|Exploits (&|and) Incidents" NOTICE-DATA LICENSE-DATA docs/SOURCE_LICENSES.md .reuse/dep5 CITATION.cff .zenodo.json`. It prints a non-zero count for any surface that names the tracker or the crosswalk seed; it must print 0 on every surface today and a non-zero count after an attribution paragraph naming either is added (the fire test: add the line, expect the count to rise).
2. MISP export carries no `description`: build `export_misp.py` output and `grep -c INC-01370` for the Marimo sentence text. Fails if the sentence appears.
3. `reuse lint` lists the legacy md files as lacking licence: re-run and show the lines.
4. OECD general terms page unreadable (HTTP 403): `curl -s -o /dev/null -w "%{http_code}" -A "<generic UA>" https://www.oecd.org/en/about/terms-conditions.html` and, if 200, grep the raw bytes for the quoted grant sentence.
5. GitHub API licence `NOASSERTION` for the four upstream repos: `gh api repos/<owner>/<repo> --jq .license` for each; structured, not exposed to the HTML failure.
6. Crosswalk `LICENSE.md` history (the 4-commit list and the copyright-line change): `gh api "repos/GenAI-Security-Project/crosswalk/commits?path=LICENSE.md"` and `git show` the diff of `ba43c096` and `69020254`; **I read messages only**.

Figures that need a different-route re-derivation before any option is acted on (agreement 6):
7. **Union of rows touched by R01 and N02**: done by the gate [R-gate 2026-12-14]: 157; the split of the 92 is 27 ASI and 65 `additional-`. (Earlier "154 to 157, not measured" superseded.)
8. **J5's character-level route**: re-run by the gate on a3276272, 92 = 70 + 22 [R-gate 2026-12-14]. The 8-gram script still cannot see edited copies (control: INC-02186 must be found).
9. **`R01c_wheel_carries_copy.py`** was run by the gate on the published v2.14.0 wheel [R-gate 2026-12-14]: 70/70 carried, all 157 union rows in the wheel's min.json. Its own control printed 18 against a "must be 0" docstring, a defect in the script's control, not in the wheel.
10. **K3-C1 on main**: the K3 comparison used the hunter's fetch cache; refetch the 20 records. (R71 was rerun by the gate, same values.)
11. **AIID-title availability for R54-B**: measured by the gate, 0 of 3,935 [R-gate 2026-12-14].

Byte check (escape-sequence control bytes) on this file: run by the gate, 0 CR and 0 control bytes [R-gate 2026-12-14]. (I could not run it; no shell.)

---

## 9. Recommended for decision order (a recommendation, not a ruling)

1. **Q5 (who answers Q-SA, and may the project operate on its recorded positions meanwhile).** It decides how much every "defers" option is worth, and it governs R01, N02 and R71 at once.
2. **Q1, Q2, Q3 and Q6 (facts only you hold).** They are cheap to answer and decide whether N02-A (the smallest option, no data change) is even available, and whether the 46 `additional-` rows are anyone else's text at all. If Q1 and Q3 answer that you wrote the text, the headline 92 shrinks to the ASI-file rows (**27 by the character route, 24 by exact match** [R-gate 2026-12-14]).
3. **R01 / N02 together, one ruling** (recommendation: the 22-row overlap makes two separate rulings liable to be inconsistent). Interim in any case, as D96 did (also a recommendation): an attribution and disclosure paragraph in NOTICE-DATA and a SOURCE_LICENSES row, so the live surfaces stop saying nothing.
4. **N01-A** (relabel the two docs). No ruling on Q-SA needed; it fixes a false description.
5. **K3-C1 (D173) at >= 0.80 on 20 rows**, after Q9. Small, and it finishes a ruled task.
6. **R71**: pick a release for the D96 rewrite, or keep D175's deferral explicitly.
7. **R54**: confirm the D116 follow-up status (Q7) and keep D116 unless OECD replies.

---

## 10. Premises in the brief that did not hold, and one it left out

- "Upstream commit authors up to 2026-05-12 (**archived repo**)": the repository is **not archived** (`archived: false`, pushed 2026-12-07). V5's label was wrong and J5 had said so.
- "R01 ... exact=154": the 154 is **not 154 tracker rows**. 87 of them are crosswalk strings (N02), and 46 of the rest come from a tracker file with no identified upstream. The OWASP-matched exact set is 24 rows (21 at 8+ tokens plus 3 short); by the character route 27 ASI and 65 `additional-` [R-gate 2026-12-14].
- `near=0 partial=0`: a metric artifact (J5), not a finding.
- The 70 vs 67 difference is explained from code (short-description skip), not unexplained.
- RESULT says "87 rows from the crosswalk, whose copyright holder has changed": true of the organisation copy's LICENSE.md line; the personal repository still names `emmanuelgjr`.
- The brief did not mention that the licence file in the crosswalk was MIT on 2026-03-27 (message-level reading only) before reading CC BY-SA at the pre-seed commit.

---

## Update 2026-12-14: rulings received

Quoted verbatim from PROGRESS.md on main 6875b6dc (the D190 ruling, the licence question and the D191 ruling); where this package's sections differ, the board governs.

> - **⚖ USER RULING D190 (2026-12-14), on the RU-10 package.** The user's words: "CC BY-SA is the license, 2 it was me feel free to improve and replace, 3,4 and 5 feel free to revamp as need to it make the repo top of class something its recognized and referable as best practice worldwide".
>   - **(1) Q-SA:** the upstream licence is recorded as CC BY-SA 4.0. **Foreman reading:** the DATASET licence is unchanged (MIT AND CC-BY-4.0); relicensing the dataset was NOT ruled. The user was told this reading and asked to say if they meant otherwise.
>   - **(2) User-held facts:** the user is the author of the upstream text (the crosswalk descriptions and the legacy files) and authorizes improving and replacing it. **Foreman reading:** this authorizes the rewrite route. It does NOT by itself state that the user wrote OWASP's ASI tracker file (21 exact rows). That file stays third-party CC BY-SA unless the user says otherwise; rewriting those rows makes the question moot.
>   - **(3–5) Foreman discretion granted ("revamp ... best practice"). Routes chosen:**
>     - **R01+N02 → rewrite from primary sources (D97) for every affected row.** That is the union of R01 (J5 floor ≥ 92 plus edit-tolerant partials) and N02 (87), less the 11-row overlap; the exact set is measured by the spec.
>     - Past-tense NOTICE-DATA disclosure for the releases that carried the text, a SOURCE_LICENSES row, and a CORRECTIONS entry.
>     - `legacy/ASI_Agentic_Exploits_Incidents.md` is KEPT with a correct CC BY-SA attribution and dep5 stanza, so `reuse lint` passes.
>     - **N01:** fix the DATA_DICTIONARY/DATASHEET wording on the curated tier.
>     - **K3-C1:** rewrite at ≥ 0.50 (61 rows), closing D173.
>     - **R71:** paraphrase the OWASP mapping descriptions now and narrow the carve-out to codes and names.
>     - **R54/RU-12:** replace OECD verbatim LLM titles (3,935 rows) with the linked AIID title where one exists, else a factual templated title. **Its full field-level delta goes to the user before merge.**
>   - **Sequencing:** every data change is serial after W6/R32 merges (shared data/). The spec phase starts now (no data). Rewrites go into source/curation files and the build regenerates data/*.json (no hand-edit). Authoring is model-assisted, so it is disclosed per the AI-assisted change policy, and no model call enters the build path.
> - **User question (2026-12-14): "what would be the best license to share with the world but to protect what I built".** Foreman options memo (not legal advice) committed BEFORE it was shown: `docs/specs/licence-options-2026-12-14.md`, bf6048ab on ws0/d190-spec-2026-12-14 (pushed, ls-remote equal). The D190 spec dispatch was HELD pending the answer.
> - **⚖ USER RULING D191 (2026-12-14), all "(Recommended)" except the name:**
>   - **(1) From the next release: data CC BY-SA 4.0, code Apache-2.0.** Published releases (v2.14.0 and earlier) stay MIT / CC BY 4.0 (irrevocable).
>   - **(2) Add a trademark/naming policy** (TRADEMARK.md).
>   - **(3) RU-09: the rights-holder is "Emmanuel G. Jr."** (as in LICENSE); the GitHub handle stays an alias.
>   - **Foreman-measured inputs:**
>     - `git log` over *.py/src/scripts: 482 commits by the owner, 7 github-actions[bot], 1 schema-architect (agent), 1 Mayur Agnihotri (069d11e3, a one-value data edit in incidents.min.json, not code). So the code relicense needs no third-party consent.
>     - The licence strings sit in root/doc files, scripts/export_huggingface.py, export_misp.py, make_og_image.py, ingest_cve_nvd_expanded.py, tests/test_export_huggingface.py and test_notice_distribution.py. data/incidents.json carries no licence field, so no data rebuild.
>     - Dated records (docs/releases/*, outreach, specs, audits, the board) are NOT rewritten (agreement 4).
>   - **Effect on D190:** the R01/N02 rewrite of the owner's own text is no longer needed for licence compatibility. It becomes quality work, re-scoped after D191 lands. The 21 OWASP ASI rows become compatible as attributed CC BY-SA content. R54 (OECD terms unknown) and K3-C1 (AVID) keep their licensing relevance.

A later board note (same date) corrects the figures quoted there: overlap 22, union 157, ASI 24 exact / 27 by the character route (gate-ru10 on a3276272).

**DO-NOT-REGENERATE.** This file is a dated record of the inputs as they stood; do not regenerate it as a source.
