# D198: evaluation of swarmproof/agent-postmortems as a candidate upstream source (issue #148)

**RECORD, dated 2026-12-20.** · **Author:** WS0 license-auditor · **Status:** DATED
RECORD, **do-not-regenerate** (supersede with a dated update; do not rewrite).
Evaluation only: no ingest code written, no `data/*.json` or `ingest/*.json`
touched, nothing posted. The SOURCE_LICENSES row in section 7 is a DRAFT held
here; per invariant 10 it lands in `docs/SOURCE_LICENSES.md` in the same PR as
any ingest. All times UTC. Worktree read: `C:/repos/gi-wt-d198` (I have no shell
and did not verify its HEAD; `data/stats.json` there reads `incident_count`
16,033, `version` 2.14.0+main, `generated` 2026-12-20).

## 0. VERDICT / RECOMMENDATION (first)

**Recommend: facts + link only, hazards admitted where INCLUSION.md section 1
passes, upstream mappings and free-text prose held out, attach-before-add dedupe,
and our own pipeline-engineer writes the adapter. The user rules.** Not "decline":
this is a real, public, CC-BY-4.0-stated, primary-sourced ledger with explicit
`incident_type`, and a substantial part of it (see section 5) is not in our corpus.
Not "ingest in full": the free-text fields are of unmeasured provenance (the
maintainer's own pipeline lets a coding agent draft records), the OWASP codes in
its mappings are the 2025 edition while our field is the 2026 edition, and the
operator is a five-month-old single-maintainer project whose ID-stability
guarantee is a policy statement with no measured history.

One paragraph each:

1. **Provenance: primary curator, not an aggregator of the trackers we hold, but
   it cross-references them.** Operator is the `swarmproof` GitHub organization
   (created 2026-01-04; sole public member `MarouaBoud`); the repo was created
   2026-07-13. `MarouaBoud` made 552 of 595 listed contributions (93%), a bot 41,
   two other users 1 each, and is the author of issue #148: **the proposer is the
   maintainer, i.e. a self-proposal.** Records are curated from vendor posts, press,
   advisories and research write-ups. It cites AIID on 8 records and OECD AIM on 2
   (`external_ids`); it does not ingest AIID/AIAAIC/OECD text. I found no sign it
   derives from genai_incidents (section 1; absence finding, routed to the
   reviewer).
2. **Licence signal is positive and consistent, with one structural wrinkle.**
   README, ADR-0009 and `LICENSE-DATA` all say the data (`incidents/`, `export/`) is
   CC-BY-4.0; `LICENSE-DATA` is the CC BY 4.0 legal code, **with no licensor named
   in it**. The GitHub API `license` field for the repo says only Apache-2.0
   (a repo-level detector result), so anything that reads the API field alone will
   mis-state the data licence. CC BY 4.0 inbound is compatible with our CC BY-SA
   4.0 outbound under the project's recorded position
   (`docs/SOURCE_LICENSES.md` header), with attribution travelling.
3. **Overlap is large for CVE-backed and AIID-linked records, and about half of a
   30-record sample matches something we hold.** Exhaustive ID-level floor: 31 of
   181 records (17%) share a CVE (22 of the 39 CVE-bearing records I could read) or
   an AIID/OECD id (8 of 8 AIID ids, 1 of 2 OECD ids) with a corpus row. Systematic
   sample of 30 (not random, see section 5): 13 same-event (43%, Wilson 95% CI
   27% to 61%), 2 parent-report-level, 15 no match found (50%, CI 33% to 67%).
   Novelty is an upper bound (absence-based matching).
4. **Scope: hazards are in scope; a few records are not.** INCLUSION.md section 1
   admits "disclosed vulnerability, or documented attack technique", so
   `incident_type: hazard` records pass gate 2 when they are PoCs/disclosures of an
   AI system. *[Correction 2026-12-20, gate-d198 bounce #1: "22 of the 39" in point 3 is 22 of 40, and the mapping facts here are wrong; see sections 3 and 4 corrections and the Update section.]* Candidate gate-2 failures to adjudicate (observed mappings none/none,
   non-security): `2025-klarna-ai-cs-reversal`, `2025-sakana-ai-cuda-reward-hacking`.
5. **Do not let upstream labels move our fields.** `schema/framework-mappings.yaml`
   states the OWASP LLM Top 10 **2025** edition; our `owasp_llm` is the **2026**
   renumbering (`docs/DATA_DICTIONARY.md` line 45). Importing their codes is the
   same shape as the 9-stale-rows migration defect (agreement 6(d)).

**Escalations for the user (not decided here):** (a) whether to ingest at all and at
which of the four options in section 8; (b) accept the proposer's adapter PR or
not (recommendation: no, build in-house); (c) whether to send the reply in the
companion draft (`D198-swarmproof-reply-draft-2026-12-20.md`); (d) the open
questions the reply asks (attribution target, prose provenance, pin target).

## Premises in the brief that do not hold, or needed correcting

- **"our CC-BY relicense" is stale.** The data grant has been **CC BY-SA 4.0**
  since D191 (2026-12-14): `README.md` line 17 badge, `LICENSE-DATA` first line
  "Attribution-ShareAlike 4.0 International", `NOTICE-DATA` lines 13-34. Releases
  up to v2.14.0 stay CC BY 4.0. I evaluated compatibility against BY-SA, and note
  BY for the old releases.
- **The field is `incident_type: incident | hazard`**, not "realized".
- **Counts are internally inconsistent upstream:** README and the feed's `count`
  say 181 (102/79); `docs/DATASHEET.md` upstream says snapshot 2026-11-12, release
  2026.11.2, **180 records (101/79)**. The newest tag is **2026.11.3**
  (2026-11-30), so the datasheet is one release behind.
- **The feed on `main` is not byte-identical to the latest release asset**
  (1,527,410 B on main via the contents API vs 1,527,570 B for the 2026.11.3
  `incidents.json` asset). I measured main; see D159 defect (1) handling in
  section 2.
- The proposer's other claims check out as far as I could measure (section 3).

## Method and limits (read before trusting any figure)

- **Every fetch was WebFetch** (markdown-converting, small-model-summarising,
  truncating at 100,000 characters per window; responses cached up to 15 minutes).
  I had no curl. The feed (1,527,091 characters) was read as 16 consecutive
  100,000-character windows with an extraction prompt; the extractions are
  **model-summarised, not raw bytes**, and records straddling a window boundary
  lost fields (about 14 records had their sources, ids or mappings cut off). The
  per-window record counts sum to 181, equal to the feed's own `count` field,
  which is the only cross-check I have on the ID list. Treat every per-record
  attribute below as **unverified until the reviewer re-derives it from raw JSON**
  (checks R1 to R4 in section 9).
- **Source kinds:** structured JSON (GitHub REST API: repo, org, users,
  contributors, contents, releases, commits, search): not exposed to the
  tag-split-HTML false negative. Raw files (`raw.githubusercontent.com`) via
  markdown summariser: method-suspect for any absence. docs.github.com ToS via
  summariser: method-suspect.
- **Corpus side:** Grep over `C:/repos/gi-wt-d198/data/incidents.json` (exact
  regex, not summarised). Where I name an INC id it was read from the file; where I
  say "URL fragment present" I know the string occurs in the file but **did not
  resolve which row holds it** (no shell, and a row-resolving regex over a 1.8M-line
  file is not practical for every hit).
- **Matcher proof of firing:** the CVE matcher returned INC-00924 for
  CVE-2025-32711 (EchoLeak, a known positive), and returned zero for the control
  strings `zzqqxx-no-such-url-198` and `CVE-1999-0001` and for `swarmproof`
  anywhere in `data/incidents.json`, `docs/**/*.md`, `ingest/**`, `scripts/*.py`
  and `README.md` (so our tree has never referenced this source: the negative
  that makes "no circular ingest from our side" checkable).
- **Not run (no shell):** raw-byte checks, byte check for control characters in
  my two files, `jq`/`sha256sum`, any test suite or CI. The foreman runs those.

## 1. Operator and provenance

| Item | Finding | Source kind |
|---|---|---|
| Owner | Org `swarmproof`, type Organization, name "Swarm Proof", no description, no location/blog/email; created 2026-01-04T16:36:21Z; 6 public repos | GitHub API JSON |
| Repo | `swarmproof/agent-postmortems`, created 2026-07-13T18:48:47Z, `pushed_at` 2026-12-20T13:08:10Z, 2 stars, 3 forks, 8 open issues, not a fork, not archived | GitHub API JSON |
| Sibling repos | all created 2026-07-13 within minutes (cairn-protocol 2026-03-15), licences Apache-2.0 / MIT / CC0 / NOASSERTION | GitHub API JSON |
| Org members (public) | `MarouaBoud` only | GitHub API JSON |
| Contributors | `MarouaBoud` 552, `github-actions[bot]` 41, `cleitonaugusto` 1, `lesbass` 1 | GitHub API JSON |
| Issue author | `MarouaBoud`, user created 2021-11-10, 38 public repos (self-declared bio omitted per gate-d198 bounce #1; the finding does not need it) | GitHub API JSON |
| Last commits | 2026-12-12 merge of PR #234 (remove private-repo links); 2026-12-01 bot "refresh exports and source archives"; branch names include `codex/...` | GitHub API JSON |
| Org funding / legal entity | DATASHEET: "unfunded open-source project"; no legal address found (unverified: only summariser reads) | WebFetch summary |

Answers to the brief's questions:

- **Org vs user:** an organisation account with one public member who is also
  ~93% of commits and the issue author. Self-proposal; independence of the
  curator from the proposer is nil. That does not make the data worse, it means
  nobody else vouches for ID stability or licensing intent.
- **Primary or aggregator?** Mostly a **curating secondary source over primary
  vendor/research/press pages**: the first-record `sources[]` carry `url, title,
  publisher, type, date_accessed, archive_url` and no quote field. It **does** use
  other trackers as inputs: AIID is "a discovery input" and cross-referenced via
  `external_ids` (8 records; I read all eight: AIID 475, 622, 1152, 1178, 1671,
  1719, 1772, 1810), OECD AIM on 2 (`2024-03-29-3dce`, `2026-05-04-4a73`); NVD and
  GitHub advisories are discovery feeds (DATASHEET/CURATION-PIPELINE, summariser
  reads). Consequences: **AIID-linked rows inherit SOURCE_LICENSES 1.2a** (we
  already hold all 8, so that is a no-op); the 2 OECD cross-references are links,
  not text. AIAAIC appears only as a URL in the README, not as a data input.
- **Circular ingest from genai_incidents?** **No evidence of it, but this is an
  absence finding made with WebFetch.** Substring search of the README
  (`genai_incidents`, `emmanuelgjr`, `AIID`): not found by the summariser (it did
  report `aiaaic` in a URL, so the search was not vacuous). ROADMAP, METHODS,
  CURATION-PIPELINE, DATASHEET, DISPUTES, RELEASING, ADR-0005/0009, CONTRIBUTING:
  the summariser reported no mention. None of the source URLs I extracted points at
  the project. **Method-suspect; route R5.** Mechanism check from our side: the
  corpus contains no reference to `swarmproof` (grep, section "Method").
- **Indirect circularity via hackingincidents.ai:** our corpus already holds the
  hackingincidents.ai ledger (186 `HIAI-` rows in `data/incidents.json`, counted by
  regex; 111 attach-only per SOURCE_LICENSES 1.9). Several swarmproof events are
  the same events as ledger rows (jadepuffer, cyberxero, norforge/Cairn, Taiwan
  nuclear agency, aurora): the overlap is shared vendor reports, **not** evidence
  that either feeds the other, and I did not test whether swarmproof discovers
  from that ledger.
- **Aggregated licences binding the CC-BY grant:** links to vendor/press/advisory
  pages only; no quote field in the first record (unverified for the other 180).
  The CVE/GHSA ids and NVD URLs are facts and pointers; any CVE description text
  would carry CVE Terms of Use / GHSA CC BY terms, not CC-BY-4.0 from this
  maintainer. The curation pipeline also lets "Claude Code headless" draft whole
  records (CURATION-PIPELINE, summariser read; "needs-review" PRs, human merge).
  Free text may therefore be machine-drafted from the cited pages: its authorship,
  and so the maintainer's power to license it, is unmeasured.

## 2. Licence and terms

**Operative text, quoted from the upstream files** (WebFetch of
`https://raw.githubusercontent.com/swarmproof/agent-postmortems/main/LICENSE-DATA`,
2026-12-20; the tool limits quotes to 125 characters, so each quote is a single
clause):

- Title line: *"Attribution 4.0 International"*
- Grant clause, section 2(a)(1): *"Subject to the terms and conditions of this
  Public License, the Licensor hereby grants You a worldwide, royalty-free,"* (the
  sentence continues in the file; truncated by the tool)
- Attribution, section 3(a)(1): *"If You Share the Licensed Material (including in
  modified form), You must:"*
