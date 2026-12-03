# W1-4.1 merge-input coverage: what the shrink guard covers and what it does not

> **Dated record, do-not-regenerate** (CLAUDE.md agreement 4). Written 2026-12-01 against branch `ws4/w1-input-shrink-guard-2026-12-01`.
> Every claim below was re-derived from the tree at that point; the repro commands are in the last section.

The guard is `scripts/input_guard.py`. It compares each input with its previous committed version (baseline: `$GENAI_OVERRIDE_BASELINE`, else `HEAD`) and refuses a well-formed short file unless `data/input_shrink_acks.json` holds an exact `file + collection + old count + new count + reason` entry. A file deleted from the tree counts as a shrink to zero.

## Covered (45 files, 56 measured collections)

| Input class | Files | Measured |
|---|---|---|
| Curation and ledgers | `data/curation_overrides.json`, `id_deprecations.json`, `issue88_remediation.json`, `source_freshness.json` | `overrides`; `deprecations`; `exclude`, `split`, `exclude_suppress_source_ids`; `sources`, `coverage` |
| Mappings | `mappings/*.json` (12 files, by glob over tree and baseline) | `cwe_capec`: keys and total CAPEC pairs; `cwe_attack_vector`: keys; the rest: every top-level collection |
| Ingest snapshots | every `ingest/*.json` except provenance (by glob over tree and baseline; 23 row files plus KEV and `cve_rejections`) | rows; KEV `vulnerabilities`; `cve_rejections` `states` |
| Attach file | `ingest/wave13_hackingincidents.attach.json` | `attachments`, `fold_exempt_urls` |
| Ruled ledgers | `docs/audits/ID-silent-ids-appends-2026-10-09.json`, `ID-group-ids-appends-2026-10-10.json`, `WS4-T19-authorized-splits-2026-09-18.json` | `entries` |

## NOT covered, with reasons

| Input | Why not guarded by a count | Where it stands |
|---|---|---|
| (a) `data/incidents.json` as the merge's prior-state input (`_load_prev_incidents`, `_load_prev_state`) | It is the previous OUTPUT. A count guard would fire on a legitimate dedupe-shrunk output, so a count is the wrong check. | **Open, routed to RESULT section 4.3 (the ID-contract guard); the next task, not built here.** Repro at b0532ede: drop the last 200 rows (well-formed, 16,040 to 15,840 in the input), full build rc 0, output 16,031 rows (I re-ran this); the gate measured 200 published IDs lost and 191 new IDs minted. **A corrupt (invalid-JSON) file was NOT fail-closed:** both loaders had `except: return []`. I re-ran it: the build did exit 1, but only incidentally, from an unrelated curation-override check. This is an R08 swallow and is fixed here: both loaders use `_load_committed_json`, so corrupt content aborts with `[FATAL] R08`; only a missing file is a first build. Test: `test_corrupt_prior_incidents_aborts_but_missing_is_a_first_build`. |
| (b) `legacy/incidents.json`, `legacy/*.md` (read by `parse_existing.py`) | Hand-curated source of a gitignored derived file. Not in the guard's file set. | Unguarded. I re-ran a 10-row well-formed shrink of `legacy/incidents.json`: the build exited 1 because of the HIAI attachment gate (an attachment target resolved to 2 entries), i.e. incidentally and for that row only. Not a designed check; do not rely on it. |
| (c) `schema/incident.schema.json` | `_disputed_emission_enabled` swallows OSError/KeyError/JSONDecodeError and returns False, silently disabling disputed emission. | Open follow-up; not a row input. |
| (d) `docs/audits/D42-approved-refresh-merges.json`, `D114-suppression-gated.json` | Absence is the normal state. A present file is verified (D42 unreadable raises; D114 marker is unreadable-checked and sha256-pinned in code) and fails closed. | Covered by their own gates, not by a count. |
| (e) `ingest/*.provenance.json` | Run metadata (hashes, stats, window), not merge rows. | By design. |
| Also | `ingest/atlas/`, `ingest/snapshots/` (directories; ATLAS pin vs snapshot sha is checked by `lint_atlas_ids.py`), `ingest/_state/source_health.json` (state), `data/legacy_consolidated.json` (regenerated, gitignored) | Not row inputs of the merge, or checked elsewhere. |

> **Update 2026-12-03 (corrects the coverage claim of row (b) above only; the rest of the table stands; do not regenerate or edit the row (b) text).** Row (b) says the `legacy/incidents.json` shrink was caught by the HIAI attachment gate "incidentally and for that row only", which reads as one lucky 10-row drop. The W1-4.1 gate re-ran it and recorded that the legacy shrink is caught on every tested drop, 5 drop shapes in all, by the HIAI attachment check, not only for that one row (the "5 drop shapes" figure is gate testimony recorded on `PROGRESS.md` at the W1-4.1 re-gate entry, line 553 at this date; not re-run for this note). The original warning still holds: the catch is incidental, not a designed check on `legacy/`, and `legacy/` remains outside `scripts/input_guard.py`'s file set.

## Known limits (follow-ups, not built here)

- A same-count replacement is not caught (for example a REJECTED to PUBLISHED flip in `cve_rejections`). The guard compares counts.
- A NEW ingest file is FATAL in a depth-1 refresh checkout (shallow clone cannot tell new from unreadable). Latent: the workflows fetch full history today.
- R15, R16 and R28 (ingester-side yield floors, cache-on-partial) are not part of this guard.

## Repros

- (a): scratch clone, `python scripts/parse_existing.py`, truncate the `incidents` list of `data/incidents.json` by 200, `python scripts/merge_and_dedupe.py`; or truncate the file text for the corrupt case.
- (b): scratch clone, drop 10 rows from `legacy/incidents.json`, run `parse_existing.py` then `merge_and_dedupe.py`.
