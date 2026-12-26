# Changelog

All notable changes to the dataset and tooling are recorded here.
The dataset uses [SemVer](https://semver.org/) — major bumps for breaking
schema or ID changes, minor bumps for additive schema fields or large
ingest expansions, patch bumps for routine refreshes and bug fixes.

## [Unreleased]

### Added - how strong the impact evidence is, on every entry: `impact_evidence` (plan U12, ruling D219)

- Every entry now lists the kinds of impact evidence it holds, strongest first: `sourced`, `rated`, `technical`, or `not-assessed` when there is none. Only `sourced` may be described as what happened.
- `cia.potential` is filled on the 6,916 entries with a CVSS vector: what the flaw **could** affect, not what happened. An empty list (13 entries) means the vector says none.
- Entries that stand: 22 `sourced` (one of them also `rated`), 1,687 `rated` only, 6,891 `technical`, 7,532 `not-assessed`. `not-assessed` does not mean there was no impact.
- `cost_stated` on a loss is also true for a charge the company gave up, such as a waived late fee. No record changes.
- No other field changes on any entry. See `docs/DATA_DICTIONARY.md`.

### Added - MIT harm ratings in a new field, `harm_severity` (plan U6, ruling D210)

- An optional field for the MIT AI Incident Tracker's 13 direct harm ratings and its highest score, one record per AI Incident Database id. The ratings are model-generated upstream, not reviewed by us, not comparable with `severity`, and never an input to it. See `docs/DATA_DICTIONARY.md`.
- 1,688 entries carry ratings for 1,769 AIID incidents, fetched on 2026-12-25 and 2026-12-26 (UTC). No other field changes on any entry.

### Added - 21 incidents from late 2026 where AI was the attacker's tool or the target (D215)

- INC-17701 to INC-17721. They include the attacks on the UK Department for Work and Pensions, Allstate, Interbank and Ivanti, the campaign against about 80 US government bodies, and the breaches that exposed Uber and Notion AI data through Fireworks AI.
- **Who says AI was used:** usually the victim or an authority, without published technical evidence. The tag `ai-evidence:suspected` marks the cases where even that party hedges. `ai-evidence:stated-by-source` means stated as fact, not proven.
- **Severity is a placeholder** (`Medium`, method `default`), because no source rates these cases.
- INC-17591 (European Commission) gains sources; nothing else on it changes apart from its dates of update.
- Of 27 candidates checked, 22 were imported as 21 entries, 1 was already here, 3 are on hold and 1 was rejected. (Notta was imported afterwards; see the next section.) Record: `docs/audits/import-ai-attack-cases-2026-12-25.json`.

### Changed - checked attack cases count as landmark (D216, D218)

- **`tier`:** the 21 cases above move from `feed` to `landmark`, and so does Notta (new, INC-17722). The published landmark count rises by 22. No other entry's tier changes. The rule: any entry with a `source_ids` value starting `CASE-`.
- **`confidence`:** an entry tagged `ai-evidence:suspected` is now `medium` at most. This lowers six entries from `high`: Allstate, ChatPlus, CSG Forte, Ivanti, the US government campaign and Wyoming.
- **Notta (INC-17722):** an attack took this AI transcription service offline for about two days. No source says AI was used in the attack or that an AI component was reached.

### Added - MIT AI risk domains in a new field, `mit_risk_domains` (plan U13, ruling D222)

- 1,687 entries carry the MIT risk domain that the AI Incident Database gives their incidents, one record per incident. A model assigned the labels upstream and we have not checked them. No domain is guessed for other entries, so absence means no label was given.
- The field feeds no other field. The `mit-risk-domain:*` tags hold the same labels and stay for one more release; switch filters to the field. See `docs/DATA_DICTIONARY.md`.

### Added - schema fields `cia`, `compliance` and `losses` (ruling D215)

- Three optional fields for what a source reports about one incident's impact: whether confidentiality, integrity or availability was affected, which laws or regimes are named, and which of 12 loss types occurred. Each statement links to one of the entry's references.
- A `losses` record says that a source reported the event, not that we measured a financial loss. `cost_stated` says whether the source mentions a cost (ruling D220).
- `cia` keeps `observed` (a source says so) apart from `potential` (derived from the CVSS vector: what a flaw could do, not what happened).
- A missing field means **not recorded**, not "no impact". See `docs/DATA_DICTIONARY.md`.
- First records, on 22 of the 23 entries checked on 2026-12-25 (INC-17701 to INC-17722 and INC-17591). INC-17703 has none and INC-17719 has only a compliance record, because their sources only suggest an effect. What was left out, and why: `docs/audits/impact-records-2026-12-25.json`. The free-text `impact` field stays as it is.

### Fixed - severity on 1,181 entries rated by AIRI (plan U9)

- **Cause:** AIRI scores severity from 1 (Negligible) to 5 (Catastrophic), and the importer read the score as 0 to 3. Minor cases were published as `High`, substantial ones as `Critical`, and the most severe ones often as `Medium`.
- **Effect:** `High` to `Medium` 593, `Medium` to `Low` 243, `Critical` to `High` 225, `Medium` to `Critical` 106, `High` to `Critical` 14. If you filter by severity, expect different results.
- **`label_method`:** the `severity` method changes on 1,256 entries. AIRI's value is now `mapping-table`, not `source-provided` or `default`.
- **Unchanged:** entry count, IDs, titles, descriptions, dates, references, taxonomy codes, corpus and tier.
- Record: `docs/audits/U9-airi-severity-2026-12-25.md`.

## [2.15.0] — 2026-12-24

### Added - 34 AI Incident Database entries

- INC-17590 to INC-17623, from the weekly refresh. No entry was removed.

### Fixed - default taxonomy codes on CVE-type entries (plan U4, rulings RU-02 and RU-03)

- **Cause:** the CVE ingest gave every entry supply-chain codes, and most entries code-execution and agentic codes, whatever the text said.
- **Now:** a code needs a reason in the entry's text, attack vector, CVSS or malware tag. ASI codes need an AI agent, supply-chain codes need a supply-chain attack, and `AML.T0049` marks applications that can be exploited over the network.
- **Effect on active entries:** `LLM04` 8,272 to 569, `ASI04` 8,082 to 320, `LLM10` 4,973 to 1,368, `ASI05` 3,877 to 697, `AML.T0010` 8,311 to 620, `AML.T0049` 577 to 4,407.
- **2,401 entries lose every taxonomy code.** 4,450 of 16,088 active entries now have none, up from 2,057. Our rules found no support for a code in them, which does not prove that none applies. If you filter by code, expect far fewer results.
- **Unchanged:** entry count, IDs, titles, descriptions, dates, references, severity, `attack_vector`, corpus and tier.
- Record: `docs/audits/U4-cve-default-codes-2026-12-23.md`.

### Added - swarmproof/agent-postmortems as a source (D198 evaluation, D200 ruling "facts and source links only"): 77 new rows, 100 upstream records attached to existing rows as references

- **What.** The Swarm Proof ledger of agent incidents and hazards (CC BY 4.0 as stated by the operator; release 2026.11.3, 181 records) is ingested from a pinned snapshot (`ingest/snapshots/swarmproof/`; tag, commit, sha256, fetch time in UTC and licence string in `ingest/wave14_swarmproof.provenance.json`) by `scripts/ingest_swarmproof.py` (`make ingest-swarmproof`, offline; `--fetch` is the only network path, writes the raw bytes outside the repository, and is not scheduled). `incident_count` 16,033 -> 16,110; rows 16,074 -> 16,151 (+77, INC-17624 to INC-17700). Built in-house; the proposer's adapter PR is declined.
- **Pinned by sha256.** `main` differs from the tag in one record while `generated_at` is unchanged. The raw tag file (1,527,570 bytes, sha256 `8b7f6b9a...`) is verified against the digest GitHub reports for the release asset. It is not fetched from the `github.com/.../releases/download/` URL: `github.com/robots.txt` disallows `/*/*/download/*` and `ingest/common.py`'s `urllib.robotparser` cannot read wildcard rules.
- **Facts and source links only.** Record id, title, date, record type (incident or hazard), system vendor, framework, models, tools and autonomy level, CVE, CWE, AIID and OECD ids, and every source URL with its publisher, title and type, plus a link to the record's page in the pinned release. The operator's narrative text, its severity, status, confidence, attack-vector, failure-class and tag labels, and its OWASP LLM (2025 edition), OWASP agentic and ATLAS mappings are never read. `description` is a deterministic template; severity is left at the build default, `corpus` and `attack_vector` come from our classifiers.
- **Join before adding.** 100 of 181 records hold an event the corpus already has and become references on the existing row (105 attachments; three umbrella reports attach to two or three rows each); 79 become new rows; 2 are excluded under INCLUSION.md section 1 gate 2 (a business decision, a benchmark-integrity story). Every key match (AIID or OECD id, CVE, source URL, title) and every event no key can find is decided individually, by an AI agent under review, in the script's review tables, or the run aborts; 6 of the 100 matches are `probable`. The review of this change found 3 duplicates in a sample of 45 new rows, and they are now attached instead; a few may remain.
- **Existing rows changed: 105, in three fields only** (`references`, `updated`, `last_seen`); the other 15,969 base rows are byte-identical, 0 removed, `id_deprecations.json` untouched. Full field-level delta, built from a control rebuild of the base tree: `docs/audits/D200-swarmproof-ingest-delta-2026-12-23.md`.
- **#88 interaction, reported not changed.** 2 of the 79 new rows carry a CVE id that `data/issue88_remediation.json` `exclude_suppress_source_ids` lists, so the merger drops them before dedupe (77 reach the corpus). The suppress list is unchanged; its overlap with AI-relevant CVE records is measured in the delta record as input for D207.
- **Licence.** `docs/SOURCE_LICENSES.md` section 1.10; `NOTICE-DATA` and `.reuse/dep5` count fourteen upstream sources with an obligation; `README.md`, `docs/DATASHEET.md` and the Hugging Face card text gain the source entry and a CC BY 4.0 attribution bullet. The attribution string is provisional: the operator has not confirmed it.
- **Tests.** `tests/test_ingest_swarmproof.py` (47 tests: parser contract, field extraction values, admitted fields only, free text and labels absent from every output, the matcher fires on known positives and not on a nonsense control, unreviewed key candidates abort, CVE ownership, fold exemption, the #88 report, the template wording triggers no classifier keyword, the fetch path against the release digest, a byte-for-byte rebuild of the committed outputs). Two existing files change with it: `ingest_hackingincidents.py` no longer dedupes against this wave's rows (re-running it against the new corpus had turned 19 ledger rows into attachments), and `tests/test_notice_distribution.py` counts fourteen sources.

### Fixed - false "remote code execution" labels on 1,820 OECD-sourced entries (audit R37, ruling D214)

- **Cause:** `scripts/ingest_oecd_aim.py` matched the letters `rce` inside words such as "source", "force" and "enforcement". It now matches whole words only.
- **Effect:** `attack_vector` moves off `rce` on 1,354 entries, 947 of them to `other`. `ASI05` is removed from 1,813, `LLM10` from 1,772 and `AML.T0050` from 1,765. Severity goes High to Medium on 1,053.
- **Unchanged:** entry count, IDs, titles, dates, references, corpus and tier. 18 OECD-only entries are still labelled `rce`: 6 on evidence of code execution, the rest from the separate "ransomware" rule.
- **Evidence:** titles, article titles, each row's own codes, and OECD's summary as read from this repository's history. Only labels derived from the summary are published, not its text. The longer text the original rule also read was never kept, so some entries may now be under-labelled.
- **OECD data stays frozen (D114).** The build accepts this one change by its exact file hashes, and only because nothing but label fields differ.
- Record: `docs/audits/R37-oecd-rce-relabel-2026-12-23.md`.

### Fixed - `benchmark_atlas.py --write-baseline --write-docs` left the doc block stale (found in RCF-F2; tooling only)

- In one invocation, the doc block was rendered before the new baseline was written, so `docs/LABEL_QUALITY.md` showed the old baseline's gate table and `--check` failed with "generated block is stale". This is the same command the gate's own failure message tells you to run. A second `--write-docs` was needed. The block is now rendered after the baseline write. Test: `tests/test_benchmark_atlas.py::test_one_pass_rebaseline_leaves_check_green` fails on the old ordering. No benchmark figure changes.

### Changed - site redesign: new colours, a flow chart, a heatmap and recordings (no data change)

- **New look** in light and dark: an ink-teal header, teal accent and new headings. Contrast is measured and listed in `docs/style.css`.
- **Flow chart (Sankey)** from source to attack type to severity. It draws the entries the table lists; selecting a block filters both. It works from the keyboard and has a table version.
- **Also new:** a Source filter, attack types by year as a heatmap, and a "Show me a case" button. The site payload gains `source_group`, derived from `source_ids`.
- **Four short GIFs** of the site in use. Each can be paused, loads only when visible, and stays still for visitors who prefer reduced motion.
- **README** opens with the flow chart, folds long release notes, and no longer tells contributors to edit `data/incidents.json` by hand.

### Changed - site rebuilt around finding a case (no data change)

- **Find:** the latest landmark cases, one-click views, and new period and tier filters sit above the table. The charts moved below it.
- **Share:** `#id=INC-...` opens one entry with its mappings, source link, copy-link and copy-citation buttons, and a prefilled error report. Back and Forward restore both the entry and the filters. Table IDs now link there instead of to the per-year page.
- **Label honesty:** severities and vectors set by a rule or default are marked as automatic. The site payload gains `severity_basis` and `vector_basis`, copied from `label_method`. The page no longer calls itself "curated" or says every entry maps to all four taxonomies.
- **Charts:** the page says the bars show collection, not how often incidents happen. Severity is drawn as a share of each year.
- **New files on the site:** `feed.xml` (Atom, the newest landmark entries) and `sitemap.xml`, from `scripts/gen_site_feeds.py`.
- **CSV export:** gains `Tier`, `Severity Basis` and `Attack Vector Basis`.
- **Fixed:** an entry dated only to a year or month sorted above exact dates in that same year or month.

### Changed - MITRE ATLAS pin refreshed 2026.10 -> 2026.11 (no entry re-mapped; benchmark re-baselined)

- **ATLAS pin: 2026.10 -> 2026.11** (`collection.version`, released 2026-11-27, format 6.2.0). The pointer chain is `dist/ATLAS-latest.yaml` -> `dist/v6/ATLAS-2026.11.yaml`, and the sha256 `e35c866d...00d3ce` is recorded in `ingest/atlas/ATLAS.provenance.json`. Release diff (`docs/audits/atlas-refresh-2026.11-release-diff.md`, checked by a second parse of both YAMLs):
  - 15 techniques or subtechniques added, among them `AML.T0147` "Poison AI Model", `AML.T0148` "Embed Malicious Code in AI Artifacts", `AML.T0149` to `AML.T0153` and `AML.T0067.001` to `AML.T0067.003`.
  - 1 retired: `AML.T0018.002` "Embed Malware".
  - 7 renamed, among them `AML.T0018` "Manipulate AI Model" -> "Manipulate AI Model Artifact", `AML.T0018.000` "Poison AI Model" -> "Modify AI Model Weights", and `AML.T0067` -> "LLM Response Components Manipulation".
  - No technique->tactic link changes and no tactic changes.
  - `taxonomy_versions.atlas` is now `2026.11`.
- **Export stamps.** `REVISIONS` gains row 5. Measured per object against a build from `632cecbc`:
  - STIX: the `identity` `modified` moves 1 ms. The 53 live `attack-pattern` objects move to the new release date (2026-11-27), and two of them change name (`AML.T0018`, `AML.T0067`). No incident, relationship or vulnerability object changes.
  - MISP: all 31 events swap the `taxonomy-atlas` tag and their timestamps move 1 s. No attribute changes.
- **No data change.** `data/incidents.json` is byte-identical: 16,065 rows, ID set unchanged, 0 fields changed on a per-entity diff. No corpus row carries the retired id. 102 rows carry the renamed `AML.T0018` and 8 carry `AML.T0067`; both ids are still valid. The only committed generated changes are the `atlas` key in `data/stats.json` and `src/genai_incidents/data/taxonomy_versions.json`, and the pin `mappings/mitre_atlas.json`. The pin gains the 15 ids and 7 new names, and marks `AML.T0018.002` `deprecated`.
- **Semantic note (not acted on).** 2026.11 moves training-time poisoning to `AML.T0147` and embedded malicious code to `AML.T0148`. The 102 `AML.T0018` rows keep the id under its narrower meaning. Re-targeting their poisoning and deserialization rows is left to a separate reviewed change (see the audit doc).
- **ATLAS benchmark (invariant 8), re-baselined to 2026.11.** The gold labels changed on 6 of the 57 evaluated case studies:
  - `AML.CS0027`, `AML.CS0031`: `AML.T0018.002` -> `AML.T0148`.
  - `AML.CS0041`: `AML.T0067` -> `AML.T0067.002`.
  - `AML.CS0009`: loses `AML.T0010.002`, gains `AML.T0048.001` and `AML.T0147.000`.
  - `AML.CS0013`: gains `AML.T0146`.
  - `AML.CS0025`: gains `AML.T0147.000`.

  No heuristic prediction changed. Against `632cecbc`, each gated F1 moves between -0.11 and +0.21 points. Against the previous baseline (measured 2026-12-01, before the W6/R32 LLM07 fix below), each moves between -0.71 and +0.03 points. Every move is within the 2-point gate. The 8 new case studies (`AML.CS0077` to `AML.CS0084`) are not yet ingested, so they are excluded (28 excluded, up from 20).
- **Gate resolution after the re-baseline.** Emptying `merge_and_dedupe.LLM_TO_ATLAS` alone now lowers merge_owasp parent micro F1 by 1.88 points (0.1948 -> 0.1760). That is 0.12 points below the 2-point tolerance. On the 2026.10 trees it was 2.33 points (0.1969 -> 0.1736) and fired with 0.33 to spare. The baseline fell 0.21 net (-0.43 from the W6/R32 LLM07 fix, +0.22 from the 2026.11 gold labels), and the mutated score rose 0.24, all from the 2026.11 gold labels. merge_text still catches the mutation (parent micro 0.1059 -> 0.0136, 9.23 points). Emptying `LLM_TO_ATLAS` and `ASI_TO_ATLAS` together fires merge_owasp (exact micro -7.71, parent micro -19.48, parent macro -3.99 points). `tests/test_benchmark_atlas.py` asserts both cases and pins the 1.88-point margin at ±0.05 points, which catches a gained or lost true positive (about 0.3 points) but not a single false positive or false negative (about 0.03). The tolerance and every heuristic are unchanged.

### Added

- **`NOTICE` (Apache-2.0 section 4(d)).** A root `NOTICE` file names the code's rights-holder (Emmanuel G. Jr.), states that the code is Apache-2.0 (`LICENSE`), and points to `LICENSE-DATA`/`NOTICE-DATA` for the data and `TRADEMARK.md`. It ships in the wheel (`license-files`) and the sdist, and `scripts/check_wheel_licences.py` now requires it. It is not copied into the data-only bundles (HF, Pages, STIX, TAXII, MISP, release assets), which carry `NOTICE-DATA`.
- `NOTICE` now says the files under `src/genai_incidents/data/` are dataset files, not code, and `NOTICE-DATA` notes that copies of the code also carry `NOTICE`.

### Changed - CI advisory follow-ups (FU-1216; tooling, tests and workflow text only; no data change)

- The R21 scan (`tests/test_no_dynamic_exec.py`) also flags `.exec_module`, `yaml.unsafe_load` / `full_load`, `yaml.load` unless given a SafeLoader/CSafeLoader/BaseLoader/CBaseLoader, `.read_pickle`, and `allow_pickle` other than the literal `False`; the one existing use (`scripts/archive/_finish_cve_from_cache.py`, `exec_module`) is allowlisted with a reason.
- The pipefail check on refresh build steps (`tests/test_ci_workflows.py`) is now ordered: `set -o pipefail` counts only before the first pipeline, a PIPESTATUS only when the very next command acts on it (`exit`/`return` with it, or it inside a test; an echo, a bare assignment, `:`, an array copy or `&& echo` does not count, and an intervening command resets it), checked per pipeline, and `shell: sh` (no pipefail, no PIPESTATUS) is flagged when the step pipes; a bare `shell: sh` is no longer reported as "no -e".
- `dispatch-pr-ci.yml`'s unresolved-head warning no longer says CI "is still dispatched" when the workflows input is refused (nothing is dispatched then), and the auto-refresh PR body's `error` description now includes "refused".
- `scripts/audit/scratch_worktree.py` refusal messages name the real relationship (is / inside / target is the registered worktree).

### Changed - CI hardening follow-ups to W3b (W3b-F)

- **Tooling and workflow comments only; no data change.** The R21 dynamic-execution scan (`tests/test_no_dynamic_exec.py`) now also flags `.exec` / `.eval` / `.__import__` attributes (`sys.modules["builtins"].exec`), `from importlib|runpy import import_module|run_path|run_module`, pickle/marshal/dill/shelve loaders (also through `import x as y` and `from x import loads`) and `getattr` with those names, and reports the first excess use in source order rather than `ast.walk` order. The refresh build-parity test (`tests/test_ci_workflows.py`) now fails when the step that runs `make build` or the merge is `continue-on-error`, has a disabling `if:`, swallows errors (`|| true`, `set +e`; `|| exit 1` is allowed), uses a custom shell or a `shell:` without `-e` (`bash {0}`), or pipes the build (`make build 2>&1 | tee x`) without `set -o pipefail`, a `PIPESTATUS` check or `shell: bash`. The D127 flag-placement test parses the workflow and ignores comments instead of substring-matching. `dispatch-pr-ci.yml` refuses a malformed `branch` input before any `gh` call, and a `workflows` input outside `validate.yml` / `a11y.yml` (or spanning several lines) before any dispatch; on a resolvable head that refusal posts `error` on both contexts, iterates the validated list instead of an unquoted `$WORKFLOWS`, and no longer trips shellcheck SC1010. The three refresh PR bodies name the `dispatched-ci / validate` and `dispatched-ci / a11y` statuses and say that a dispatched validate run skips the `pull_request`-only declared-field delta step (measured on refresh #141: errors=9, 8 changed fields plus 25 rows added, so enforcing it would turn every refresh PR red; a missing status means none could be posted, not only that the job did not run). The concurrency-hold bound of the dispatch job is documented in its header; no timeout changed.

### Changed - LICENCE CHANGE after v2.14.0: data CC BY-SA 4.0, code Apache-2.0 (D191, user ruling 2026-12-14)

- **What changes.** The licence files a copy carries decide its terms. From the commit that adds the new licence files, the **dataset** (`data/`, `INCIDENTS.md`, `mappings/`, `docs/`) is licensed **CC BY-SA 4.0** (`LICENSE-DATA`, SPDX `CC-BY-SA-4.0`) instead of CC BY 4.0, and the **code** (`scripts/`, `schema/`, `src/genai_incidents/`) is licensed **Apache-2.0** (`LICENSE`) instead of MIT. The package licence expression (`pyproject.toml`, which describes the files a build ships) becomes `Apache-2.0 AND CC-BY-SA-4.0`. In plain terms: anyone may still use, cite and build on the data, including commercially, with credit; a modified version of the dataset itself, if shared, must be shared under the same licence. The licence states the scope of its ShareAlike condition in section 3(b): it applies "if You Share Adapted Material You produce".
- **Release metadata describes the release (FD-6).** `CITATION.cff` and `.zenodo.json` describe the published v2.14.0 (version 2.14.0), so their `license` stays `CC-BY-4.0` until the release is cut; at the cut, their version and licence switch together (`docs/VERSIONING.md`).
- **What does not change.** Copies carrying the earlier MIT `LICENSE` and CC BY 4.0 `LICENSE-DATA` (every release up to and including v2.14.0, on GitHub, PyPI, Hugging Face and Zenodo, and the main branch before the new licence files) stay under the MIT and CC BY 4.0 terms they carry. CC BY 4.0 states its grant to be irrevocable (section 2(a)(1)); the MIT text does not use that word. Third-party rows keep their own terms (CVE Terms of Use, Apache-2.0 for the MITRE ATLAS and garak text, AIID facts-plus-link, OECD terms unknown, the `ingest/` snapshots under `LicenseRef-upstream-terms`); the OWASP and AIAAIC attribution duties and the row-level `content_license` markers stay. The licence change does not decide the open AIAAIC database-right question (E13). This is not legal advice.
- **New: `TRADEMARK.md`**, a short naming policy. Forks are welcome, but must not use the project name or imply endorsement. Neither licence grants trademark rights.
- **Rights-holder spelling (RU-09).** The rights-holder is written "Emmanuel G. Jr." on the licence surfaces (`NOTICE-DATA`, `.reuse/dep5`, `TRADEMARK.md`, `pyproject.toml`, the site footer, the methods paper); the Apache-2.0 `LICENSE` text carries no name. Citations use the form of user ruling D194: `CITATION.cff` has given name "Emmanuel", family name "Guilherme Junior", with the GitHub handle as `alias`, and `.zenodo.json` has "Guilherme Junior, Emmanuel".
- **Contributions** are accepted under the same licences (`CONTRIBUTING.md`).
- **Also in this change:** `.reuse/dep5` gains stanzas for `legacy/` (the OWASP ASI tracker copy is attributed to the OWASP Gen AI Security Project under CC BY-SA 4.0; the two other legacy files are stated by the owner to be their own), and the five OWASP mapping stanzas become `CC-BY-SA-4.0` with the attribution kept. The generated Hugging Face card, the MISP feed README and the social-preview image carry the licence strings from the scripts and change when those are rebuilt (the STIX bundle and TAXII collection carry no dataset-level licence string, only the per-row `x_content_license`).

### Changed - `corpus` no longer moves when AIID re-runs its MIT classifier upstream (D189-F1; no data change)

- **Cause:** the corpus classifier keyword-matched title + description + every tag. AIID's `mit-risk-domain:*` tags come from AIID's automated MIT classifier, which AIID re-runs upstream. On the 2026-12-14 refresh (#141) that re-run flipped `corpus` on 57 rows (40 security→ai-harm, 17 ai-harm→security), with no other content change on any of them. Every flip was the row gaining or losing `mit-risk-domain:1-discrimination-and-toxicity`, whose slug contains the ai-harm keyword `discriminat`. No other MIT slug matches either keyword list.
- **Change:** the classifier drops the live `mit-risk-domain:*` tags. In their place it reads `ingest/pins/aiid_mit_domain.json`, a frozen copy of the tags that 1,757 AIID records carried at commit `ae16b9b8`. A later upstream reclassification still updates the row's published `tags`, but not `corpus`. An AIID record first ingested after the pin contributes no MIT text. A missing or truncated pin stops the build. `python scripts/build_aiid_mit_domain_pin.py --check` re-derives the pin from that commit.
- **No row changes:** per-entity delta over all 16,065 rows is empty, because the pin equals the live tags at introduction. A relabel of AIID corpus stays held under D154. Removing the MIT text outright would have moved 203 rows ai-harm→security, and most of those moves were wrong: 19 of 24 in a seeded sample and 28 of 31 in the 2026-11-24 adjudication, under corpus reading R1 (single annotator). Options, measured deltas and samples: `docs/audits/D189-F1-corpus-tag-decouple-2026-12-14.md`.

### Fixed - OWASP LLM07 (Misinformation) no longer maps to ATLAS "Publish Poisoned Models" (W6 / audit R32)

- **2,575 rows lose `AML.T0115.001`** ("Models", under "Publish Poisoned AI Artifacts"; the 2026.07+ id of `AML.T0058` "Publish Poisoned Models") from `mitre_atlas`, and 2,563 of them lose the tactic `AML.TA0003` (Resource Development) it implied from `mitre_atlas_tactics`. Every one carried OWASP `LLM07`; 1,201 are deepfake rows (of 1,300), 251 misinformation, 28 hallucination. 406 rows are left with no ATLAS technique. Nothing is added; `owasp_llm`, `nist_ai_rmf` and every other label are unchanged. `label_method` drops the method of each removed value, and `updated`/`last_seen` take the build date on those rows (2,347 change value; the other 228 already carried it from the 2026-12-14 refresh). **Filters on `AML.T0115.001` or `AML.TA0003` return fewer rows.**
- **Why:** a seeded, stratified, single-annotator sample of 30 of these rows found the label wrong on 30 of 30 (no row describes a model being published), and it is wrong on all 4 rows the 2026-12-14 refresh added to the population; the register's alternative, `AML.T0048.002` "Societal Harm", was right on 7 of 30. Two rows lose a label MITRE's own case-study labels support, both of which had it only through this mapping (`label_method` `mapping-table`): INC-04803 (PoisonGPT, `AML.CS0019`) and INC-08183 (whose merged sources include `AML.CS0031` "Malicious Models on Hugging Face"; the row's title story is a different case study).
- **Emitters changed:** `merge_and_dedupe.LLM_TO_ATLAS["LLM07"]` (now empty), `parse_existing.LLM_TO_ATLAS["LLM07"]` (keeps `AML.T0048.001`), the `scrape_aiid.py` `hallucinat` rule, and the `ingest_external.py` reverse map. The 27 AIID rows whose committed ingest output (the 2026-12-07 AIID snapshot) carried the rule's `AML.T0058` are re-derived offline (`scripts/audit/w6_r32_aiid_rule_rederive.py`; only that id is removed). `tests/test_w6_r32_llm07_atlas.py` fails if any emitter maps LLM07 to the id again.
- **ATLAS benchmark (invariant 8):** each gated F1 falls by 0.03 to 0.62 points, within the 2-point gate; the baseline is unchanged. Sample, option scores and field-level delta: `docs/audits/repo-audit-2026-12/W6-R32-sample-2026-12-04.md`, `W6-R32-delta-2026-12-04.md` (dated update 2026-12-14 for the integrated tree).

### Added - per-label provenance: new public field `label_method` (plan C1, WS3; audit 2026-12 R41 prerequisite)

- **New field on every row of `data/incidents.json` and the Hugging Face export** (schema: `label_method`, `$defs.label_method_value`). It records how each label was assigned: `source-provided`, `rule`, `mapping-table`, `default`, `override` or `assisted` (reserved: no row carries it yet). Scalars (`severity`, `attack_vector`, `category`, `corpus`, `quality_tier`) carry one method; list labels (`owasp_llm`, `owasp_asi`, `owasp_dsgai`, `nist_ai_rmf`, `mitre_atlas`, `mitre_atlas_tactics`, `maestro_layers`) carry one method per value, in an array aligned with the field. `default` means the pipeline could not show that any source, rule or table chose the value. It is usually the fallback, but a `Medium` recorded `default` may be a real rating the committed inputs cannot separate from it: of the 3,451 such rows, 1,320 have an AIAAIC source id and 340 have an AIRI member rated `Medium`, and 7 hold a member whose own `Low` lost to a defaulted `Medium` under merge's take-the-higher-severity rule. On the eight hand-curated seed files `source-provided` means taken as written from a committed file, not copied from an upstream authority (user ruling D186; DATA_DICTIONARY "Hand-curated seed files"). Definition, per-source attribution and limits: `docs/DATA_DICTIONARY.md` "Label provenance".
- **No other field changed.** Per-entity delta over all 16,040 rows: 0 changes outside `label_method`, `updated`/`last_seen` unchanged (the field is outside the content snapshot). 16,031 rows carry it; the 9 `retained` rows carried from a pre-C1 build do not, because their inputs are no longer committed. Not in `incidents.min.json`, STIX, MISP or TAXII. Counts at introduction (for example severity: 3,466 `default`, 9,480 `source-provided`, 2,975 `rule`, 85 `mapping-table`, 25 `override`): `docs/audits/repo-audit-2026-12/C1-label-method-delta-2026-12-03.md`.
- **Recorded at the assigning code path:** `scripts/merge_and_dedupe.py` (fallbacks, classifiers, `fill_taxonomy`, `seed_frameworks_from_vector`, curation overrides, merges, the retained-row ATLAS refresh), `scripts/parse_existing.py` (legacy trackers), and `scripts/label_provenance.py`, which attributes values arriving in a committed `ingest/*.json` file to the ingest code that produced them. The build stops on a labelled value with no method; `scripts/validate.py` checks coverage; `tests/test_label_method.py` re-derives expected methods from the raw inputs by a separate route, row by row.
- **GHSA `Moderate` severity** is now renamed to `Medium` explicitly instead of reaching `Medium` through the invalid-value fallback. Same value; the method reads `source-provided`.
- The rows now differ from the v2.14.0 release rows, so the D132 version label reads `2.14.0+main` (stats, README, `INCIDENTS.md`, `incidents.min.json`), as for any data change between releases.

### Fixed - live-doc sweep flagged the generated `+main` version label (LDS-FIX; no data change)

`scripts/check_live_docs.py` scanned tense phrases inside `<!-- stats:KEY -->` spans (FU-CODE), so the legitimate D132 label `2.14.0+main` in `stats:version` failed CI whenever data differed from the release. A span whose value equals what `render_docs_stats.py` renders from `data/stats.json` is now exempt from the phrase scan; a phrase hand-typed or stale inside a span, and `+main` outside a span, still fail. The phrase error no longer says "outside any marker".

### Fixed - Hugging Face export let `datasets` read `date` as a timestamp (HF-DATE; no data change)

- `datasets` reads `incidents.jsonl` in ~10 MB chunks with no schema and casts to the card's features only afterwards. A chunk whose `date` values are all full `YYYY-MM-DD` is inferred as `timestamp[s]` and comes back as `"2020-03-09 00:00:00"`; loading the file without features fails outright. Measured on the data in this tree (15,999 rows, 45,953,200 JSONL bytes) 0 rows were affected, by where the chunk boundaries fall; on a build with the C1 `label_method` field (52,426,337 bytes) 3,136 rows were. The card's documented raw-JSONL recipe (`features=`) is also affected, because the cast happens after the inference. The build now also writes `incidents.parquet` with an explicit schema (the card's `date32` / string / struct types), and the card's `configs.data_files` points at it; `incidents.jsonl` still ships, unchanged. `load_dataset("<repo>")` and a downloaded copy of the folder read the Parquet file; the card's "Loading the raw JSONL file" section is replaced by "Loading the files directly". `requirements.txt` gains `pyarrow`. Tests: `tests/test_hf_load_dataset.py` (`test_date_survives_a_chunk_of_only_full_dates`, which fails on the previous export with 6,279 of 12,000 synthetic rows differing).

### Fixed - export-integrity check could not see a withdrawn mapping going live again (PGFIX-F1; no data change)

- `scripts/export_integrity.py` compared tombstones with `ledger ids - live ids`, which mirrors the exporter's own skip-if-live rule, so stripping `revoked` from the 1,971 relationship and attack-pattern tombstones in the built STIX bundle and TAXII collection returned 0 errors. A live relationship must now have a live incident SDO of a standing row as its source and a target (technique / CVE) that row holds in `data/incidents.json`; a live attack-pattern must be a technique some standing row carries. Derived from the corpus rows, not from `export_stix.py`. Tests: `tests/test_export_integrity.py` (`test_pgfix_f1_*`).

### Fixed - live-doc sweep missed wrapped and marker-hidden release-tense phrases (W2-F; no doc change)

- `scripts/check_live_docs.py` matched tense phrases line by line, so "next" + line break + "release" passed, and it matched on text with stats-marker spans blanked, so a phrase typed between the markers was skipped (the HF card source included). Phrases are now matched on whitespace-collapsed text (blockquote markers dropped) including marker spans; number kinds still ignore spans. The docstring wrongly said the release notes are checked for "the first three only"; it now says all except "+main", as the code does. The sweep of the current tree found nothing new; the baseline is unchanged.

### Fixed - `make clean && make build` was always refused (W1-IDC-F; no data change)

- `Makefile` `clean:` no longer deletes `data/incidents.json`, the committed source of record for stable INC-ids that `merge_and_dedupe.py` has refused to build without since W1-IDC. It still removes the regenerated `data/incidents.min.json` and `INCIDENTS.md` and the untracked `data/legacy_consolidated.json`.

### Fixed - ingest scripts swallowed a corrupt committed JSON and disabled their own guards (W1-F; no data change)

- `scripts/ingest_aiid_snapshot.py` (`load_existing_aiid_ids`), `scripts/ingest_aiaaic_sheet.py` (new `committed_count`) and `scripts/ingest_oecd_aim.py` (new `load_accumulated`) returned an empty result when `data/incidents.json` / the committed ingest output existed but could not be parsed, silently disabling the never-drop-an-AIID-incident guard (invariant 3), the AIAAIC yield floor, and the accumulate-don't-overwrite union. They now exit with a restore instruction. A missing file still means a first run. Tests: `tests/test_ingest_fail_closed.py`.

### Fixed - arXiv relevance regex held raw backspace bytes (audit 2026-12 V3-N01; no data change)

- `scripts/ingest_arxiv_oaipmh.py`: the `cves?` and `rce` evidence alternatives of `CONCRETE_RE` were wrapped in literal 0x08 bytes instead of a regex word boundary, so they could not match ordinary text. They now use `\b`. The hygiene baseline entry for the file is removed, so a returning control byte fails CI. `make ingest-arxiv` is manual-only and was not run; how many papers the bug excluded cannot be measured offline and is not estimated.

### Fixed - Pages export-integrity check counted STIX tombstones as live incidents (main Pages deploy red after W4)

- `scripts/export_integrity.py` now counts only non-revoked `x-genai-incident` and `vulnerability` SDOs against the standing rows and `incident_count`, and checks the `revoked: true` tombstones separately: the revoked object ids (every type) must equal the ids in `data/feed_withdrawals.json` (less any live again), with none duplicated, and no incident id may be both revoked and standing. MISP has no tombstones and is unchanged. No data change.

### Added - CI wave, first slice (W3a; 2026-12 audit R09, R13, R14, R30, R77; no data change)

- **Main-red alert (R09, D167).** New `.github/workflows/main-red-alert.yml` runs on `workflow_run` (Validate, Pages and a11y on main; CodeQL is not monitored because its default-setup runs have event `dynamic`, not `push`, and a `workflow_run` from them is unmeasured) and a 6-hourly watchdog cron. All logic is in `scripts/main_red.py`: one open issue labelled `main-red` per red streak, updated in place, closed when every monitored workflow is green again, escalated (assignee, and the scheduled run goes red) after 24 h. The watchdog also flags a head commit with no validate run 45 min after the commit, or a run stuck for 40 min. `scripts/ci_status.py <sha>` exits non-zero unless validate succeeded on that exact commit (the gate-on-CI rule, 04 section 6.3). Tests (`tests/test_main_red.py`, `tests/test_ci_status.py`) use committed JSON fixtures and show a forced-red fixture opening the issue, a duplicate red leaving it alone and a green closing it. The workflow only fires from the default branch, so the first live run is after merge.
- **Validate guards survive a failed step (R13).** Every step after Unit tests carries `if: ${{ !cancelled() }}`; the matrix is `fail-fast: false`; a new `required-gate` job (`scripts/ci_required_gate.py`) is red unless every needed job concluded exactly `success`, so a failed, cancelled or skipped leg fails it. New `package-compat` job (Python 3.10 and 3.11) builds the wheel and exercises the public API from a clean venv, so the pyproject classifiers (3.10-3.13) are all backed by CI.
- **Skips can no longer hide (R14).** The refresh, ATLAS-refresh and CVE-enrich checkouts use `fetch-depth: 0`; every CI pytest run uses `-ra`; and `tests/ci_skip_allowlist.json` lists every expected skip by test id, reason and context. An unlisted skip fails the run (`scripts/ci_skip_gate.py`, a pytest plugin that is inert locally).
- **Pages waits for validate (R30).** `pages.yml` gains a `validate-gate` job that waits up to 45 min for the Validate run on the same commit and fails the deploy when it is red or never finishes. The site now trails a push by one validate run. The deploy-time integrity gates are unchanged.
- **Pages integrity on the PR (R30).** `validate.yml` gains a step that builds the Pages export trees with pages.yml's own command sequence and runs `verify_data_integrity.py --require docs/data,docs/taxii2,docs/misp` without deploying, so a break like the one on main's Pages run 46957244862 shows on the PR. A test pins the command list and order against pages.yml. On a tree without the PGFIX checker fix the step fails even on a clean build (12 revoked tombstones counted as live); it passes once that fix is merged.
- **CI hygiene (R77).** `timeout-minutes` on every job and a `concurrency` group on every workflow (validate and a11y cancel superseded PR runs only; main runs are never cancelled); the a11y path filter gains the five paths the job consumes; `${{ }}` removed from three `run:` bodies (tripwire, two finalize steps); the validate checkout comment no longer enumerates readers.

### Added - published-ID contract guard (W1 follow-on, audit 2026-12 R06/R20/V1-N01/R17; no data change)

- `scripts/id_contract.py` (offline) fails when: (a) an id that appears in ANY `v*` release tag, or was live at the baseline, is neither live nor tombstoned (checking the last tag alone misses a truncated `id_deprecations.json` that the union of all tags catches); (b) `data/incidents.json` has a duplicate or id-less row (`validate.py` passes a count-preserving duplicate); (c) the high-water mark falls, is below an id ever seen, a new id is minted at or below it, or a published id now identifies a different incident (no source/CVE id in common with any tag); (d) a NEW `merged` tombstone retires a published id without an exact `{from, into, reason}` entry in `data/id_merge_acks.json`.
- `data/id_high_water.json` is written by the build and never hand-edited; `merge_and_dedupe.py` now mints above it (V1-N01) and runs the guard before its first write. `make build` runs `make id-contract`; `validate.yml` runs it before and after the re-merge (same named baseline) and includes the mark in the drift paths.
- A shallow or tagless git checkout fails with a message (`fetch-depth: 0`); a tree with no git metadata warns and skips the git-dependent parts.
- R20 root cause closed at the row: `normalize_entry` accepted a row with no `source_id` and no CVE id, and merge step 6 keys an INC-id to those, so such a row was re-minted a fresh id on every build (the old id orphaned, the mark rising, rc 0). `merge_and_dedupe.py` now refuses it at the ingest loop (`_require_identity_key`), naming the ingest file, the title and the first reference URL. 0 committed rows are keyless, so the committed corpus rebuilds with no data change.
- J1 closed for a missing corpus: `_load_prev_state` refuses (rather than minting from 1) when `data/incidents.json` is missing but `data/id_high_water.json` exists (`make clean` used to delete the former; it no longer does, see W1-IDC-F above); a first build has neither. The mark is now written after the corpus and tombstones it describes, so a stop after the guard cannot leave a raised mark over an unshipped corpus.

### Added - merge-input shrink guard and fail-closed curation/mapping loaders (W1-4.1, audit 2026-12 R08; no data change)

- `scripts/input_guard.py` compares every merge input (every `ingest/*.json` snapshot, `mappings/*.json`, `data/curation_overrides.json`, `id_deprecations.json`, `issue88_remediation.json`, `source_freshness.json`, `ingest/cisa_kev.json`, `cve_rejections.json`, the attach file and the `docs/audits` ruled-append and split ledgers) with its previous committed version and refuses a well-formed SHORT file (fewer keys or rows, a renamed key, a missing file). The baseline is `$GENAI_OVERRIDE_BASELINE` when set (PR CI: `HEAD^1`), otherwise `HEAD`; an unresolvable baseline or a shallow clone that cannot show it fails closed. An intended shrink is acknowledged by an exact entry (file, collection, old count, new count, reason) in `data/input_shrink_acks.json`. It runs first in `make build` (`make guard-inputs`), at the top of `merge_and_dedupe.py`, and in the validate.yml re-merge step.
- **Operational effect.** The weekly refresh now FAILS on any upstream drop in a guarded input (for example a KEV entry removed) until an exact-count acknowledgement is merged to main and the refresh is re-run. An acknowledgement matches one transition (old count to new count), so a count that keeps drifting needs a new entry each time. With no `.git` (an sdist, a scratch tree) the guard is skipped with a stderr WARNING. A file deleted from the tree counts as a shrink. Not covered (see `docs/audits/repo-audit-2026-12/W1-input-coverage-2026-12-01.md`): the prior `data/incidents.json` row set (routed to the ID-contract guard), a same-count replacement, `legacy/`, the schema file.
- A corrupt `data/incidents.json` read as the prior state now aborts the build (`[FATAL] R08`) instead of being treated as empty; a snapshot with no measurable row collection is refused.
- Truncated or unreadable `curation_overrides.json`, `cwe_capec.json`, `cwe_attack_vector.json`, `cisa_kev.json`, `cve_rejections.json`, `source_freshness.json`, `mitre_atlas.json`, `atlas_id_translations.json`, `issue88_remediation.json` and `id_deprecations.json` now abort the build (`[FATAL] R08`) instead of degrading to an empty mapping with exit code 0.

### Added - ATLAS ground-truth benchmark and the invariant-8 gate (WS2-T1; measurement only, no label or data change)

- `scripts/benchmark_atlas.py` scores the repo's heuristic ATLAS mappings against MITRE's own technique labels on the ATLAS case studies that are both in the pinned release and ingested. It calls the merge heuristics (`normalize_entry`, `seed_frameworks_from_vector`, `fill_taxonomy`, `parse_existing.derive_atlas_and_nist`) with every ATLAS field withheld, and reports per-technique, micro and macro P/R/F1 at exact and parent-technique granularity. It also reports a per-cell table for every mapping-table entry, a naive top-k baseline, and the labels the dataset actually ships. Results, method and caveats are in `docs/LABEL_QUALITY.md`, regenerated by `python scripts/benchmark_atlas.py --write-docs`.
- Withholding ATLAS ids does not make every measure independent of MITRE. `merge_text` sees only the case-study text, so it is independent of MITRE's labels. `merge_owasp` and `legacy_owasp` take their OWASP codes from the published rows, which come largely from hand-curated case-study rows. The curators may have read MITRE's pages, so those two measures share the shipped labels' curator dependency. `docs/LABEL_QUALITY.md` gives a lower bound on that dependency, not its size.
- The numbers are low. Every gated heuristic scores below the naive top-k baseline, and the page publishes them as measured.
- New CI step `ATLAS benchmark gate (invariant 8)` in `validate.yml`. It fails when any gated F1 is more than 2 points below `docs/benchmark_atlas_baseline.json`, or when the page's generated block is stale. Metrics whose baseline is too low for a 2-point drop to be possible are marked "armed: no" on the page.
- Tests: `tests/test_benchmark_atlas.py`. They show the gate firing on a dropped cell, an emptied table and a broken classifier, and they test the doc-drift and pin-fingerprint checks.

### Changed - export and public-API wave (W4; 2026-12 audit R02-R05, R43, R44, R61, R62, R82; no `data/incidents.json` change)

- **PUBLIC BEHAVIOUR CHANGE: `query()` now excludes `retracted` and `unverified` rows by default (R43, D184 RU-07).** `len(list(query()))` equals `len(load_incidents())` and the published `incident_count`; before, it was 41 higher (`year=2026` 7,690 against 7,684; `has_cve=True` 7,475 against 7,446). `disputed` rows stay. **One-line restore:** `query(..., include_retracted=True)`. `by_id`, `by_cve` and `resolve_*` are unchanged (every row).
- **PUBLIC BEHAVIOUR CHANGE: `resolve_id_status` no longer reports a `retracted` or `unverified` row as `live` (R62).** The status is now `"retracted"` or `"unverified"`; `IdStatus` gains `standing` (False for those) and `row_status`; `successor` is still the ID, so code that reads only `successor` is unchanged. **Restore:** treat `status in ("live", "retracted", "unverified")` as the old `live`.
- **Accessors return copies (R62).** `load_incidents`, `query`, `by_id` and `by_cve` no longer hand out the shared cached dicts; mutating a returned row does not change later calls. `by_id`/`resolve_*` ignore case and whitespace; `by_cve(5)` raises `TypeError`; the package ships `py.typed` (R82).
- **`genai_incidents.__version__` added; `VERSION` now equals it (R05).** `VERSION` read `"2.0.0"` in every release including the 2.14.0 wheel (the first schema version, never bumped). One source, `src/genai_incidents/_version.py`; `tests/test_version_single_source.py` and a clean-venv wheel step in `validate.yml` fail on drift.
- **STIX/TAXII `EXPORTER_VERSION` 1 to 2, MISP `EXPORTER_VERSION` 1 to 2 (one bump per exporter).** Every STIX object's `modified` moves by 1 ms and every MISP event timestamp by 1 s, so a client that dedupes on `id`+`modified` re-imports. What moved: (a) attack-pattern URLs are per technique (`.../techniques/AML.T0051.000`), they were all `.../techniques/AML` (R03); (b) the bundle is valid STIX 2.1 by the reference `stix2-validator`, run on every object in CI: empty lists and nulls are omitted (so `x_cve_ids: []` is now absent), reference URLs are percent-encoded or dropped, and a `cve` reference carries an `external_id` parsed from its URL (R04, V2-N01, V2-N02); (c) `x_status: "disputed"` on the 22 disputed incident SDOs and a `genai-incidents:status="disputed"` MISP tag on their attributes (R44); (d) a consumer that tests for `x_cve_ids` (and the like) must now treat an absent property as an empty list.
- **`revoked: true` tombstones for withdrawn feed objects (R02, D184 RU-08 reopened D75).** v2.14.0 dropped the 12 `unverified` incident SDOs, 1,967 relationships and 4 attack-patterns with no marker; they are now emitted with the same id, the original `created`, a later `modified`, `revoked: true`, `x_withdrawn_in` and `x_withdrawn_reason`, and stay in the TAXII manifest. The withdrawn set is the committed, append-only `data/feed_withdrawals.json`, derived by `scripts/feed_withdrawals.py` from two release bundles (no network access in the build). MISP has no withdrawal mechanism and is unchanged. The README's "none removed" now says it is true of dataset rows only; see CORRECTIONS.
- **Static TAXII README (R61):** it said `tier`, `quality_tier`, `corpus` and `content_license` reach `modified` "only through an exporter-version bump"; they are content fields (D73/D81) and move `updated`. Corrected to match the MISP README, with a test that compares the generated text to `_CONTENT_FIELDS`.
- Delta of the rebuild, field by field: `docs/audits/repo-audit-2026-12/W4-export-delta-2026-12-01.md`.

### Added - guards wave (W2, merge `495a2549`; 2026-12 audit R10, R11, R12, R22, H2-E1; no data change)

- **Text hygiene (`scripts/check_text_hygiene.py`, tested by `tests/test_no_control_bytes.py`).** Every git-tracked text file must hold no C0 byte other than TAB, LF and CR, and no DEL; raw bytes are scanned, and the same set is checked in the decoded string values of `data/incidents.json`. Shipped row text is also scanned for mojibake by a round-trip detector (a run of cp1252/latin-1 characters that re-encodes to bytes which decode as strict UTF-8 into different text, or a run of four or more latin-1 letters that decodes as strict GBK into CJK). Existing occurrences are pinned in `tests/baselines/text_hygiene_baseline.json`: 2 control-byte entries at the W2 merge `495a2549` (one byte, once, in `docs/board-archive/PROGRESS-log-to-2026-10-04.md`, and four backspace bytes in `scripts/ingest_arxiv_oaipmh.py`; the arXiv entry was later removed by the arXiv regex fix listed under Fixed above), 54 mojibake `ROW-ID:field` entries and 0 corpus control characters. Only a new occurrence fails, and a count that falls fails too, so the baseline stays tight.
- **Live-doc sweep (`scripts/check_live_docs.py`, called from `check_stats_drift.py`).** Sweeps `README.md`, `CONTRIBUTING.md`, `SECURITY.md`, `INCLUSION.md`, `NOTICE-DATA`, `.reuse/dep5` and every top-level `docs/*.md` for thousands-grouped numbers, unseparated 5+-digit counts before incidents/rows/entries/records, and the release-tense phrases "next release", "upcoming release", "not yet in a PyPI release", "will ship in", "will land in", "DRAFT" and "+main". The latest release notes are checked for unseparated counts and the tense phrases other than "+main", but not for thousands-grouped numbers. The Hugging Face card source is checked for the tense phrases other than "+main", with no baseline (the card check reports phrase findings only). Dated records (`docs/audits/**`, `docs/specs/**`, `docs/outreach/**`, `docs/board-archive/**`, `docs/archive/**`, older release notes, CHANGELOG, CORRECTIONS) are exempt. Existing hits are pinned in `tests/baselines/live_docs_baseline.json` (9 files) as the docs follow-up list; a raised or new count fails, and so does a fallen one.
- **Slim projection (`scripts/check_slim_projection.py`; a `validate.yml` step).** Each row of `data/incidents.min.json`, `docs/data/incidents.min.json` and `src/genai_incidents/data/incidents.min.json` must equal the build's own `_slim_entry` applied to its full row, row by row and in order. The function is compiled out of `scripts/merge_and_dedupe.py`, not copied; if it cannot be found the guard fails rather than skips. This catches a swap between two rows that leaves every count and schema check green.
- **Declared-field delta (`scripts/check_field_delta.py`, `.github/field-delta-declarations.json`; a `validate.yml` step on pull requests, baseline `HEAD^1`).** Compares `data/incidents.json` with a named baseline entity by entity and field by field. A changed field must be declared in the committed declarations file with an exact id set or row count and a reason; an undeclared change, a declaration that did not happen, a count mismatch, or any removed row fails, and an added row must be declared as `@added`. Declarations expire once merged. The committed file holds no declarations.
- **Export content re-derivation (`scripts/verify_data_integrity.py --require`, `scripts/export_integrity.py`).** `--require docs/data,docs/taxii2,docs/misp` makes a missing tree a failure instead of a pass on whichever subset exists. The exports are also compared with the corpus: the STIX and TAXII incident SDO ids must equal the standing ids and `incident_count` in `data/stats.json` (the Pages export-integrity fix above later restricted this to non-revoked SDOs), the vulnerability SDOs must equal the non-rejected CVE ids of standing rows, and the MISP incident-id tags must equal the standing ids. SHA-256 sums alone cannot see a bundle regenerated with an SDO removed.
- **`make self-check` (`scripts/self_check.py`).** One command that runs text hygiene, the stats and live-doc drift check, the slim projection, the field delta against `origin/main` (`make self-check BASE=HEAD` names another baseline), schema validation, and the doc-guard tests, and exits non-zero if any step fails or cannot run. `make self-check EXPORTS=1` adds the export verification. It is offline and makes no model call.

### Added - CI wave, second slice (W3b; 2026-12 audit R24, R21, R29, RCF-F3; no data change)

- **R24, refresh-PR CI.** A PR opened with `GITHUB_TOKEN` starts no `pull_request` workflows. The new reusable `.github/workflows/dispatch-pr-ci.yml` dispatches `validate.yml` and `a11y.yml` on the refresh branch and posts the outcome as commit statuses on the branch head (`dispatched-ci / validate`, `dispatched-ci / a11y`; pending, then success, failure or error). It uses the run's own token with `actions: write` and `statuses: write`; no PAT or GitHub App (RU-19 option a). `auto-refresh.yml` (`auto-refresh/data`), `atlas-refresh.yml` (`atlas-refresh/monthly`) and `cve-enrich.yml` (`cve-enrich/data`) each call it from a `dispatch-pr-ci` job. `cve-enrich.yml` now runs `make build` and `make check-stats-drift` (it had skipped the doc-stats render and drift check), and `atlas-refresh.yml` gains the drift check. A parity test holds all three to the Makefile's `build` steps.
- **RCF-F3.** Every step of `cve-enrich.yml` has its own `timeout-minutes`; the job cap goes from 120 to 150 minutes.
- **R21.** `tests/test_no_dynamic_exec.py` fails on `exec`, `eval`, `compile`, `__import__`, `__builtins__`, `import builtins`, `importlib.import_module` and `runpy.run_path` in `scripts/`, `src/`, `ingest/` and root `*.py`, with a count-capped allowlist (three entries over two files, each with a reason). `scripts/scrape_aiid.py` no longer uses `__import__`.
- **R29.** `.github/workflows/windows.yml` runs the full suite on `windows-latest` on every PR, every push to `main`, nightly and on dispatch, using the R14 skip allowlist in a new `windows` context (one windows-only entry: `socket.sendmsg` does not exist there). The main-red alert (`main-red-alert.yml`, `scripts/main_red.py`) now covers red push and scheduled runs of "Windows tests" on `main`. Windows is not part of `scripts/ci_status.py`'s PASS gate; that is a separate ruling (RU-15). Evidence and fire-proofs: `docs/audits/repo-audit-2026-12/W3b-fire-proofs-2026-12-14.md`.

## [2.14.0] — 2026-11-30

### Fixed - notice tests made able to fail, and the "next release" lines re-tensed (D175, D176; merge `f51e2dcd`; no data change)

- The notice tests can now fail: banned phrases are lowercased, the source count and group word are parsed, and the bare "next release" is banned. The D96 "next release" lines were re-tensed (D175) on README, TAXONOMIES, DATASHEET, NOTICE-DATA, `.reuse/dep5` and SOURCE_LICENSES; the GHSA section 2.3 Action cell and the atlas docstring example were corrected.

### Changed - licence-obligation review of the distribution surfaces (D169, rulings D170, D171, D174; audit only, no data change)

- Merged `e213192c`. The review (`docs/audits/D169-licence-obligation-gaps-2026-11-26.md`) found that the licence notices were not carried in several distributed copies (the Hugging Face dataset, the GitHub Release assets, the Pages downloads, the STIX/TAXII/MISP trees), that the Apache-2.0 text was distributed nowhere, that the NOTICE-DATA sentence about marked rows was broader than the data, and that the Hugging Face card summary named neither MIT exception. It records the corrections as drafts; the live surfaces are changed by D172 (not part of this entry). User rulings D171 and D174 decided the shape: ship the notices in every copy, correct the texts, state the correction in `CORRECTIONS.md`, set the package licence expression to `MIT AND CC-BY-4.0`, republish the Hugging Face dataset after the change merges.

### Fixed - Linux-only `validate` failure in the corpus-flip step tests (D166; test infrastructure only, data unchanged)

- Merged `c5c6c5f0`. `validate` had failed on every push to `main` from the D156(a) merge (`8b6df9a9`, 2026-11-25) because the PATH wrapper used by the corpus-flip step-harness tests lacked the execute bit on Linux. It is now `chmod`ed, with a stub-ran sentinel so a harness that never ran the stub cannot pass, and a mutant test (M3). No script, workflow or data logic changed.

### Changed - Dependabot bumps merged (11 PRs: #105 to #109, #111 to #116)

- Ten GitHub Actions version bumps (checkout #105, setup-chrome #106, pypi-publish #107, create-pull-request #108, configure-pages #109, setup-python #113, upload-pages-artifact #112, deploy-pages #114, upload-artifact #115, download-artifact #116) and one accessibility-test npm bump (#111), merged at `89a9825c`, `f275e609`, `88d7f393`, `eee312fa`, `35c27d0c`, `446f6972`, `33802ddd`, `8724a4d2`, `d9527f00`, `a96c0c52` and `836e72c9`. Every bumped action stays SHA-pinned (`tests/test_actions_pinned.py`). Sunday 2026-11-29's scheduled refresh is the first real run of these bumps, because the refresh, pages and publish workflows do not run on PRs. Data unchanged.

### Fixed - AIID `rce` substring matched inside ordinary words (D155; code merged `d7017c5c`, data effect shipped by refresh PR #118)

- Merged `d7017c5c`. `scripts/scrape_aiid.py`'s attack-vector rule `rce` and the `severity_for` High seeding matched the substring inside "enforcement", "Reinforced", "source" and the like; both now use a word boundary (`\brce\b`). **No data row changes in this merge**: it reads `ingest/aiid_full.json` as stored and never calls the classifier, so the fix applied only when a networked AIID snapshot was next ingested, which was refresh PR #118 (below, user ruling D178). `SECURITY_KEYWORDS` (the admission filter) is deliberately unchanged. Tests: `tests/test_d155_aiid_rce_boundary.py` (11 cases; 6 fail against the old code). Evidence and alternative rules with the same flaw (reported, not changed): `docs/audits/d155-aiid-rce-boundary-2026-11-25.md`.

### Changed - INC-07572 pinned to `corpus: ai-harm` (O1; one row; AIID corpus audit)

- Merged `ea2574bc`. Refresh PR #110 flipped INC-07572 (predictive policing) from `ai-harm` to `security` through the same `rce` artifact (the AIID description embeds "Law Enforcement", and the corpus classifier read `rce` inside "enforcement"). A `data/curation_overrides.json` entry pins it back. It is the only data change in the merge. The audit (`docs/audits/aiid-corpus-classifier-2026-11-24.md`) also measures the wider AIID corpus labelling: it is a diagnosis and an option menu, and no mass relabel was made (D153 defines the corpus, D154 requires a second-annotator study before any relabel).

### Known issue - six existing AIID rows moved `ai-harm` to `security` at the D114 lift, and the 183 new AIID rows are all `security`

- The D114 AIID lift (INC-17221 to INC-17333, above) changed `corpus` from `ai-harm` to `security` on six existing rows: INC-01371, INC-04094, INC-04801, INC-07170, INC-08167, INC-08169 (facial-recognition misidentification cases). The cause is the `rce` artifact fixed in code by D155 (above); the six rows are **not** corrected in the data, and the lift's entry does not declare them. D155 reached the data through refresh PR #118 (below), which relabelled attack vector, severity and framework codes on 163 AIID rows but made **0 corpus changes**, so the six flips stand. All 183 AIID rows added since v2.13.0 carry `corpus: security` (the classifier's no-match fallthrough accounts for much of that). Correcting the labels waits on D154's second-annotator study and a user ruling on the option; until then a consumer that splits on `corpus` should treat the AIID `security` population as unreliable at the margin. Counts: `docs/audits/aiid-corpus-classifier-2026-11-24.md`. From D156(a)/D158 the weekly refresh PR flags every corpus change as `needs-ruling`.

### Changed - weekly refresh PR #118: D155 first live run, +9 AIID rows, 163 AIID rows relabelled (D178)

- Merged `8c2a004b` (2026-11-29; refresh run of 2026-11-29; user ruling D178 put it into v2.14.0). `incident_count` 15,990 -> 15,999 (rows 16,031 -> 16,040); `landmark_count` 2,080 -> 2,089. **+9 AIID rows**, INC-17581 to INC-17589 (AIID-1830, 1832, 1834, 1836, 1838, 1841, 1842, 1843, 1845). Per-entity review: `docs/audits/refresh-pr-118-review-2026-11-29.md` (0 of 172 changed rows and 0 of 9 added rows unexplained).
- **D155's effect has now shipped.** 163 existing AIID-carrying rows change, each exactly the `rce`-artifact signature: `attack_vector` 153 (all from `rce`), `owasp_asi` 154 (`ASI05` removed), `mitre_atlas` and `owasp_llm` 111 each (`AML.T0050`, `LLM10` removed), `nist_ai_rmf` 108, `mitre_atlas_tactics` 106, `severity` 47 (all High -> Medium), plus `updated` and `last_seen` on all 163. Three rows (INC-02781, INC-17333, INC-17358) gain labels from the merge's backfill step because the fix left them with no framework mapping. 9 retracted or disputed rows change only `status_reason.as_of` (the weekly CVE sweep).
- **0 corpus flips, 0 removed rows, no title, description, status, tier or reference change.** The six D114-lift corpus flips are not reversed (Known issue, above).
- **Premise correction.** AIID-443, AIID-947 and AIID-994 stay `rce` (the separate `ransom` rule matches "ransomware" or "ransom" in their descriptions; D155 left that rule alone). Nine snapshot rows remain `rce` (six by `ransom` in the title, these three by it in the description); 170 = 161 moved + 9 kept. This corrects the D155 audit's "124 description-decided rows", which includes these three.

### Added - weekly refresh PRs #103 and #110 (data; AIID rows)

- **#103** (merged `9ccc0f45`, 2026-11-10; refresh run of 2026-11-08): +37 AIID rows, INC-17334 to INC-17370; `incident_count` 15,745 -> 15,782 as recorded by the merge (the later D130-2 and D130-3a markings are counted separately above); 9 existing rows changed.
- **#110** (merged `f6f3e36c`, 2026-11-24; refresh run of 2026-11-22): +24 AIID rows, INC-17371 to INC-17394; `incident_count` 15,780 -> 15,804; 33 existing rows changed, including INC-07572's corpus flip (pinned back by O1, above). Both PRs also refreshed the CVE sweep (`as_of` dates on retracted and disputed rows).

### Changed - public licence and source-list surfaces aligned with the hackingincidents.ai source (D168)

- `NOTICE-DATA` now counts twelve upstream sources with an obligation (adds the ledger); `README.md`, `docs/DATASHEET.md` and the Hugging Face card gain the ledger source entry and an MIT attribution exception bullet (and AVID's MIT notice bullet); the Hugging Face card and datasheet source lists now say the AIRI source is retired (2026-10-13, D108) with its rows kept and marked stale. No data change.

### Added - hackingincidents.ai ledger as a source (D159 evaluation, D160 ruling "Facts + link", D161): 186 new rows, 111 ledger incidents attached to existing rows as references

- **What.** The ledger of cyberattacks in which the attacker used AI (Unsupervised Learning, MIT; the site copy of 2026-11-24, 298 incidents) is ingested from a pinned snapshot (`ingest/snapshots/hackingincidents/`, sha256, fetch time in UTC and licence string in `ingest/wave13_hackingincidents.provenance.json`) by `scripts/ingest_hackingincidents.py` (`make ingest-hackingincidents`, offline; `--fetch` is the only network path and is not scheduled). `incident_count` 15,804 -> 15,990; rows 15,845 -> 16,031 (+186, INC-17395 to INC-17580).
- **Facts and a link only.** Slug, title, dates, actor, targets, AI roles and models, and the ledger's confidence grade (a third-party label, recorded in tags, not our assessment), plus every source URL and a link to the ledger's own page. The ledger's `quote` and `summary` are never read; `confidence_reason` (embeds publisher text: measured, 15 of 298 rows share an 8+ word run with their quote) and `outcome` are excluded too. `description` is a deterministic template over the facts, `description_provenance: original`. New rows are `quality_tier: auto`, `corpus: security`, severity left at the schema default (Medium), `confidence: low`; `attack_vector` comes from the ledger's `ai_role` where it maps to an existing value, otherwise `other` (about a third of the rows: the vocabulary has no value for an attacker using an AI agent to intrude). MIT notice in `NOTICE-DATA` and `.reuse/dep5`, row-level `content_license`, SOURCE_LICENSES section 1.9.
- **Dedupe first, never a duplicate row.** 111 of the 298 ledger incidents match an existing row (22 by AIID id, 48 by shared source URL, 41 by a hand-reviewed title match) and become references on that row instead of new rows (35 of the URL matches and 3 reviewed ones are REPORT-LEVEL: the corpus row is the parent vendor report the ledger splits per actor). One in-ledger near-duplicate pair (`cairn-monai-label-university-intrusion(s)`) is collapsed. Event-level recall is not measured; a seeded sample of 30 found 2 duplicates before they were added to the reviewed list, so some are likely among the new rows.
- **Existing rows changed: 81, in three fields only** (`references`, `updated`, `last_seen`); the other 15,764 base rows are byte-identical, 0 removed, 0 corpus flips, `id_deprecations.json` untouched. Full per-row table and the new-row distributions: `docs/audits/D161-hackingincidents-ingest-delta-2026-11-26.md`.
- **Merger.** New side file kind `ingest/*.attach.json`: `_apply_reference_attachments` appends references to an existing row (after curation overrides, so a whole-list `references` override does not swallow it), aborts if a target is missing or ambiguous, and a post-ID check aborts if a target's INC id differs from the one recorded. The same file lists `fold_exempt_urls`: vendor-report URLs the ledger cites from several incidents are treated like aggregate pages so the per-actor rows are not URL-folded into one.
- **Stripped snapshot (D162).** The committed snapshot keeps only the fields the ingest reads; `quote`, `summary`, `confidence_reason`, `outcome`, `single_source_reason`, `enrichment` and per-source fetch bookkeeping are dropped before anything is written, and the raw download's sha256 and size are kept in the provenance file. `--from-file` accepts the stripped snapshot or the raw download (verified against the pinned raw sha256, stripped in memory).
- **Tests.** `tests/test_ingest_hackingincidents.py` (30 tests: no network, excluded fields absent, dedupe attaches instead of creating and a doctored copy creates a row, the cairn pair, the provenance pin, a byte-for-byte rebuild of the committed outputs, the merger side).

### Changed - reference remediation, second tranche part a (D130-3a): 33 rows corrected, 2 marked unverified, 6 demoted out of the landmark tier

- **Scope.** The 6 rows D130-2 deferred (INC-01015, INC-01291, INC-01589, INC-02471, INC-02871, INC-04207; ruling D139) plus batch 1 (32 rows) of the D130-3 target list (`docs/audits/reference-audit-2026-11-11/list.json`: the 126 non-legacy rows tripping R1/R2 plus those 6; batches 2-4, 94 rows, follow). All edits are `data/curation_overrides.json` entries (`references_remove` for 29 rows, a whole-list `references` for 4 single-reference rows); every URL written into a row was fetched through `ingest/common.py` in the session that wrote it and names the incident. Agent-suggested, pending the user's re-review. Evidence, per-row outcomes and the field-level delta: `docs/audits/reference-audit-2026-11-11/`.
- **33 rows corrected.** 29 had a flagged homepage, index, dead or unrelated reference removed (the row keeps its other references); 4 single-reference rows had the index page replaced by the confirmed article (INC-01641, INC-02498, INC-03212, INC-03248). Each is demoted to `quality_tier: auto` (ruling D130(c); never promoted), except INC-03292 which was already auto. INC-02498 and INC-03212 also have title and description re-derived (INC-03212 `affected` too): claims the source does not support (e.g. the Crowdstrike and Postman package names) are dropped.
- **2 rows marked `status: unverified`** (`no-confirmed-source`, as of 2026-11-11): INC-00570 and INC-03573, after a wider documented search (the routes tried are in each row's override note and the audit; aim.security is unfetchable under the fail-closed robots rule). References, title and `quality_tier` untouched.
- **Kept references evidenced.** The references the 29 remove-rows keep were fetched through `ingest/common.py`: in full on rows with 15 or fewer kept references, and as a deterministic sample (first 5, last 5, 5 seeded by row id) on the 5 larger rows. Of 193 fetched: 153 evidenced (HTTP 200 and an identifying token), 23 dead or blocked, 17 HTTP 200 without a token; none was removed (the dead and blocked ones go to the WS4 link-health task); one removal candidate is listed for review (INC-04383's off-topic sibling citation arXiv 2110.14168, kept because it is neither R1-shaped nor R2-flagged). `docs/audits/reference-audit-2026-11-11/kept-evidence-2026-11-11.json`.
- **3 rows left unchanged.** INC-00864 and INC-05052 are R1/R2 false positives (fetched, naming the incident). INC-01600 is deferred to WS4-T19 and user re-review: the only on-topic source found is INC-01589's first reference, so re-pointing it would create a duplicate; it is a likely duplicate/over-merge of INC-01589, and its flagged reco.ai/newsroom reference stays as found.
- **Headline counts.** `incident_count` 15,782 -> 15,780 (the 2 unverified rows); `unverified_count` 10 -> 12; `landmark_count` 2,062 -> 2,056 (the 6 curated deferred rows become `tier: feed` by demotion; INC-04207 also moves `confidence` high -> medium; `confidence` moves on 20 rows in all, derived from the demotion). Entry count (15,821), the ID set and order are unchanged.
- **`discovery_method` cleared on INC-04207, INC-02471 and INC-02871.** A landmark-only label (integrity check): INC-04207's INC-030 override line is dropped (D139(b)); INC-02471 and INC-02871 hit the same check after demotion, so the same key is dropped from their entries (same mechanism as D139(b), which named only INC-04207; not separately ruled; flagged for user re-review).
- **Export consumers.** Unverified rows are omitted from the STIX, TAXII, MISP, Hugging Face and site exports and from the counts, but remain in `data/incidents.json` and the slim/min JSON with their `status` (like retracted rows).
- **Test change.** `tests/test_aiid_signal_provenance.py` rebuilds the surviving rows from a subset of the pipeline and now leaves `references_remove` / `fields_clear` out of the overrides it applies (a listed URL can be absent from that partial rebuild; neither key can affect the description, title or provenance it checks). Real build behaviour is unchanged.
- **Not re-derived.** The classifier-derived labels keep their base values; INC-02498 and INC-03212 are queued for a separate WS2 re-label. Corrections are logged in `CORRECTIONS.md`.

### Changed - DATASHEET and Hugging Face card explain `retracted` / `unverified` (docs only; data unchanged)

- **DATASHEET.** The Composition bullet now states which statuses are outside `incident_count` (`retracted` and `unverified`; `disputed` rows are counted) and gives the count identity `incident_count + retracted_count + unverified_count` = rows in `data/incidents.json`, with the two counts taken from the stats markers. A new Limitations bullet, "Legacy-seed sourcing quality", describes rows that cite generic pages and points to the reference audit.
- **Hugging Face card.** The card text generated by `scripts/export_huggingface.py` now says what `status: retracted` means (the CVE Program rejected the row's CVEs), that those rows are outside the incident count, and that they, like `unverified` rows, stay in the full JSON on GitHub and still resolve by ID.
- **README.** The opening paragraph's "Rows are never deleted" is corrected to "Retracted and unverified rows are kept, not deleted" (rows do leave the file through merges and scope removals, each recorded as a tombstone in `data/id_deprecations.json`).

### Security - SHA-pin every GitHub Action and add dependabot (D134(ii); tooling only, data unchanged)

- **What.** All 40 previously tag-pinned `uses:` lines in `.github/workflows/*.yml` (13 checkout, 13 setup-python, 6 upload-artifact, 2 download-artifact, and one each of setup-ruby, setup-chrome, upload-pages-artifact, setup-node, deploy-pages, configure-pages) are now `@<40-hex commit sha> # vX.Y.Z`, within the major already in use. The 4 already-pinned lines are unchanged. Each sha was resolved from its tag (annotated tags peeled to the commit) and re-checked with a second API call and a tag-to-sha compare.
- **Dependabot.** New `.github/dependabot.yml` (`github-actions`, directory `/`, weekly) so the pins receive update PRs.
- **Tests.** `tests/test_actions_pinned.py` fails on any `uses:` that is not a 40-hex sha with a trailing `# v` comment (local `./` and `docker://` exempt), across `.github/workflows/*.y*ml` and `.github/actions/**/action.y*ml`, and checks dependabot covers `github-actions`.

### Changed - PUBLIC BEHAVIOUR CHANGE: `load_incidents()` excludes `retracted` and `unverified` rows by default (D134(i); data unchanged)

- **What.** `load_incidents(include_retracted: bool = False)`. By default it now drops rows whose `status` is `retracted` or `unverified`, so `len(load_incidents())` equals `incident_count` in `data/stats.json`. `disputed` rows are kept (they are counted in `incident_count`). `include_retracted=True` returns every row. The parameter keeps the ruled name although it also governs `unverified` rows. `query()`, `by_id()`, `by_cve()` and `resolve_*()` are unchanged and still read every row; the `query()`, `by_id()` and `by_cve()` docstrings now say so. The slim `incidents.min.json` is unchanged and still carries every row.
- **Consumer impact.** Code that called `load_incidents()` and counted or iterated rows now sees fewer rows (retracted + unverified; read both counts from `data/stats.json`, not from this entry). To restore the old result, call `load_incidents(include_retracted=True)`. The count identity (since D130) is `incident_count + retracted_count + unverified_count == len(all rows)`.
- **Docs.** README opening and release text, `docs/DATA_DICTIONARY.md` Access line and the function docstring now state which statuses each accessor returns, and the README explains `retracted` / `unverified` and why `incident_count` is below the row count.

### Changed - D138: ingest shape guards in `load_source` (tooling only; data unchanged)

- `scripts/merge_and_dedupe.py` `load_source` now refuses (`[FATAL]`, `IngestParseError`) four more silent-drop shapes: a non-side dict whose row keys are all empty while a non-row key holds a non-empty list; a side file (`cisa_kev.json`, `cve_rejections.json`, `*.provenance.json`) holding a non-empty `incidents`/`entries`/`data` list; more than one non-empty row key; and a side-file name with a list payload.
- Measured: every real `ingest/*.json` returns the same rows from the old and new `load_source` (28 files), and re-running the build scripts leaves `data/`, `docs/` and `src/` unchanged. New tests in `tests/test_d138_ingest_shape_guards.py`.

### Changed - WS4 follow-ups: tests and one workflow comment (data and pipeline behaviour unchanged)

- **Tests and test infrastructure only; no script, data or workflow logic changed.** The only edits outside `tests/` are a corrected comment in `.github/workflows/validate.yml` and this CHANGELOG entry.
- `tests/test_auto_refresh_workflow.py`: new `check_threshold_text` ties the "failed N weeks running" sentence in the refresh PR body to the effective source-health threshold (the `--threshold` the workflow passes, else `DEFAULT_THRESHOLD` in `scripts/check_source_health.py`) and to a weekly cron.
- `check_ci_dispatch` now strips shell comments before substring matching, requires the dispatch `if:` to be a pure AND of `!cancelled()` and the `pr_number` guard, requires `GH_TOKEN` to be exactly `${{ github.token }}` or `${{ secrets.GITHUB_TOKEN }}`, requires the `gh workflow run` line to start with the command (a lexical check, not a shell parser), and applies "only `dispatch-pr-ci` may hold an `actions` permission" to every job. A new test executes validate.yml's re-merge baseline shell block under bash in a scratch git repo for `workflow_dispatch`, `push` and `pull_request` (skipped when no usable bash+git exists).
- `tests/test_owasp_dsgai_vocab.py`: the TAXONOMIES planted-drift test now runs the real doc-vs-recount comparison (`doc_mismatches`) with expected values derived from the doc and corpus instead of the literal 29.
- `tests/conftest.py` network guard (D145): UDP `sendto`/`sendmsg` are guarded; loopback is decided by `ipaddress.ip_address(...).is_loopback` (all of 127.0.0.0/8 and `::1`) and accepts `bytes` hosts. `tests/test_network_guard.py` covers DNS, connect, connect_ex, create_connection, sendto, IPv6 and loopback.
- `.github/workflows/validate.yml`: the checkout comment no longer claims no other step reads git history; it lists the readers.

### Changed - independent CI on the weekly refresh PR (tooling only; data unchanged)

- A PR opened with `GITHUB_TOKEN` does not trigger `pull_request` workflows, so "Validate dataset" and the accessibility workflow sat at `action_required` on refresh PRs (e.g. #103) and reviewers merged with no CI run independent of the refresh job. `validate.yml` now accepts `workflow_dispatch` (`a11y.yml` already did), and `auto-refresh.yml` dispatches both on `auto-refresh/data` whenever the run leaves an open refresh PR (created, updated, or already up to date) (a separate `dispatch-pr-ci` job holding only `actions: write`, so the `refresh` job that runs fetched ingest code never has it; a failed dispatch only warns). A dispatched validate run uses the tip of `main` as the override baseline, the equivalent of `HEAD^1` in a PR run. Test: `tests/test_auto_refresh_workflow.py`.

### Fixed - `REVISIONS` append-only is now tested; export-stamp docs corrected (D146-2 advisories A1/A3/A4; data unchanged)

- `tests/test_taxonomy_revisions_frozen.py` freezes a sha256 per published `scripts/taxonomy_versions.py` `REVISIONS` row (rows 1-4) and fails if one is edited, reordered or removed, or if two rows are identical; appending a row needs no edit to this test's frozen digests (a second unfrozen row fails with the digest line to paste; `tests/test_taxonomy_pins_maestro_nist.py` still asserts `tv_revision() == 4 == len(REVISIONS)` and needs its own edit). `docs/VERSIONING.md` "What bumps what in the exports" now states that the STIX `identity` `modified` and MISP event `timestamp` carry `EXPORTER_VERSION + (revision - 1)` and that a taxonomy pin change always appends a `REVISIONS` row, plus an `EXPORTER_VERSION` bump when the pinned value is embedded in per-object content (today: the OWASP LLM edition in the STIX incident `source_name`); the ShadowLeak example in `docs/TAXONOMIES.md` uses `AML.T0085.002` in place of the retired `AML.T0057`.

### Added - MAESTRO and NIST AI RMF pinned in `taxonomy_versions` (D146-2; data unchanged)

- **What.** `taxonomy_versions` gains `maestro: "1.0"` (from `mappings/maestro_layers.json` `version`) and `nist_ai_rmf: "1.0"` (from `mappings/nist_ai_rmf.json` `version`), closing the asymmetry recorded under D133. It now reaches `data/stats.json`, `build_manifest.json`, `genai_incidents.taxonomy_versions()`, the STIX `identity` object's `x_taxonomy_versions`, the Hugging Face card and every MISP event (new machinetags `genai-incidents:taxonomy-maestro="1.0"` and `genai-incidents:taxonomy-nist-ai-rmf="1.0"`).
- **NIST mapping file.** `mappings/nist_ai_rmf.json` `version` was the descriptive `"1.0 (AI 100-1, January 2023)"`; it is now the short machine value `"1.0"`, and the description moves to a new `edition` field (`"AI 100-1, January 2023"`). Anyone reading that file's `version` directly sees the shorter string.
- **Manifest schema.** Both keys are **required** in `schema/build_manifest.schema.json`, so every manifest stamped before this change fails the current schema on them. The v2.13.0 manifest now fails on exactly four missing keys (`unverified_count`, `taxonomy_versions.owasp_dsgai`, `.maestro`, `.nist_ai_rmf`); see `docs/VERSIONING.md`.
- **Export timestamps.** `REVISIONS` gains row 4. Measured per object against a build from the previous `main`: 1 of 65,304 STIX objects changes content and exactly that one `modified` moves (the `identity`, by 1 ms); 31 of 31 MISP events gain the two tags and all 31 timestamps move by 1 second; no other object changes. `data/incidents.json` is byte-identical; the only committed generated changes are the two keys in `data/stats.json` and in `src/genai_incidents/data/taxonomy_versions.json`. Tests: `tests/test_taxonomy_pins_maestro_nist.py`.
- **MISP feed README.** Its list of taxonomy tags now names `owasp-dsgai`, `maestro` and `nist-ai-rmf` (`owasp-dsgai` had been missing since D133).

### Changed - MITRE ATLAS pin refreshed 2026.09 -> 2026.10 (1,744 entries re-mapped; `AML.T0024.002` generalised, D149)

- **ATLAS pin: 2026.09 -> 2026.10** (`collection.version`; `dist/ATLAS-latest.yaml` -> `dist/v6/ATLAS-2026.10.yaml`, sha256 `ac41ee9f...e142d`, in `ingest/atlas/ATLAS.provenance.json`). Release diff: 18 techniques/subtechniques added, 5 retired (`AML.T0024.000`, `AML.T0024.001`, `AML.T0024.002`, `AML.T0056`, `AML.T0057`), 8 renamed (`AML.T0005*`, `AML.T0010*`), 1 technique->tactic link added (`AML.T0005` -> `AML.TA0003`; no entry carries it), no tactic changes (`docs/audits/atlas-refresh-2026.10-release-diff.md`). `taxonomy_versions.atlas` is `2026.10`; `REVISIONS` gains row 3, so the STIX `identity` `modified` and the MISP event timestamps move.
- **1,744 entries change `mitre_atlas` and/or `mitre_atlas_tactics`; no entry added, removed or re-IDed.** Superseded ids are translated mechanically as the upstream release notes state: `AML.T0057` -> `AML.T0085.002` (1,082 entries), `AML.T0056` -> `AML.T0085.003` (733), `AML.T0024.001` -> `AML.T0137.002` (3). Those targets sit under "Data from AI Services", so affected entries gain tactic `AML.TA0009` (Collection) and lose `AML.TA0010` (Exfiltration) where nothing else achieves it. **`AML.T0024.002` ("Extract AI Model", 4 entries) has no stated successor** and is generalised to its parent `AML.T0024` (the `AML.T0015.001` precedent); a semantic re-target is pending label-scientist review. On changed entries `updated`/`last_seen` move to the build date and nothing else does. Every changed entry with its reason, and the proof the other 14,040 are identical: `docs/audits/atlas-refresh-delta-2026-10-29.md`. **Consumer impact:** anything filtering on `AML.T0056`/`AML.T0057` must use `AML.T0085.003`/`AML.T0085.002` (and expect `AML.TA0009`); the old ids stay in the pin marked `deprecated`.
- **Build fix.** A curation override that pins `mitre_atlas` is now carried through the same id translation (the AIjacking row's D130-2L override still named `AML.T0057`). When that changes the list, the override's pinned `mitre_atlas_tactics` are re-derived from the translated techniques (D151; `INC-02899` loses `AML.TA0010`). `lint_atlas_ids.py` gains a check that every retained tactic is achieved by one of the row's techniques (0 of 15,784 rows violate it). `scripts/atlas_entry_delta.py` attributes a tactic gained through a translation target to that target instead of reporting it UNEXPLAINED.

### Added - `owasp_dsgai` documented and given a committed vocabulary (D133; data unchanged)

- **What.** `docs/TAXONOMIES.md` gains a section for `owasp_dsgai`: source (OWASP GenAI Data Security Risks & Mitigations 2026, CC BY-SA 4.0), edition, tier (companion, not one of the six counted taxonomies), how codes are assigned (seed-assigned, not computed), the 21-code title table with corpus counts, and the command that derives them. The new `mappings/owasp_dsgai_2026.json` is the controlled vocabulary; `tests/test_owasp_dsgai_vocab.py` fails if a row carries a code outside it (all 21 corpus codes are in it; a planted `DSGAI99` fails the check). `.reuse/dep5` and `NOTICE-DATA` carry the CC BY-SA 4.0 attribution, as for the ASI mapping.
- **Hugging Face card.** Lists `owasp_dsgai` with its tier, says what `status: unverified` means, and the intro now reads "six taxonomies (four core, one companion, one experimental)" in line with the README.
- **`taxonomy_versions.owasp_dsgai`.** `data/stats.json` `taxonomy_versions`, `build_manifest.json`, `genai_incidents.taxonomy_versions()`, the STIX `identity` object's `x_taxonomy_versions`, the HF card and every MISP event (new machinetag `genai-incidents:taxonomy-owasp-dsgai="2026"`) now carry `owasp_dsgai: "2026"`, derived from `mappings/owasp_dsgai_2026.json` `version` by `scripts/taxonomy_versions.py`. The key is **required** in `schema/build_manifest.schema.json`, so the v2.13.0 manifest, which lacks it, fails the current schema for a second reason beside `unverified_count` (see `docs/VERSIONING.md`). MAESTRO and NIST AI RMF were still not in `taxonomy_versions` at this step (they are pinned by D146-2, above). `data/incidents.json` is unchanged; the only committed generated changes are that one key in `data/stats.json` and in `src/genai_incidents/data/taxonomy_versions.json`.
- **Export timestamps (defect found when the key was added).** The STIX `identity` object's `x_taxonomy_versions` and the MISP version tags changed with no `modified`/`timestamp` change, so a client deduping on (`id`, `modified`) would never re-import them. `scripts/taxonomy_versions.py` now keeps an append-only `REVISIONS` registry of published pin sets; the `identity` `modified` (millisecond field) and every MISP event `timestamp` (seconds) add `revision - 1`, and `tv_revision()` raises if the pins are not registered, so an unregistered change fails the STIX/MISP exports and pytest (`validate` and `make build` do not check it). Measured against the published pin set: 1 STIX object changes content and 1 `modified` moves (identity, `.001Z` to `.002Z`); 31 of 31 MISP events gain a tag and 31 timestamps move by 1 second; nothing else moves; two builds are identical. Tests: `tests/test_taxonomy_versions_stamp.py`.

### Changed - non-release counts are labelled `<release>+main` (D132)

- **What.** `data/stats.json` `version`, the build manifest, `INCIDENTS.md`, the HF card, the README badge cell and the site header now read `2.13.0+main` while the data differs from v2.13.0, and the plain version only when it is exactly the release's. Before, `version: 2.13.0` sat beside post-release counts (15,745 standing / 10 unverified / 2,025 landmark vs the released 15,637 / 0 / 1,915). `data/stats.json` gains a `last_release` object (the released version, date, counts, `rows_sha256`); the README "Latest release" paragraph states the released counts through it. The README sentence "the counts above are unchanged from v2.12.0" was false for `main` and is re-tensed to the release.
- **How.** A committed marker `data/last_release.json` (written by the new `scripts/mark_release.py` at each cut) is compared with a digest of the current rows by `scripts/release_label.py`; no network, no git tags, byte-reproducible. `check_stats_drift.py` fails on a plain version beside differing counts. `schema/build_manifest.schema.json` accepts the `+main` suffix. Package version strings (`pyproject.toml`, `.zenodo.json`, `CITATION.cff`, `USER_AGENT`) stay plain. Rows in `data/incidents.json` are unchanged; the slim `incidents.min.json` files gain a `version_label` field.
- **Disclosure.** The `build_manifest.json` attached to the v2.13.0 Release lacks `unverified_count` and fails the current manifest schema; `docs/VERSIONING.md` now says so at the verify step. See `docs/VERSIONING.md` "The `+main` label".

### Added - curation-override mechanisms `references_remove` and `fields_clear` (D139(a)/(b), mechanisms only)

- `data/curation_overrides.json` entries can now remove a named reference URL (exact match, upstream additions survive, order kept) or clear an optional label field (`discovery_method`, `reversibility_class`, `mitre_atlas_tactics`). Both fail the build closed on a stale or malformed request. On a retained row a `references_remove` URL new since the baseline revision (`HEAD`, or `GENAI_OVERRIDE_BASELINE`; PR CI uses `HEAD^1`; push CI uses `github.event.before` and the job fails, with no `HEAD^1` fallback, if that SHA is empty, all-zero or not a commit in the clone, e.g. new branch or force-push) must be on the row, on that row in the baseline's `data/incidents.json`, or already listed for the same key in the baseline's overrides (D140, D141); the baseline is resolved on every build. No data row uses either yet and no output changes; see `docs/DATA_DICTIONARY.md`.

### Changed - labels re-derived on the 11 rows D130-2 corrected (D130-2L, ruling D139(c)): 9 rows relabelled

- **What moved.** The D130-2 rows kept labels written for their old text. They are now recomputed by the build's own label code on the corrected text and sources, as `data/curation_overrides.json` entries (agent-suggested, pending user re-review). 9 rows change: INC-02454, INC-02774, INC-02899, INC-03004, INC-03472, INC-04179, INC-04221, INC-04653, INC-04955. INC-03955 and INC-03972 recompute to their existing labels.
- **Why the labels were stale.** For these legacy rows the labels are seed data (hand OWASP/DSGAI codes, tags, severity, MAESTRO layers; ATLAS/NIST computed from those codes), not output of a description classifier, so rewriting the description did not move them. Two defects fed them: three rows are over-merges of two different legacy incidents (INC-02454 with NYT v OpenAI, INC-02774 with a noyb erasure challenge, INC-04179 with AI companion apps), and a substring match in `parse_existing.py` read "enfo**rce**ment" as `rce` (INC-02774 and INC-04955, two GDPR fines, were `attack_vector: rce` with RCE ATLAS techniques).
- **Fields.** `attack_vector` (5 rows: `rce` x2 -> `privacy-violation`, `auth-bypass` -> `prompt-injection`, `adversarial-input` -> `jailbreak`, `supply-chain` -> `other`), `severity` (INC-04179 Critical -> High; Critical came from the merged AI-companion seed), `category` (INC-04653 `research-demonstrated` -> `real-world`), `owasp_llm`/`owasp_asi`/`owasp_dsgai`/`nist_ai_rmf`/`mitre_atlas`/`mitre_atlas_tactics`, `tags`, `maestro_layers` (removals only). INC-04179 and INC-04653 are now unmapped to OWASP LLM/ATLAS/NIST. No other field and no other row changes; `data/stats.json`, README and the other templated counts do not change; the per-framework and severity counts in `INCIDENTS.md` and the charts move by 1-4 each.
- **Format note.** `maestro_layers: []` and `mitre_atlas_tactics: []` now appear on a few rows where the key used to be absent when empty; both mean "none".
- Per-row/per-field table with reasons, field-level delta and reproduce commands: `docs/audits/relabel-d130-2l-2026-10-16.md`. Logged in `CORRECTIONS.md`.

### Changed - legacy-seed reference remediation, first tranche (D130-2): 11 rows corrected, 10 marked unverified

- **Scope.** The 30 legacy-seed rows (source_ids `INC-<n>` / `LEGACY-INC-<n>`) whose references trip R1 (homepage / index page) or R2 (wrong or non-existent arXiv paper) in `docs/audits/reference-detection-2026-10-14.md`. All edits are `data/curation_overrides.json` entries; every URL in a corrected row's `references` was fetched through `ingest/common.py` in the session that wrote it and its page names the incident (references that could not be confirmed were dropped). Agent-suggested, pending the user's re-review. Evidence per row: `docs/audits/reference-audit-2026-10-15/`.
- **11 rows corrected** (reference replaced or removed, title/description/impact/affected re-derived from the new sources, figures the sources do not contain dropped): INC-02454, INC-02774, INC-02899, INC-03004, INC-03472, INC-03955, INC-03972, INC-04179, INC-04221, INC-04653, INC-04955. Each is demoted to `quality_tier: auto` (ruling D130(c); never promoted), which moves the derived `confidence` and, for three curated rows (INC-02774, INC-02899, INC-04179), `tier`. INC-02454 is also demoted, but its `corpus` is pinned to `ai-harm` (its base value; the classifier would have flipped it to `security` on the corrected text), and that keeps it in the landmark tier.
- **10 rows marked `status: unverified`** (`no-confirmed-source`, as of 2026-10-15) after a documented search found no source naming the incident: INC-02353, INC-02703, INC-02922, INC-03247, INC-03444, INC-03447, INC-03491, INC-03570, INC-03810, INC-04310. Their references, title and `quality_tier` are untouched.
- **Headline counts.** `incident_count` 15,755 -> 15,745 (the 10 unverified rows); `unverified_count` 0 -> 10 (the earlier entry's "no entry is unverified yet" describes the state before this change); `landmark_count` 2,028 -> 2,025 (INC-02774, INC-02899, INC-04179 leave the landmark tier by demotion); README and the other templated surfaces follow `data/stats.json`. Entry count (15,784) and the ID set are unchanged.
- **Export consumers.** Unverified rows are omitted from the STIX, TAXII, MISP, Hugging Face and site exports and from the counts, but remain in `data/incidents.json` and the slim/min JSON with their `status` (like retracted rows). A consumer that pinned an ID among the 10 sees `status: unverified`.
- **Rows left unchanged (9 of the 30):** INC-04142 and INC-04067 are over-merges (a WS4-T19 question), INC-08181 is an R1 false positive; INC-01015, INC-01291, INC-01589, INC-02471, INC-02871 are feed-merged rows that need a remove-by-URL override (the existing `references` override replaces the whole list), and INC-04207's demotion would strand its landmark-only `discovery_method` label. See the audit.
- **Not re-derived.** The classifier-derived mappings (`attack_vector`, `severity`, `owasp_*`, `nist_ai_rmf`, `mitre_atlas*`, `category`, `tags`) keep their base values, so on the corrected rows they still reflect the OLD wording until re-labelled. Full field-level delta: `docs/audits/reference-audit-2026-10-15/delta-2026-10-15.json`. Corrections are logged in `CORRECTIONS.md`.

### Added - `status: unverified` and `unverified_count` (D130, schema machinery only)

- **Additive schema value.** `status` gains `unverified` (with `status_reason.code: no-confirmed-source`) for an entry whose references turn out not to be sources for it and for which no confirmed primary source could be found after a documented effort. It is treated like `retracted`: kept in `data/incidents.json` with its ID resolvable, not counted in `incident_count`, omitted from the site and the STIX/TAXII/MISP/Hugging Face exports. It is set only by a reviewed decision in `data/curation_overrides.json`, never by hand in `data/`.
- **New count.** `unverified_count` (outside `incident_count`, like `retracted_count`) is in `data/stats.json`, `build_manifest.json`, and the envelope of `data/incidents.json` and every `incidents.min.json` copy. In the envelopes it is **always present, 0 included** (D135), so those files change by one header line each; no entry changes. `INCIDENTS.md` gains an "unverified" line.
- **Consumer impact.** No entry is unverified yet (`unverified_count` is 0), so no row and no export changes. Later releases may mark rows unverified, and those rows will then drop out of the exports and out of `incident_count`. A consumer that checks `incident_count + retracted_count == len(incidents)` should add `unverified_count`.
- **Build-manifest schema now requires `unverified_count`.** A v2.13.0 `build_manifest.json` (which lacks the key) fails validation against the new `schema/build_manifest.schema.json`; validate each manifest against the schema shipped with it.
- **Precision sampling.** Future draws by `scripts/precision_sample.py` exclude unverified rows as they exclude retracted ones (D135); the ratified sample is unchanged and still reproduces from its pinned data.

### Changed - an ingest file that yields 0 rows from a dict now fails the build closed (D131)

- `merge_and_dedupe.py` used to load any dict lacking `incidents`/`entries`/`data` as 0 rows, so a source whose row key drifted (`{"items": [...]}`) silently dropped out with exit 0, and `{"incidents": {}}`/`""` counted as empty. It now refuses, with the job-aware abort sentence, unless the file is an allowlisted side file (`*.provenance.json`, `cisa_kev.json`, `cve_rejections.json`); a row key holding a non-list (`{}`, `""`, `0`, `null`) refuses too. A real `[]`, bare or under a row key, still loads. Also adds the missing test for the unreadable-file (OSError) branch. No data change.

### Changed - a corrupt ingest file now fails the build closed (D129)

- `merge_and_dedupe.py` used to print a WARN for an unparseable `ingest/*.json`, drop that source to 0 rows and exit 0 with its outputs written. It now refuses before any output is written, naming the file and the parse error, with the job-aware abort sentence. A payload that is not a list of rows (a scalar, or `incidents`/`entries`/`data` holding a non-list) is refused the same way. A legitimately empty list, and the dict-shaped side files in `ingest/` that carry no rows (provenance records, CISA KEV, CVE rejections), still load as before. No data change.

### Added - AIID-side lift of the OECD/AIID freeze (D114): 113 new AIID rows, 169 updated rows (INC-17221 to INC-17333)

- **+113 AIID-only rows, INC-17221 to INC-17333.** All are new AIID incidents the frozen
  snapshot did not carry. The title is the only AIID-authored text kept (E23 shape);
  the description is the project template.
- **169 existing rows updated, including 25 title edits** that use the row's own AIID
  snapshot title. **0 merges and 0 tombstones.** No ID is retired or reused.
- **OECD stays held.** The OECD side of the freeze is lifted only after suppression is
  built (D114 precondition); the refresh gate still holds the OECD inputs.
- **Title effects (D116, D119):** `INC-00437` and `INC-14682` switch from the OECD title to
  the AIID title, so OECD-titled rows go from 3,937 to 3,935.
- **Counts:** `incident_count` goes from 15,637 (v2.13.0) to 15,755 (15,784 rows including
  29 retracted), which is the 113 AIID rows plus the 5 AIAAIC rows below.
- AIID changes now ship through the weekly refresh. The first scheduled refresh under D114
  is Sunday 2026-10-18.

### Added - refresh PR #102: +5 AIAAIC rows (D112)

- Five new AIAAIC rows, INC-17216 to INC-17220, merged at `692bb672`. It was the first clean
  scheduled refresh since PR #97 (2026-07-27).

### Changed - AIRI Navigator retired (D108); the D57 hold is resolved (D124)

- **AIRI Navigator is retired as of 2026-10-13 (D108).** Its last successful download was on
  2026-05-31; it has returned 404 since 2026-06-07. It is no longer fetched and no longer alerts (`RETIRED_SOURCES` in
  `scripts/check_source_health.py`); the monthly retry and the `try_airi` workflow input
  are gone. Its rows and provenance stay unchanged and stay marked stale; none is
  deleted or tombstoned.
- **D124 (2026-10-13): D108 resolves the D57 hold.** `data/source_freshness.json` records
  the retirement and the resolution. The registry status stays `stale` (retirement is not
  a freshness value), and each row's `source_freshness` marker is unchanged.
- `make ingest-all` no longer runs `ingest-airi`.

### Changed - licensing own-wording rewrites (D97/D98) and one wrong-CVE fix (4 rows, 0 added or removed)

Merged after the v2.13.0 tag (`e6eb3410`).

- **INC-02436, INC-02646, INC-03233:** `description` rewritten in the project's own wording
  (D97/D98); `updated` and `last_seen` move with it.
- **INC-02382:** `title` and `tags` corrected, with the wrong CVE removed; `updated` and
  `last_seen` move with it.

### Changed - licensing: OWASP LLM mapping files are CC BY-SA 4.0 in part; ingest/ snapshots stay under upstream terms (D96, D99, D101; merge `48ffe0db`)

- **`mappings/owasp_llm_top10_2026.json`, `mappings/owasp_llm_top10_2025.json` and the crosswalk `mappings/owasp_llm_2025_to_2026.json`** are now marked `CC-BY-SA-4.0 AND CC-BY-4.0` (`.reuse/dep5` carve-out). Their OWASP risk codes, names and description or scope text come from, or follow, the OWASP Top 10 for LLM Applications, which is CC BY-SA 4.0 (D96, D99). The dataset itself stays CC BY 4.0.
- **`ingest/*.json`** is declared `LicenseRef-upstream-terms` (D101): these upstream snapshots stay under each upstream's own terms and are not covered by the project's CC BY 4.0 data grant or its MIT code licence. See `NOTICE-DATA` and `docs/SOURCE_LICENSES.md`.

### Fixed - refresh repair (merge `24adc076`): held inputs, overdue alert, empty-result guards

- **D66:** during a refresh the freshly fetched copies of the held OECD/AIID inputs are moved outside the work tree (`scripts/hold_pair_inputs.py`) and the committed versions restored, so the merge sees main's bytes; a guard fails the run before any PR is opened if a held path still differs or stash content is in the tree.
- **D63:** a scheduled overdue alert (`.github/workflows/refresh-overdue-alert.yml`, `scripts/refresh_overdue.py`) opens or updates one issue labelled `refresh-overdue` when no weekly refresh PR has been merged in time, and closes it once one has.
- **Empty-result guards** for the KEV and AIID ingests: a fetch that parses to nothing
  leaves the committed file untouched instead of overwriting it.

### Fixed - over-merge rule (D117); 0 data changes

- Aggregate round-up URLs (the OWASP "round-up" reference pages) are no longer
  reference-URL dedupe keys in `scripts/merge_and_dedupe.py`, so unrelated incidents that
  cite one such page are not merged. Grandfathered pairs still merge. **Published output is
  byte-identical** before and after. The split of the 3 rows already merged is a separate,
  later decision (D118).

### Added - refresh PR tooling: per-field change report (D120), PR-body size caps (D123), loud abort (D121)

- **D120:** the refresh PR reports every AIID-driven field change as a count per field, and lists
  the rows for severity, date, year, corpus, title and attack_vector only, with a flag for
  rows that carry an OECD id.
  It does not block; if it cannot be built it fails soft to a needs-ruling PR.
- **D123:** the report is truncated with a note when long, the full report goes to the
  step summary, and the whole `pr-body.md` is capped below GitHub's 65,536-character
  limit (`scripts/cap_pr_body.py`).
- **D121:** the AIID-side refusal stays fail-closed, and the abort message now says that
  AIAAIC, KEV and the CVE sweep did not ship.
- **D156(a) / D158:** the refresh PR runs a per-entity corpus-flip check
  (`scripts/check_corpus_flips.py`). Every existing row whose `corpus` changed against `main`
  is listed in the PR body with its source ids, marked declared or UNDECLARED against the
  D120 report (read from its new JSON sidecar, `aiid_change_report.py --out-json`), and flags
  the PR `needs-ruling` (D158: corpus feeds the site filter and the exports). Added or removed
  rows are not flips. If the check cannot run the PR is flagged with the state UNKNOWN. It does
  not block, and the dataset is unchanged.

### Fixed - refresh drift gate and AIAAIC loud failure (tooling only)

- The scheduled refresh now renders the doc stats (`render_docs_stats`) and runs
  `check_stats_drift` as a hard step before it opens a PR, so a refresh PR cannot carry
  counts that disagree with the docs. Main's drift check had been red after PR #102.
- `scripts/ingest_aiaaic_sheet.py` fails loudly when a required column is missing
  (`REQUIRED_COLUMNS`) instead of silently emitting fewer fields, and it adapts to the
  2026-10 sheet header. A yield drop below 90% of the committed count needs an explicit
  maintainer override (`accept_aiaaic_yield_drop`), which is now also written to the step
  summary and appended to the refresh PR body (B3). The headline/system sanity check reads
  the mapped id column rather than position 0 (B2).

### Fixed - precision-audit gate follow-ups (register items b4, b17; tooling only, 0 data changes)

- **b4:** `scripts/validate.py` no longer prints "precision: pending, authorised by D76"
  when the gate has found problems (for example a non-ISO `decided` in the marker). The
  line now reads "NOT authorised (N problem(s) ...)". A measured state with problems is
  suffixed "FAILING". On the committed tree the line is unchanged.
- **b17.1:** the audit-directory pin rejects every directory under
  `docs/audits/precision/` except the pinned one. The old date-shaped glob did not see a
  variant such as `2026-10-11b`.
- **b17.2:** `scripts/wilson_ci.py` and `scripts/evaluate_ai_relevance.py` no longer pick
  the newest audit directory. Without `--audit-dir` they refuse (rc 2) if more than one
  directory exists.
- **b17.3:** a precision figure typed into `docs/DATASHEET.md` outside the generated
  block now fails `validate.py` and `wilson_ci.py --check`. The check looks for three
  things:
  - a percentage or a 0.xx proportion in any paragraph, list item or table that mentions
    precision. A sentence-final "0.92." counts. Version strings such as "v2.13.0" and
    "CVSS 9.8." do not. "Precisions" counts as a mention. So does any
    "precision-<word>" compound, such as "precision-recall", "precision-weighted" or
    "precision-at-10", except the two design compounds the ingest rules use,
    "precision-first" and "precision-oriented". A figure next to only one of those two
    is not checked;
  - any figure in the "Measured precision" section, including explanatory ones. Figures
    there must come from the generator;
  - a duplicate block.

  It does not catch a bare integer, a figure written in words, or figures in other files.
  These limits are listed in `stray_precision_figures` and pinned by a test.

## [2.13.0] — 2026-10-13

### Changed - OWASP ASI re-pinned to the 2026 Top 10 for Agentic Applications; citation fixed; OWASP attribution added (v2.13.0 item 9, D78-D80, D83-D88)

- **Metadata relabel only: 0 entries change.** The codes `ASI01`-`ASI10`, their order, all
  ten risk names (D78 keeps the "&" form of ASI02/ASI03) and all ten descriptions are
  unchanged, so per-entry `owasp_asi` (and STIX `x_owasp_asi`) values are untouched:
  0 of 15,666 entries in `data/incidents.json` differ from the previous build, field by
  field, keyed by id; `updated` moves on 0 rows. Evidence:
  `docs/audits/item9-owasp-asi-2026-source-check-2026-10-12.md` (Correction 2 governs).
- **`mappings/owasp_asi_top10.json`:** `framework` "OWASP Agentic Top 10 (ASI)" ->
  "OWASP Top 10 for Agentic Applications" (D79); `version` "2025" -> "2026" (the PDF
  cover states "Version 2026 / December 2025"); `url` now points to the 2026 Top 10
  (<https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/>)
  instead of the separate "Agentic AI - Threats and Mitigations" document, which it
  mis-cited. New keys: `citation` (cover title "OWASP Top 10 For Agentic Applications
  2026", edition, publisher, licence) and `related` (Threats and Mitigations v1.1,
  December 2025, cited separately).
- **`taxonomy_versions.owasp_asi` is now "2026"** in `data/stats.json`, the package's
  `taxonomy_versions()`, the STIX identity's `x_taxonomy_versions`, the MISP
  `genai-incidents:taxonomy-owasp-asi` tag and the Hugging Face card. **Consumer
  impact:** anything that keys on `owasp_asi == "2025"` must accept "2026". No exported
  code or name changes.
- **D89 exception notes:** the `.zenodo.json` description and the `CITATION.cff` abstract now
  state that `mappings/owasp_asi_top10.json` is CC-BY-SA-4.0 AND CC-BY-4.0 (the OWASP ASI
  codes and names are CC BY-SA 4.0), pointing to `NOTICE-DATA`.
- **Served TAXII discovery description (D90)** now names the "OWASP Top 10 for LLM
  Applications" and the "OWASP Top 10 for Agentic Applications" (was the unofficial
  "OWASP LLM/ASI" shorthand); the Hugging Face card now uses the current "OECD AI
  Incidents and Hazards Monitor" name for AIM.
- **Display name:** "OWASP Top 10 for Agentic Applications" on the live surfaces
  (`INCIDENTS.md`, README, `docs/TAXONOMIES.md`, `docs/DATASHEET.md`,
  `docs/DATA_DICTIONARY.md`, `CONTRIBUTING.md`, the site, `.zenodo.json`,
  `CITATION.cff`, `pyproject.toml`, the HF card, the coverage chart and the README
  taxonomy map). Every label that introduces or labels the codes carries "(ASI)" after
  the name (D85, extended by D88): the headings, the coverage chart title, the site's
  chart caption, the README banner chip and taxonomy-map card, `CONTRIBUTING.md`,
  `docs/DATA_DICTIONARY.md`, the `docs/TAXONOMIES.md` quick chooser, the README
  mapping-sources line, the `NOTICE-DATA` attribution lead and the
  `docs/SOURCE_LICENSES.md` section 3.6 heading. The mapping file's `framework` stays the
  bare title. The README tagline and red-teamer row now name "the OWASP Top 10 for LLM
  Applications" and "the OWASP Top 10 for Agentic Applications" instead of the
  shorthand "OWASP LLM/ASI (Top 10)" (D87). Four Threats-and-Mitigations mis-citations
  for the ASI codes are corrected (the mapping `url`, README, `docs/TAXONOMIES.md`, the
  site subtitle link); T&M is now cited separately.
- **Older variants of the name renamed too (D86).** "OWASP Agentic ASI Top 10" /
  "OWASP Agentic (ASI)" / "OWASP Agentic" are replaced in: the dataset-level
  `description` of `data/incidents.json` (the only key that moves in that file: 0
  entries change, `updated` moves on 0 rows; it reaches no export, and
  `incidents.min.json` does not carry it); the per-incident label in
  `docs/incidents/*.md` ("**OWASP Top 10 for Agentic Applications (ASI):**",
  13,586 lines in 30 files, one line per entry with ASI codes, nothing else
  changed); the README banner chip (hand-authored SVG; the chips now sit in two rows,
  because the full name with "(ASI)" does not fit one row in DejaVu Sans Bold without
  running into the artwork, and every chip is sized to fit its label in DejaVu Sans
  Bold, Arial and Segoe UI); the README taxonomy-map card (its title now wraps onto two
  lines clear of the "core" badge, `scripts/readme_assets/tax.py`); the social-card image (the taxonomy line is now set at
  26 px and wraps at its separators, because the full name does not fit one line at
  28 px); and the methods paper. The dated 2026-05-25 per-incident-pages plan is a
  record and is left as written. The two schema descriptions that named the
  framework (the top-level `description` and the `owasp_asi` property's) now read
  "OWASP Top 10 for Agentic Applications (ASI)" in `schema/incident.schema.json` and
  its packaged copy (D86); description text only, no type, enum, pattern or
  `required` change.
- **Attribution (D80, D83, D84):** OWASP's CC BY-SA 4.0 licence is verified from the
  PDF. New `docs/SOURCE_LICENSES.md` section 3.6; an OWASP attribution paragraph in
  `NOTICE-DATA` that covers the codes and names wherever they are reproduced; a
  `.reuse/dep5` carve-out for `mappings/owasp_asi_top10.json` (CC BY-SA 4.0 for the codes
  and names, CC BY 4.0 for the project's own descriptions); `LICENSES/CC-BY-SA-4.0.txt`,
  the SPDX License List text (`reuse download CC-BY-SA-4.0`, from
  spdx/license-list-data `text/CC-BY-SA-4.0.txt`; 18,375 bytes) (D84). `NOTICE-DATA` now
  counts eight upstream sources with an obligation detailed in it (it said three), and
  the OWASP attribution in it and in section 3.6 also lists `docs/charts/owasp_asi.svg`,
  which reproduces the ten risk names.
  The 21 `OWASP-*` source ids (18 `OWASP-GENAI-*` and 3 `OWASP-AIX-*`) of
  `ingest/avid_owasp_incidents.json`, folded into 6 rows, are a different
  upstream and stay OPEN.
- **New guard** `tests/test_owasp_asi_naming.py`. Before it, `validate.py` and
  `check_stats_drift.py` caught a stale `owasp_asi` only in `data/stats.json`. The guard
  fails on the retired name (with or without "OWASP", possessive, hyphenated, or split
  by a no-break space, `&nbsp;` or `<br>`), any other "OWASP Agentic ..." variant (no
  site is held, so any variant fails), the "ASI Top 10" / "LLM/ASI Top 10" shorthand
  (D87), the bare "OWASP LLM/ASI" or "OWASP LLM and ASI" used as a name for the two
  frameworks (D90; also with `&`, emphasis or a Unicode slash, and across adjacent Python
  string literals; "OWASP LLM and ASI codes" and the "OWASP ASI" label pass), an
  `owasp_asi` / `owasp-asi` version literal (including the MISP tag form),
  prose edition or title edition that disagrees with the pin, a T&M URL whose link text
  or preceding text does not name Threats and Mitigations, a missing "(ASI)" on a label
  for the codes (D88), a missing "(ASI)" heading, and an old name in the dataset
  description or the per-incident pages. Planted-input tests prove each rule fires, and
  legitimate-text controls prove the prose lists, the dated citation title, slugs and
  correct T&M citations pass. Known limits are stated in the file.

### Changed - tier, quality_tier, corpus and content_license are now content fields (user-ruled, D81/D82)

- **Consumer-visible.** `scripts/merge_and_dedupe.py` `_CONTENT_FIELDS` gains `tier`,
  `quality_tier`, `corpus` and `content_license` (`source_freshness` stays out). From now on a
  licence relabel or a classifier change on a row moves that row's `updated`, and with it its
  STIX `modified` and MISP timestamp, so a consumer keyed on those sees the change. This
  matters most for the 3,767 rows that carry `content_license` today (CVE-TOU 2,171, AIAAIC
  1,517, AVID 79).
- **Reversal.** This knowingly reverses the WS0-T3 link-1 gate ruling (2026-07-27) and the
  shape owner's recommendation that kept `content_license` out of the content set; the
  affected docs are corrected in place and the WS0-T3 spec carries a dated supersession note.
- **Build order.** `tier`, `quality_tier` and `corpus` are now derived before the `updated`
  comparison instead of after it. Without that, every rebuild on a new calendar day would
  have bumped `updated` on 15,657 rows (all except the 9 retained priors); the D73 gate
  measured this on two simulated new days (2026-10-13 and 2026-10-20). With it, the first rebuild moved 0 rows (no `updated`,
  `added` or other field moves, measured against origin/main).
- **Freeze widening (D82).** The D71 stage-1 OECD/AIID freeze now also holds `tier`,
  `quality_tier`, `corpus` and `content_license` changes on published OECD/AIID rows, because
  they are content fields and the freeze gates any content change on those rows. No OECD/AIID
  row carries `content_license` today (0 of the non-retracted OECD/AIID rows; the field is
  populated on 3,767 rows, none of them OECD/AIID), so this holds nothing yet.

### Changed - OECD description provenance labels; refresh merge gate made deliberate (agent-suggested, D58 stage 1)

- Agent-suggested; held for the user's merge ruling (the data change is user-visible
  only through two non-content fields). Labels-only: `description_provenance =
  "original"` and `description_source = "oecd-aim"` are now set on the 3,936
  OECD-template rows that lacked them (3,937 now carry it with INC-00437), from the
  WS4-T12 ingest stamp and a merge-time backfill keyed on the `OECD-AIM-` source id.
  Neither field is a content field, so `updated`, `generated`, counts, titles, IDs
  and `id_deprecations.json` are unchanged (0 rows, 0 deprecations). It is a
  provenance label, not a licence marker. The labels reach `incidents.json` and the
  Hugging Face JSONL export only; not `incidents.min.json`, STIX, MISP, TAXII,
  `INCIDENTS.md`, `docs/incidents/*.md` or `stats.json`.
- The OECD/AIID refresh freeze is now a deliberate gate (D58, extended by D67 and D71: nothing
  from the OECD/AIID pair reaches main until stage 2. It holds added OECD-AIM- and AIID- source rows, upstream
  title edits and, while an OECD/AIID ingest input differs from its commit, any content change to a published
  OECD/AIID row; the baseline is read from git HEAD and the gate fails closed if it is unreadable).
  `merge_and_dedupe.py` aborts with "Nothing was written" when a build would merge or
  retitle a previously published ID through an OECD-AIM-/AIID- source id, edit the
  title of a published OECD/AIID row, or add an OECD-AIM- source row not already
  published, without a signed user approval
  (`docs/audits/D42-approved-refresh-merges.json`, absent; a test asserts the set is
  empty). The weekly refresh gains the AIID snapshot step (WS4-T14, continue-on-error,
  output not committed) and therefore fails at "Re-merge + render + validate" while the
  freeze holds, instead of at the unrelated E21 unit test. That test
  (`test_oecd_aiid_content_disagreement_is_unique_to_inc00437`) is superseded by
  `tests/test_aiid_signal_provenance.py`. See `docs/audits/oecd-stage1-build-2026-10-09.md`.

### Changed - export integrity: STIX `modified`, SHA256SUMS over STIX/TAXII/MISP, `build_manifest.json` on every channel, D57/D64 surfaces (agent-suggested, draft)

- **STIX `modified` now changes when content changes.** It is the entry's `updated` date with
  the exporter version (`EXPORTER_VERSION`, currently 1) in the millisecond field, never earlier
  than `created`: an entry with no content change keeps a byte-identical SDO across builds, a
  changed entry moves forward, and an exporter change moves every object by 1 ms. Before this,
  `modified` was the bare `updated` date, so a change to the exporter (the 2026-10-01 OWASP
  `source_name` relabel) changed object content without changing `modified`. **Every object present in both the v2.12.0 and v2.13.0 bundles gets a new `modified`.** That is
  +1 ms for the 9,132 CVE objects and for the 9,784 incidents and 19,848 relationships whose
  entry is unchanged. The 5,853 incidents and 17,928 relationships whose entry changed take the
  new `updated` date. The 53 surviving ATLAS `attack-pattern` objects take the 2026-09-15 pin
  date. The ATLAS re-map retires 3 `attack-pattern` objects (`AML.T0019`, `AML.T0058`,
  `AML.T0015.001`) and 2,540 relationships, and adds 2 (`AML.T0115.000`, `AML.T0115.001`) and
  2,540 new relationships. A new `identity` object (carrying `x_taxonomy_versions`) appears for
  the first time. The count stays 65,141. Retired objects are not emitted as `revoked`; they are
  dropped. A client that dedupes on (`id`, `modified`) re-imports every surviving object, which
  also delivers the earlier label fix, but keeps the retired objects unless it prunes against
  the current bundle; static TAXII has no deletion signal. TAXII `manifest.json` `version`
  follows. What bumps what: `docs/VERSIONING.md`.
- **MISP event `timestamp` is derived from the data** (newest `updated` among the event's
  incidents, plus the exporter version in seconds) instead of the fixed Jan 1 of the event's year.
  A subscribed MISP decides whether to re-pull an event from that stamp, so no content change had
  ever reached a subscriber.
- **`SHA256SUMS` now covers the STIX bundle, the TAXII collection and the MISP feed.** The Pages
  workflow ran `gen_data_integrity.py` before `export_stix.py`, so the live `data/SHA256SUMS`
  listed only `incidents.core.json`, `incidents.min.json` and the `detail/` shards; it never
  listed the STIX bundle. The step now runs after the exports, writes one `SHA256SUMS` per
  served tree (`data/`, `taxii2/`, `misp/`), and the workflow re-verifies them against the built
  `_site/`. `scripts/verify_data_integrity.py` also checks every manifest against its schema and
  against `data/stats.json`.
- **`build_manifest.json` on every channel** (`commit`, `built_at`, `built_at_basis`, `dirty`,
  `version`, `incident_count`, `retracted_count`, `disputed_count`, `landmark_count`,
  `taxonomy_versions`; schema `schema/build_manifest.schema.json`; counts copied from
  `data/stats.json`): the Pages `data/`, `taxii2/` and `misp/` trees, the Hugging Face dataset,
  the PyPI package (`genai_incidents.build_manifest()`, `None` for an unstamped source checkout)
  and, new, the GitHub Release: a Release carried no assets before; `release-assets.yml` now
  attaches the STIX bundle, `incidents.min.json`, `taxii2.zip`, `misp-feed.zip`,
  `build_manifest.json` and `SHA256SUMS`. `built_at` is the committer date of `commit` (or
  `SOURCE_DATE_EPOCH`), not the wall clock, and the manifest is written only in export/release
  steps, never by `make build`, so builds stay byte-reproducible.
- **D57 on the exports.** STIX incident SDOs of rows carrying a `source_freshness` marker (1,382,
  all AIRI Navigator) gain `x_source_freshness {status, as_of, sources, review_by}` (absent
  elsewhere, never null, not in `labels`); their MISP attributes (6,002) gain the machinetags
  `genai-incidents:source-freshness`, `source-as-of` and `source-review-by`; the Hugging Face
  card now defines `review_by`. The rows themselves are unchanged.
- **D64 on the counts.** `data/stats.json` gains `disputed_count` (22). Disputed entries
  **stay counted**: they are inside `incident_count` (15,637), not beside it, and
  `retracted_count` (29) is outside it; no combined headline count exists. Year-shard cards of
  the 22 gain a **DISPUTED** note, `INCIDENTS.md` shows both sub-counts, the README headline row, the
  DATASHEET Instances line and the site hero carry a templated `stats:disputed_count` subset figure
  (the og/twitter meta descriptions quote neither sub-count, as with `retracted_count`), the Hugging Face card
  states the disputed count, and `check_stats_drift.py` now re-derives `incident_count`,
  `retracted_count`, `disputed_count` and `landmark_count` from the full and slim corpus and fails
  on any difference.
- Wording fix: `modified` / `updated` are documented as moving on content-field changes only;
  `tier`, `quality_tier`, `corpus`, `content_license`, `source_freshness` reach `modified` via an
  `EXPORTER_VERSION` bump (DATA_DICTIONARY, TAXII and MISP READMEs).
- The served `docs/data/incidents.core.json` gains the `status` field (`CORE_FIELDS` in
  `scripts/gen_docs_core_data.py`), present on the 22 disputed rows it carries (retracted rows are
  not served): 6,687,566 → 6,688,006 bytes (+440 B), re-measured by building the payload with and
  without `status` from the same corpus.
- No row in `data/incidents.json` or `incidents.min.json` changed. Field-level delta:
  `docs/audits/ws6-v2130-export-integrity-2026-10-11.md`.

### Added - N9 precision audit: seeded stratified sample, review sheet, Wilson script, DATASHEET section and validate gate (agent-suggested; measurement pending)

- `scripts/precision_sample.py` draws a seeded (`20261011`), stratified sample.
  It takes 100 rows from the `feed` tier and 50 from the `landmark` tier. The
  strata are tier x source family, and allocation is proportional within each
  tier. Inside a stratum, the draw is systematic over (quality_tier, year, id).
  Retracted rows are excluded. The output goes to
  `docs/audits/precision/2026-10-11/`: the frame with population per stratum,
  the sample, and the review sheet. `--check` reproduces every generated file
  byte-for-byte; a different seed does not reproduce them. The frame is `tier`,
  not `quality_tier == "auto"`. The two overlap, and most of the CVE/GHSA rows
  behind board note N9 are `quality_tier: reviewed` (see the audit README).
- `review_sheet.csv` comes pre-filled with **agent-suggested** labels and
  reasons (`suggested_by: agent`). The `human_label`/`human_by` columns are
  empty. No row has been human-reviewed. The suggestions are not a
  measurement and are not quoted as one; `agent_suggested_precision.json`
  holds them, marked as such.
- `scripts/wilson_ci.py` computes Wilson 95% intervals per tier, per stratum
  and overall from **human labels only**. It uses a stratified estimator
  weighted to stratum populations, at Kish effective n, and reports both
  `unsure` treatments. Labels without a reviewer, or with a reviewer that names
  an agent or model, are refused. With only suggestions filled, it reports
  "no human labels". It is unit-tested against Newcombe (1998), Table I. It
  also gives per-`quality_tier` domain estimates within each tier, flagged
  when n < 30. The sheet loader tolerates a spreadsheet's byte-order mark,
  CRLF line endings and re-quoting.
- `docs/DATASHEET.md` has a new "Measured precision" section. The figure block
  is generated from `results.json` (`wilson_ci.py --render-datasheet`) and
  currently reads "measurement pending", with the method, sample size and date.
- `scripts/validate.py` has a new precision gate. In every status (pending,
  partial and measured) it checks that:
  - the audit directory is the pinned one, with no other dated directory
    beside it;
  - the sample's entries match their own declared hash and a hash pinned in
    code;
  - the whole `frame.json` (stratum populations, which are the estimator's
    weights) matches a second hash pinned in code;
  - the sheet ids match the sample;
  - `results.json` and the DATASHEET block equal a fresh computation.

  While the measurement is pending or partial, it also requires a D28-form
  marker (`pending_authorization.json`). The marker's decision id is a
  placeholder for the user. While it is unratified, the gate passes with a
  warning through dataset version 2.13.x and fails from 2.14.0.
- `scripts/evaluate_ai_relevance.py` scores `ai_relevance.assess()` against the
  human labels with a confusion matrix. It does not run until the sheet
  returns: today it prints "no human labels".
- `.gitattributes`: `docs/audits/precision/**` is kept LF, so the
  byte-for-byte check holds on every OS. No `data/*.json` change.
- **Ratified and corrected (2026-10-11).** User ruling D76 ratified the
  pending state and accepted that the "100 auto" frame is the feed tier:
  `pending_authorization.json` and `REQUIRED_PRECISION_PENDING_DECISION`
  both carry `D76`, so validate passes without the UNRATIFIED warning at any
  version, and a placeholder or other id now fails. Precision is still
  unmeasured. Under ruling D75, `INCLUSION.md` §5 (the feed is not
  `quality_tier: auto`; 69% of it is `reviewed`) and §4 (no CI gate
  sample-audits ingest changes) were corrected in place, with two
  `CORRECTIONS.md` rows. In the same commit, §6's "admitting at `auto` tier"
  became "admitting at `quality_tier: auto`" (a meaning-preserving wording
  edit, so no `CORRECTIONS.md` row).
- **Tamper test runs again (2026-10-12).** When `data/incidents.json` moved past
  the frame's pinned hash, two tests began to skip. The test that proves
  `--check` rejects a tampered sample copy now reads the pinned blob
  (`git show 6da13032:data/incidents.json`) and runs on every CI run, as the
  reproduction test already did. The default-data test no longer skips. While
  the working data matches the pin, it asserts reproduction. Once the data has
  moved, it asserts that `--check` refuses. A new test proves that refusal
  fires. The gate now also requires the marker's `decided` to be an ISO
  `YYYY-MM-DD` date on the ratified path, so a `<YYYY-MM-DD>` placeholder no
  longer passes. No `data/*.json` change.

### Changed - drift check now covers the README "Latest release" line, version metadata and the HF card template

- `scripts/check_stats_drift.py` additionally fails CI when the README
  `## Latest release` lead line names a version or release date different from
  `data/stats.json` / the top released CHANGELOG heading, when `pyproject.toml`,
  `.zenodo.json` or `CITATION.cff` (version, `date-released`) disagree with them,
  (version read from the `[project]` table; CITATION must carry both a
  top-level and a preferred-citation `version:`), when the `ingest/common.py`
  `USER_AGENT` version or `INCIDENTS.md`'s `**Version:**` line disagree, or
  when the Hugging Face card template in `scripts/export_huggingface.py`
  loses its `{count}`/`{version}` placeholders or gains a literal total
  (grouped or ungrouped, 4+ digits, bare years excepted) or any `X.Y.Z`
  version literal (third-party `VERIS X.Y.Z` excepted). CHANGELOG headings
  with em dash, en dash or hyphen are all read. `docs/VERSIONING.md` steps 2,
  4 and 5 updated to match (CHANGELOG heading promotion and README lead line
  now belong to step 2). Previously a stale release date beside a current `stats:version`
  marker passed. No data or published-doc content changed (the audit found
  nothing stale at 4edd6bad).

### Changed - MITRE ATLAS pin refreshed 2026.06 -> 2026.09; `taxonomy_versions` published (draft)

- **ATLAS pin: 2026.06 -> 2026.09** (`collection.version` of the upstream release;
  `mitre-atlas/atlas-data` `dist/ATLAS-latest.yaml` is a text pointer to
  `dist/v6/ATLAS-2026.09.yaml`). The verbatim release is committed under `ingest/atlas/`
  with a sha256 (Apache-2.0, notice in `NOTICE-DATA`); `mappings/mitre_atlas.json` is now
  derived from it by `scripts/atlas_pin.py`, never hand-edited. Release diff: 38
  techniques/subtechniques added, 3 retired (`AML.T0019`, `AML.T0058`, `AML.T0104`, folded
  into the new `AML.T0115` "Publish Poisoned AI Artifacts"), 4 renamed, 5 technique->tactic
  links changed, tactic `AML.TA0001` renamed "AI Attack Staging" -> "AI Attack Adaptation"
  (`docs/audits/atlas-refresh-2026.09-release-diff.md`). Upstream also published 2026.07
  and 2026.08 in between; the pin went straight from 2026.06 to 2026.09, so this diff
  covers 2026.06 to 2026.09 directly and does not attribute changes to the intermediate releases.
- **5,841 entries change `mitre_atlas` and/or `mitre_atlas_tactics`; no entry added,
  removed or re-IDed.** 2,532 have a superseded technique id mechanically translated
  (`AML.T0058` -> `AML.T0115.001` on 2,498 entries, `AML.T0019` -> `AML.T0115.000` on 41,
  `AML.T0015.001` -> `AML.T0015` on 1, an id that never existed in these releases; those
  per-id counts sum to 2,540 but 8 entries carry both `AML.T0019` and `AML.T0058`, so 2,532
  distinct entries; re-derive with the command in the delta audit's correction note); 3,309
  change tactics only, through the new technique->tactic links. On those entries `updated`
  (and `last_seen`) move to the build date and nothing else does. Mapping heuristics are
  unchanged. 2,532 + 3,309 = 5,841. Every changed entry, with before/after and reason, and the per-entity proof
  that the other 9,825 are byte-identical:
  `docs/audits/atlas-refresh-delta-2026-10-06.md`. **Consumer impact:** anything filtering
  on `AML.T0058`/`AML.T0019` must use the `AML.T0115.*` ids; the old ids stay in the pin
  marked `deprecated`, never deleted.
- **Two pre-existing pin errors corrected (also in `CORRECTIONS.md`).** (a) `INC-06842`
  (AVID-2023-V012, `quality_tier: reviewed`) carried `AML.T0015.001`, an id absent from
  ATLAS 2026.06 and 2026.09 alike; it is now `AML.T0015`. (b) The old
  `mappings/mitre_atlas.json` listed `AML.T0009`, `AML.T0030`, `AML.T0038` and `AML.T0045`
  as part of "2026.06", but ATLAS 2026.06 does not contain them (nor 2025.12 or 2026.01,
  checked against the upstream releases); they are now marked `deprecated` in the pin
  (retained, never deleted). No entry in the corpus carried them.
- **`taxonomy_versions`** (`atlas`, `owasp_llm`, `owasp_asi`, `capec`, `veris`), derived
  from the pinned `mappings/*.json` and published in `data/stats.json`, as
  `x_taxonomy_versions` on a STIX `identity` object, as `genai-incidents:taxonomy-*` tags
  on every MISP event and manifest entry, in the Hugging Face card, and as
  `genai_incidents.taxonomy_versions()` in the package. `capec` is `null`: the CWE->CAPEC
  map predates version recording.
- **New CI lint** `scripts/lint_atlas_ids.py` (in `make build` and `validate.yml`): fails on
  any `AML.*` id in the corpus or `mappings/` that is absent from, or deprecated in, the pin,
  and on a pin that does not match the committed snapshot. **New monthly workflow**
  `.github/workflows/atlas-refresh.yml` re-pulls ATLAS and opens a PR with the diff report
  and the per-entry delta.

### Changed - rejected-CVE sweep runs on every weekly refresh; DISPUTED CVEs are detected (agent-suggested, draft)

- **First full sweep (2026-10-09).** All 9,169 corpus CVE ids were checked against the CVE
  List (0 fetch failures): 37 REJECTED (the same 37 as 2026-10-03, all `Rejected` in NVD, no
  disagreement), 9,124 PUBLISHED, 8 not in the CVE List. This covers the 2,171 CVEs on the wave
  1-2 entries that had no recorded state (2,150 from cvelistV5, 21 AVID-only): none is
  rejected. **No entry was newly retracted**; the 29 retractions stand. Their
  `status_reason.as_of` moved from 2026-10-03 to 2026-10-09 (the re-check date), which is the
  only change to `data/incidents.json` (29 fields, no `updated` bump).
- **The weekly refresh budget rose from 600 to 1,200 CVE fetches per run**, so every corpus
  CVE is re-checked within ceil(9,169 / 1,200) = 8 weeks instead of 16. The sweep runs as its
  own job (own 60-minute limit) with a 40-minute wall-clock cap (`--max-seconds 2400`; 1,200
  requests measure about 21 minutes), because inside the refresh job, after a 26-51 minute OECD
  step, it could be cancelled with the job. The 8 weeks assumes up to 2.0 s per request
  (measured 1.07).
  The refresh PR body now lists every entry the build newly retracts (retracted in this build,
  not on `main`: entry, CVE ids, tier) and the PR is labelled `needs-ruling` when one is a
  landmark entry or more than 10 are retracted; the refresh is flagged, never blocked. The
  summary shows the sweep step's own outcome, so a failed sweep reads as failed.
  Never-checked ids, then records that predate dispute detection, then the stalest check, go
  first. Every run writes a dated log (`docs/audits/cve-sweep/<date>.md` and `.json`: ids
  checked, state changes, NVD disagreements, new REJECTED, new DISPUTED, failures, coverage)
  and exits non-zero if more than 10 percent of fetches fail.
- **DISPUTED detection.** Upstream, "disputed" is not a record state: it is a CNA or ADP
  `disputed` tag, or a `** DISPUTED **` description prefix. The sweep now records it on the
  PUBLISHED record (`disputed: true`, `dispute_signals`): 26 CVEs today, all CNA tags, on 22
  entries that rest only on those CVEs. The merge can mark such an entry `status: disputed`
  with `status_reason.code: cve-disputed` and lower its `confidence` one level (it stays in
  `incident_count`), and `validate.py` checks it, **but it does not apply this yet: it needs
  one new value in `schema/incident.schema.json` (`status_reason.code` enum), which the
  schema owner has to add.** Until then the 22 entries are unchanged in the data.

### Changed - 22 CVE-disputed entries marked; AIRI rows carry a review date (agent-suggested, draft)

- **`cve-disputed` is now a `status_reason.code`** (user ruling D61). This turns on the
  emission described in the entry above. **22 entries are now `status: disputed`**: all
  `tier: feed`, none landmark. Their `confidence` drops one level (17 high to medium, 5 medium
  to low). They **stay counted**: `incident_count` is still 15,637, `retracted_count` is
  still 29, and the ID set is the same 15,666. Each of the 22 changes `status`,
  `status_reason`, `confidence`, `updated` and `last_seen`, and nothing else. The schema now also
  enforces two pairings: `retracted` goes only with `cve-rejected`, and `disputed` goes only
  with `cve-disputed` and never with `confidence: high`. `status_reason.as_of` is described
  as the date of the last re-check (D62), for both codes.
- **AIRI Navigator review date: 2027-01-07** (user ruling D57, option A). The registry's lapsed
  D8 hold (until 2026-08-28) is replaced by a D57 hold until 2027-01-07. Its note records the
  D8 lapse. Every `stale` source in `data/source_freshness.json` must now carry a dated
  `hold`. The 1,382 marked rows gain `source_freshness.review_by: 2027-01-07`, which is derived
  from the registry. This adds no `updated` bump, because the marker is not a content field.
  There is no separate `review_by` field in the registry; see
  `docs/audits/ws3-v2130-review-by-design-2026-10-09.md`. Tagging the date in the STIX, MISP
  and HF exports is a separate change.
- Field-level delta: `docs/audits/cve-sweep/v2130-schema-delta-2026-10-09.md` and `.json`.
  It covers 1,404 entries and 1,492 fields, with 0 defects.

### Behaviour changes - `load_deprecations()` returns a different shape for three keys (user ruling D72)

- **If you read `load_deprecations()` directly, three values change shape** compared with
  v2.12.0. The return type is still `dict[str, str | list[str]]`, but code that branches on
  `isinstance(value, list)` takes a different branch for these keys:
  - `INC-00311`: a list of 12 IDs -> the string `"INC-14726"`.
  - `INC-01897`: a list of 8 IDs -> the string `"INC-14612"`.
  - `INC-00497`: the string `"INC-00311"` -> a list of the same 12 IDs (`INC-14660` ...
    `INC-14907`) it used to reach through `INC-00311`.

  Two more values change but keep their shape (string -> string, item 4): `INC-03128`
  `"INC-00754"` -> `"INC-14909"` and `INC-08185` `"INC-08139"` -> `"INC-14742"`. No other key
  of the mapping changes (293 keys in both, of which 7 lists now and 8 in v2.12.0).
  **Use `resolve_id_status()`** rather than indexing the mapping; it names the reason for
  every ID. Re-derive: run `load_deprecations()` from the v2.12.0 tag's package
  (`src/genai_incidents` plus that tag's `data/id_deprecations.json` and
  `data/incidents.min.json`) and from this tree's, and diff the two mappings.
  The `resolve_id()` and `resolve_id_group()` answers that change are listed in the two
  entries below.

### Changed - three split IDs narrowed to their identified incidents; "never reused" claim corrected (agent-suggested, draft)

- **`resolve_id("INC-00311")` now returns `INC-14726` and `resolve_id("INC-01897")` returns
  `INC-14612`** instead of `None` (user ruling D69). `resolve_id_group()` returns one ID for
  each instead of 12 and 8. Each is the only live entry carrying the title the published row
  had in every release, cross-checked on date, description and headline source.
  `INC-00554` gets release-scoped records: `resolve_id_status("INC-00554", release=...)` gives
  `INC-14756` (v2.0.0-v2.7.0), `INC-14742` (v2.8.0) or `INC-14609` (v2.9.0-v2.10.0).
  Its `resolve_id()` stays `None` and `resolve_id_group()` stays the 100 IDs.
  `INC-00754` stays a group. This updates the entry below: of its four split retirements,
  only `INC-00754` still reports `group`.
- **7 deprecation records appended**, none edited (the 1,077 existing records are a byte
  prefix of the new file). The records include an unscoped restatement for `INC-00497`, which
  used to reach its 12 successors through `INC-00311`. Without it, `INC-00497` would have
  moved to `INC-14726`, an incident it never named. No other `resolve_id()` or
  `resolve_id_group()` answer changed, over a sweep of 16,731 IDs against `main`'s own
  package. The raw `load_deprecations()` mapping changed for `INC-00311`, `INC-01897` and
  `INC-00497`. Input: `docs/audits/ID-group-ids-appends-2026-10-10.json`, a new dated file
  read by the build after the 2026-10-09 one. Step 8a's D28 check now expands approved
  targets through `content_into_map()`, so a `successor-identified` record is not read as
  where a split's content went. `data/incidents.json` and every other data file are
  byte-identical.
- **Corrected: incident IDs are not "never reused"** (user ruling D70). Across release tags
  v2.0.0-v2.12.0, 591 IDs carried more than one title, some of them a different incident
  (e.g. `INC-00004`). The claim was corrected in place in `docs/DATA_DICTIONARY.md` and
  `README.md`. `docs/ID_POLICY.md` §4 rule 1 gets a dated compliance note, and
  `CORRECTIONS.md` gets a row. An audit to classify the 591 is queued:
  `docs/audits/ID-reuse-audit-spec-2026-10-10.md`. See `docs/ID_POLICY.md` §8.6.

### Added - `resolve_id_status()`: no published ID answers with silence (agent-suggested, draft)

- **17 published IDs answered with silence, not the 8 the v2.11.0 notes named.** The other
  nine were published in v2.0.0, dropped in v2.1.0 and never recorded (`INC-00522`,
  `INC-00609`, `INC-00951`, `INC-00952`, `INC-00955`, `INC-00956`, `INC-00957`, `INC-01355`,
  `INC-01660`; `docs/ID_POLICY.md` §1.4(a)). Re-derive:
  `python scripts/audit/silent_ids.py silent --ref 816b9271`.
- **New `genai_incidents.resolve_id_status(id, release=None)`** (user ruling D49). It returns a
  typed `IdStatus` whose `status` is one of `live`, `successor`, `group`, `release-dependent`,
  `pre-tombstone`, `withdrawn` or `unknown`, and which carries the successor, the full
  successor set and, where it applies, a per-release map. `resolve_id()` keeps its signature
  `str | None`. This closes the "never to silence" deviation the v2.11.0 notes disclosed
  (`docs/ID_POLICY.md` §8).
- **17 deprecation records appended**, and no existing record changed (byte-prefix checked).
  `INC-03128` -> `INC-14909` and `INC-08185` -> `INC-14742` (`successor-identified`), so
  **`resolve_id()` now returns these two instead of `None`**, and `resolve_id_group()` returns
  one ID for them instead of 11 and 100. No other `resolve_id()` or `resolve_id_group()`
  answer changed for any of the 1,065 distinct `from` IDs in `data/id_deprecations.json` after
  this change (golden comparison against `main`'s own package), nor across the 16,731 IDs that
  were live in any release tag, are live now, or appear as a `from`. `INC-00497` and `INC-08139` gain
  `release-scoped` records carrying the new `valid_for_releases` field, which give their
  successor per cited release (for example, `INC-00497` cited from v2.1.0 -> `INC-14789`, cited
  from v2.5.0 -> `INC-14907`). Each is followed by an unscoped restatement, so "last record
  wins" readers get the same answer as before. The nine IDs get `into: null` records with
  reason `unrecorded-drop-v2.1.0`. The four split retirements (`INC-00311`, `INC-00554`,
  `INC-00754`, `INC-01897`) have no data change and report `group`.
- **`data/id_deprecations.json` now has a schema** (`schema/id_deprecations.schema.json`),
  which `validate.py` enforces together with the cross-record rules for release-scoped records.
  `data/incidents.json` and every other data file are byte-identical. Delta:
  `docs/audits/ID-silent-ids-delta-2026-10-09.json`.

## [2.12.0] — 2026-10-04

> **These notes were gated before the cut** and the release was cut on
> 2026-10-04. Full disclosure, the consumer-impact section on the changed
> meaning of `incident_count`, and the re-derivation recipe for every figure:
> [`docs/releases/v2.12.0.md`](docs/releases/v2.12.0.md). Minor release: the new
> schema fields are optional and additive.

### Added - wave 1-2 sources: +2,305 machine-ingested entries (D40, D43)

- **2,305 new entries, `INC-14911` to `INC-17215`** (contiguous append; none
  removed; no existing entry changed by the ingest). All are
  `quality_tier: auto`, `tier: feed`, `confidence` derived per entry (2,070 medium, 131 low, 104 high): 2,250
  `vulnerability-disclosure` and 55 `research`, all in the `security` corpus.
  `incident_count` (stands) 13,361 -> 15,637 together with the retraction
  below; the landmark count (1,915) is unchanged.
- **Sources:** AVID (`avidml/avid-db`, MIT; repo tarball, not the website),
  cvelistV5 (CVE Program, CVE-TOU; including the huntr CNA slice, as CVE
  records only), and arXiv cs.CR metadata via OAI-PMH (CC0; deterministic
  selection only, no human-approved list, D43; the abstract is discarded and
  the description is original prose). New ingests `scripts/ingest_avid.py`,
  `scripts/ingest_cvelistv5.py`, `scripts/ingest_arxiv_oaipmh.py` and shared
  filter `scripts/ai_relevance.py` write `ingest/wave12_*.json`.
- **Not new-source coverage:** 1,374 of the 2,250 new vulnerability entries
  are dated after 2026-06 and mostly fill the corpus's stalled NVD refresh;
  876 are dated 2026-06 or earlier (857 in 2024-01 to 2026-06, 19 earlier; the ingest window is by publication date). Existing entries are **not**
  enriched by these sources (498 + 2,139 CVE-already-in-corpus rows and 72
  would-fold rows are skipped, crosswalk kept in the provenance files).
- **410 emitted rows (352 cvelistV5, 58 AVID; 79 of them huntr) are suppressed
  at merge** because their CVE ids are on the issue-#88 out-of-scope key list
  (`data/issue88_remediation.json`); they never reach the corpus.
- **EUVD (ENISA) is not ingested**: licence unresolved, outreach drafted and
  not sent.
- Delta: `docs/audits/wave12-ingest-delta-2026-10-03.md`; integration delta
  `docs/audits/v2.12.0-integration-delta-2026-10-04.md` (0 unintended).

### Changed - licensing and ingest conduct

- `docs/SOURCE_LICENSES.md`: new rows 2.5, 6.1 (AVID), 6.2 (cvelistV5/huntr),
  6.3 (arXiv OAI-PMH), 6.4 (EUVD, not ingested). CVE Terms of Use and AVID MIT
  notices added to `NOTICE-DATA` and `.reuse/dep5`.
- **Row 2.4 (OSV.dev) corrected in place:** the claim that every OSV database
  reachable by the script is CC-BY 4.0 was false; OpenSSF `MAL-` records
  (Apache-2.0) are now excluded from the OSV path.
- `ingest/common.py`: redirect targets are now robots-checked and
  rate-limited (previously only the first host was); new `fetch_to_file` for
  large streamed downloads. The refresh workflows gain a rejection-snapshot
  step.

### Known limitations (v2.12.0)

- The OECD/AIID weekly refresh remains frozen (D25(a), kept by D42).
- The AIRI Navigator ingest has been dead since 2026-05-31 (board note N8).
- The CVE/GHSA feed precision audit is open (board note N9).

### Changed - 29 entries retracted because their CVEs are REJECTED (WS4-T2, board note N1)

- **29 entries now carry `status: retracted`** and 6 more carry a
  `rejected_cve_ids` flag. A full sweep of the 6,998 CVE ids in the corpus
  **before wave 1-2** against the CVE record found 37 REJECTED (all 37 also `Rejected` in NVD);
  the evaluation's 18 were the huntr slice of them. Nothing was deleted and
  every `INC-*` ID still resolves. The 2,150 cvelistV5-sourced CVEs on the new entries were PUBLISHED at ingest (that ingest drops every non-PUBLISHED record), and the 21 CVEs that reach new entries only through AVID have no recorded rejection state yet; the next refresh checks never-checked ids first.
- **`incident_count` now counts incidents that stand** (D44): measured alone
  against 13,361 entries it was 13,332 (-29); integrated with the wave 1-2
  ingest above it is **15,637**. Retracted entries stay in `incidents` (file
  length is 15,666) and are counted in the new `retracted_count` (29;
  `incident_count + retracted_count == len(incidents)`). `load_incidents()`
  and the slim JSON return the retracted rows too. They are omitted
  from the INCIDENTS.md tables and charts, the site, and the
  STIX/MISP/TAXII/Hugging Face feeds; their year-shard cards stay, bannered.
  **Consumers asserting `len(incidents) == incident_count` must change.**
- New optional fields `status`, `status_reason`, `rejected_cve_ids` (absence
  of `status` means the entry stands). New ingest
  `scripts/ingest_cve_rejections.py` -> `ingest/cve_rejections.json`; the
  merge applies the rule offline. 4 of the 29 were rejected as duplicates of
  another CVE; see the delta. STIX/MISP/TAXII no longer emit rejected CVEs as
  vulnerabilities (`x_rejected_cve_ids` added). Delta:
  `docs/audits/rejected-cve-reconcile-delta-2026-10-03.md`.

### Changed — STIX/TAXII OWASP LLM `source_name` relabel (live since 2026-10-01, after the v2.11.0 cut)

- **Every OWASP LLM `external_reference` in the STIX bundle
  (`data/incidents.stix.json`) and the TAXII collection `05bbe2e9…` now has
  `source_name: "owasp-llm-top10-2026"`; it was
  `"owasp-llm-top10-2025"`.** 17,750 references changed, equal to the sum of
  `len(owasp_llm)` over the corpus. Commit `7dc80602`, merged 2026-10-01
  after the v2.11.0 cut (board ruling D32), so it is **not** in the v2.11.0
  release notes; it is live on Pages now.
- **Why:** the `owasp_llm` codes have been the 2026 edition since v2.10.0
  (migration applied 2026-08-17), so the 2025 label was wrong. Under the
  2025 edition `LLM03` reads as *Supply Chain*; in this data it means
  *Excessive Agency*. The edition is now derived from the crosswalk
  (`mappings/owasp_llm_2025_to_2026.json`, `to_version`), so a future
  migration cannot leave the label stale.
- **Consumers keying on the old string must change.** Replace
  `owasp-llm-top10-2025` with `owasp-llm-top10-2026` in your queries, or
  match both strings during the transition.
- **Re-import the STIX bundle.** The relabel changed object content
  (**11,753 `x-genai-incident` objects** carrying the 17,750 references, as measured on the v2.11.0 corpus; the v2.12.0 bundle carries 21,017 on 14,004 objects)
  without changing `modified`; SDO `id` and `modified` are unchanged
  (`modified` derives from entry dates). Consumers that treat an unchanged
  (`id`, `modified`) as an already-seen object version, as STIX 2.1
  versioning permits, **may not** pick up the corrected label from a normal
  re-sync. Prefer **delete-then-import** of the affected objects, or import
  the bundle into a clean instance.
- **Did not change:** SDO `id` and `modified`, the object count (54,485),
  the MISP feed, PyPI, the Hugging Face dataset, and every **committed**
  `data/*.json` file (the corpus). Only the STIX bundle and the TAXII
  `objects.json` changed. `docs/data/SHA256SUMS` does not cover the STIX
  bundle.

## [2.11.0] — 2026-10-01

> **These notes were gated before the cut** (board ruling D30, 2026-09-20)
> and the release was cut on 2026-10-01. Version strings read `2.10.0`
> across the repo before the cut; the data and code below were already on
> `main` from 2026-09-18. Full disclosure, the
> consumer-impact section, and the re-derivation recipe for every figure:
> [`docs/releases/v2.11.0.md`](docs/releases/v2.11.0.md).

### Added
- **`tier` now ships in every distributed variant** of the corpus, not only
  the full `data/incidents.json`: `data/incidents.min.json` (and the site
  and PyPI copies of it), the Hugging Face export, the STIX bundle
  (as `x_tier`), and the MISP feed. Previously the README-cited landmark
  count could not be reproduced from any distributed artifact except the
  full file. A known gap remains, deliberately deferred: the site's CSV
  export still lacks a `tier` column.
- **A build-time authorization guard** aborts before writing whenever a
  previously-single published ID would newly resolve to more than one row,
  unless the write is authorized by a list carrying the D28 approval
  marker, closed against tamper-plus-recompute by pinning the expected
  hash in code. Covered by 13 dedicated tests in
  `tests/test_merge_and_dedupe.py` (9 exercising the authorization check
  directly, 4 covering the retirement/resplit-correction paths it gates).
  File presence alone authorizes nothing.

### Fixed — the 47-split remediation (D28, 2026-09-18)
- **Fixed a query-string URL over-merge in `normalize_url()`** that had been
  silently collapsing unrelated incidents together under a single shared
  published ID whenever their source URLs differed only by query string.
  Concretely: `INC-00311`'s military-targeting incident had absorbed an
  unrelated Greek tax-authority AI story, and `INC-00754`'s ChatGPT case had
  absorbed an unrelated Jason Momoa deepfake-scam story.
- **Executed the previously-deferred unmerge the fix enables**, authorized
  by the user as D28 after review of per-split evidence
  (`docs/audits/WS4-T19-authorized-splits-2026-09-18.json`, 55 entries):
  - **13,060 → 13,361 entries (+301)** — 306 new IDs, 5 removed from the
    live set.
  - **43 published IDs keep their identity** (`keep_id` splits).
  - **D28 authorized and executed 4 permanent retirements** —
    `INC-00311`, `INC-00554`, `INC-00754`, `INC-01897` — because the row
    that had been mechanically inheriting the old ID was not its real
    successor.
  - **A 5th ID, `INC-07738`, also stops resolving to itself in this
    release**, via a separate, ordinary `reason: "merged"` tombstone into
    `INC-14757` — pre-existing dedupe behaviour, not part of the D28
    authorization, named here because it is just as real a
    stop-resolving-to-itself event for a consumer citing that ID.
  - **8 existing inbound redirects corrected** so they resolve to the
    D28-authorized successor set (4 needed new `id_deprecations.json`
    records; 4 already chain-resolved correctly once the 4 retirements
    above were in place).
  - **Every retired ID still resolves** through
    [`data/id_deprecations.json`](data/id_deprecations.json)
    (1,051 → 1,060 records, **+9**, append-only under invariant 9). No citation of any ID that carries a tombstone breaks; the nine IDs
    that predate the tombstone machinery (`INC-00522`, `INC-00609`,
    `INC-00951`, `INC-00952`, `INC-00955`, `INC-00956`, `INC-00957`,
    `INC-01355`, `INC-01660`) are a known, documented exception recorded
    in `docs/ID_POLICY.md` section 1.4(a), unchanged by this release. **Two
    counts over that file now diverge for the first time**: 1,060
    records but only **1,056 distinct `from` IDs** — `INC-07771`,
    `INC-08109`, `INC-08133`, `INC-08146` each carry an original
    `merged` tombstone (2026-06-28) plus the `resplit` record (2026-09-18)
    that corrects it; neither is deleted, per invariant 9. Reason
    breakdown across all 1,060: `out-of-scope` 704, `merged` 289,
    `orphaned-ingest-source-retired` 59, `split` 4, `resplit` 4.
  - **`landmark_count` 1,905 → 1,915 (+10)**, entirely a consequence of the
    split, not a re-classification: **−2** retired landmark rows, **+12**
    new landmark rows among the 306 new IDs, **0** existing rows flipped
    tier in either direction.
  - **`generated` moves to 2026-09-18**; the weekly refresh is unblocked for
    the first time since 2026-07-27, when a since-fixed CI persistence bug
    and then the D25(a) freeze had kept it dead or blocked.
- Full field-level delta:
  [`docs/audits/WS4-T21-delivered-delta-2026-09-18.md`](docs/audits/WS4-T21-delivered-delta-2026-09-18.md).

### Consumer impact
Anyone holding v2.10.0 or earlier has a corpus where `INC-00311`,
`INC-00554`, `INC-00754`, and `INC-01897` point at content that is not
theirs, and where `INC-07738` (a separate, ordinary merge, not part of the
D28 remediation) has also stopped resolving to itself. Anyone joining on
incident IDs across versions must re-resolve through
`data/id_deprecations.json`.

**Twelve IDs whose `resolve_id()` answer changes in this release** (re-derived
by sweeping the v2.10.0 tag's own package against this tree). Under v2.10.0
all twelve resolved to a single ID, and **four of those answers were wrong**.
- **Four were wrong under v2.10.0 and are corrected in this release (D31;
  `resolve_id()` now follows a one-element successor list):** `INC-07771`
  (was `INC-01271`) -> `INC-14814`, `INC-08109` (was `INC-01412`) ->
  `INC-14847`, `INC-08133` (was `INC-07736`) -> `INC-14850`, `INC-08146`
  (was `INC-00554`) -> `INC-14853`. They never returned `None` in a published
  package. `INC-01271`, `INC-01412` and `INC-07736` are still live rows about
  unrelated incidents; `INC-00554` is one of the retirements. **If you cached
  `resolve_id()` output from v2.10.0 or earlier for these four, re-resolve.**
- **Eight return `None`, for three different reasons. In every case the
  content still exists; what `None` means differs:**
  - **Four retirements - ambiguity:** `INC-00311` (12 successors),
    `INC-00554` (100), `INC-00754` (11), `INC-01897` (8). The over-merged row
    was split into real groups; no single successor exists.
  - **Two with an identified successor this release does not write as a
    record - a known answer the package does not yet give:** `INC-03128` ->
    **`INC-14909`** (Momoa deepfake), `INC-08185` -> **`INC-14742`** (Wolf
    Robots), identified by source IDs and reference URLs. v2.11.0 does not
    resolve them to it (D28's authorized fan-out ships as authorized);
    narrowing the records is a follow-up.
  - **Two whose meaning changed between releases - depends on the release
    cited; resolve by the release you cited:** `INC-00497` was the Saint
    Paisios scam in v2.0.0-v2.1.0 (-> `INC-14789`) and the Greek tax AI story
    in v2.2.0-v2.8.0 (-> `INC-14907`); `INC-08139` was the South Korea robotic
    endoscope project in v2.2.0-v2.5.0 (-> `INC-14852`) and Wolf Robots in
    v2.6.0-v2.7.0 (-> `INC-14742`).
- Two ways to act: (1) read `data/id_deprecations.json` directly - `into`
  is the full successor array, last record per `from` wins; (2) upgrade and
  call the new `resolve_id_group()`, which does not exist in the v2.10.0
  package.
- These eight remain an **open, disclosed deviation** from
  `docs/ID_POLICY.md` section 3 ("never to silence"), owned by the
  ID-policy workstream; this release does not resolve it.

**`load_deprecations()` return type change (D34).** It returned
`dict[str, str]` through v2.10.0; its values are now `str | list[str]`. **8 of
its 293 values are lists** (the four corrected IDs and the four retirements);
v2.11.0 is the first release with any list value. **v2.10.0's own
`resolve_id()`, run on v2.11.0 data, raises `TypeError: unhashable type:
'list'`** for each of the twelve IDs above. Upgrade the package and the data
together. A stable always-list accessor is a follow-up.

## [2.10.0] — 2026-09-18

### Changed (breaking for consumers of `owasp_llm`)
- **Migrated every `owasp_llm` code from the OWASP Top 10 for LLM Applications
  2025 edition to the 2026 edition** (published 2026-08-03). The 2026 revision
  is a renumbering plus one rename — no entry added, none removed — so the
  mapping is a bijection over `LLM01`–`LLM10`. All **17,498** code assignments
  across **11,556** entries were rewritten. Full delta, verification and scope
  limits: [`docs/audits/owasp-llm-2026-migration-delta-2026-08-17.md`](docs/audits/owasp-llm-2026-migration-delta-2026-08-17.md).
- **This is a silent breaking change for anyone matching on code strings.** The
  code space is identical before and after, so `LLM03` remains valid but now
  means *Excessive Agency* instead of *Supply Chain*. Data published up to and
  including **v2.9.0** (and its Zenodo DOIs) carries 2025 codes. Notable moves:
  Excessive Agency `LLM06`→`LLM03`, Supply Chain `LLM03`→`LLM04`, Improper
  Output Handling `LLM05`→`LLM10`, Unbounded Consumption `LLM10`→`LLM06`,
  Misinformation `LLM09`→`LLM07`.
- **`LLM07` System Prompt Leakage → `LLM08` Hidden Context Exposure**, renamed
  and widened by OWASP to all non-user-facing context assembled into the model's
  context window, not just the system prompt.
- Codes were **renumbered, not re-classified**. Entries that would newly qualify
  under a 2026 entry's widened scope were not added; that is annotation work
  (WS2) and is not claimed as done.

### Added
- `mappings/owasp_llm_top10_2026.json` — the 2026 catalog, sourced from the
  official text at
  <https://github.com/GenAI-Security-Project/GenAI-LLM-Top10/tree/main/2026/final>.
- `mappings/owasp_llm_2025_to_2026.json` — machine-readable crosswalk with
  per-entry rank moves and scope changes; the single source of truth for the
  migration.
- `scripts/migrate_owasp_llm_2026.py` — the deterministic migration, with a
  full field-level delta report and two independent double-apply guards (a
  permutation applied twice is silently wrong and passes schema validation).
- `mappings/owasp_llm_top10_2025.json` is retained and marked superseded:
  releases at or before v2.9.0 cannot be read correctly without it.

### Fixed
- **Sanitized one description.** `INC-11516` (`CVE-2023-36464`) quoted a GitHub
  attachment link from its upstream CVE text; that link was an S3 pre-signed URL
  whose `X-Amz-Credential` parameter is an AWS access key **ID** (a public
  identifier, not a secret), bound to a signature that expired five minutes after
  2023-06-27. `scripts/strip_presigned_urls.py` removes `X-Amz-*` parameters from
  URLs in the ingest snapshot, preserving the object path, any other query
  parameter, and prose mentions of `X-Amz-*` HTTP header names elsewhere. One
  entry, three fields (`description`, `updated`, `last_seen`); no row added or
  removed. Secret scanners match the `AKIA` pattern regardless of whether a
  secret is present, which blocked this release from being pushed.
- Retain-on-drop rows (entries carried verbatim out of the previous
  `data/incidents.json` after every source drops them) are a build **input**, not
  just an output. An inputs-only migration missed 9 of them — visible only as a
  distribution shift, since the totals still matched. Recorded in the audit above
  so future taxonomy migrations include that third input.

## [2.9.0] — 2026-07-31

Licensing and provenance release (Phase 1, "Honest"). Draft release notes
with the full field-level delta, a consumer-impact section listing every
tombstoned ID, and the re-derivation recipe for every figure below:
[`docs/releases/v2.9.0.md`](docs/releases/v2.9.0.md). **Cut 2026-07-31** as `v2.9.0`; the maintainer sent the final outreach
thread the same day, closing WS0-T4's outreach obligation at 4 of 4. Composition since the last cut release
(`v2.8.0`, 12,986 entries): **12,986 → 13,060 (+74 net** — 135 added by
routine refresh, 61 removed: 59 tombstoned by the orphaned-ingest-file
retirement below, `into: null`; 2 by ordinary cross-entity merge, `into:` a
surviving ID. Never silently deleted — `data/id_deprecations.json`).

### Added (licensing — row-level marking and attribution)
- **`content_license` row-level marker**, CC BY-SA 4.0, now carried by all
  **1,517** AIAAIC-derived rows (100% of AIAAIC-sourced rows in the
  corpus), mirrored into the STIX export as `x_content_license`
  (`docs/audits/WS0-E13-database-right-2026-07-18.md`, D11).
- **Per-entry OECD AIM attribution reference**, landed on **all 3,829 of
  3,829** OECD-AIM-sourced rows (plus 368 further rows that absorbed OECD
  content into a merged AIID entry) — `OECD (<year>), AI Incidents and
  Hazards Monitor, <page-url> (accessed on <first-ingest date>)`
  (`scripts/merge_and_dedupe.py::_apply_oecd_attribution`,
  `docs/audits/E21-5.3-oecd-attribution-2026-07-30.md`). Lands at
  `references[0]` — and so becomes the "Cite this incident" line — on
  3,667 of those rows; the one exception (`INC-00437`) correctly renders
  its AIID citation instead per existing render precedence.
- **`source_freshness` row-level marker** on **1,380** rows derived from a
  source whose feed went stale on 2026-05-31 (`status`, `as_of`,
  `sources`), plus a published, reconciled-against-a-named-copy
  `data/source_freshness.json` registry that `validate.py` holds to its
  own claim (D8).

### Changed (licensing — E21 outcome (B))
- **OECD AI Incidents and Hazards Monitor (AIM) `description` field
  reduced from LLM-synthesized narrative to an originally-templated,
  structural-facts-only sentence** (`scripts/ingest_oecd_aim.py::normalize_body()`
  / `build_description()`). AIM's `summary`/`title` fields are LLM-generated
  (OpenAI o3-mini) from third-party news article text of uncertain,
  unresolved copyright status (docs/audits/E21-oecd-narrative-licence-2026-07-30.md
  §2.4/§3) — `summary`/`evidences` continue to feed taxonomy/severity/corpus
  classification as ephemeral, never-persisted signals, exactly as
  `ingest_aiid_snapshot.py` already does for AIID's excluded `reports.text`.
  Applied retroactively to all 4,160 already-committed rows in
  `ingest/oecd_aim_full_incidents.json` via a one-off local transform
  (`scripts/migrate_oecd_description_reduction.py`, no network/model calls,
  no re-fetch) — 3,667 shipped rows' `description` changed as a result. The
  other 162 OECD-AIM-sourced rows ship a different upstream source's
  `description`, having lost the entity-merge — disclosed, not a miss.
  **`title` is explicitly out of scope for this reduction and still ships
  the same LLM-generated text verbatim on 3,667 of the 3,829 rows** — same
  posture as AIAAIC's retained-headline question below, not resolved here.
- **AIAAIC-derived rows carry facts and a source pointer, not narrative
  prose** — system/technology/sector/jurisdiction/affected plus a link to
  the specific AIAAIC entry, disposing of the copyright share-alike
  question over AIAAIC's cell text (D2). The retained AIAAIC headline is a
  separate, still-open question (E15/D17), same posture as OECD `title`
  above.
- **AIID ingestion moved to AIID's own official weekly snapshot channel**,
  replacing the retired high-volume scraper
  (`scripts/ingest_aiid_snapshot.py`, D1,
  `docs/audits/WS0-T4-aiid-snapshot-swap-2026-07-18.md`). AIID's
  license-excluded `reports.text` is never opened.
- **AIID content-licensing question resolved: no row-level marker is
  required for the population that ships (0 of 1,466 AIID-identified
  rows carry one) — a decision, not a gap.** AIID's US-situated maker
  categorically excludes the only AIID text this dataset ships (`title`)
  from copyright, and fails both the UK and EEA database-right
  qualification tests (`docs/audits/E23-aiid-marking-ruling-2026-07-30.md`).
  A separate, **dormant, non-shipping** population (hand-curated AIID rows
  plus AIRI Navigator's own AIID-derived rows) is **not** cleared by this
  ruling and is kept out only by current merge order — now enforced by a
  regression test, `tests/test_e23_aiid_dead_letter_tripwire.py`, rather
  than relying on that order holding by convention.
- **`corpus` (security/ai-harm) now persisted at OECD ingest time** from a
  derived signal only (never the narrative text itself), closing a
  merge-time reclassification coupling that would otherwise have silently
  moved 77–150 rows `ai-harm`→`security` once the narrative was removed —
  the same defect class WS0-T3 already fixed once for AIAAIC (2026-07-18).
  Verified: 0 unintended `corpus` moves from the reduction itself.

### Removed (dead ingest source)
- **`ingest/oecd_aim_incidents.json` retired** — an 86-row hand-curated OECD
  file with no producing script and no code reference anywhere in the repo,
  orphaned since `edaefc92` (2026-05-13) yet still silently shipping rows
  into every build via `merge_and_dedupe.py`'s generic `ingest/*.json` glob.
  59 of its 86 rows were the corpus's *only* source for that incident and
  are now tombstoned (`data/id_deprecations.json`, `into: null`); the
  remaining 27 were already cross-covered by AIID/OECD-AIM and simply lost
  the orphan file's contributed `source_ids`/`tags`/framework mappings on
  rebuild (disclosed, justified — not part of the narrative reduction
  itself). One row's classification changed as a direct, verified
  consequence (`INC-08170`: `security` → `ai-harm`, a correction, not a
  regression — `docs/audits/E21-reduction-delta-2026-07-30.md` §6).

### Conduct
- **All HTTP(S) ingest fetches route through a single module**
  (`ingest/common.py`): identifying User-Agent, fail-closed robots.txt
  check, per-host rate limiting, with one enumerated, evidenced host
  exception (`ROBOTS_UNVERIFIABLE_ALLOWLIST`). Non-HTTP egress (`gh api
  graphql`, vendor CLIs) is registered with its conduct properties, not
  exempted from disclosure (`docs/INGESTION_CONDUCT.md`).

## [2.8.0] — 2026-07-13

Data-quality release. Net composition 12,770 → 12,986 (+241 from the weekly
source refresh, −25 from removing non-GenAI scope contamination); landmark
1,858 → 1,865.

### Removed (scope precision)
- **25 non-GenAI CVE-bridge buckets excluded** per INCLUSION.md — entries where
  a weak key (shared reference URL / templated title) had collapsed dozens to
  hundreds of *unrelated, non-GenAI* CVE advisories into one incident:
  `dexidp/dex` (708 CVEs, was landmark), Juju (93, was landmark), ~11 ×
  Magento/Adobe Commerce, KaiOS, Google Chrome, four Jenkins plugins, Liferay,
  Mattermost, MantisBT, jackson-dataformat-toml, Firefox. Decisions and
  per-bucket rationale in `data/issue88_remediation.json`; each removal carries
  an `out-of-scope` deprecation so citations still resolve. The excluded
  buckets' source keys are suppressed **before** dedupe (enumerated statically),
  so the removal is idempotent and cannot resurrect on rebuild. (#88, #95)

### Added (labels)
- **55 landmark-tier `reversibility_class` / `discovery_method` labels**
  populated across two evidence-gated curation batches, each label citing
  closing-action or discovery-channel evidence in `data/curation_overrides.json`.
  (#91, #92)

### Changed
- **Weekly source refresh** — AIRI Navigator, AIAAIC, OECD AI Incidents Monitor
  (+241 incidents net; routine dedupe deprecations recorded). (#93)

### Tooling
- **`scripts/audit_cve_bridge.py`** — reproducible precision audit of the
  grandfathered disjoint-CVE weak-key merges (#36), classifying each multi-CVE
  incident. It surfaced the scope-contamination removed above and characterises
  the remaining GenAI over-merges (a ~542-advisory recovery) as the v3.0 one-way
  split re-baseline tracked in #88. (#94)

## [2.7.0] — 2026-07-03

Data-quality and interoperability release. Incident composition is unchanged
from v2.6.0 (12,770 entries, 0 added / 0 removed) — the work is in
classification precision, threat-intel mapping freshness, and the first
populated landmark-tier label.

### Changed (interoperability)
- **MITRE ATLAS mapping refreshed to content v2026.06** (`mappings/mitre_atlas.json`;
  ATLAS froze the old `dist/ATLAS.yaml` at 5.6.0, so `scripts/ingest_external.py`
  now parses the pinned `dist/v6/ATLAS-2026.06.yaml`). Adds techniques
  `AML.T0113`, `AML.T0114`, `AML.T0091.001`; no renames or removals for existing
  IDs. (#86)

### Changed (classification precision)
- **844 `attack_vector: other` entries reclassified from unanimous CWE evidence**
  (`other` 4,589 → 3,745). A new `mappings/cwe_attack_vector.json` maps 35
  unambiguous CWE classes to 10 vectors, applied only when text classification
  left an entry at `other` **and** every mappable CWE on it agrees (unanimity
  rule — mixed signals stay `other`). A 50-entry random sample reviewed 50/50
  defensible. (#89)

### Added (first labels)
- **First `reversibility_class` label populated** — INC-03152 (the Replit
  agent production-database deletion) classified `external-reversible`, with
  closing-action evidence in the curation override. The boundary rubric
  (realized-outcome, "who had to act?") is now documented in `TAXONOMIES.md`.
  First community-contributed label (proposal #74). (#85)

### Fixed
- **Dedupe no longer over-merges distinct-CVE incidents** on a full CVE-feed
  refresh — weak keys (shared reference URL, templated title) can no longer
  bridge two entries with disjoint CVE sets, including transitive claims
  (the shape that collapsed six distinct MLflow CVEs into one). Historical
  merges are grandfathered so committed data is byte-stable. (#87, #36)

### Docs
- Datasheet/methods-paper truth-pass: incident count corrected, the two v2.6.0
  landmark labels and the VERIS crosswalk documented, TAXII/MISP distribution
  and `veris:*` machinetags surfaced; Hugging Face `size_categories` now
  derived from the record count. (#84)

## [2.6.0] — 2026-07-02

### Added (Schema — landmark-tier labels)
- **`reversibility_class`** — optional enum (`read-only` / `reversible` /
  `external-reversible` / `irreversible`) classifying the reversibility of the
  action that closed the incident. Landmark-tier only, evidence-gated via
  `data/curation_overrides.json`, enforced by a new validate.py integrity
  invariant. Community proposal #74 (lineage: OWASP AISVS C09-02). (#76)
- **`discovery_method`** — optional enum (`security-researcher`,
  `actor-disclosure`, `customer-report`, `media-report`, `law-enforcement`,
  `internal-monitoring`, `internal-report`, `vendor-monitoring`, `other`)
  recording how the incident was first surfaced; same landmark gate (the
  validate.py invariant now covers both label fields). Lineage: VERIS 1.4.1
  `discovery_method`, flattened and AI-adapted. (#81)

### Added (Integrations)
- **VERIS 1.4.1 crosswalk** — hand-curated `mappings/veris.json` (35
  attack_vectors → 48 enum entries, mechanically verified and adversarially
  reviewed against official VERIS definitions), emitted as `veris:*`
  machinetags in the MISP feed alongside `genai-incidents:*` /
  `mitre-atlas:*`. Opens the dataset to VERIS consumers (DBIR contributor
  pipeline, cyber insurers, FAIR-style risk quantification) with zero schema
  surface. (#79)

### Data
- 11,658 → **12,770 incidents**: weekly auto-refresh (#75), OpenClaw
  ingest-coverage fix (#77 — `openclaw` added to the NVD keyword list,
  AI-context tokens, npm ecosystem allowlist and strict malware gate after
  CVE-2026-44112 was missed on wording alone), and a CVE-enrichment run
  (#78: +788 incidents including 276 previously-invisible OpenClaw
  advisories and CVE-2026-44112 itself as INC-14014; +936 CVEs; all 42
  removals recorded as merge deprecations).

### Notes
- Both new fields are additive and optional — absence means **unassessed**,
  never a claim. No existing records were modified for the schema change.
- Hardcoded marketing lower bound updated "11,500+" → "12,500+" (canonical
  count remains `data/stats.json`).

## [2.5.0] — 2026-06-11

### Added (Coverage — linkage graph, #30)
- **`capec_ids`** on every CWE-bearing entry — MITRE CAPEC attack patterns
  derived from `cwe_ids` via an authoritative CWE→CAPEC map
  (`mappings/cwe_capec.json`, built by `scripts/build_cwe_capec.py` from MITRE's
  CAPEC corpus). The complete, uncapped union; ~4,433 entries.
- **`purl`** on every entry with a structured `affected` identifier — Package-URLs
  (`pkg:type/namespace/name`) for entity resolution of affected packages
  (`pip/foo`→`pkg:pypi/foo`, `maven/g:a`→`pkg:maven/g/a`, scoped npm `%40`-encoded);
  ~3,620 entries.

### Added (Adoption — integrations, #33)
- **Static TAXII 2.1 endpoint** at `docs/taxii2/` (discovery, API root,
  collections, objects + manifest envelopes) — a read-only mirror of the STIX
  collection, generated at Pages deploy. `make taxii`.
- **MISP feed** at `docs/misp/` (manifest + one Event per year + `hashes.csv`)
  with `genai-incidents:*` / `mitre-atlas:technique` attribute tags. Subscribe a
  MISP instance to the feed URL. `make misp`.

### Notes
- Schema gains `capec_ids` + `purl` (additive). Both fields are derived in the
  provenance pass, kept out of the content snapshot, and added to the full
  `data/incidents.json` only (the slim site payload is unchanged). Incident
  composition is identical to v2.4.0 (0 added / 0 removed).

## [2.4.0] — 2026-06-11

### Added (Trust foundation)
- **[INCLUSION.md](INCLUSION.md)** — explicit scope policy: every entry must
  satisfy AI-nexus + security/safety-relevance + evidence gates.
- **Provenance fields** on every entry: `confidence` (transparent
  high/medium/low rule), `source_count`, `source_status` (active/retained),
  `first_seen`/`last_seen`.
- **Corrections process** — `data_correction` / `scope_dispute` issue
  templates and a public [CORRECTIONS.md](CORRECTIONS.md) log.

### Changed (enforced quality)
- CI now enforces two cross-entry invariants on every build: every entry has
  a resolvable primary source, and no out-of-scope malicious-package entry
  may survive (the v2.3.1 scope-purge is now a hard gate).

## [2.3.1] — 2026-06-10

### Fixed
- **Data precision:** the v2.3.0 GHSA MALWARE pass matched generic npm
  malware on weak substrings (`ai` in `chai-mocks`, `prompt` in
  `sudo-prompt`, `nemo` in `nemo-reporter`) and a loose description-token
  fallback — ~71% of the 465 malicious-package entries were not AI-related.
  MALWARE advisories now require a **strong, segment-boundary** match
  against a curated AI package allowlist (no weak substrings, no
  description fallback); the noise entries are dropped.

### Security / docs
- Documented that `title`/`description`/`affected`/`impact`/`mitigations`
  are **untrusted verbatim free text** (may contain raw HTML/exploit
  payloads); consumers must escape before rendering (schema + DATASHEET).
- Light/dark theme now also applies to the year-shard and 404 pages.

## [2.3.0] — 2026-06-10

### Added

- **9,209 → 12,062 incidents.** Deeper GitHub Security Advisory ingest
  (paged back to the 2022 floor) plus a new **MALWARE-classification
  pass** that surfaced **465 malicious-package** advisories (AI-ecosystem
  typosquats / trojaned deps), and ~31 new NVD keywords + OSV packages
  for high-CVE-count AI products (Langflow, LiteLLM, LangGraph, NeMo,
  DeepSpeed, vLLM, llama.cpp, …).
- **CISA KEV enrichment**: `exploited_in_wild` + `kev_date_added` flag
  incidents whose CVEs are in the Known Exploited Vulnerabilities catalog
  (deterministic, from a committed snapshot refreshed by the workflows).
- New `exploited_in_wild` / `kev_date_added` schema fields. README now
  carries a live incident-count badge fed by `data/stats.json`.

### Security

- **Fixed a stored XSS** on the generated incident pages: advisory
  descriptions containing raw HTML (e.g. `<img src=x onerror=...>`)
  executed when rendered as Markdown. All incident free-text is now
  HTML-escaped and link schemes are restricted to http(s)/mailto; a CI
  guard fails the build if raw HTML reaches a shard.

### Changed

- **Site rebuilt to scale**: custom Jekyll build (the managed builder
  stopped finishing at 12k pages) and the per-incident standalone pages
  were retired in favour of self-anchored year shards + client-side
  detail. Added a **light/dark theme** toggle.
- CI hardened: cross-entry integrity invariants (no CVE/source held by
  two live entries; deprecations resolve) and UTC-stable date stamps.

## [2.2.0] — 2026-06-10

### Added

- **CVE enrichment**: `cwe_ids` populated on 2,411 and `cvss_vector` on
  2,094 of the 2,493 CVE-bearing incidents (previously 0). New
  manually-dispatched `CVE enrichment` workflow re-pulls NVD + GHSA +
  OSV on CI (supports the `NVD_API_KEY` secret).
- **+1,361 incidents** from the first working GHSA ingest — a Windows
  encoding bug (`text=True` decoding `gh api` output as cp1252) had
  silently yielded 0 advisories; now UTF-8. Plus the weekly refresh
  (+427) and 9 hand-curated crosswalk-watch CVEs. Total: 7,725 → 9,209.

### Fixed

- **Core dedupe tombstone bug**: stale index pointers could merge new
  content into already-absorbed (tombstoned) entries, silently dropping
  it. Dedupe now resolves every hit to the live absorber and reindexes
  until stable; recovered 24 previously-lost incidents (+39 CVEs,
  +210 source_ids). See
  `docs/superpowers/specs/2026-06-03-dedup-tombstone-bug.md`.
- **UTC date stamps**: `added`/`updated`/`generated` now derive from
  the UTC calendar (`utc_today()`), so local builds behind UTC can't
  drift against CI.
- Removed CNA-rejected `CVE-2026-35020`; removed the phantom MITRE
  ATLAS technique `AML.T0039`.

### CI

- Validate workflow runs a Python 3.12/3.13 matrix with least-privilege
  permissions; publish/PR actions pinned to release commit SHAs
  (`gh-action-pypi-publish` v1.14.0, `create-pull-request` v8.1.1);
  weekly refresh reports per-source ingest outcomes and aborts if all
  sources fail.

## [2.1.0] — 2026-06-03

### Added

- Hugging Face dataset publishing (`emmanuelgjr/genai-incidents`) with
  enriched dataset card; STIX 2.1 export; retain-on-drop (incidents are
  never silently lost when a source drops them); red-team benchmark
  catalogue; MITRE ATLAS tactic backfill; CWE/CVSS-vector capture in the
  CVE ingester; GitHub Pages site redesign ("amber threat console").

## [2.0.0] — 2026-05-16

### Breaking

- `INC-*` IDs are now **stable across rebuilds**. Previously they were
  reassigned on every merge based on year+title order; citing
  `INC-00139` was unsafe because tomorrow's `INC-00139` could refer to
  a different incident. New rule: once assigned, an ID never moves. If
  an entry is merged away, the old ID is recorded in
  `data/id_deprecations.json` pointing at the surviving entry.
- Schema field `version` in `data/incidents.json` bumped to `2.0.0`.

### Added

- New schema fields: `quality_tier` (`curated` / `reviewed` / `auto`),
  `corpus` (`security` / `ai-harm`), `cwe_ids`, `cvss_vector`,
  `aiid_id`, `disclosure_date`.
- `CITATION.cff` for academic citation; `.zenodo.json` for DOI minting
  on GitHub releases.
- New ingest sources: AIAAIC public spreadsheet (~1,500 net-new entries
  after dedupe), OECD AI Incidents Monitor full corpus (~2,900 net-new
  after dedupe + security filter), MIT FutureTech AI Risk Navigator
  (~400 net-new + authoritative AIID dates for 1,020 existing entries).
- `make ingest-all`, `make test` targets.
- `tests/` with 33 unit tests covering dedup, classifiers, renderer.
- `docs/incidents/<year>.md` shards so the top-level `INCIDENTS.md`
  stays under GitHub's render budget.

### Fixed

- **Dedupe correctness** — three independent bugs caused the same
  incident to live as multiple `INC-*` records: (a) the dedup indices
  weren't refreshed after a merge, so absorbed CVEs missed the target
  on subsequent passes; (b) when an absorbed key already mapped to a
  different entry, the two should have transitively merged but didn't;
  (c) `AIID-N-OECD` (from the legacy bridge file) and `AIID-N` (from
  the fresh AIID scrape and OECD AIM) referenced the same incident but
  never matched. All three fixed; **0 duplicate CVEs, source IDs, or
  reference URLs** across 7,714 entries.
- **AIID year-fallback bug** — pages without machine-readable dates
  were getting the *maximum* year mentioned in title/description, so
  references to "the 2027 election" produced incidents dated 2027.
  Now: minimum plausible year, capped at the current year. 1,020
  AIID entries got authoritative dates via the AIRI bridge.
- **Deterministic builds** — `updated`/`generated` no longer stamped
  with `today` on every run; CI drift checks now stable.
- **Severity normalisation** — NVD's literal string `"None"` no longer
  fails schema validation.
- **CVE title cleanup** — generic NVD descriptions like _"A flaw has
  been found in MLflow…"_ and _"Gradio is an open-source Python
  package…"_ are rewritten to _"\<Product\> — \<Vector\> (CVE-…)"_.

### Changed

- `INCIDENTS.md` restructured: single unified table, newest-first.
  Per-incident detail blocks moved to year shards.
- README documents the full toolchain, sources, and reproducibility
  contract.

## [1.0.0] — 2026-05-13

Initial public release. ~3,200 incidents covering 2015–2026, mapped
across OWASP LLM Top 10 (2025), OWASP Agentic Top 10, NIST AI RMF, and
MITRE ATLAS.
