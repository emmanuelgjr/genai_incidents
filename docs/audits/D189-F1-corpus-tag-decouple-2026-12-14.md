# D189-F1: decouple `corpus` from upstream AIID MIT tag text (2026-12-14)

**Author:** label-scientist (WS2). **Base:** origin/main `ae16b9b8` (W6/R32 merged). **Branch:** `ws2/d189-f1-corpus-tag-decouple-2026-12-14`.
**Status:** a dated audit record. Do not regenerate or rewrite it. If later work overtakes it, add a dated update that names what changed (working agreement 4).
**Evidence files:** `D189-F1-corpus-tag-decouple-2026-12-14/delta-summary.json` (per-entity delta of every build below) and `.../sample_a.csv` (the judged sample).
**Script:** `scripts/audit/d189_corpus_tag_decouple.py`. It builds in throw-away worktrees under a scratch directory, never writes the repository tree, makes no network calls and no model calls.

## 0. Summary

- **Mechanism.** Of the seven MIT risk-domain slugs, only `mit-risk-domain:1-discrimination-and-toxicity` matches a corpus keyword: the ai-harm keyword `discriminat`. **No MIT slug matches a security keyword.** All 57 of #141's flips were a row gaining or losing that one tag.
- **Dependence today.** 4,458 rows reach the keyword text in a build. `corpus` depends on MIT tag text on **203** of them. Without that tag, every one of the 203 falls to the default branch: ai-harm becomes security, and `label_method.corpus` goes rule→default. Non-MIT tags decide `corpus` on one more row and `label_method` alone on 73 more.
- **Removing the MIT text outright (option a) would move 203 rows, and most of those moves are wrong.** The 2026-11-24 adjudication (31 of the 203) and a new seeded sample (24 of the remaining 172) put the share wrong at about **81% under R1** (est. 164 of 203) and **86% under R2** (est. 174 of 203). Single annotator in both cases. The tag carries real signal.
- **Implemented: option (d), a frozen pin.** The classifier drops the live `mit-risk-domain:*` tags and reads a committed copy, frozen at `ae16b9b8` (`ingest/pins/aiid_mit_domain.json`, 1,757 AIID records). **The data delta is empty** across all 16,065 rows. Replaying #141's tag swap through a full build moves corpus on exactly #141's 57 rows on the old code and on **0** rows on the new code.
- **The cost of (d), stated up front.** AIID records first ingested after the pin get no MIT text. On #141's 25 new rows, 2 depended on it, and both read as ai-harm. At that rate, future new rows of this kind will default to `security`.
- **For the user to rule:** keep (d), or take (a)'s 203-row delta (§4, §6), or (e) first-seen pinning (§4). Under D154, (a) cannot merge until the second-annotator study.
- *Update 2026-12-15 (D195): the user ruled **keep (d), the frozen pin**, to be retired when the AIID corpus rule is ruled after the D154 study.*

## 1. Premises in the brief and on the board, checked

| claim | verdict | evidence (route) |
|---|---|---|
| `privacy-security`, `malicious-actors-misuse` and `discrimination-and-toxicity` slugs hit `_SECURITY_KEYWORDS_FOR_CORPUS` / `_AI_HARM_KEYWORDS` | **Partly refuted.** Only `1-discrimination-and-toxicity` matches, and it hits `_AI_HARM_KEYWORDS` (`discriminat`). No slug hits a security keyword. | Each of the 7 slugs in `data/incidents.json` was matched against both tuples (§2). |
| #141's 57 flips: 36 security→ai-harm, 21 ai-harm→security | **Refuted: 40 security→ai-harm, 17 ai-harm→security** (the 57-row set itself is confirmed) | Per-entity diff over three ref pairs: `3698b289^1..3698b289`, `3698b289^1..3698b289^2` and `7419b97b^1..7419b97b`. All three give 40/17. |
| every flip's only content change is a `mit-risk-domain:*` swap | **Confirmed** | `replay141`: no content field other than tags/corpus/label_method/updated/last_seen changed on any of the 57, and each one gains or loses domain 1. |
| 460 rows' MIT tags changed: 235 gained a first domain, 225 changed domain | **Confirmed on published rows** (460 / 235 / 225). The ingest level gives 471 / 240 / 231, because several ingest rows merge into one published row. | `data/incidents.json` and `ingest/aiid_full.json` diffed at `3698b289^1..3698b289`. |
| prompt versions aiid.v2.1/v2.2; 459 of 460 `Human Corrected: False` | **Not verified.** It needs the upstream `classifications_MIT.csv`, and I did not read another agent's cache. | n/a |
| RU-05 (R1 vs R2) is UNRULED | **Conflict with the board.** PROGRESS.md records **D153 (2026-11-25): "corpus definition = R1"**. REGISTER.md's RU-05 row ("open since 2026-11-24") does not cite D153. Either the register is stale or D153 was later reopened, and I found no record of a reopening. | `grep -n D153 PROGRESS.md` gives :2204/:2206. REGISTER.md:149. |
| D154 holds AIID corpus relabels | **Confirmed** (PROGRESS.md :2211): no mass relabel until a two-annotator study is gated and the user rules. | n/a |
| classifier at `merge_and_dedupe.py` ~810; tags written at `ingest_aiid_snapshot.py:316-322` | **Confirmed** | n/a |

