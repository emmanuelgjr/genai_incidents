# Carlini-loop verification of the 2026-12 repo audit

> **Dated record, do-not-regenerate** (CLAUDE.md agreement 4). Started 2026-11-30 at `33302858`.

## Why

`../REGISTER.md` ranks 85 items. Its consolidation step "re-measured nothing", and many figures are
**[A] attested** or were measured only by the auditor who raised them. Working agreement 6 says a second party
re-running the first party's method is not verification (form (b)). This pass applies the loop that
Nicholas Carlini described for model-driven bug hunting: **no finding counts unless it comes with a
reproduction that runs, and a fresh party has tried and failed to refute it.**

## The loop

1. **Hunt + prove (round N, verifier agents).** Each verifier takes one domain slice of the register.
   - For every item, it writes a reproduction under `repros/` that **derives the defect independently**: from the code
     and data directly, not by re-running the auditor's script.
   - It runs the reproduction and records the output.
   - It **proves the repro fires**: it names the input under which the repro would report "no defect", and where
     feasible runs it against a corrected or control copy in a scratch clone (never in the repo).
   - It then hunts for **new** findings in its domain under the same rule.
2. **Judge (round N, judge agents).** A fresh agent sees only the claims and the repro scripts, not the verifier's
   reasoning. It reruns every repro, reads it for vacuity (agreement 6 forms a–d), and tries a different route to
   refute the claim. Verdicts are `CONFIRMED`, `PARTIAL` (the defect is real but a figure or scope differs), `REFUTED`
   or `UNVERIFIABLE`.
3. **Iterate.** Round N+1 hunts only where round N found something new. The loop stops when a hunt round produces
   **zero judge-confirmed new findings**, or after 3 rounds; either stop is recorded.

## Verdicts

| Verdict | Meaning |
|---|---|
| CONFIRMED | The repro runs, fires, and the judge could not refute it by another route. |
| PARTIAL | The defect is real, but the register's figure, scope or tier is wrong (the corrected figure is given). |
| REFUTED | The repro shows that the register claim does not hold at `33302858`. |
| UNVERIFIABLE | It cannot be executed read-only from here, for example it needs an external account state. It stays [A]. |

## Rules for repros

- **Read-only against the repo.** A repro may read `data/`, `scripts/`, `src/`, `tests/` and the git history. Any mutation
  happens in a scratch clone outside the repo and is never committed or pushed. No `exec`/`eval` hooks are committed.
- **Excluded:** `ingest/common.py` and `docs/INGESTION_CONDUCT.md` are never opened.
- **Network:** read-only GitHub API (`gh api`) and public artifact GETs only, with no identifying headers.
- **Runtime:** each repro prints one line per claim: `CLAIM <id> <observed figure>`.

## Files

- `repros/<Vn>/Rxx_*.py`: the reproductions, one per item or per new finding (`Nxx`).
- `V1..V6-round1.md`: verifier reports.
- `JUDGE-round1.md`: the judges' verdicts.
- `RESULT.md`: the final verified register delta (confirmed, corrected, refuted, new).
