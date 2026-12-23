# D209 — Evaluation: MIT AI Incident Tracker harm-severity taxonomy

**Status: RECORD, dated 2026-12-23, do-not-regenerate.** Evaluation only. No
ingest code, data, schema or outreach was changed or sent. This file is a
dated record of what was found on 2026-12-23; later changes to the MIT pages
or to our posture get a dated supersede note, not a rewrite.

Author: license-auditor (WS0). No shell. Every fetch below used WebFetch
(markdown-converted, possibly truncated, answered by a small model) or
WebSearch. **Every absence below is method-suspect** (see section 9) and is
routed to red-reviewer for a raw-HTML check before it is relied on.

## 1. What the taxonomy is

> **Correction 2026-12-23, gate-d209 bounce #1 (original text below preserved;
> see Update section 13).** The category names, level names and rating
> structure are established, and this section misdescribes the structure.
> Levels: 1 Negligible, 2 Minor, 3 Substantial, 4 Severe, 5 Catastrophic (a
> natsec variant uses 5 = Critical). The 13 categories: Physical Harm,
> Psychological Harm, Infrastructure Damage, Property Damage, Financial Loss,
> Environmental Damage, Toxic or Malicious Content, Differential Treatment,
> Human and Civil Rights, Democratic Norms, Epistemic Harm, Privacy, Child
> Sexual Exploitation and Abuse (CSEA). Each category is rated
> `*SeverityDirect` and `*SeverityIndirect`, i.e. 26 ratings per incident.
> The arXiv conflict (10 vs 13 categories, 0-5 vs 1-5) is settled: the
> 10-dimension, 0-5 export is the legacy set (item 6 of section 13).

Source pages (WebFetch, 2026-12-23):
- https://airisk.mit.edu/ai-incident-tracker/harm-taxonomy
- https://airisk.mit.edu/ai-incident-tracker/harm-severity (same content)
- https://airisk.mit.edu/ai-incident-tracker/incident-view
- https://airisk.mit.edu/ai-incident-tracker (landing page)

Established (quoted or paraphrased from those pages):
- It rates "the severity of harm from each incident in the AI Incident
  Database" using an LLM pipeline "built and run by Arcola AI".
- 13 harm categories, each with five severity levels "from Negligible to
  Catastrophic". A search snippet of the tracker pages gives the numeric form:
  "scores ... ranging from 1 ('negligible') to 5 ('catastrophic')". The
  incident-view page embeds `"minSeverityHighest": "4"` and
  `"sortBy": "highestSeverityScore"` filter settings, so a per-incident
  "highest severity" figure exists in the tool.
- Ten categories "based on the CSET AI Harm Taxonomy"; three added:
  Psychological Harm, Epistemic Harm, Child Sexual Exploitation and Abuse.
- Rated per incident, per category. Incidents can cause several harm types,
  so counts overlap across categories. Individual incidents only; diffuse
  harms (e.g. labour displacement) are not captured.
- Incident view shows "how severe the harm is, across 13 categories of
  harm". A search snippet says the incident view also lists a confidence
  assessment per classification (unverified: I did not see it on the fetched
  page).

NOT established (the fetches did not return it; method-suspect):
- The names of the ten CSET-derived categories. The landing page names only
  "physical harm, property damage, financial loss, human rights" as examples.
  CSET's own page lists "harm to physical health or safety, financial loss,
  property damage, detrimental content, bias and differential treatment,
  violation of privacy, human and civil rights, or democratic norms", which is
  not a list of ten.
- The names and definitions of the three middle severity levels.
- Model name, prompt version, run date. The page states none of these.
- The classifier validation: the page says agreement with expert consensus is
  "comparable to agreement between two human experts"; the article is
  "forthcoming" (no title or link). The landing page separately says "a
  systematic validation study has not yet been completed" and that patterns
  "should be taken as indicative".