Because of the RU-05/D153 conflict, every judgment below is given under R1 and R2 separately, as the brief asks.

*Update 2026-12-15 (D195): the conflict is resolved. D153 stands (corpus definition = R1), confirmed by the user under D195, so RU-05 is answered, and REGISTER.md carries a dated note. The R2 columns below remain as recorded; R1 is the reading of record.*

## 2. Mechanism

Each MIT slug, matched against both keyword lists (the counts are row occurrences in `ae16b9b8:data/incidents.json`):

| slug | rows | security hit | ai-harm hit |
|---|---|---|---|
| `4-malicious-actors-misuse` | 630 | none | none |
| `7-ai-system-safety-failures-and-limitations` | 390 | none | none |
| `1-discrimination-and-toxicity` | 276 | none | **`discriminat`** |
| `3-misinformation` | 156 | none | none |
| `2-privacy-security` | 119 | none | none |
| `5-human-computer-interaction` | 66 | none | none |
| `6-socioeconomic-environmental-harms` | 53 | none | none |

So the MIT tag can only push a row toward ai-harm, and only when nothing in the title, the description or another tag hits a security keyword. Gaining domain 1 moves such a row security(default)→ai-harm; losing it moves the row back. That accounts for all 57 of #141's flips. `replay141` re-scores each flip from the published rows: under (a) and (b), 57 of 57 hold.

## 3. Measured first: how much `corpus` depends on tag text (origin/main `ae16b9b8`)

**Method.** The `probe` build patches the scratch copy of the classifier so it logs, for every row it scores, the decision under the full text, under (a) and under (b), and which tags carry a keyword. The decisions themselves are unchanged, and the probe build's data output is byte-identical to origin/main. 4,458 rows reach the keyword text: the rows with no CVE id and no source-set corpus. All 4,458 probe records map to exactly one INC id.

| what the decision depends on | rows | class today | moves to |
|---|---|---|---|
| a `mit-risk-domain:*` tag (always domain 1, via `discriminat`) | **203** | ai-harm, rule | security, default |
| a non-MIT tag, for `corpus` | 1 (INC-07511, AVID, tag `fairness`) | ai-harm, rule | security, default |
| a non-MIT tag, for `label_method` only | 73 | security, rule | security, default |
| tags not at all | 4,181 | n/a | n/a |

- The 203 split as AIID 184 and AIID+OECD 19. All 203 are standing rows.
- The 73 method-only rows have security keywords only in their tags. The tags involved are `rce` 18 (including the substring artefacts `perception` and `law-enforcement`), `supply-chain` 11, `jailbreak` 9, `deepfake` 7, and others. By source family they split as GHSA 13, AVID 11, AIID 10, VTR 7, AIAAIC 5 and others.

**Different-route check (agreement 6).** The probe *predicts* each row's decision from the inputs at build time. The variant builds *produce* their output through the real build path. For (a), 203 rows were predicted and 203 built, with 0 mismatches either way. For (b), 204 corpus moves plus 73 method-only rows were predicted, and the build produced exactly those.