- Database rights, section 4: *"Where the Licensed Rights include Sui Generis
  Database Rights that apply to Your use of the Licensed Material:"*
- Preamble (not part of the licence): *"Licensors should also secure all rights
  necessary before applying our licenses so that the public can reuse the material
  as expected. Licensors should clearly mark any material not subject to the
  license."* The file marks nothing.

Other licence statements: README *"incident data (`incidents/`, `export/`) under
CC-BY-4.0 (./LICENSE-DATA)"* and *"reuse freely with attribution"*; ADR-0009
decision: data "licensed CC-BY-4.0" under `LICENSE-DATA`, code Apache-2.0 under
`LICENSE`; `CITATION.cff` (version 2026.11.3) lists "Apache-2.0 and CC-BY-4.0".
GitHub API `license` field for the repo: Apache-2.0. `LICENSE` is 11,358 bytes
(the size of the unmodified Apache-2.0 text, not compared byte for byte);
`LICENSE-DATA` is 18,657 bytes, no licensor, year or project named in it, and the
tool reported a trailing `---` line after the CC closing paragraph (possibly a
rendering artefact; R6).

| Question | Finding | Method / kind |
|---|---|---|
| Per-record licence exceptions | **None found**: no per-record licence field in record 1 (the field list: schema_version ... sources); no licence key at the top level (`export_schema_version`, `generated_at`, `taxonomy_version`, `count`, `incidents`) | WebFetch summaries; **absence, method-suspect**, R3 |
| Attribution target | **Ambiguous.** `LICENSE-DATA` names no licensor; `CITATION.cff` names one individual as sole author, "Swarm Proof toolkit"; README says "reuse freely with attribution". CC BY 4.0 3(a)(1) needs the creator identification "designated"; none is. Proposed string: "agent-postmortems, Swarm Proof (swarmproof/agent-postmortems), CC BY 4.0" pending the operator's answer | WebFetch |
| Compatible with our grant | **Yes, with attribution.** CC BY 4.0 material inside a CC BY-SA 4.0 collection is the project's recorded position (`docs/SOURCE_LICENSES.md` lines 24-28; not legal advice); for copies at v2.14.0 and earlier (CC BY 4.0) it is the same licence. No share-alike flows back onto the maintainer's records beyond what BY-SA already says about our adaptation; **the maintainer's records stay CC BY 4.0, ours are BY-SA** (the NOTICE-DATA carve-out shape used for GHSA) | our files read directly |
| Verbatim redistribution of their description text | **Permitted by the stated grant, not advisable, and not claimed by us.** Their free text (`summary`, `trigger`, `root_cause`, `contributing_factors`, `detection`, `recovery`, `prevention`) is of unmeasured provenance: model-drafted pipeline, no third-party text policy (DATASHEET and ADR-0009 both say they do not cover it), preamble says "mark any material not subject to the license" and nothing is marked. D159 found vendor text inside the ledger's `quote`; here no `quote` field exists in record 1, but **I did not measure verbatim runs** (R7) | WebFetch; unmeasured |
| robots.txt for the fetch host | `https://raw.githubusercontent.com/robots.txt` returned **HTTP 404** to WebFetch. `ingest/common.py::_get_robots_parser` treats a confirmed 404 as "no stated restriction"; we already fetch `raw.githubusercontent.com` in `scripts/ingest_avid.py`, `ingest_cvelistv5.py`, `ingest_cve_rejections.py`, `fetch_atlas.py` | WebFetch (single status line; low truncation risk but R8 confirms) |
| GitHub ToS posture | docs.github.com Terms of Service (summariser): D.5 public-repo licence to other users; D.8 "these Terms do not restrict lawful access to or use of the contents of public repositories by third parties"; H: API abuse/excess left to GitHub's discretion. No clause forbidding a single bulk GET of a raw file found; **absence, method-suspect** | WebFetch; R8 |
| Site/ToS/rate-limit text of the project | No `TERMS`/`PRIVACY` file in the 23-entry root listing (structured JSON: CITATION.cff, CODE_OF_CONDUCT, CONTRIBUTING, DISPUTES, LICENSE, LICENSE-DATA, README, ROADMAP, SCHEMA, SECURITY, TAXONOMY ...). The Astro site was not fetched at all | GitHub API JSON; site **not evaluated** |
| Fetch posture | "no scraping, no API key" (README); exports "regenerated ... on every merge" (README) and "when records, schema, or scripts change, and daily" (METHODS). Releases are CalVer tags with `SHA256SUMS` and `manifest.json` (2026.11.3 only) | WebFetch |

