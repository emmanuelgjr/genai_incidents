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
shell). This document contains no escape sequences typed as such; the two
`\u201c`-style sequences in the table are the literal six-character text for
curly quotes and should be replaced by plain quotes if a byte check objects. *(Foreman, 2026-12-23, before commit: those three sequences in the section 3 table were replaced by the real characters U+201C, U+201D and U+00A9.)*

## 10. Draft outreach (UNSENT; the user sends)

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