## 4. Options and their measured deltas (vs `ae16b9b8`, all 16,065 rows, 0 added, 0 removed, ID order unchanged)

| option | what | corpus moved | label_method | other fields | cascade | compatible with D154 / RU-05 | wrong moves (§6) |
|---|---|---|---|---|---|---|---|
| **(a)** drop `mit-risk-domain:*` from the classifier text | `dryrun --variant a` | **203**, all ai-harm→security (AIID 184, AIID+OECD 19) | 203: corpus rule→default | none | tier 0 (AIID rows stay landmark through `aiid_id`). Reverts **all 40** of #141's accepted security→ai-harm flips. | **No.** A 203-row AIID corpus relabel is held by D154. It adopts neither R1 nor R2. | R1 ≈81%, R2 ≈86% |
| **(b)** drop every tag | `dryrun --variant b` | **204** (a + INC-07511 AVID COMPAS) | 277 (204 + 73 method-only) | INC-07511: `tier` landmark→feed, `updated`/`last_seen` 2026-05-16→2026-12-14 | `landmark_count` −1 | **No** (as a, and it goes beyond the MIT text) | as (a) on the 203; INC-07511 (COMPAS bias) is wrong under both readings |
| **(c)** keep tag text; corpus sticky for existing rows when only tags changed | not built | **0** at introduction, by construction | 0 | none | none | Yes (no relabel) | n/a |
| **(d)** classifier reads a frozen, committed pin of the MIT tags (**implemented**) | branch build, plus `dryrun --variant emptypin` as its control | **0** | 0 | none | none | **Yes** (no relabel, no new rule) | n/a |
| **(e)** first-seen pin: like (d), but the AIID ingest appends each new record's MIT tags once and never updates them | not built | 0 at introduction | 0 | none | none | Yes | n/a |
| O6 (2026-11-24 audit): MIT domain as an explicit rule (2/4 → security, else ai-harm) | measured at `8753a7fe`, not re-run | 577 then | n/a | n/a | n/a | No: held by D154, and it re-couples corpus to upstream on purpose | 23.1% held out (R1, that audit) |

**Why (c) was not built.** Its delta at introduction is zero by definition, and its defects are structural, so a build would not show them:
1. The label depends on build history. A from-scratch build and an incremental build give different `corpus` for the same committed inputs.
2. The rule needs the previous build's classifier inputs. AIAAIC seed fields are stripped before publication.
3. It does not decouple. New rows, and any row whose title changes, still read the live MIT tag.

**Why (d) and not (c).** (d) is a pure function of committed inputs. A from-scratch build gives the same answer, and `scripts/build_aiid_mit_domain_pin.py --check` re-derives the pin from `ae16b9b8` byte for byte. Upstream reclassification still reaches the published `tags`, which stay a faithful copy of AIID, but it cannot reach `corpus`.

**(e)** keeps the MIT signal for new rows: 2 of #141's 25 new rows needed it, and both read as ai-harm. The price is that the weekly ingest path writes the pin, and a new row's corpus is still set, though never later moved, by an unreviewed upstream label. That contradicts the plain reading of D189 ("decouple"), and the change belongs in the ingest path (pipeline-engineer). I offer it, but have not implemented it.

**Recommendation: (d) now.** At the D154 study, the user rules on the AIID corpus rule (O5, O6 or a hybrid), and that ruling retires the pin. It either drops the MIT text, as in O5, or reads the domain through an explicit, documented rule, as in O6, which is deliberate coupling rather than incidental substring coupling.

## 5. D154 and RU-05

- **D154** forbids a mass AIID corpus relabel until a two-annotator study is gated and the user rules on the option. (a) and (b) are AIID corpus relabels of 203 and 204 rows, so they are held. (d) and (c) move nothing.
- **RU-05 / D153.** (d) adopts neither reading. It changes no keyword, no default and no precedence, and it decides every row exactly as before. (a) also adopts neither reading, since it removes an input and nothing else, but §6 shows that what it removes is mostly correct signal under both.
- *Update 2026-12-15 (D195): D153 (R1) stands and RU-05 is answered. (d) remains compatible: it adopts no reading. D154 still holds any AIID corpus relabel, including (a) and (b).*