**Which copy (D159 defect 1).** Three different byte sets exist: `main`
`export/incidents.json` (1,527,410 B, blob sha `cdf214205e...`, `count` 181,
`generated_at` "2026-11-12T00:00:00Z", which DATASHEET says is deterministic, the
newest incident date), the latest release asset 2026.11.3 (1,527,570 B), and the
2026.11.2 asset (1,508,646 B; DATASHEET's 180). **Everything measured here is `main`
as of 2026-12-20.** If the recommendation is to fetch a release asset, the figures
in sections 3 to 5 describe a neighbouring copy, not that asset. Recommendation:
**pin the tagged release asset** (immutable, checksummed, byte-reproducible per
RELEASING.md) and re-measure those exact bytes in the ingest PR; the `main` copy is
mutable (daily regeneration) and cannot satisfy a pinned snapshot (WS4-T1). The
`incidents.v2.json` file (1,545,195 B on main) carries enrichments and is a
**different dataset shape**; I did not evaluate it.

## 3. Data shape

Verified claims from #148 (each is the proposer's claim; status as measured):

| Claim | Status |
|---|---|
| 181 sourced records | **Holds for `main`:** feed `count` 181; per-window extraction sums to 181. Upstream DATASHEET says 180 (release 2026.11.2). |
| 102 incidents / 79 hazards | My tally from the extraction: 101 incident, 78 hazard, 2 records with the type cut off by a window boundary (`2026-kiro-hidden-web-text-mcp-config-rce`, `2026-openclaw-email-deletion-context-compaction`): consistent with 102/79 if the two split 1/1. Unverified at raw (R1). |
| 40 CVE-backed | 39 records with a non-empty CVE seen; up to 6 records have unreadable ids at window boundaries. Consistent. Several records carry `cve: []` (empty), and some carry the CVE only as `CVE-2026-24834`-style bare string or inside text (e.g. a GHSA/MAL id in `detection`), so a raw count must define "CVE-backed" (R1). **Correction 2026-12-20, gate-d198 bounce #1 (gate, 2026-12-20): the original text in this cell is wrong at raw bytes. CVEs live in a TOP-LEVEL `cve` list (51 records have the key, 40 are non-empty, 48 distinct ids; a top-level `cwe` is on 46 records). No record carries a CVE only as a bare string or inside text, and there is no `ghsa` key. 40 matches the claim exactly.** |
| 2023-2026 | First record 2023-12-18; DATASHEET: 97.2% of records dated 2025 or 2026. |
| Feed URLs | `export/incidents.json` and `incidents.v2.json` exist (contents API). |
| Regenerated per merge, no API key | Anonymous fetch worked; bot commits "refresh exports" exist (41 bot contributions). |
| Stable slug IDs | **Policy only.** METHODS: `incident_id`s "are stable and are never renamed once published"; ADR-0008 "Sourced incidents are never deleted"; DISPUTES: "we correct records, we never delete them". **No measured history:** the repo is five months old; GitHub commit search for "rename" returned total_count 0 (structured JSON, weak evidence). I did not diff ID sets across the five tags (R9). |
| Ordered causal chain | Record 1 has `failure_classes` (array of `{class, subclass}`) and `primary_failure_class`; "ordered" is the proposer's word, not checked. |
| Derived OWASP/ATLAS mappings | `mappings: {owasp_llm, owasp_agentic, mitre_atlas}` per record, produced by `scripts/apply_mappings.py` from `schema/framework-mappings.yaml` (header, summariser read). The crosswalk itself is a maintainer-authored table; whether its rows were model-proposed is not stated. |
| Apache-2.0 code, CC-BY-4.0 data | Holds (section 2). |

Record 1 fields (summariser read of `incidents[0]` only; **field population over
the other 180 records is unmeasured**): `schema_version, taxonomy_version,
incident_id, title, summary, date, incident_type, status, confidence, severity,
severity_rationale, system{framework,models,tools,vendor,autonomy_level},
primary_failure_class, failure_classes[], attack_vector, causation{entity,
intentionality,timing}, trigger, root_cause, contributing_factors[], detection,
recovery, prevention, blast_radius{user_harm,scope,reversibility}, external_ids,
mappings, tags[], machine_export{replayable, stampede_scenario_hint}, sources[]
{url,title,publisher,type,date_accessed,archive_url}`. `status` takes
`preliminary | factual | final`; `confidence` takes values seen: `reported`,
`corroborated`, `confirmed`, `disputed` (two records observed: `2026-grok-cfo-bot-
slack-disclosure`, `2026-kimi-k3-eval-sandbox-escape`). *[Correction 2026-12-20, gate-d198 bounce #1 (gate): `external_ids` is on 10 records only, keys `aiid` (8) and `oecd_aim` (2); no `cve` or `ghsa` key inside it. Fields missing from the list above: `timeline` (97 records), `related_incidents` (158), `last_updated` (110), top-level `cve` (51 have the key) and `cwe` (46).]* `external_ids` keys seen:
`aiid`, `oecd_aim`, `cve`, `ghsa` (and a stray bare `CVE-...` string).

**Mapping to our corpus/status model (a proposal for schema-architect and
pipeline-engineer, not a ruling):**

| Theirs | Ours (proposed) | Note |
|---|---|---|
| `incident_type: incident` | `category: real-world`; `corpus` set by OUR deterministic classifier | never read upstream tags into the classifier |
| `incident_type: hazard`, no CVE | `category: research-demonstrated` | in scope under INCLUSION s.1 ("documented attack technique") when AI-nexus + security hold |
| `incident_type: hazard`, CVE-backed | `category: vulnerability-disclosure` | and attach to the existing CVE row first |
| `confidence: disputed` | carried as a reference note only; **not** `status: disputed` until ruled | our `status` is a lifecycle field with tombstone rules (invariant 3) |
| `severity`, `status`, `confidence` | **excluded** | curator judgements; same constraint as the D159 grades |
| `mappings.*` | **excluded**: see below | |
| `incident_id` slug | source id with a project prefix, append-only (invariant 9) | pipeline-engineer chooses the prefix and the `content_license` marker |

**Which records qualify under INCLUSION.md (read in full).** Gate 1 (AI-nexus),
gate 2 (security or safety relevance, "not a feature, benchmark, or routine
release") and gate 3 (at least one primary source). The README's own inclusion
test is "agent or LLM systems taking or recommending actions" plus one public
source, which is broader on safety and narrower on security. From the extraction:
hazards are mostly vendor-disclosed vulnerabilities and researcher PoCs (e.g.
EchoLeak, Framelink Figma MCP, the OpenClaw/Claude Code/Cursor exploit rows): **in
scope**. *[Correction 2026-12-20, gate-d198 bounce #1 (gate): the mapping facts in this paragraph and in section 0.4 are wrong. Sakana has `owasp_agentic: ["T6"]`, not none/none. Klarna and McDonald's have NO `mappings` key at all (179 of 181 records have one). The scope candidates stand as candidates only.]* Candidate gate-2 failures to adjudicate in the ingest PR (observed
mappings `none | none`; this is a heuristic, not a ruling): `2025-klarna-ai-cs-
reversal` (a business decision), `2025-sakana-ai-cuda-reward-hacking` (a
benchmark integrity story). `2024-mcdonalds-ibm-drivethru-ended` has the same
mappings but we already hold it as AIID-475, so scope precedent exists. I did not
adjudicate the 181; the ingest must run the gates per row.

**Interaction with our mapping pipeline.** `framework-mappings.yaml` header: OWASP
LLM Top 10 **2025** edition (its comment cites "(2025)", no 2026 reference);
OWASP Agentic "Threats and Mitigations" T1-T15 (a different taxonomy from our
`owasp_asi` ASI01-ASI10); ATLAS techniques AML.T0116/T0117 noted as "release
2026.08, verified against 2026.10" (we are on 2026.11, RCF-F2). So:
(1) their `owasp_llm` codes (e.g. LLM06) are 2025-edition and **would be wrong in
our 2026-keyed field** if copied; (2) their ATLAS ids are fine as ids but the
mapping is a failure-class crosswalk, i.e. a **derived label**, not an observation;
(3) `docs/DATA_DICTIONARY.md` "Label provenance" requires a `label_method` per
labelled value: an upstream-derived label has no honest path in that vocabulary.
D189-F1's history (an upstream tag text coupling into the `corpus` classifier and
flipping 57 rows) is the precedent: **the ingest must not feed upstream tags,
`failure_classes`, `tags[]` or `mappings` into any classifier input or label
field.** Spec for pipeline-engineer: an ingest test that fails when any
swarmproof-sourced row has a non-empty `owasp_llm`/`owasp_asi`/`mitre_atlas`/
`nist_ai_rmf` that was not produced by our own code path (inject a row with a
known upstream `LLM06` and assert the output field is produced by our classifier,
not copied; a corrupted-fixture run proves it fires).

## 4. What it would add, and what it would collide with

- **CVE-backed rows (39 seen).** 22 share at least one CVE with a corpus row
  (table below); 17 share none (the corpus has zero occurrences of their CVE ids).
  Our corpus is NVD/GHSA-fed, so for the 22 the gain is the primary write-up link
  and the hazard/incident typing, not a new vulnerability.
- **[Correction 2026-12-20, gate-d198 bounce #1 (gate): the CVE-overlap count is 22 of 40, not 22 of 39; the missed record is the kiro record (CVE-2026-10591, not in our corpus), so 18 CVE-backed records are unmatched, not 17. The "corpus gap" bullet below is also wrong for CVE-2025-53773: it and CVE-2026-42271 are deliberate exclusions in `data/issue88_remediation.json` `exclude_suppress_source_ids`, so `merge_and_dedupe` would silently drop 4 swarmproof records (agenthopper, copilot-autoapprove, microsoft-litellm-ragflow-kestra, poellm). Any ingest spec must state this; it overlaps D199 (#88).]**
- **Corpus gap signal (unverified, see correction above):** the 17 CVE-bearing records with no CVE in the
  corpus include widely discussed AI-agent CVEs (CVE-2025-53773 GitHub Copilot
  auto-approve RCE, CVE-2025-48757 Lovable, CVE-2026-70335 VS Code Copilot).
  Whether those ids are in NVD at all and merely outside our window, or are wrong
  or not-yet-published ids, is **unchecked** (R10: look them up in cvelistV5 or
  NVD, structured JSON).
- **Report-level splits.** swarmproof splits single vendor reports into several
  records: 18 `2026-openai-*` records (OpenAI alignment/misalignment reports), 7
  `2026-anthropic-gtg-*` records from one Anthropic threat-intelligence report,
  3 CVE rows per the Check Point frameworks report. This is D159's REPORT-LEVEL
  class: default disposition is attach as a reference to the parent row, split only
  under a granularity decision. Counts are from my window extraction.
- **Internal duplicate noticed in OUR corpus (not a D198 finding to fix):**
  INC-02434 and INC-02435 both describe CVE-2025-55284 (Claude Code DNS
  exfiltration). Route to the board separately (as D159 did for A6).

CVE overlap (exhaustive over the 47 distinct CVE ids I read; regex over
`data/incidents.json`, incl. `source_ids`, `cve_ids`, titles, descriptions):

| swarmproof record | CVE in corpus | Corpus row | Disposition |
|---|---|---|---|
| 2025-echoleak-m365-copilot | CVE-2025-32711 | INC-00924 | SAME |
| 2025-framelink-figma-mcp-rce | CVE-2025-53967 | INC-02592 | SAME |
| 2025-cursor-cli-sensitive-file-case-bypass-rce | CVE-2025-61593 | INC-02467 | SAME |
| 2026-langflow-csv-agent-python-repl-rce | CVE-2026-27966 | INC-01297 | SAME |
| 2025-claude-code-dns-exfiltration | CVE-2025-55284 | INC-02435 (+ INC-02434 duplicate) | SAME |
| 2026-daytona-sandbox-git-clone-tls-credential-leak | CVE-2026-54323 | INC-13479 | SAME |
| 2026-claude-code-ci-hf-exfiltration | CVE-2026-54316 | INC-13493 | SAME |
| 2026-fastgpt-agent-sandbox-unauthenticated-code-server | CVE-2026-42302 | INC-00990 | SAME |
| 2026-paperclip-import-authz-bypass-unauthenticated-rce | CVE-2026-41679 | INC-01623 | SAME |
| 2026-programdata-writable-config-ai-coding-tools-windows | CVE-2026-35603 | INC-00824 | SAME |
| 2025-neuron-ai-mysql-write-tool-destructive-sql | CVE-2025-67510 | INC-02948 | SAME |
| 2025-anthropic-slack-mcp-exfiltration | CVE-2025-34072 | INC-02141 | SAME |
| 2026-litellm-mcp-auth-bypass-kestra-workflow-rce-cisa-kev | CVE-2026-59822 (CVE-2026-49869 absent) | INC-16431 | SAME (one of two CVEs) |
| 2026-nemoclaw-ollama-template-poisoning | CVE-2026-65105 | INC-16573 | SAME |
| 2026-flowise-custom-js-sandbox-escape-rce | CVE-2026-69253 | INC-16643 | SAME |
| 2026-gitspawn-git-config-coding-agent-rce | CVE-2026-71963 (CVE-2026-72718 absent) | INC-16704 | SAME (one of two) |
| 2026-deepseek-harness-sandbox-self-disable | CVE-2026-82533 | INC-16975 | SAME |
| 2026-langflow-auto-login-code-validation-rce-kev-exploitation | CVE-2026-9198 | INC-17148 | SAME |
| 2026-bragjack-extension-hijacks-browser-ai-assistants | CVE-2026-0628 (CVE-2026-55945 absent) | INC-01063 | SAME (one of two) |
| 2026-check-point-agent-frameworks-post-injection-exploitation | CVE-2025-67644, CVE-2026-28277, CVE-2026-27022 | INC-09952, INC-09262, INC-09401 | REPORT-LEVEL (1 swarmproof record : 3 corpus rows) |
| 2026-openai-frontier-training-microvm-escape-covert-channel | CVE-2026-24834 | INC-09393 (Kata Containers) | CVE-RELATED only (infra CVE; different event) |
| 2026-jadepuffer-agentic-ransomware | CVE-2025-3248 | INC-02805 (Langflow RCE, AVID) | CVE-RELATED; the event itself is the HIAI ledger row (section 5) |

The 17 CVE-bearing records with **no** CVE in the corpus: agenthopper (CVE-2025-
53773), github-copilot-autoapprove-rce (CVE-2025-53773), lovable-access-control
(CVE-2025-48757), cosnitch (CVE-2026-24301), db-gpt-react-agent (CVE-2026-77932),
langflow-mcp-stdio (CVE-2026-105740, -105697), loom-aws-agent (CVE-2026-103956),
mcphub (CVE-2026-79748), microsoft-litellm-ragflow-kestra (CVE-2026-42271,
-48710, -49869), papercut (CVE-2026-81578, -82078), php2shell (CVE-2026-109618,
-109619, -123039), plugin4shell (CVE-2026-86063), poellm (CVE-2026-42271, -48710),
pydantic-ai (CVE-2026-107295), sharedroot (CVE-2026-46331), vibe-trading
(CVE-2026-114107), vscode-copilot (CVE-2026-70335).

**ID-level floor, whole feed (exhaustive, not a sample):** 22 CVE-record matches
above + 8 AIID (`AIID-475, 622, 1152, 1178, 1671, 1719, 1772, 1810`, each present
as a `source_ids` entry and an `incidentdatabase.ai/cite/<n>` URL in the corpus)
+ 1 OECD (`OECD-AIM-2026-05-04-4a73`, present; `2024-03-29-3dce` not found as a
source id, but the NYC chatbot event may be held under another id) = **31 of 181
records (17.1%) have at least one hard identifier already in the corpus.** This is
a floor, not a rate: the other 150 were not checked by identifier because they have
none.

## 5. Overlap sample

**Method (stated so it can be re-derived):** systematic sample, **positions 6, 12,
18, ... 180 of the 181-record feed order** (stride 6, n = 30), where position is my
reconstruction of the `incidents[]` order from the 16 windows. **This is NOT a
seeded random sample:** I cannot run `random.Random(198)` without a shell. The feed
is sorted by `incident_id` (year prefix first), so a fixed stride covers 2023 to 2026
evenly rather than skewing newest-heavy (D159 defect 2), but it is not random and
the positions themselves are unverified (R2 recomputes them with `jq`). Matching
used four independent identifier paths over the **corpus file read directly**: CVE
id, AIID/OECD source id, distinctive URL path fragment (scheme-less, not
normalised), and a title keyword regex over `title`. A same-event call needs one of
those plus the record's subject agreeing. **All "NOVEL" rows are absence findings
by those four paths only; recall of the matcher is not measured.**

Legend: SAME = same event already in corpus; PARENT = the corpus cites the parent
report URL but no event-level title match was found; NOVEL = no path matched.

| # | Pos | swarmproof record | Disposition | Evidence |
|---|---|---|---|---|
| 1 | 6 | 2025-agenthopper-self-propagating-coding-agent-injection | NOVEL | CVE-2025-53773 0 hits; `agenthopper-a-poc-ai-virus` 0; title "AgentHopper" 0 |
| 2 | 12 | 2025-anthropic-slack-mcp-exfiltration | SAME | INC-02141 (CVE-2025-34072); URL fragment present |
| 3 | 18 | cross-agent-privilege-escalation-config-poisoning (id as extracted, no year prefix: suspect) | NOVEL | fragment 0; title "Cross-Agent" matched only INC-13815 (AgenticMail, different) |
| 4 | 24 | 2025-github-copilot-autoapprove-rce | NOVEL | CVE-2025-53773 0; fragment 0; titles "auto-approve/autoapprove" 0 |
| 5 | 30 | 2025-neuron-ai-mysql-write-tool-destructive-sql | SAME | INC-02948 (CVE-2025-67510) |
| 6 | 36 | 2026-agentforger-chatgpt-workspace-agent-forgery | NOVEL | fragment `agentforger` 0; title 0 |
| 7 | 42 | 2026-anthropic-gtg-15001-dating-app-persona-fraud | PARENT | parent URL `threat-intelligence-report-september-2026` present in the corpus; no dating/GTG-15001 title |
| 8 | 48 | 2026-anthropic-unintended-model-actions | SAME | INC-17336 (AIID-1751) "Anthropic AI Agent Reportedly Submitted a Fabricated Homicide Tip to Police in Philadelphia" (title-level) |
| 9 | 54 | 2026-barracuda-dual-layer-phishing-ai-inbox-assistant-injection | NOVEL | fragments `blog.barracuda.com`, `email-attacks-target` 0; title "Barracuda" 0 |
| 10 | 60 | 2026-cairn-cl-sta-1238-autonomous-intrusions | SAME | unit42 `cairn-framework-ai-autonomous-attacks` present (row id not resolved) |
| 11 | 66 | 2026-check-point-agent-frameworks-post-injection-exploitation | PARENT/REPORT-LEVEL | 3 CVEs map to INC-09262, INC-09401, INC-09952 |
| 12 | 72 | 2026-codex-gpt-5-6-sol-home-directory-deletion | SAME | AIID-1671 |
| 13 | 78 | 2026-cyberxero-iab-claude-code-agents | SAME | `cyberxero` present (5 hits; row id not resolved) |
| 14 | 84 | 2026-deepseek-hermes-autonomous-campaign | SAME | unit42 `autonomous-ai-cyber-attack-campaign` present |
| 15 | 90 | 2026-ghostjacking-poisoned-logs-agent-insider | NOVEL | fragment 0; title "Ghostjack" 0 |
| 16 | 96 | 2026-grok-cfo-bot-slack-disclosure | NOVEL | `ai-agent-posted-bank-balances` 0; title "Grok"+Slack not run (weaker) |
| 17 | 102 | 2026-jadepuffer-agentic-ransomware | SAME | corpus row titled "hackingincidents.ai ledger entry jadepuffer-agentic-ransomware-langflow" + sysdig URL |
| 18 | 108 | 2026-langflow-mcp-stdio-rce-honeypot-exploitation | NOVEL | CVE-2026-105740/-105697 0; Langflow titles are other CVEs |
| 19 | 114 | 2026-manus-encoded-email-injection-sandbox-credentials | NOVEL | fragment `how-we-hijacked-an-ai-agent` 0; title "Manus" 0 |
| 20 | 120 | 2026-microsoft-litellm-ragflow-kestra-control-plane-intrusions | NOVEL | CVE 42271/48710/49869 0; `when-ai-infrastructure-becomes-target` 0 |
| 21 | 126 | 2026-norforge-cairn-agent-panels | SAME | `norforge.com` present |
| 22 | 132 | 2026-openai-astra-compaction-summary-self-injection | NOVEL | `alignment.openai.com/misalignment-reports` 0; title "compaction/misalignment" 0 |
| 23 | 138 | 2026-openai-research-model-leaked-api-keys-fabricated-figures | NOVEL | same |
| 24 | 144 | 2026-openai-sol-compaction-summary-concealment-notes | NOVEL | same |
| 25 | 150 | 2026-paperclip-import-authz-bypass-unauthenticated-rce | SAME | INC-01623 |
| 26 | 156 | 2026-plugin4shell-coding-agent-plugin-pin-bypass | NOVEL | CVE-2026-86063 0; fragment 0 |
| 27 | 162 | 2026-salesforce-agentforce-salesbleed | NOVEL | `salesbleed` 0; title 0 |
| 28 | 168 | 2026-taiwan-nuclear-agency-autonomous-attack | SAME | cyberscoop `near-autonomous` URL present (a different-looking AIID row, INC-17261 AIID-1646 "Taiwanese Government Systems ... Personnel Records", was NOT adjudicated as the same) |
| 29 | 174 | 2026-unit42-ai-agent-enterprise-intrusion-10-hours | SAME | `ai-assisted-cyber-attack-inside-a-unit-42` present |
| 30 | 180 | 2026-workos-artex-agent-sandbox-escape-breach | SAME | AIID-1810 |

**Tally:** SAME 13, PARENT 2, NOVEL 15 (n = 30). Same-event rate 13/30 = **43%**
(Wilson 95% CI 27% to 61%), parent-level 2/30 = 7%, no-match 15/30 = **50%**
(Wilson 95% CI 33% to 67%). Novelty is an **upper bound** for the reasons above.
Naive extrapolation to the feed (unverified, a planning figure only): about 60 to
121 records with no corpus match, of which a large block is the 18-record OpenAI
cluster, the Anthropic GTG cluster, and vulnerability rows not in our NVD window.
Two sampled records (#17, #21) and the whole-feed URL hits (aurora, cyberxero,
norforge, Taiwan) land on **events the hackingincidents.ai ledger already supplied**,
so part of the overlap is through that source, not independent coverage.

## 6. Interaction with ingest rules

- **Invariant 5:** the fetch goes through `ingest/common.py`
  (`fetch_once()` with robots check, host spacing, identifying User-Agent).
  Pattern precedents: `scripts/ingest_avid.py`, `scripts/fetch_atlas.py`,
  `scripts/ingest_hackingincidents.py`.
- **Pinned snapshot (WS4-T1):** commit a **stripped** snapshot under
  `ingest/snapshots/<source>/` (precedent D162: only the fields the ingest reads),
  with a provenance file (URL, tag, raw and stripped sha256, bytes, fetched UTC,
  `generated_at`, count, licence string, dropped fields). Fetch the tagged release
  asset, verify against the release `SHA256SUMS`, record the tag.
- **Invariants 3, 4, 9:** new ids only, append-only; no deletion on upstream
  disappearance (set status); the upstream "never deleted" policy is a promise,
  not a mechanism, so the ingest needs the disappearance path anyway.
- **Invariant 10:** the row in section 7 lands in the ingest PR.
- **WS0-T3:** any prose we publish for these rows is generated from structured
  facts by our deterministic template, as for the ledger (`description_provenance:
  original`), or generated offline and committed to `data/summaries/`; never during
  `make build`.
- **Invariant 8:** the benchmark guard applies if the ingest changes any merge
  heuristic; an attach-by-URL/CVE/AIID-id step that reuses existing dedupe should
  not, and the PR must say so.

## 7. DRAFT SOURCE_LICENSES.md row (do not paste until the ingest PR)

### 1.10 swarmproof/agent-postmortems (Swarm Proof) - DRAFT, D198, 2026-12-20
*Ingested by:* (proposed, not implemented) a fetch of one pinned release asset
`https://github.com/swarmproof/agent-postmortems/releases/download/<tag>/incidents.json`
(tag to be chosen and re-measured in the ingest PR; the figures below describe
`main` `export/incidents.json`, 1,527,410 bytes, `generated_at` 2026-11-12, 181
records, not that asset) through `ingest/common.py`, with the release `SHA256SUMS`
verified and a stripped snapshot committed.

| Field | Value |
|---|---|
| License | **CC-BY-4.0 (stated by the operator), applied to the data.** `https://raw.githubusercontent.com/swarmproof/agent-postmortems/main/LICENSE-DATA` is the CC BY 4.0 legal code ("Attribution 4.0 International"; names no licensor); README: *"incident data (`incidents/`, `export/`) under CC-BY-4.0"*; ADR-0009 and `CITATION.cff` agree. Code is Apache-2.0 (`LICENSE`). The GitHub API `license.spdx_id` for the repo is `Apache-2.0` only; the data licence rests on `LICENSE-DATA` and the README, not on that field. **Retrieval:** WebFetch (markdown-converting summariser) of `LICENSE-DATA`, README, ADR-0009, CITATION.cff, DATASHEET on 2026-12-20; GitHub REST API JSON for repo/org/contributors/contents/releases. **Raw-HTML/raw-file verification: PENDING (reviewer R6).** |
| Scrape-permitted | **Yes for a single GET of a tagged release asset (provisional).** `https://raw.githubusercontent.com/robots.txt` returned HTTP 404 to WebFetch (no stated restriction under `ingest/common.py`); GitHub ToS (summariser read) D.8: Terms "do not restrict lawful access to or use of the contents of public repositories by third parties". README: "no scraping, no API key". **The 404 and the absence of a ToS bar are absence findings, WebFetch only: PENDING raw verification (R8).** Our cadence: monthly, never faster than weekly, via `ingest/common.py`. |
| Redistribute-verbatim | **PARTIAL.** Structured facts (slug, date, `incident_type`, vendor/system names, CVE/GHSA/AIID/OECD ids, source URLs and publisher names) and the record `title`: YES under CC BY 4.0 with attribution. **Free text HOLD** (`summary`, `trigger`, `root_cause`, `contributing_factors`, `detection`, `recovery`, `prevention`, `severity_rationale`): provenance unmeasured, records may be model-drafted from the cited pages, no third-party-text policy; verbatim-run measurement against sources PENDING (R7). **Upstream labels EXCLUDED** (`mappings.*`, `severity`, `status`, `confidence`, `failure_classes`, `tags`): derived or judgement labels; their `owasp_llm` codes are the 2025 edition. |
| Relicense-compatible | **YES with attribution** (CC BY 4.0 inbound; our grant is CC BY-SA 4.0 since D191, CC BY 4.0 for copies up to v2.14.0). The maintainer's records stay CC BY 4.0; the BY-SA grant covers only our selection and annotation. Attribution string pending the operator's answer (LICENSE-DATA names no licensor; proposed: "agent-postmortems, Swarm Proof (github.com/swarmproof/agent-postmortems), CC BY 4.0"). AIID-linked records inherit SOURCE_LICENSES 1.2a; CVE ids/text inherit the CVE Terms of Use; GHSA text, CC BY 4.0 (links only). Maker residence not established (org has no location; **database-right position UNKNOWN**, not resolved in the project's favour). |
| Action | **(a) compatible, facts + link; (c)-style for free text and labels.** Dedupe first by CVE, AIID/OECD id, normalised source URL and hand-reviewed title; REPORT-LEVEL matches attach to the parent row by default; attach-only rows get the reference, not a new INC. Adapter built in-house (not by the proposer), tests per section 3 (upstream labels must not reach our label fields). `content_license` marker on every emitted row; NOTICE-DATA and `.reuse/dep5` updates below. Outreach/reply drafted, NOT sent (`docs/audits/D198-swarmproof-reply-draft-2026-12-20.md`). The user decides whether to ingest at all. |
| Date-checked | 2026-12-20 (WebFetch + GitHub REST API JSON); raw-file checks pending reviewer. All dates UTC. |

**NOTICE-DATA and `.reuse/dep5` implications (for the ingest PR, not now):**
- *(Correction 2026-12-20, gate-d198: the third NOTICE-DATA line is 448, not 447.)* `NOTICE-DATA` lines 43, 64 and 447 say "thirteen" upstream sources and line 453
  "nine of the other ten"; `.reuse/dep5` line 69 ("thirteen") and line 74
  ("nine of the other ten") say the same. Adding a source makes those counts stale;
  they are live surfaces and must be corrected in place in the same PR (invariant 6
  spirit; there is no automated check I know of, so list them in the PR).
- Add a swarmproof paragraph to `NOTICE-DATA` alongside the hackingincidents.ai one:
  CC BY 4.0 notice for the fields carried, the attribution string, a statement that
  the grant covers the operator's own fields only (not the sources linked), the
  fetched tag and sha256. `LICENSES/CC-BY-4.0.txt` already exists (GHSA uses it).
- `.reuse/dep5`: a stanza for `ingest/snapshots/<source>/*` upstream terms (the
  existing `ingest/*.json` stanza is `LicenseRef-upstream-terms` and does not match
  the nested snapshot directory pattern; the hackingincidents snapshot precedent
  must be copied) and the README upstream-source bullet list.
- No AIAAIC/AIID row-level share-alike marker change: the 8 AIID-linked rows are
  already held.

## 8. Recommendation (for the user to rule on)

| Option | What | My view |
|---|---|---|
| A. Ingest in full | Take free text and mappings | **No.** Prose provenance unmeasured, labels wrong-edition and derived, one maintainer. |
| **B. Facts + link (recommended)** | Structured facts, title, ids, source links; attach to existing rows first; new rows for the rest; hazards admitted per INCLUSION gates; no upstream labels | Matches D159/D160 precedent. Smallest rights claim. |
| C. Hazards excluded | Realized incidents only | Possible, but INCLUSION s.1 already admits disclosed vulnerabilities and documented techniques; excluding hazards drops mainly CVE rows we largely hold anyway (22 of 39) *(Correction 2026-12-20, gate-d198 bounce #2: 22 of 40; see U1. Foreman re-derivation 2026-12-21: 21 of the 40 match a structured corpus `cve_ids`/`source_ids` CVE; the 22nd, CVE-2025-3248 (jadepuffer), is named only in the title of INC-02805, the Langflow CVE-2025-3248 row, which carries no `cve_ids`)*, so the saving is small and it discards the genuinely novel PoC class (cross-agent, ghostjacking, plugin4shell, agentforger in the sample). |
| D. Decline | Do not ingest | Defensible if the user weighs the single-maintainer/age risk above a ~50% novel yield. A one-line decline reply is in the draft's alternative. |

Operator-side conditions if B: pin a release tag; re-measure that exact asset;
conditions in section 3 (labels) and 6.

**Adapter authorship.** **Do not accept the proposer's ingest PR as the adapter.**
Reasons: invariant 5 and the deterministic pinned-snapshot rules need the fetch,
robots/rate handling and the stripped-snapshot logic in our own code; invariant 10
needs the SOURCE_LICENSES row to be written by us from our checks, not from the
source's own account of its terms; the maintainer is the source and the licensor, so
the review would not be independent; the field-level delta rule (working agreement
2) is easier when the author is our pipeline-engineer. **Do accept** (separately,
and only as a courtesy) the proposer's offer of mapping or schema notes, and ask
the three questions in the reply draft. Escalate nothing to the user beyond the
ruling in section 0.

## 9. Checks for red-reviewer (shell required; I have none)

R1. *(Correction 2026-12-20, gate-d198: the `.external_ids.cve` query below returns 0; use the top-level `cve` list. R1 to R11 are superseded where the Update section at the end reports gate measurements.)* Re-derive the feed facts from raw bytes. `curl -sL
https://raw.githubusercontent.com/swarmproof/agent-postmortems/main/export/incidents.json -o f.json;
wc -c f.json; sha256sum f.json` (expect 1,527,410 bytes unless `main` moved);
`jq '.count, (.incidents|length), .generated_at'`;
`jq -r '.incidents[].incident_type' f.json | sort | uniq -c` (expect about 102
incident / 79 hazard; I read 101/78 + 2 unreadable);
`jq '[.incidents[]|select((.external_ids.cve // [])|length>0)]|length'` and a
second count including CVE strings only in text; `jq '[.incidents[].external_ids|keys]|add|unique'`.
It fails if any of my counts is wrong: a reviewer disagreement on 181 or 40 voids
section 3.
R2. Recompute my sample positions: `jq -r '.incidents|to_entries|map(select((.key+1)%6==0))|.[].value.incident_id' f.json`
and diff against the 30 slugs in section 5 (fails if my reconstruction mis-ordered
the feed; the slug `cross-agent-privilege-escalation-config-poisoning` should be
checked for a missing `2025-` prefix). Then run a **seeded random** 30 of 181
(`random.Random(198).sample(sorted(ids),30)`) and the full 181, matching by (a) CVE
vs `source_ids` + `cve_ids` + text, (b) normalised URL set vs every
`references[].url`, (c) normalised-title similarity, (d) manual adjudication.
**Prove the matcher fires:** re-key INC-00924, INC-02592 and INC-17336 as fake
swarmproof rows and confirm they match; confirm a nonsense row does not.
R3. Absence checks on raw bytes, not rendered text: `jq 'keys' f.json` and
`jq '.incidents[0]|keys' f.json`; `jq '[.incidents[]|keys]|add|unique' f.json` (any
`license`/`rights`/`attribution` key anywhere would void "no per-record licence
exception"); `grep -il 'licen' export/*.json` after a `git clone --depth 1`.
R4. Whole-feed field population: `jq` counts of non-empty `summary`, `sources`
length distribution, `sources[].type` values, any `quote`/`excerpt` field in any
record (D159 found 7 of 7 quotes verbatim vendor text; none was seen here in record
1 only).
R5. Circularity: after the clone, `grep -rliE 'emmanuelgjr|genai_incidents|genai-incidents' .`
(expect none; README `aiaaic` URL expected); `grep -c 'incidentdatabase.ai' export/incidents.json`.
R6. Licence texts: `curl -sL .../LICENSE-DATA | head -3; | tail -3` and a `diff`
against `https://creativecommons.org/licenses/by/4.0/legalcode.txt` (the trailing
`---` line the summariser reported); `curl -s https://api.github.com/repos/swarmproof/agent-postmortems/license | jq .license`
(expect Apache-2.0); run the repo's licence detector on `LICENSE-DATA` and report
what it identifies (the file has no licensor, so SPDX detection should still pass).
R7. Verbatim runs, D159 method: for 10 records spread across the feed, fetch the
cited source pages and compute the longest shared word run with `summary`, `trigger`,
`root_cause`, `detection`, `prevention`; also the 18 OpenAI-cluster records against
`alignment.openai.com`. This decides the free-text hold.
R8. `curl -si https://raw.githubusercontent.com/robots.txt | head -1` (expect 404);
`curl -sI` the release asset URL for rate-limit headers; read GitHub's current ToS
for bulk/automated access to raw content from the page's raw HTML.
R9. ID stability: download `incidents.json` for tags 2026.10, 2026.11, 2026.11.1,
2026.11.2, 2026.11.3 and `main`; `jq -r '.incidents[].incident_id'` each; `comm` the
sorted lists: removals or renames fail the "never renamed" claim. Also
`git log --diff-filter=D --name-only -- incidents/` and `--diff-filter=R`. Diff
2026.11.3 against `main` (1,527,570 vs 1,527,410 bytes) and record what changed.
R10. CVE existence for the 17 unmatched ids (cvelistV5 JSON or NVD API, structured):
which exist, which are in our NVD ingest window, which are not published.
R11. Whole-feed URL overlap, ledger-style: normalise (strip scheme, www, query,
fragment, trailing slash) all source URLs and intersect with every
`references[].url` in `data/incidents.json`; report rows sharing a URL, rows sharing
only a non-AIID primary URL, and how many land on `HIAI-` rows. Compare with my
sample (13/30 same-event) and the 31/181 floor.
R12. Byte check for the two files I wrote (no control characters; I typed none and
describe none by escape). **Not run by me.**
R13. Optionally read `.claude/` and `.github/workflows/` in the upstream repo (I did
not) to see what the auto-draft layer does and which model it calls.

## 10. Notes the foreman may want on the board

- INC-02434 / INC-02435 duplicate pair (CVE-2025-55284), not a D198 defect.
- NOTICE-DATA and `.reuse/dep5` counts ("thirteen") go stale on any ingest.
- Upstream DATASHEET (180) vs README (181) vs feed (181) disagree: a signal that
  the upstream docs lag its exports; a reason to pin a tag and re-measure it.

---

## Update 2026-12-20 (after gate-d198 bounce #1). Original text above is preserved; this update supersedes the named halves. Do-not-regenerate.

All measurements below are the gate's, from a full upstream clone (HEAD b5f98dad,
`export/incidents.json` 1,527,410 B, sha256 ef99a78d...), attested [A] by gate-d198
(gate, 2026-12-20). I have no shell and re-measured none of them.

**U1. Data-shape corrections** are inline at each passage (sections 0, 3, 4, 7, 8, 9; section 8 added after gate-d198 bounce #2).
Summary: CVEs are a top-level `cve` list (51 records have the key, 40 non-empty, 48
distinct ids), `cwe` on 46; `external_ids` only on 10 records (`aiid` 8,
`oecd_aim` 2); no `ghsa` key; extra fields `timeline` (97), `related_incidents`
(158), `last_updated` (110); 179 of 181 records have `mappings`, Klarna and
McDonald's have none, Sakana has `owasp_agentic: ["T6"]`. CVE overlap is 22 of 40;
18 CVE-backed records are unmatched (the missed one is kiro, CVE-2026-10591).

**U2. Deliberate exclusions on our side (supersedes the "corpus gap" bullet).**
CVE-2025-53773 and CVE-2026-42271 are in `data/issue88_remediation.json`
`exclude_suppress_source_ids`. `merge_and_dedupe` would silently drop 4 swarmproof
records (agenthopper, copilot-autoapprove, microsoft-litellm-ragflow-kestra,
poellm). **Any ingest spec must state this and decide it explicitly;** it overlaps
D199 (#88).

**U3. Overlap (supplements section 5).** Seeded sample, `Random(198)`, n = 30:
15 same-event, 1 parent-level, 14 no match, against my systematic 13/2/15. "About
half is not in the corpus" holds, and my 15 no-match calls held under a broader
keyword search (gate). Whole feed: 72 of 181 share a hard id or a normalised source
URL with us; 17 of those land on HIAI rows. URL+CVE matching found only 10 of the
16 overlapping records in the seeded sample, because AIID rows cite only
`incidentdatabase.ai/cite` URLs: **the ingest must NOT dedupe on URL alone**; it
needs AIID/OECD id joins and reviewed title matches too. My 31-of-181 "floor"
stands as a floor; the gate's 72 is the better whole-feed figure. *(Correction 2026-12-20, gate-d198 bounce #2 advisory: this overreads the 72. It is an unadjudicated pointer-overlap count, records sharing a hard id or a normalised source URL with us, including report-level URL shares, and it misses records held only as AIID rows; it is not an overlap rate.)*

**U4. Verbatim runs (replaces PENDING R7).** Measured on 23 records: longest shared
run 17 words (gym `detection`, Meta `trigger`, both quoted statements); 4 records at
12 words or more; none at 20 or more. Supports the free-text hold. Replace
"PENDING (R7)" in the section 7 draft row with this measurement.

**U5. Licence and terms (replaces PENDING R5, R6, R8 where stated).**
`LICENSE-DATA` is byte-identical to the CC BY 4.0 `legalcode.txt` (18,657 B): the
trailing `---` was a summariser artefact. `raw.githubusercontent.com/robots.txt` is
404, confirmed. No reference to `emmanuelgjr`, `genai_incidents` or
`genai-incidents` anywhere in upstream history (the search fires on `aiaaic`).

**U6. ID stability (replaces PENDING R9).** No ids removed across tags 2026.10 (63
records), 2026.11 (81), 2026.11.1 (148), 2026.11.2 (180), 2026.11.3 (181) and main
(181): no deletions or renames in history. `main` differs from 2026.11.3 only in
`2026-binance-internal-ai-tool-lateral-movement`, while `generated_at` is unchanged:
**pin by sha256, not by `generated_at`.** This is five months of history; the
policy is still a promise.

**U7. Auto-draft layer.** Upstream `autocurate.yml` is opt-in and dormant unless
`ANTHROPIC_API_KEY` is set; there is also `.claude/agents/incident-curator.md`.
Whether the layer ever ran is unmeasured. This weakens, but does not remove, my
"may be model-drafted" caution; the hold rests on U4 and on provenance being
unstated.

**U8. R10.** 8 of 8 unmatched CVEs spot-checked return HTTP 200 on
`cveawg.mitre.org`, so they are published ids (not wrong ids).

**U9. Recommendation: unchanged.** Facts + link only, hazards admitted per
INCLUSION gates, no upstream labels or prose, attach-before-add dedupe with joins
beyond URL, in-house adapter. The only additions are the explicit decision on the
two excluded CVEs (U2) and the join requirement (U3). The reply draft no longer
asserts any of this as our practice (defect 1).

**U10. R3/R4 (gate, 2026-12-20; added after gate-d198 bounce #2).** No `license`,
`rights`, `attribution`, `quote` or `excerpt` key anywhere in the raw feed, and no
quote field in any of its 589 sources.

**U11. Ruling (2026-12-21, user, D200; recorded on the board).** Option B: facts +
links only, built in-house by our pipeline-engineer; the reply goes on #148 after
the ruling, posted by the user. This record stays an evaluation; the ingest task
re-measures the pinned asset.
