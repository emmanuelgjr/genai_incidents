# genai_incidents: plan v2, "Useful"

**Written:** 2026-12-23 · **Replaces:** v1.1, kept unedited at
[docs/archive/MASTER_IMPROVEMENT_PLAN-v1.1.md](docs/archive/MASTER_IMPROVEMENT_PLAN-v1.1.md). Code comments and dated
documents that cite a `WS` task number mean v1.1.

## Goal

Someone doing AI security work can find a relevant case, trust its labels, and open its source in under a minute.
A task belongs in this phase only if it moves that goal.

## Where we start (measured 2026-12-23)

| Measure | Value |
|---|---|
| GitHub repo visitors, last 14 days | 49 unique |
| Hugging Face downloads (the hub's `downloads` figure) | 310 |
| Entries labelled `rce` from OECD alone | 1,372, of which 35 have a code or exploit term in the title |
| CVE entries carrying `LLM04`, `ASI04` and `AML.T0010` together | 7,311 |
| Severity ratings set by a rule or default, not a source | 6,559 of 16,033 |
| Entries whose attack vector is `other` | 4,571 of 16,033 |
| Gated tasks that bounced at least once (2026-10-06 to 11-29) | 51 of 75, with 81% of defects in prose |

## Tasks, in order

Review levels (R0 to R2) are defined in `CLAUDE.md`.

### U1 · Ship what is finished (R0 and R2, small)
- Merge PR #161 (MIT harm-severity evaluation). Documents only, CI green.
- Gate and merge the swarmproof import: branch `ws4/d200-swarmproof-ingest-2026-12-23`, 77 new entries (82 before its
  review; 5 were events already held).
- The two drafted replies on #148 and #88: posted 2026-12-23.
- **Done when:** both branches are merged and both issues have a reply.

### U2 · Rebuild the site around finding a case (R1, medium)
- Newest landmark cases and one-click views above the table; charts below it.
- A shareable link and record view for each entry, with copy-citation and report-an-error.
- Automatic labels marked as automatic; charts say they show collection, not frequency; an Atom feed and a sitemap.
- **Done when:** merged, the live site serves it, and axe, Lighthouse (90 or more) and the 380px check pass.

### U3 · Remove the false "remote code execution" labels (R2, medium) · ruled in D214, PR #164
`scripts/ingest_oecd_aim.py` matches the letters `rce` inside words such as "source" and "enforcement". The OECD
input is frozen (D114), so a plain re-run is not possible.
- One label-only change to the frozen file: match whole words only, and re-derive the labels from titles, the row's own
  codes and OECD's summary in git history. Only derived labels are published.
- **Done when:** no OECD-only entry is labelled `rce` because of letters inside another word; IDs and entry count are
  unchanged; the field-level delta is published; a test fails on the word "source".

### U4 · Stop default taxonomy codes on CVEs (R2, medium) · ruled in RU-02 and RU-03
Register items R33, R34 and R39. CVE rows get supply-chain codes by default, code-execution codes sit on rows that do not
execute code, and agentic (ASI) codes sit on rows with no agent. As ruled: supply-chain codes only on a supply-chain
signal, `AML.T0049` for exploitable apps, and ASI codes only on an agentic signal.
- **Done when:** the default is gone, the delta is published, and `make benchmark-atlas` shows no F1 drop over 2 points.

### U5 · Release v2.15.0 (R2, small)
One release gate, after U1 to U4.

### U6 · MIT harm severity (R2, medium) · ruled in D210
Schema field `harm_severity` (13 direct ratings plus the upstream highest score), never feeding `severity`; then the
import from the pilot API. That host answers 401 for robots.txt, so the import first needs its own reviewed, per-host
waiver.

### U7 · Tell the people who would use it (R0, ongoing)
The assistant drafts and the user sends: the OWASP GenAI Security Project, AIID, AVID, and two practitioner newsletters.
- **Done when:** five messages are sent.

### U8 · Measure the labels on the cases people read (R1, medium)
The user labels 100 seeded landmark entries for attack vector and severity. Publish the accuracy in
`docs/LABEL_QUALITY.md` and link it from the site. A second annotator (v1.1 WS2-T2) would strengthen this but does not
block it.

### U9 · Correct the severity taken from AIRI (R2, small) · approved 2026-12-25
`scripts/ingest_airi_navigator.py` reads AIRI's highest-severity score as 0 to 3, with 3 as `Critical`. The scale is 1 to 5.
So "Minor" (2) is published as `High`, "Substantial" (3) as `Critical`, and "Severe" and "Catastrophic" (4 and 5) fall
through to `Medium`. AIID-826, a teenager's suicide, scores 4 and was read as `Medium`. 1,382 entries carry an AIRI row.
- New mapping: 1 `Low`, 2 `Medium`, 3 `High`, 4 and 5 `Critical`. One severity-only change to the frozen AIRI file.
- The frozen file cannot tell 1 from 4 or 5, because all three became `Medium`. As approved, those scores come from
  AIRI's public page.
- Result on the U8 sample (99 entries): exact matches rise from 35 to 44, and entries off by two or more levels fall from 22
  to 15. This is the sample that exposed the problem, so it is not an independent test; the mapping follows AIRI's own
  level names, not the sample.
- **Done when:** a test fails on an unknown score instead of using `Medium`; IDs and entry count are unchanged; the
  field-level delta is published; and `docs/LABEL_QUALITY.md` says which release its figures describe.

### U10 · Checked attack cases count as landmark (R2, small) · approved 2026-12-25 (D216)
Security cases that were each checked against original reporting (`CASE-2026-` rows, PR #179) land in the feed, although they are the
kind of case people cite.
- Add them to the landmark rule in `_derive_tier`, the schema's `x-derivation`, `INCLUSION.md` section 5 and the public descriptions.
- Added by D218: an entry tagged `ai-evidence:suspected` has `medium` confidence at most, and Notta is imported.
- **Done when:** only `tier` and that `confidence` change, on exactly those entries; the published landmark count is updated everywhere; and no
  other entry moves.

### U11 · Try OWASP AIVSS on a small set (R2, small) · requested 2026-12-25 (D217)
[AIVSS v1.0](https://aivss.owasp.org) (OWASP, 2026-12-22, CC BY-SA 4.0) adjusts a CVSS v4.0 score for flaws in AI agents.
- Pilot on the 24 entries that have a CVSS v4.0 vector and an agent-related attack type. A person or an AI assistant judges the
  five metrics from the entry's sources, and the record says which. Use "insufficient evidence" instead of guessing.
- Store the version, vector, effect class, score and assessor in a separate field. It never feeds `severity`.
- **Done when:** each score is reproduced by OWASP's own calculator, a sample has been judged twice independently and the agreement is
  published, and the user has decided whether to go wider.

### U12 · Impact on every entry, with its evidence level (R2, large) · ruled 2026-12-25 (D219)
Every entry, landmark or feed, shows what supports its impact: sourced, rated, technical, typical or not assessed. Rule, first test and
pass marks: `docs/specs/impact-on-every-entry-2026-12-25.md`.
- Order: U6 (MIT ratings), then the `cia`, `compliance` and `losses` fields, then this.
- The attack-type table failed its first test, so it is not published on entries until it passes.
- **Done when:** every entry has a level; each published level meets its pass mark on entries not used to design it; the measured
  errors are published; and no surface presents a derived impact as something that happened.

### U13 · MIT AI risk domains as a field (R2, small) · ruled 2026-12-25 (D222)
Entries from the AI Incident Database carry MIT's risk domain only as a tag. Give it a proper field, filled only from the label the
source gives.
- **Done when:** every entry with the tag has the field and no other entry does; every surface says a model assigned it and we have
  not checked it; the old tags stay for one release; and `docs/TAXONOMIES.md` lists it.

## Success, checked 2027-03-31

| Measure | Now | Target |
|---|---|---|
| Unique repo visitors per 14 days | 49 | 150 |
| Outside users, citations or contributions gained | 0 | 3 |
| OECD-only entries labelled `rce` | 1,372 | 18 or fewer |
| Gated tasks that bounce | 68% | under 25% |

## Not now

These v1.1 tasks are paused, not cancelled. Pick one up when a real user needs it.

- **Three-file corpus split, schema v2 and the v3.0 break** (WS1-T1 to T3, WS3-T1 to T4, WS6-T8): breaks every current
  consumer.
- **Real TAXII server, STIX enrichment, release signing** (WS6-T3, WS6-T4, WS4-T8).
- **Two-annotator study** (WS2-T2): waiting on a second annotator. U8 is the smaller version.
- **Related-work table, notebooks, user registry** (WS7-T1, T2, T4): after U7 shows who is reading.
- **`GOVERNANCE.md` and a PII policy** (WS5-T1, T3): first after this phase, or at once if anyone asks for a takedown.

These v1.1 deliverables do not exist in the repo today: `GOVERNANCE.md`, `docs/PII_POLICY.md`, `docs/RELATED_WORK.md`,
`docs/CORPUS_MODEL.md`, `docs/SEVERITY_RUBRIC.md`, `docs/PIPELINE_THREAT_MODEL.md`, `docs/MIGRATING_TO_V3.md`,
`examples/`, `data/rejects.jsonl`, `data/merge_review_queue.json`, `data/ai_package_allowlist.json`,
`scripts/reconcile_upstream.py`.

The remaining audit findings stay ranked in
[docs/audits/repo-audit-2026-12/REGISTER.md](docs/audits/repo-audit-2026-12/REGISTER.md).

## Invariants

Numbers are unchanged from v1.1 because code and tests cite them.

| # | Rule | Status |
|---|---|---|
| 1 | Never headline-count incidents + vulnerabilities + capabilities as one number | Advisory (WS1-T3) |
| 2 | Every taxonomy mapping carries a method and confidence | Advisory (WS2-T3); `label_method` exists |
| 3 | Never delete an entry; set a status and tombstone | Active |
| 4 | `added` never changes; `updated` moves only on content change | Active |
| 5 | All HTTP(S) fetching goes through `ingest/common.py`; other network access is registered in `docs/INGESTION_CONDUCT.md` in the same PR | Active |
| 6 | Counts in docs come from `data/stats.json` | Active |
| 7 | Raw upstream text only in the full JSON | Advisory (WS3-T6) |
| 8 | No ATLAS benchmark F1 drop over 2 points | Active |
| 9 | IDs are append-only and never reused | Active |
| 10 | A new source adds its `docs/SOURCE_LICENSES.md` row in the same PR | Active |