## 6. Judged rows (both readings, single annotator, title + entity list)

Readings, as in `docs/audits/aiid-corpus-classifier-2026-11-24.md` §3.1:
- **R1:** security = an exploit, a vulnerability or a security primitive, or misuse (including CSAM and deepfakes); ties go to security.
- **R2:** as R1, except that synthetic-media, CSAM and disinformation harms with no fraud, extortion or security primitive are ai-harm.

A move is *right* when the reading's label equals (a)'s new value, `security`.

**6.1 The independent route: the 2026-11-24 adjudication.** It was made before this task existed, so it is blind to which rows (a) moves. 31 of the 203 had been adjudicated (sample 28, holdout 2, new24 1).

```
$ python scripts/audit/d189_corpus_tag_decouple.py prior --dir $SCRATCH --variant a
variant a: 203 corpus moves; 31 were adjudicated on 2026-11-24
   R1: move right 3, move wrong 28
   R2: move right 0, move wrong 31
```
Under R1 the move is right only on INC-05785, INC-01914 and INC-05029, the three rows R1 reads as security.

**6.2 New seeded sample.** n = 24, seed 20261214, drawn id-sorted from the 172 moved rows *not* in 6.1, so it adds information:

```
$ python scripts/audit/d189_corpus_tag_decouple.py sample --dir $SCRATCH --variant a --ref ae16b9b8 --exclude-prior --n 24 --out sample_a.csv
wrote 24 rows (seed 20261214; pool 172, excluded as prior-adjudicated 31; strata {'ai-harm->security': 172})
```

| reading | move right | move wrong | wrong share | 95% Wilson |
|---|---|---|---|---|
| R1 | 5 (INC-02282†, 02339†, 02340, 03518, 03637†) | 19 | 79.2% | 59.5–90.8% |
| R2 | 4 (INC-02282†, 02339†, 02340, 03637†) | 20 | 83.3% | 64.1–93.3% |

† marks a borderline row. INC-03631 is the fourth borderline row and is judged ai-harm under both readings. INC-03518 (AI-generated CSAM) is the only row where R1 and R2 differ. Per-row labels and reasons are in `sample_a.csv`.

**6.3 Population estimate for (a).** Combine the 31 known rows with the 172-row pool scaled by 6.2:
- **R1:** 28 + 172 × 19/24 = **164 of 203 wrong (80.9%)**; range 130–184 from the Wilson interval.
- **R2:** 31 + 172 × 20/24 = **174 of 203 wrong (85.9%)**; range 141–192.

So (a) would fix roughly 30 to 40 rows and break roughly 165 to 175.

**Limits.** These are a single annotator's labels, from titles and entity lists only. The 2026-11-24 labels come from the same role, and they are an independent route only in *time and blindness*, not in *person*. This is not the D154 / WS2-T2 measurement, and there is no kappa.

## 7. Cascade (what reads `corpus` or tags)

- **`corpus` feeds:** `_derive_tier` (ai-harm → landmark), the `updated` content snapshot (D73/D81), the four `incidents.min.json` copies, the site's corpus filter, STIX `x_corpus`, the MISP `genai-incidents:corpus` tag, the HF column and TAXII.
- **Under (d):** none of these move. The per-entity delta is empty.
- **Under (a):** tier does not move, because all 203 are AIID rows. `updated` does not move *only because* every one of the 203 already carries `updated: 2026-12-14` (1,327 of the 1,679 AIID rows carry that date at `ae16b9b8`). **Built on any later date, (a) would also move `updated` and `last_seen` on all 203**, and through them STIX `modified`.
- **Under (b):** INC-07511 moves tier landmark→feed, which moves `landmark_count`.
- **attack_vector, OWASP, ATLAS and severity do not read `corpus`.** They are assigned before step 5. The ATLAS benchmark (`benchmark_atlas.py --check`) is unaffected: gate OK, doc block current.
- **The OECD ingest classifier** (`ingest_oecd_aim.classify_corpus_signal`) promises parity with `_classify_corpus`. OECD rows carry no `mit-risk-domain:*` tag and no AIID source id, so parity holds; its docstring now says so.