- A third-party paper (arXiv 2609.16004, "Measuring AI harms with
  multidimensional Lorenz Zonoids", CC BY 4.0) reports analysing an export
  "dated 10 June 2026 ... 1498 incidents", severity "0 to 5", ten harm
  dimensions, and direct/indirect/inferred pathways (search-engine summary
  only; the PDF body was compressed and unreadable to my tool). This is the
  only evidence that a downloadable export exists, and it also conflicts with
  the 13-category, 1-5 description (10 vs 13 categories; 0-5 vs 1-5). Treat
  the structure as UNVERIFIED and possibly versioned.

## 2. Where the per-incident ratings are published

> **Correction 2026-12-23, gate-d209 bounce #1 (original text below preserved).**
> "Dashboards only" and "no stable machine-readable URL" are REFUTED by raw
> bytes. There are two data channels (gate, 2026-12-23, [A]): (i) the
> harm-taxonomy page embeds a published Google Sheet
> (docs.google.com/spreadsheets/d/e/2PACX-1vSpCMLxgUTv7nxD2G05OGOOzhVy_kzlnAknKSzZHLppiHiBRRHhukmJW2p7VI8pBQ-n7SCB1-6C74cq/pubhtml?gid=1189599743)
> holding the level definitions, not per-incident data; (ii) the dashboards
> load per-incident JSON from
> https://airi-echarts-visualizations.vercel.app/api/data/incidents?src=incidents-arcola&chartType=incident-detail&incidentId=N
> (one probe: HTTP 200, application/json, 13,688 B). The AIID-snapshot
> question is answered NEGATIVE (section 13, item 2): the snapshot does not
> carry the ratings. Deterministic fetchability is still NOT established, but
> for different reasons than stated below: the API is undocumented, labelled
> pilot, re-synced nightly and has no stated terms, not "no endpoint exists".

Findings, by source type:
- **airisk.mit.edu tracker pages** (rendered HTML, WebFetch): dashboards only.
  The landing, incident-view and harm-taxonomy pages show "no download or
  export button", no CSV/JSON/XLSX/Sheet/GitHub/API link. Absence, WebFetch
  of rendered HTML: METHOD-SUSPECT. Dashboards may be client-rendered
  (the page embeds a JSON filter block), so the data may load from an
  endpoint a markdown conversion cannot show.
- **AIID snapshot** (`classifications_MIT.csv`, read by
  `scripts/ingest_aiid_snapshot.py:206,369`): our ingest reads only
  `Incident ID` and `Risk Domain`. AIID's page
  https://incidentdatabase.ai/taxonomies/mit/ lists these fields: Risk
  Domain, Entity, Timing, Intent, Additional Subdomains, Risk Subdomain,
  Prompt Version, Revision, Human Corrected. **No harm-severity field is
  listed there.** WebFetch, rendered HTML: METHOD-SUSPECT.
  The same page states (verbatim) "Since November 2026 these
  classifications are refreshed automatically from the Arcola AI platform's
  classifier." So AIID's MIT classification is already produced by the same
  vendor, and **Prompt Version / Revision / Human Corrected** are the
  provenance fields AIID itself exposes for that classifier. Whether the
  harm-severity ratings are a second AIID taxonomy in the snapshot (a
  separate `classifications_*.csv`) is **unknown**: the snapshot page
  (https://incidentdatabase.ai/research/snapshots/) "does not list the
  individual files inside each archive", and I cannot list the archive.
- **AIID taxonomy index** https://incidentdatabase.ai/taxonomy/ lists three
  taxonomies (CSETv1, GMF, MIT AI Risk Repository); harm severity is not
  among them. Same method caveat.
- **AIID Excel export** (`AIID_Excel_Export-<date>.xlsx`, "combines all
  numbered incidents with many of their taxonomy classifications"): contents
  unknown; not downloaded.
- **Third-party export** (arXiv 2609.16004): an export existed on 2026-06-10;
  provenance and URL unknown.

Deterministic fetchability: **not established.** No stable machine-readable
URL for the severity ratings was found. The only sanctioned bulk channel we
already use (the AIID weekly snapshot) may or may not contain them.

## 3. Licence and terms

> **Correction 2026-12-23, gate-d209 bounce #1 (original text below preserved).**
> The claim below that no page says the classification dataset is covered is
> REFUTED. The landing page's schema.org JSON-LD has WebPage.about =
> {"@type":"Dataset","name":"AI Incident Tracker","creator":"MIT FutureTech","description":"A classification database of more than 1,400 real-world AI incidents from the AI Incident Database, categorized by risk, cause, harm, severity, and other relevant dimensions using AI Risk Repository taxonomies.","isBasedOn":["https://incidentdatabase.ai/","https://airisk.mit.edu/risks"],"license":"https://creativecommons.org/licenses/by/4.0/"}
> (gate, 2026-12-23, [A]). UNKNOWN may survive only on these stated grounds:
> "1,400+" points at the legacy set, not clearly the 1,898-record pilot; the
> output is Arcola vendor output; and the transitive AIID share-alike question
> remains (isBasedOn names AIID). The API host's robots.txt returns HTTP 401
> (a Vercel "Preview access" page), so its robots policy is unknown and no
> terms are stated. Flag for the WS0 record, out of D209's scope: AIID Terms
> also say "nor may you modify or create derivative works from the material,
> without our express permission".

All quoted 2026-12-23 via WebFetch (rendered pages).

| Surface | Verbatim | URL |
|---|---|---|
| Tracker footer | "Data from the AI Risk Initiative is licensed under CC BY 4.0" | https://airisk.mit.edu/ai-incident-tracker/harm-taxonomy |
| About | "Our work is free to use and openly available, and most of our outputs are published under a CC BY 4.0 licence" | https://airisk.mit.edu/about |
| About, tracker | "Developed in collaboration with the AI Incident Database." No separate licence statement for tracker data | https://airisk.mit.edu/about |
| AIID Terms | "The following database collections are licensed under the Creative Commons attribution share-alike license"; "classifications: All the taxonomic classifications of incident records."; "taxa: Metadata describing the taxonomies of the classifications collection." | https://incidentdatabase.ai/terms-of-use/ |
| AIID Terms, bots | "“High-volume” means of accessing the Site, including but not limited to bots and spiders, are prohibited." | same |
| AIID Terms, commercial | "You are not allowed to sell or commercially exploit any aspect of the Site without express permission of RAIC." | same |
| AIID snapshot licence.txt | "Unless otherwise noted, the database is shared under (CC BY-SA 4.0)." (quoted in SOURCE_LICENSES 1.2a, 2026-07-18; not re-fetched today) | docs/SOURCE_LICENSES.md:126 |
| CSET page | "©2026 Center for Security and Emerging Technology. All Rights Reserved." No other reuse terms | https://cset.georgetown.edu/publication/adding-structure-to-ai-harm/ |

robots.txt: https://incidentdatabase.ai/robots.txt returned HTTP 404 (WebFetch);
https://airisk.mit.edu/robots.txt returned only two Sitemap lines in the
converted content (no Disallow seen; method-suspect). Neither is a ToS.

Analysis (conservative; claims fewer rights):
1. **Two possible licence regimes, and which applies depends on the
   channel.** If the ratings come from the AIID snapshot, they are AIID
   "classifications", which AIID's Terms license under CC BY-SA 4.0, the same
   grant as our dataset (LICENSE-DATA is CC BY-SA 4.0 since D191;
   LICENSE-DATA line 1 reads "Attribution-ShareAlike 4.0 International").
   Compatible, with attribution. If they come from airisk.mit.edu, the stated
   grant is CC BY 4.0 for "Data from the AI Risk Initiative", which is
   one-way compatible into a CC BY-SA 4.0 dataset (CC BY material may be
   included in a BY-SA collection with attribution). But neither page says the
   *classification dataset* is covered; "most of our outputs" is not "all".
   Per the standing rule that ambiguity is never resolved in our favour, the
   MIT-site channel is **UNKNOWN for the classification data specifically**.
2. **The CSET lineage is a taxonomy, not data we would copy.** Our 3.2 row
   (docs/SOURCE_LICENSES.md:387-395) resolves CSET-AIID under a single
   hand-authored reference entry, with a tripwire: if CSET-derived entries
   grow beyond that, the row reopens as UNKNOWN and outreach must precede
   shipping. Using MIT's per-incident ratings means storing category names and
   level names derived from CSET's harm categories. Category *names* are
   short phrases/ideas (low exposure; US Circular 33 posture used in E23),
   but this is a scope growth on the CSET lineage and **should be put to the
   user as a tripwire decision, not assumed resolved.** CSET's copyright
   notice is all-rights-reserved; the repo is `license: null` per 3.2.
3. **The ratings were produced by a vendor's (Arcola AI) LLM pipeline.** No
   page states who owns the output or under what licence beyond MIT's CC BY
   line and AIID's CC BY-SA terms. Unverified.
4. **Scrape channel.** AIID Terms prohibit "high-volume" bot access. Scraping
   per-incident tracker pages would repeat the retired 1.2 scrape (SOURCE_LICENSES
   1.2, RETIRED 2026-07-18). Not recommended on any option. The only channel
   this audit would treat as sanctioned is the AIID snapshot, and only if
   verified to contain the ratings. airisk.mit.edu ToS: not located
   (WebFetch only; method-suspect).
5. **Transitive share-alike (open item, SOURCE_LICENSES 1.4):** the AIRI
   Navigator row is UNKNOWN on whether AIID's share-alike applies to
   AIID-derived fields MIT wraps, with outreach sent and awaiting reply. The
   tracker severity data is the same class of MIT wrap of AIID content and
   inherits that open question if taken from MIT rather than AIID.

## 4. Label provenance and quality risk

> **Correction 2026-12-23, gate-d209 bounce #1 (original text below preserved).**
> "Model and prompt version not stated" is REFUTED: the API exposes them per
> incident. Incident 1, Arcola: model "gemini-3.5-flash", promptVersion
> "aiid.v2.1", classifiedAt 2026-09-27T02:22:08.351Z, confidence "High". The
> legacy set: model "anthropic/claude-sonnet-4", promptVersion null. Available
> provenance fields: model, promptVersion, classifiedAt, confidence.
> **Version drift is measured:** incident 1 maliciousContentSeverityDirect is 3
> in the legacy set (and in arXiv Table 2) but 2 in the Arcola pilot;
> highestSeverityScore is 3 vs 2. The same incident changes rating between
> upstream versions, so a retrieval date and set name are mandatory
> provenance. Any ingest takes numeric/enum fields only: the payload also
> carries summary, domainJustification, *HarmCaused and causalJustification
> LLM narrative text, which must not be copied (the AIID description rule).

Facts: LLM-assigned; model and prompt version not stated on the pages;
validation article unpublished; AIID's analogous MIT classification carries
`Human Corrected: False` on nearly all rows (D189-F1: 459 of 460 changed rows,
per foreman; I did not re-derive). D189-F1 is OPEN at PROGRESS.md:374 and
documents a tag-to-classifier coupling that moved `corpus`.

If ever ingested, each row must record, at minimum:
`harm_severity.method = "llm-upstream"`, `source = "MIT AI Incident Tracker
(AIID snapshot|airisk.mit.edu)"`, `upstream_model` and `upstream_prompt_version`
(only if the source exposes them; else the literal value `not-stated`),
`upstream_revision` and `upstream_human_corrected` (if AIID exposes them),
`retrieved` date, snapshot sha256 (the existing
`ingest/aiid_full.provenance.json` pattern), and `confidence` = `not-provided`
(invariant 2 requires {method, confidence}; do not invent a number).

Isolation requirements (D189-F1 / D120 / D156a):
- The new field must be written by an ingest step that has **no read path**
  into `severity`, `corpus`, `tier`, `quality_tier`, `attack_vector`,
  taxonomy codes or tags, and no classifier or heuristic may take it as input.
  Concretely: no `harm-severity:*` tag (D189-F1 arose from tag text feeding
  the classifier); store as a structured field only.
- The weekly D120 per-field change report and the D156a per-entity flip check
  must list it as a declared field, and a pre/post field-level delta (working
  agreement 2) must show 0 changes to every existing field. Input that makes
  the isolation check fail: a build where any existing row's `severity` or
  `corpus` differs after the ingest is added.
- Because the upstream labels are re-classified automatically (AIID says the
  classifier is refreshed; `Revision` increments), values will drift week to
  week unreviewed. A refresh must not silently overwrite: either pin to a
  retrieval date or surface changes in the D120 report.

## 5. Coverage and what "ranking" can mean

> **Correction 2026-12-23, gate-d209 bounce #1 (original text below preserved).**
> Coverage measured (gate, 2026-12-23, [A]): our 1,688 AIID-linked rows cite
> 1,769 distinct AIID ids, and all 1,769 are in the snapshot's 1,899 MIT ids,
> so coverage of our AIID subset is essentially complete (the proxy is AIID's
> MIT set; Arcola has 1,898 records). The tracker's "1,600" (hero text) and
> "more than 1,400" (JSON-LD) are stale against 1,898. The roughly 10% corpus
> share holds. Row figure: 16,074 is the `data/incidents.json` ROW count;
> stats `incident_count` is 16,033 (invariant 6). Upstream already publishes
> highestSeverityScore ("Highest Direct Severity, Negligible to Catastrophic
> (in any single category)") and severitySumDirect.

- Per the foreman (not re-derived by me, no shell): 16,074 rows; 1,688 carry
  an `AIID-` source id; 1,687 carry a `mit-risk-domain:*` tag. The tracker
  itself says it classifies "1,600" incidents (landing page), "more than
  1,300" (search snippet) and the third-party export had 1,498; so coverage
  is at most about 1,600 AIID incidents and probably fewer, and AIID has more
  incidents than that. A cross-check of AIID IDs the tracker covers against
  our 1,688 is not possible without the data.
- CVE, GHSA, OSV, ATLAS, garak, promptfoo, vendor and AIAAIC rows: nothing
  (about 90% of the corpus).
- A "ranking" would be valid only within the AIID-sourced subset and only
  as "how severe MIT's LLM rated the harm", on a 5-level ordinal scale per
  harm category. Different harm categories are not commensurable (a 4 in
  Epistemic Harm vs a 4 in Physical Harm), and a "max across categories" is a
  convenience ordering, not a measure. It cannot be compared with our
  `severity` (CVSS-derived or heuristic) or with CVE ratings, and must never be
  merged into a corpus-wide ranking (invariant 1 spirit; WS2-T5 forbids bare
  max()). Ties will be extensive: five levels.

## 6. Representation options (for the user to rule on)

> **Correction 2026-12-23, gate-d209 bounce #1 (original text below preserved).**
> Option (a)'s shape is revised: ratings are per category AND per pathway
> (Direct and Indirect), so `harm_severity` would be
> `{category: {direct: 1-5, indirect: 1-5}}`, with provenance fields from
> section 4's correction; direct, indirect or both is a user question
> (section 14). Option (b) is revised: upstream already publishes a
> direct-only max (highestSeverityScore) and severitySumDirect, so ours need
> not be derived; it would be a copied upstream field with the same
> provenance. Options (c) and (d) are unchanged.

Schema is owned by schema-architect (sole writer of the schema directory). Any
field needs DATA_DICTIONARY, STIX/MISP/HF export decisions and a field delta.

**(a) New separate field `harm_severity`** = `{category: level}` plus provenance
object, populated only from the source, never mixed into `severity`.
- For: honest, additive, isolates D189-F1 risk, keeps per-category detail.
- Against: new schema field and four export decisions; only about 10% of rows
  populated; shipping CSET-derived category names triggers the 3.2 tripwire;
  weekly drift; licence of the channel unresolved.

**(b) (a) plus a derived `harm_severity_max`** for sorting.
- For: gives the user the single "ranking" they asked for.
- Against: max across incommensurable categories; ties; a derived number
  invites readers to compare with `severity`; derived from unvalidated LLM
  labels, so provenance must say `method: derived-max`.

**(c) Map into `severity`.** **Strong objection; not recommended.** D189-F1
is exactly this class of failure (unreviewed upstream LLM label moving an
existing field); WS2-T5 requires severity to be rubric-derived, never a bare
max of source values (`MASTER_IMPROVEMENT_PLAN.md:157-159`); invariant 2 would
need a validated mapping with confidence; the 6,874/5,996/2,728/476 severity
distribution would shift without a measured basis; it would change published
fields for about 1,688 rows.

**(d) Decline or defer** until (i) the channel and licence are verified,
(ii) MIT publishes the validation article and model/prompt versions, (iii)
the WS2-T5 rubric exists. No cost to current rows.

## 7. Draft SOURCE_LICENSES row (HELD; not in the live file; invariant 10)

### X.Y MIT AI Incident Tracker harm-severity ratings (DRAFT, NOT INGESTED)
| Field | Value |
|---|---|
| License | **UNKNOWN for the classification data.** MIT: "Data from the AI Risk Initiative is licensed under CC BY 4.0" (https://airisk.mit.edu/ai-incident-tracker/harm-taxonomy, 2026-12-23); "most of our outputs are published under a CC BY 4.0 licence" (https://airisk.mit.edu/about). If sourced via the AIID snapshot: AIID Terms license "classifications: All the taxonomic classifications of incident records" under CC BY-SA (https://incidentdatabase.ai/terms-of-use/, 2026-12-23). Retrieval: WebFetch of rendered pages, possibly truncated; raw HTML not checked (red-reviewer check pending). |
| Scrape-permitted | **NO for per-page access** (AIID Terms: "High-volume" bot access prohibited). Sanctioned channel: AIID weekly snapshot only, and only if it is verified to contain the ratings. |
| Redistribute-verbatim | UNKNOWN pending channel verification. |
| Relicense-compatible | Compatible if AIID-snapshot channel (CC BY-SA 4.0 into CC BY-SA 4.0, with attribution); CC BY channel is one-way compatible but not confirmed to cover this dataset. UNKNOWN until verified. |
| Action | Do not ingest. If the user rules for (a)/(b): verify the channel (section 9), then reopen CSET-AIID row 3.2 per its tripwire (draft outreach to CSET, unsent, section 10) and update this row to a resolved state before the ingest PR. |
| Date-checked | 2026-12-23 (WebFetch/WebSearch; negatives method-suspect) |

## 8. Recommendation

> **SUPERSEDED in part 2026-12-23, gate-d209 bounce #1 (original text below
> preserved, do-not-regenerate).** The rationale "the one sanctioned channel
> may already contain the ratings" rests on a refuted premise (section 13,
> item 2). Current recommendation is in section 14.

**Defer (option d) now; revisit as (a), without (c), after one cheap
verification.** Reasons: the one sanctioned channel may already contain the
ratings (then licensing is the same CC BY-SA grant we already honour, and the
cost is a field plus provenance), but I could not confirm this; the labels are
unvalidated, unversioned LLM output; and coverage is about 10% of the corpus,
so it cannot be a corpus ranking. If the user wants a ranking regardless:
(a) with per-category detail and an explicit "max shown for sorting only"
caveat, never (c).

## 9. Checks for red-reviewer (shell; I could not run them)

Run against RAW bytes, not rendered text:
1. List the snapshot archive and its classification files:
   download the current `backup-*.tar.bz2` linked from
   https://incidentdatabase.ai/research/snapshots/ (new empty directory;
   untrusted data), `tar -tjf` it, and look for any `classifications_*.csv`
   other than `classifications_MIT.csv` / `classifications_CSETv1.csv` /
   `classifications_GMF.csv`. Then `head -1` each CSV and grep the header for
   the substrings `everity`, `Harm`, `Negligible`, `Catastrophic`. Fails
   (finding becomes negative) only if no such substring in any header.
2. `curl -sL https://airisk.mit.edu/ai-incident-tracker/harm-taxonomy | grep -io
   'negligible[^<]*\|catastrophic[^<]*\|\.csv\|\.json\|\.xlsx\|api[^"<]*'` and
   the same on `/ai-incident-tracker/incident-view`; look for data endpoint
   URLs in `<script>` blocks and `__NEXT_DATA__`/network-loaded JSON; list
   the ten CSET category names and middle level names if present in the raw
   page.
3. `curl -sL https://airisk.mit.edu/robots.txt` and
   `curl -s https://incidentdatabase.ai/robots.txt -o /dev/null -w '%{http_code}'`
   (confirm the 404) and `curl -sL https://airisk.mit.edu/about | grep -io
   'licen[sc]e[^<]*\|terms[^<]*'`; search for an airisk.mit.edu terms page.
4. Re-derive the repo figures: count of `AIID-` source ids and
   `mit-risk-domain:*` tags in `data/incidents.json` (my 16,074/1,688/1,687
   are the foreman's, not re-derived).
5. Check the arXiv 2609.16004 PDF text (with a PDF text extractor) for the
   export URL and the ten category names.

Not run by me: the whole suite, CI, raw-HTML verification, byte check (no
shell). [Correction 2026-12-23, gate-d209 bounce #1: the claim "contains no
escape sequences typed as such" was false as first written, and "the two" was
the wrong count; the foreman replaced three. The text below is the original.]
This document contains no escape sequences typed as such; the two
`\u201c`-style sequences in the table are the literal six-character text for
curly quotes and should be replaced by plain quotes if a byte check objects. *(Foreman, 2026-12-23, before commit: those three sequences in the section 3 table were replaced by the real characters U+201C, U+201D and U+00A9.)*

## 10. Draft outreach (UNSENT; the user sends)

> **Correction 2026-12-23, gate-d209 bounce #1 (original text below preserved).**
> The draft addressee and wording are overtaken. SOURCE_LICENSES 1.4 (AIRI
> Navigator) was retired by D108 (2026-10-13), but its 2026-07-29 email to
> airisk@mit.edu already asked for a sanctioned export or API, with no reply on
> record. A follow-up should cite that email and use that address, and should
> ask about the Vercel API (airi-echarts-visualizations.vercel.app) and the
> published Sheet: terms, stability, and whether the 1,898-record "pilot"
> set is the intended public release. Question (1) below (does a downloadable
> dataset or snapshot exist) is now answered by measurement: the snapshot does
> not carry the ratings.
> *(Correction 2026-12-23, gate-d209 bounce #2 (applied by the foreman under user ruling D210): question (1) is answered only for the AIID channels measured, the weekly snapshot and the AIID Excel export (`AIID_Excel_Export-20261221.xlsx`, 2,737,510 bytes, gate read 2026-12-23: 1,897 incidents and 59 columns, MIT block of 5 columns, 0 "Catastrophic" and 0 "Arcola"). Whether MIT publishes or provides an export is OPEN: arXiv 2609.16004 used an "export dated 10 June 2026, which contains 1498 incidents" whose source is unknown. Keep question (1) in the email.)*

To: MIT FutureTech / AI Risk Initiative (contact via the form linked on
airisk.mit.edu) and info@incidentdatabase.ai (AIID's stated address for
licence clarification).

> Subject: Reuse terms for AI Incident Tracker harm-severity ratings
>
> We maintain an open dataset of AI incidents and vulnerabilities under CC
> BY-SA 4.0 and would like to cite, with attribution, the per-incident
> harm-severity ratings shown in the AI Incident Tracker. Three questions:
> (1) Are the ratings published as a downloadable dataset or via the AIID
> snapshot, and where? (2) Are they covered by the CC BY 4.0 statement on
> airisk.mit.edu, or by AIID's CC BY-SA terms for classifications? (3) Which
> model and prompt version produced a given rating, and is there a stable
> revision identifier we can record? We would not alter or reinterpret the
> ratings and would record them as upstream, LLM-generated and unreviewed.

CSET (only if the user rules for (a)/(b) and the tripwire in 3.2 fires): draft
a separate short request asking whether the harm category names and level
descriptors may be reproduced as field names/values with attribution. Not
drafted here because it depends on question 1 below.

## 11. Questions for the user

> **SUPERSEDED in part 2026-12-23, gate-d209 bounce #1 (original text below
> preserved).** Question 3 is moot (the snapshot check was run and is
> negative); question 4 (outreach) is the live branch; a direct/indirect
> question is added. Current questions are in section 14.

1. Do you want to proceed at all, given about 10% coverage and unvalidated LLM
   labels (defer vs build)?
2. If proceed: (a) per-category only, (b) with a sorting max, or both? (c) is
   advised against.
3. Is it acceptable to hold ingest until red-reviewer verifies whether the
   AIID snapshot contains the ratings, since that decides licence channel and
   whether any outreach is owed?
4. If ratings are found only on airisk.mit.edu: do you authorise outreach
   (section 10), given scraping is not an option?
5. Does shipping CSET-derived category names count as scope growth that
   reopens SOURCE_LICENSES 3.2 (my reading: yes, as a tripwire decision)?
6. Is the "ranking" intended to be corpus-wide? It cannot be; confirm that an
   AIID-subset-only ranking is acceptable.

## 12. Premises of the brief I could not confirm

- "No download URL on those two pages": confirmed on four pages (landing,
  harm-taxonomy, harm-severity, incident-view), all WebFetch, method-suspect.
- "Severity is assigned by an LLM pipeline built and run by Arcola AI":
  confirmed on harm-taxonomy and incident-view pages.
- The brief says AIID's MIT classification is `Human Corrected: False` on
  459 of 460: not re-derived by me.
- AIID's MIT taxonomy page says classifications are Arcola-refreshed "Since
  November 2026"; I quote it as written and did not independently date it.

## 13. Update 2026-12-23, gate-d209 bounce #1: gate measurements

Attribution: every figure here is "(gate, 2026-12-23)" and is [A] attested: I
did not measure it (no shell); the foreman string-checks it. Raw-byte checks
(curl, raw HTML/JS, the AIID snapshot, pdftotext of the arXiv PDF) refuted
several absence findings above, as the method caveats in section 2 warned.

1. **Two data channels exist.** A published Google Sheet embedded on the
   harm-taxonomy page (docs.google.com/spreadsheets/d/e/2PACX-1vSpCMLxgUTv7nxD2G05OGOOzhVy_kzlnAknKSzZHLppiHiBRRHhukmJW2p7VI8pBQ-n7SCB1-6C74cq/pubhtml?gid=1189599743)
   holds level definitions (the 10 originals, one header spelled
   "Human/Civil Rights", with per-level definitions), not per-incident data.
   The dashboards load per-incident JSON from
   https://airi-echarts-visualizations.vercel.app/api/data/incidents?src=incidents-arcola&chartType=incident-detail&incidentId=N
   (one probe: HTTP 200, application/json, 13,688 B). `/api/sync-status`
   lists "incidents-arcola": recordCount 1898, "AI incident classifications
   mirrored from Arcola AI (pilot)", lastUpdated 2026-12-23T00:01Z, nightly
   cron; a legacy "incidents" dataset has recordCount 1497. The host's
   robots.txt returns HTTP 401 (a Vercel "Preview access" page): policy
   unknown; no terms stated.
2. **The AIID snapshot does NOT carry the ratings (measured negative).**
   Archive backup-20261221100610.tar.bz2: 170,315,619 B, sha256 e211a709....
   Classification namespaces: MIT 1899, GMF 326, CSETv1 214 (+ annotators),
   CSETv0 100. MIT docs carry only Risk Domain, Risk Subdomain, Entity,
   Intent, Timing, Additional Subdomains, Prompt Version, Revision and Human
   Corrected. "Catastrophic", "Epistemic", "Child Sexual" and "Arcola" occur 0
   times in the classifications bson; the severity hits are CSETv0's own
   Severity field.
3. **Names (from embed.js).** Levels: 1 Negligible, 2 Minor, 3 Substantial,
   4 Severe, 5 Catastrophic (natsec variant: 5 = Critical). Categories: the 13
   listed in the section 1 correction.
4. **Structure.** `*SeverityDirect` and `*SeverityIndirect` per category (26
   ratings per incident); also highestSeverityScore ("Highest Direct
   Severity, Negligible to Catastrophic (in any single category)"),
   severitySumDirect, and per-category LLM free text (`*HarmCaused`).
5. **Provenance fields exist.** Incident 1, Arcola: model "gemini-3.5-flash",
   promptVersion "aiid.v2.1", classifiedAt 2026-09-27T02:22:08.351Z, confidence
   "High". Legacy set: model "anthropic/claude-sonnet-4", promptVersion null.
6. **arXiv settled (pdftotext of 2609.16004 section 4).** "export dated 10
   June 2026, which contains 1498 incidents"; ten dimensions; pathways
   "direct, indirect, and inferred"; "the observed rating scale runs from 0 to
   5" (0 = absence). That is the legacy set. **Version drift:** incident 1
   maliciousContentSeverityDirect is 3 in the legacy set (and in arXiv Table
   2) but 2 in the Arcola pilot; highestSeverityScore is 3 vs 2.
7. **Licence signal.** Landing-page JSON-LD names the tracker a Dataset with
   license https://creativecommons.org/licenses/by/4.0/ (quoted in the
   section 3 correction). Remaining UNKNOWN grounds: "1,400+" points at the
   legacy set; Arcola vendor output; transitive AIID share-alike.
8. **Coverage.** 1,688 AIID-linked rows cite 1,769 distinct AIID ids, all in
   the snapshot's 1,899 MIT ids; Arcola has 1,898 records; about 10% of the
   corpus. The row count 16,074 is `data/incidents.json` rows; stats
   `incident_count` is 16,033.

Effect on the section 7 held row: replace "neither page says the
classification dataset is covered" with the JSON-LD quote; the License cell
stays UNKNOWN on the three grounds in item 7 only; the Scrape-permitted cell
must add that the Vercel API has no stated terms and an unknown robots policy
(401), so it is not a sanctioned channel until MIT says so. The Action cell's
"if sourced via the AIID snapshot" branch is dead: the snapshot does not carry
the ratings.

## 14. Current recommendation and questions (re-derived 2026-12-23, bounce #1)

**Recommendation: defer (option d) pending MIT's reply; if the user wants
it built, option (a) only, in its revised per-category, per-pathway shape,
sourced from the API after written confirmation of terms; never (c).**
Re-derivation: (i) the AIID snapshot, our only sanctioned bulk channel, does
not contain the ratings, so the "free" licence path is gone. (ii) The data
is retrievable only from an undocumented, pilot-labelled Vercel API *(Correction 2026-12-23, gate-d209 bounce #2 (applied by the foreman under user ruling D210): read "of the channels measured, is found only at")* re-synced
nightly, with no terms and an unreadable robots policy; the AIID Terms'
bot prohibition covers AIID's site and is not a ruling on this host, but we
have no permission either, so scraping 1,769 incident URLs without a reply is
not a conservative act. (iii) Ratings drift between upstream versions (a
measured 3 to 2 change on one incident), so any copy is a dated snapshot.
(iv) A CC BY 4.0 Dataset declaration exists on the landing page, which is
meaningful positive evidence, but is UNKNOWN-surviving on the three grounds
above. (v) Provenance is now recordable (model, promptVersion, classifiedAt,
confidence), which removes the earlier honesty obstacle. (vi) CSET-lineage
category names remain a 3.2 tripwire decision. (vii) Coverage of our AIID
subset is essentially complete, so the benefit is real but is confined to
about 10% of rows.

Questions for the user (replace section 11):
1. Authorise outreach (draft, unsent, section 10 with its correction: cite the
   2026-07-29 email to airisk@mit.edu and ask about the API and Sheet terms)?
   This is the live branch; the snapshot question (old Q3) is moot.
2. If the user wants to proceed before a reply, is the JSON-LD CC BY 4.0
   Dataset declaration enough to ingest numeric/enum fields only, or must MIT
   confirm in writing first? (My conservative reading: confirm first.)
3. Direct pathway only, indirect only, or both (26 ratings per incident)?
4. Store upstream's highestSeverityScore as a copied field, or none? (Not
   derived by us; direct-only; labelled as upstream.)
5. Does shipping CSET-derived category names count as scope growth reopening
   SOURCE_LICENSES 3.2 (my reading: yes, a tripwire decision)?
6. Which upstream set: the Arcola pilot (1,898, model gemini-3.5-flash) or the
   legacy set (1,497, claude-sonnet-4, 0-5 scale)? They disagree on the same
   incident, so the choice must be recorded in each row.
7. The ranking cannot be corpus-wide; confirm an AIID-subset-only ranking is
   acceptable.

Not run by me in this bounce: any shell check, the suite, CI, byte check;
all section 13 figures are the gate's, not mine. New check to name: the
foreman's string-check of section 13 against the gate's report; it fails if
any quoted string (the Sheet URL, the API URL, the JSON-LD block, the model
and promptVersion values) differs by one character.

## 15. Update 2026-12-23 (Correction 2026-12-23, gate-d209 bounce #2 (applied by the foreman under user ruling D210))

AIID Excel export, measured by gate-d209 (reviewer read, not ingest): `AIID_Excel_Export-20261221.xlsx`, 2,737,510 bytes, from the snapshot index's R2 link. Incidents sheet: 1,897 incidents, 59 columns; its MIT block is Risk Domain, Risk Subdomain, Responsible Entity, Intent and Timing; "Catastrophic" and "Arcola" occur 0 times in the Incidents and Data Dictionary sheets (the few "severity" and "Negligible" hits are words in incident text). The AIID Excel channel is negative, like the snapshot. Section 13 item 2's "CSETv0's own Severity field" should read 100 CSETv0 hits plus 1 CSETv1 hit (not a severity field) (gate advisory).

User ruling D210 (2026-12-23), recorded on the board: build now from the pilot API (not this document's DEFER recommendation), in the shape of the 13 direct ratings plus upstream `highestSeverityScore`, as a separate field that never feeds `severity`. This record stays the evaluation; it is not regenerated.
