# Board

Plan: [MASTER_IMPROVEMENT_PLAN.md](MASTER_IMPROVEMENT_PLAN.md). Only the main session writes here.
Earlier log, unedited: [2026-10-04 to 2026-12-23](docs/board-archive/PROGRESS-log-2026-10-04-to-2026-12-23.md) ·
[to 2026-10-04](docs/board-archive/PROGRESS-log-to-2026-10-04.md). A `PROGRESS.md` line number or D-number cited in code
or a dated document refers to those logs.

**Keep it short.** One row per task and one line per event. Record a gate verdict as PASS or BOUNCE, the commit, the CI
run and the numbered defects. Long evidence goes in `docs/audits/`. Archive this file when it passes 300 lines.

## Tasks

| Task | Status | Next step |
|---|---|---|
| U1 finish D209 | **Done** 2026-12-23: PR #161 merged as `f9e90b62` | - |
| U1 finish D200 | **Merged** as `c97e1bc4` (#168), all checks green on `7fcdec1f`. R2 gate: BOUNCE on `a1819351` (3 duplicate rows), PASS on `7fcdec1f`. 77 new rows, 100 records attached | Done |
| U1 replies | **Done** 2026-12-23: posted on #148 and #88 | - |
| U2 site | **Done** 2026-12-23: PR #165 merged as `b39fe317` (contains #162) | - |
| U3 false `rce` labels | **Done** 2026-12-23: PR #164 merged as `bf7b49a1` | - |
| U4 CVE default codes | **Merged** as `2eb8ff35` (#169), all 11 checks green on `38d3066b`. R2 gate: BOUNCE on `d05fb9f8` (3 defects), PASS on `38d3066b`. 8,037 rows changed, same ID set, 2,401 lost every code. Known miss: `grunt-autogen-bemdecl` gets ASI codes from the word "autogen" | Done |
| U5 release v2.15.0 | **Released** 2026-12-24, approved by the user. Merged as `b77b0a42` (#170), all 11 checks green on `a86e2700`, main green on the merge. Gate: BOUNCE on `f1705179` (5) and `46c86f04` (1, ruled by the user), PASS on `a86e2700`. Checked after publishing: GitHub Release body and 9 assets against `SHA256SUMS`, PyPI install, Hugging Face card, Zenodo `10.5281/zenodo.25609341`, live site and STIX. Follow-ups: the release-label test should assert that the marker tag equals "v" plus the version, and check that the tag exists rather than that its file can be read | Done |
| U6 MIT harm severity | **Merged** 2026-12-25 as `0ecd1b5c` (#183), all 11 checks green on `15ce7f96`. R2 gate: BOUNCE on `3ba08d1a` (1: three licence notices cited section 1.11 instead of 1.12), PASS on `15ce7f96`. Ratings for 1,769 incidents on 1,688 entries, no other field changed. Two copies of the fetch overlapped at the start; disclosed in SOURCE_LICENSES 1.12, and the script now takes a lock | Next data PR: add the fetch dates to 1.12 |
| U7 outreach | Five drafts in `docs/outreach/u7-drafts-2026-12-24.md` | User sends them and logs the dates |
| U8 label check | **Done** 2026-12-24: #172 and #175 merged (`c585e3c2`), R1 PASS on `8386e4f1`, main green, result live on the site. The user labelled 100 landmark entries with AI help: attack type matches on 48 of 100, severity on 35 of 99 | Proposed next plan task: severity runs too high (55 above the check, 9 below) |
| U9 fix severity | **Merged** as `f9961d62` (#177), all 11 checks green on `77385e03`, main green on the merge. R2 gate: BOUNCE on `f47d6d46` (1: page read not in the access register), PASS on `77385e03`. 1,181 severities corrected, same ID set | Done |
| D215 import and U10 landmark rule | **Merged** as `13c60ff2` (#181, contains #179), all 11 checks green on `d522b707`. R2 gates: #179 BOUNCE on `7dae41b3` (4: a refused source not disclosed, Ivanti did not mention AI, HelloFresh attack type, a licence sentence), PASS on `db610de4`, `8bcfbee0` and `e281aa05`; #181 PASS on `d522b707`. 22 new entries, INC-17701 to INC-17722 | Reviewer's wording notes go with the impact data |
| U11 AIVSS pilot | Planned (D217) | After U12's schema |
| U12 impact on every entry | Rule merged as `fe22e28d` (#182). Fields and first records **merged** as `11d12cd1` (#185, contains #184), all 11 checks green on `d7b3c324`. R2 gate: BOUNCE on `6112b6c3` (4: three summaries said more than the linked page; compliance definition), PASS on `d7b3c324`. 22 entries, 32 CIA effects, 15 compliance records, 36 losses | Levels sourced, rated, technical and not-assessed built on `ws3/impact-levels-2026-12`: PR and R2 gate. The spec asks for a person to read 50 MIT ratings. Then the attack-type table |
| U13 MIT risk domains as a field | **Merged** as `478fe3d9` (#187), CI green on `9a86da8f`. R2 gate: BOUNCE on `a2dcef79` (2, both missing text: MIT not credited for the domain names; `docs/TAXONOMIES.md` did not list the field). Data and code confirmed: 1,687 entries, 1,768 labels, 0 wrong. Fixed; PASS on `98a90521` | CI, merge. Next release: when the tags go, decide whether a label change moves `updated`. Follow-up: the AIID snapshot also has Risk Subdomain, Entity, Timing and Intent (seen in the 2026-09-28 copy) |
| Comparison pages | **Merged** as `38b92085` (#186), CI green on `c0ae734e` | none |

## Decisions waiting on the user

1. RU-01, 04, 05 and 09 to 20 are still unruled. None blocks this phase.

## User rulings

- **D210, 2026-12-23** (recorded late; until now it existed only in session memory):
  1. D209 bounce #2: apply the gate's text and check it. Applied as `6d091fd2`.
  2. MIT harm ranking: build now from the pilot API, overriding the evaluation's DEFER.
  3. Shape: 13 direct ratings plus the upstream highest score, in a separate `harm_severity` field that never feeds
     `severity`.
- **D213, 2026-12-23:** review by risk (R0 to R2 in `CLAUDE.md`) replaces a full gate on every task, and wording alone
  never bounces a task. The next phase is about usefulness (plan v2).
- **D214, 2026-12-23 (closes RU-06):** one label-only change to the frozen OECD file is approved, to remove the false
  "remote code execution" labels. OECD stays held otherwise (D114).

- **D215, 2026-12-25 (user: "approved, import the 27 cases and merge the dependabot PRs"):** the impact design in
  `docs/specs/impact-and-loss-types-draft-2026-12-25.md` is approved: a loss profile per attack type, kept separate from the
  impact a source reports for one incident. The 27 candidate incidents are to be checked against original reporting and
  imported if they hold up. The user confirmed that the loss-type descriptions are their own work, so they may be published. The user
  asked for the profile table to be checked: it was revised (compliance areas, who bears the loss, 3 missing types).
- **2026-12-24 (confirms D210):** build U6 now and do not wait for MIT. The user was told that the pilot API states no terms of
  use and that its robots.txt cannot be read.

- **2026-12-25 (U9):** one severity-only correction to the frozen AIRI file is approved, with the missing scores taken from
  AIRI's public page. AIRI stays retired (D108).

- **D216, 2026-12-25:** late-2026 attacks checked against original reporting, such as DWP, Interbank and Uber, count as
  landmark (plan U10).
- **D217, 2026-12-25:** the user asked to add OWASP AIVSS. Added to `docs/TAXONOMIES.md` as a reference; scoring entries starts with
  a pilot (plan U11).
- **D218, 2026-12-25 (user: "do it"):** entries whose AI role is only suspected show `medium` confidence at most, and Notta is imported
  as an AI service that was the target. QANDA stays rejected; Logz.io and CJ Logistics stay on hold.
- **D219, 2026-12-25 (user: "I want to apply to all entries, add to the rule and check robustness"):** impact applies to every entry,
  not only landmark (changes D215). Each record names its evidence level (plan U12).
- **D220, 2026-12-25 (user: "yes, widen them"):** business interruption, supplier business interruption and breach response costs cover any
  system, not only AI. The event is recorded when a source reports it, and `cost_stated` says whether the source mentions a cost.
- **D221, 2026-12-25 (user: "keep them"):** a compliance record may name the authority that was notified or is acting when the source
  names no law. We never fill in the law ourselves.
- **D222, 2026-12-25 (user: "add the domains"):** MIT's AI risk domains become a field on the entries whose source already gives the
  label, marked as assigned by a model and not checked by us. No domain is guessed for other entries.

## Open follow-ups

- From U9: a keyword rule on AIID text outranks AIRI's score on 143 entries, and a placeholder hides a lower stated severity on
  8 entries without AIRI data (`Medium` on 4, ATLAS's constant `High` on 4). Both need a ruling. A general rule would also stop
  the AIRI exception from depending on merge order, which affects no entry today.
- D204: small D200-family fixes. D205: split the 18 grandfathered #88 merges; needs a per-ID list the user authorises.
- D206: 187 multi-advisory rows outside #88. D207: the #88 suppress list also drops GenAI CVEs such as CVE-2025-53773;
  needs a ruling.
- D208: the robots check now follows RFC 9309 (branch `ws4/d208-robots-rfc9309`). Sweep of every importer address:
  no source newly refused (`docs/audits/robots-sweep-2026-12-24.json`).
- From gate-r37: the merge rule `\bsuicid\w+` labels military "suicide drone" rows `unsafe-advice` (INC-06431, 05716,
  02020, 13334, 14707); INC-06431 also keeps `LLM10` and `AML.T0050`; INC-00599 looks wrong as `supply-chain`; the
  "ransomware" rule sets `rce` on 12 OECD-only rows, several of them general news.
- D200 keeps upstream titles because option B of the D198 evaluation, the one chosen in D200(2), includes them. The user
  has not ruled on titles separately.

## Log

- 2026-12-23: plan v2 and this board written; v1.1 and the old log archived unedited.
- 2026-12-23: GitHub repo description no longer says "Single source of truth".
- 2026-12-23: U3 gate-r37 BOUNCE on `e05ac7f2`, 4 defects: false `dos` vectors from article titles; true code-execution
  labels removed; "page text was never kept" untrue, with 67 severities wrongly lowered; one wrong count.
- 2026-12-23: U3 gate-r37 PASS on `dc8f2371`, once CI is green (Validate run 51410283384). 1,820 rows change, same IDs;
  OECD-only `rce` 1,372 to 18. The relabel reads OECD's summary from git history and publishes only derived labels.
- 2026-12-23: U3 CI failed on `dc8f2371`: the new script was missing from the producer list in
  `tests/test_landmark_distribution.py`. Fixed in `aa578f85`; no data change since the gate.
- 2026-12-23: U2 R1 review of #162 found one defect (Back left the record open), fixed in `6a433090`. The user then asked
  for a redesign: PR #165, R1 PASS on `63aa8d6c` with no defects. Afterwards chart tooltips were changed to plain text,
  because the older bar charts put data into the page as HTML.
- 2026-12-23: merged on the user's instruction, each with every PR check green: #161 `f9e90b62`, #164 `bf7b49a1`, #163
  `078b91b0`, #166 (review rules, D213) `bd98281e`, #165 `b39fe317`. #162 closed as merged through #165.
- 2026-12-25: U9 cause measured by matching AIRI's public page (read once, nothing stored in the repo) to
  `ingest/airi_navigator_incidents.json`. All 1,456 rows found on both fit: 1 `Medium` (296), 2 `High` (701), 3 `Critical` (301),
  4 `Medium` (145), 5 `Medium` (13). AIRI's labels: 1 Negligible, 2 Minor, 3 Substantial, 4 Severe, 5 Catastrophic.
- 2026-12-25: draft PR #178 proposes loss types, CIA and compliance, and lists 27 AI incidents to check. Waiting on the user.