## 8. What was implemented (option d)

- **`scripts/merge_and_dedupe.py`.**
  - `_corpus_tags(entry, mit_pin)` drops the live `mit-risk-domain:*` tags and appends the sorted pinned tags of the row's source ids.
  - `_classify_corpus[_with_method](entry, mit_pin=None)` reads it. `mit_pin` exists for tests only.
  - `_load_aiid_mit_pin()` **fails closed**: a missing file, the wrong schema, `len(domains) != count`, a non-AIID key or a non-MIT tag each stop the build with `[FATAL] D189-F1` plus the D121 abort sentence.
  - Every other tag, keyword and branch is unchanged, and so is `label_method` ("rule" / "default").
- **`ingest/pins/aiid_mit_domain.json`.** 1,757 AIID records, derived from `ae16b9b8:ingest/aiid_full.json` (blob `3c3162d8`, AIID snapshot `backup-20261207100658`). It sits in a subdirectory so that no `ingest/*.json` row loader, input guard or health check enumerates it. The dep5 `ingest/*.json` stanza (upstream terms) covers it, which is right for a copy of AIID's own classification. The same tags are already published on each row.
- **`scripts/build_aiid_mit_domain_pin.py --check | --write`** re-derives the pin from the pinned commit. It is not a refresh step: regenerating the pin from a newer commit would re-import upstream reclassification.
- **`tests/test_d189_corpus_mit_pin.py`** (18 tests). Docs: `DATA_DICTIONARY.md` (`corpus` row), `ingest/README.md`, `CHANGELOG.md` [Unreleased].

**Forward behaviour.**
- An AIID record ingested after `ae16b9b8` has no pin entry. Its corpus comes from its title and description, which is what (a) does for every row.
- A pinned record whose upstream domain later changes keeps its corpus, while its published `tags` show the new domain. A consumer can therefore see `corpus: ai-harm` with `label_method.corpus: rule` next to a live tag that no longer contains `discriminat`. `DATA_DICTIONARY.md` states this.

*Update 2026-12-16 (D189-F1 bounce 1, gate-d189 on 1e135f92):*
- *§7 and §8 missed one in-repo caller. `scripts/audit/aiid_corpus_audit.py` `reclassify()` built its entry without `source_ids`, so after this change it scored every AIID row without the pinned MIT text, that is, as option (a). `paths --ref <main>` reported 204 mismatches instead of 1. No build path was affected: the data delta stays empty.*
- *Fix: that script's `corpus_text`, `reclassify` and `path_of` now pass `source_ids` and are ref-faithful. They use the pin committed at `--ref`, or, for a ref that predates the pin, that ref's own live MIT tags. Run on the fixed branch, `paths` (at 8753a7fe and at main), `crosscheck`, `flip` and `project` print byte-identical output to the same commands on origin/main's pre-D189 code: 0 and 1 (INC-07572) mismatches. `tests/test_d189_corpus_mit_pin.py::test_audit_reclassify_reads_the_pin` guards this, and it fires (204) when `source_ids` is dropped.*
- *A full grep of the callers (calls of `_classify_corpus`, `_classify_corpus_with_method` and `_corpus_tags`, and re-implementations of the title + description + tags text) found no other non-synthetic caller that omits `source_ids`. `tests/test_aiid_corpus_inc07572.py` omitted them on a real row (AIID-195); its verdict did not change, because security wins through `rce`, but it now passes them.*
- *Non-MIT tags are still read by the classifier unchanged (§8, "every other tag"). Only `mit-risk-domain:*` is swapped for the pin.*

## 9. Checks that can fail (agreement 6): each one shown failing

