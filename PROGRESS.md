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
| U1 finish D209 | PR #161 at `6d091fd2`, CI green | Merge (R0) |
| U1 finish D200 | Built at `f4205f53`, CI green, not gated | One R2 gate, then merge |
| U1 replies | **Done** 2026-12-23: posted on #148 and #88 | - |
| U2 site | PR #165 (redesign, contains #162): R1 PASS, waiting for CI | User merges #165 after #164, closes #162 |
| U3 false `rce` labels | PR #164 at `aa578f85`, gate PASS, waiting for CI | User merges |
| U4 CVE default codes | Todo | After U3 |
| U5 release v2.15.0 | Todo | After U1 to U4 |
| U6 MIT harm severity | Todo | After U5 |
| U7 outreach | Todo | Draft after U2 is live |
| U8 label check | Todo | Draw the sample after U3 and U4 |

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

## Open follow-ups

- D204: small D200-family fixes. D205: split the 18 grandfathered #88 merges; needs a per-ID list the user authorises.
- D206: 187 multi-advisory rows outside #88. D207: the #88 suppress list also drops GenAI CVEs such as CVE-2025-53773;
  needs a ruling.
- D208: the robots check ignores RFC 9309 wildcards. Fix before adding any new source.
- From gate-r37: the merge rule `\bsuicid\w+` labels military "suicide drone" rows `unsafe-advice` (INC-06431, 05716,
  02020, 13334, 14707); INC-06431 also keeps `LLM10` and `AML.T0050`; INC-00599 looks wrong as `supply-chain`; the
  "ransomware" rule sets `rce` on 12 OECD-only rows, several of them general news.
- D200's docs still say the title question is undecided. Correct this in the same gate.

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