| check | input that makes it fail | shown |
|---|---|---|
| Full-build replay of #141 (`tagswap`) | the old classifier text | Old code (`ae16b9b8`): 471 ingest rows swapped back to their pre-#141 MIT tags gives **57 corpus moves** (40 ai-harm→security, 17 security→ai-harm), the same set as #141's per entity. New code (`f57ad5e6`): **0 corpus moves**. Both builds show the same 460 `tags` changes. |
| `emptypin` build | the classifier not reading the pin, or the pin emptied | 203 corpus moves, **per-entity equal (before and after) to variant (a)**. This is a second route: the new code with no pin against the old code with patched text. |
| Missing pin | the pin file deleted | `[FATAL] D189-F1 … unusable (FileNotFoundError …) Build refused; nothing was written.`, rc 1. `data/` unchanged. |
| `test_replay_141_on_the_committed_pin` | the old classifier | Run on `ae16b9b8`'s code: `AssertionError: assert 'security' == 'ai-harm'`. 16 of the 18 new tests fail there: this one on behaviour, 15 on the missing API. The 2 that pass test the pin-check script, which does not depend on the classifier. |
| `test_pin_check_fires_on_an_edited_pin` / `build_aiid_mit_domain_pin.py --check` | any edit to the pin | AIID-41 reset to domain 7 gives rc 1. |
| `check_field_delta` / `check_corpus_flips` | (a)'s output | On a scratch copy of the data carrying (a)'s 203 moves: `fields_changed={'corpus': 203, 'label_method': 203} errors=2`, rc 1, and `flips=203 undeclared=203`, rc 1. On the branch: both rc 0, empty delta. |
| `base` dryrun (reproducibility control) | a non-deterministic build | origin/main rebuilt in scratch: empty delta, no file changed. Without this control, every variant delta above could be build noise. |

## 10. Reproduce

```
SCRATCH=<a directory outside the repo>
python scripts/audit/d189_corpus_tag_decouple.py dryrun --variant base  --scratch $SCRATCH/wt --ref ae16b9b8 --json $SCRATCH/base.json
python scripts/audit/d189_corpus_tag_decouple.py dryrun --variant probe --scratch $SCRATCH/wt --ref ae16b9b8 --json $SCRATCH/probe.json
python scripts/audit/d189_corpus_tag_decouple.py dryrun --variant a     --scratch $SCRATCH/wt --ref ae16b9b8 --json $SCRATCH/a.json
python scripts/audit/d189_corpus_tag_decouple.py dryrun --variant b     --scratch $SCRATCH/wt --ref ae16b9b8 --json $SCRATCH/b.json
python scripts/audit/d189_corpus_tag_decouple.py dryrun --variant emptypin --scratch $SCRATCH/wt --ref f57ad5e6 --json $SCRATCH/emptypin.json
python scripts/audit/d189_corpus_tag_decouple.py tagswap --ref ae16b9b8 --scratch $SCRATCH/wt --json $SCRATCH/tagswap-old.json
python scripts/audit/d189_corpus_tag_decouple.py tagswap --ref f57ad5e6 --scratch $SCRATCH/wt --json $SCRATCH/tagswap-new.json
python scripts/audit/d189_corpus_tag_decouple.py report --dir $SCRATCH --ref ae16b9b8 --summary delta-summary.json
python scripts/audit/d189_corpus_tag_decouple.py prior  --dir $SCRATCH --variant a
python scripts/audit/d189_corpus_tag_decouple.py replay141
python scripts/build_aiid_mit_domain_pin.py --check
```

Each build takes about 40 s; the probe build takes a few minutes. `f57ad5e6` is the first commit carrying the pin. Every figure in §0–§9 was printed by one of these commands on 2026-12-14.

## 11. Follow-ups and interface notes

- **For the user (needs a ruling):** keep (d), or choose (a)/(b) (203/204 rows; held by D154), or (e) (an ingest change). Also the RU-05 / D153 register conflict (§1).
- *Update 2026-12-15 (D195): ruled. Keep (d); D153 (R1) stands; RU-05 is answered.*
- **WS2-T3 / schema-architect (no change requested):** `label_method.corpus` reads `rule` for a decision made by pinned text that can differ from the row's live `tags`. A distinct method value (for example `mapping-table`, or a new `pinned`) would need a schema enum change. I do not propose one before the D154 ruling retires the pin.
- **D154 study:** the 203 MIT-dependent rows and the 73 tag-only security rows are natural strata for the two-annotator packet.
- **Out of scope, noted:** the `rce` substring artefact is still reached through tags (`perception`, `law-enforcement`) on some of the 73 method-only rows; it is O2, held under D154.
