# Label quality

This page puts measured error rates on the dataset's taxonomy mappings. It
starts with MITRE ATLAS, because that is the one framework where an independent,
official ground truth exists: MITRE's own technique labels on its ATLAS case
studies. The other frameworks (the OWASP Top 10 for LLM Applications, the
OWASP Top 10 for Agentic Applications, NIST AI RMF) have no published ground
truth. They will be measured by the human-annotation study (WS2-T2) and
are **not** covered here.

<!-- label_check:start -->
## Attack type and severity on landmark entries

One person, helped by an AI tool, labelled 100 randomly chosen landmark entries, as published in v2.15.0. This table counts how often the published label is the same.

| Label | Same | 95% interval | Always guessing the commonest answer | Can't tell |
|---|---|---|---|---|
| Attack type | 48 of 100 (48%) | 38% to 58% | 22% (`other`) | 0 |
| Severity | 35 of 99 (35%) | 27% to 45% | 37% (`Medium`) | 1 |

Counting a second acceptable attack type, 57 of 100 match.
The labelling page hid the published labels, but the text of 6 entries stated the attack type. Without them, 45 of 94 match.
Where severity differs, the published label is higher on 55 entries and lower on 9.

| Label | How it was set | Same |
|---|---|---|
| Attack type | `default` | 18 of 50 |
| Attack type | `rule` | 30 of 50 |
| Severity | `default` | 22 of 46 |
| Severity | `rule` | 2 of 6 |
| Severity | `source-provided` | 11 of 47 |

**Limits:** one annotator, who maintains the dataset; how far the AI tool shaped the answers was not recorded; landmark entries only; and the severity meanings were written for this check, while many published severities come from sources with their own scales.
Sample, guide and every disagreement: [`docs/audits/label-check-2026-12/`](audits/label-check-2026-12/).
<!-- label_check:end -->

## ATLAS benchmark (WS2-T1)

**Reproduce every number in the generated block below with one command:**

```
python scripts/benchmark_atlas.py --write-docs
```

`python scripts/benchmark_atlas.py --check` is the CI form. It fails if any
gated F1 falls more than 2 points below the committed baseline
(`docs/benchmark_atlas_baseline.json`; plan invariant 8), or if this page's
generated block no longer matches what the script computes from the tree. The
script is deterministic: no randomness, no network, no model calls. The method
is documented in full in the module docstring of `scripts/benchmark_atlas.py`.

### What is measured

- **Ground truth.** The pinned ATLAS release committed under `ingest/atlas/`
  (`ingest/atlas/ATLAS.provenance.json` names the file and its sha256). A case
  study's gold set is every technique (`AML.T*`) that MITRE attaches to its
  procedure steps (`relationships.<case study>.employs`).
- **Overlap.** Only case studies that are both in the pinned release and
  ingested into the corpus (`ingest/atlas_full.json`, one published row in
  `data/incidents.json`) are scored. Every other case study is listed with a
  reason at the end of the generated block.
- **The heuristic is scored, not the label it produced.** The gated systems
  *call* the pipeline's own functions (`merge_and_dedupe.normalize_entry`,
  `seed_frameworks_from_vector`, `fill_taxonomy`, and
  `parse_existing.derive_atlas_and_nist`) on inputs with every ATLAS field
  withheld. A change to those heuristics therefore moves these numbers.
  Nothing is reimplemented in the benchmark.
- **Withholding ATLAS ids is not the same as independence.** The case-study
  text rows (`ingest/atlas_full.json`) carry no technique ids. The
  hand-curated case-study rows (`ingest/atlas_incidents.json`) do carry
  curated ATLAS ids, which are not MITRE's verbatim. Those ids are withheld,
  and a test checks that no gold technique id reaches any heuristic input.
  Withholding ids still does not make every gated system independent of
  MITRE; see the caveats.
- **Systems.** `merge_text` uses the case-study text only, with every label
  field blanked. `merge_owasp` uses the published row's OWASP codes, NIST
  codes and attack vector, with ATLAS withheld (merge step 4c).
  `legacy_owasp` runs the `parse_existing` mapping tables on the same inputs,
  then `fill_taxonomy`. Three context rows are not gated:
  - `merge_as_ingested` is the text path with the ingest's constant
    `attack_vector` kept.
  - `published` is the ATLAS labels the dataset actually ships.
  - `naive_top_k` predicts the k most frequent gold techniques for every case
    study. k is the median gold-set size. The baseline is in-sample, so it is
    optimistic.
- **Matching.** `exact` compares ids verbatim. `parent` rolls every
  sub-technique up to its parent on both sides, so `AML.T0051` vs
  `AML.T0051.001` counts as a hit.
- **Averaging.** Micro averages sum TP/FP/FN over (case study, technique)
  pairs. Macro F1 is the unweighted mean of per-technique F1 over the union of
  gold and predicted techniques.

### Caveats

- **Small n, skewed population.** ATLAS case studies are mostly adversarial-ML
  research exercises and incidents, labelled at procedure-step granularity
  (reconnaissance, resource development, staging, and so on). The heuristics
  map a single incident-level category (OWASP code / attack vector) to one or
  a few techniques. Low recall against a step-level gold set is partly
  structural.
- **Per-cell support is low.** A mapping-table cell can only be scored on the
  case studies where it fires. The cell table states that count for every
  cell, and many cells fire on zero or one case study. A cell's corpus-wide
  footprint can be far larger, and its corpus rows can be a different
  population from the ATLAS case studies (see the LLM07 note below). Print the
  current footprint with `python scripts/benchmark_atlas.py --corpus-impact`.
  It is not stored on this page because it changes with every data refresh
  (invariant 6).
- **`published`, `merge_owasp` and `legacy_owasp` are not independent of
  MITRE in principle.**
  - `published`'s labels come from hand-curated ingest rows
    (`ingest/atlas_incidents.json`, legacy trackers) plus heuristics. The
    curators may have read MITRE's pages.
  - `merge_owasp` and `legacy_owasp` see no ATLAS id, but they take their
    OWASP codes and attack vector from the published row. Those inputs
    therefore share the same curator dependency.
  - The generated block's "Curator dependency" line gives a LOWER BOUND on
    that dependency, not its size: how many published rows carry OWASP codes,
    how many of those have a row in `ingest/atlas_incidents.json` that itself
    carries OWASP codes, and how many of each system's true positives fall on
    that subset. The count looks only at OWASP codes in that one file, so
    it leaves out other curated input: for example the curated rows for
    AML.CS0008, AML.CS0034 and AML.CS0040, which carry no OWASP codes there.
    The true dependency is at least the generated figure and has not been
    measured beyond it.
  - Only `merge_text` is free of this caveat. It sees MITRE's case-study text
    with every label field blanked.
- **A 2-point absolute gate is weak on low baselines.** A metric whose
  baseline is at or below 2 points cannot fail the gate even if it falls to
  zero. The generated gate table marks every such metric `armed: no`, so
  nobody cites it as protection. The micro-F1 rows are the ones that carry
  the gate. `tests/test_benchmark_atlas.py` demonstrates that the gate fires
  when a mapping-table cell is dropped, a table is emptied, or the
  attack-vector classifier is broken.
- **Resolution changes with the baseline: one emptied table is below
  merge_owasp's resolution (measured 2026-12-16, ATLAS 2026.11 baseline).**
  Emptying `merge_and_dedupe.LLM_TO_ATLAS` alone lowers merge_owasp parent
  micro F1 by 1.88 points (0.1948 -> 0.1760), 0.12 points under the 2-point
  tolerance. On the 2026.10 trees (`14f9b272` and `632cecbc`) the same
  mutation lowered it by 2.33 points (baseline 0.1969 -> 0.1736) and fired with
  0.33 points to spare. Two things moved that margin by 0.45 points. The
  baseline fell 0.21 net: -0.43 from the W6/R32 LLM07 fix, then +0.22 from the
  2026.11 gold labels. The mutated score rose 0.24 (0.1736 -> 0.1760), all from
  the 2026.11 gold labels; W6/R32 did not move it (0.1736 on both 2026.10
  trees). The gate still catches that mutation, through
  merge_text (parent micro 0.1059 -> 0.0136, 9.23 points). Emptying
  `LLM_TO_ATLAS` and `ASI_TO_ATLAS` together fires merge_owasp: exact micro
  -7.71, parent micro -19.48 and parent macro -3.99 points. The test pins the
  1.88-point figure (±0.05), so it fails if a later re-baseline moves this
  margin by more than 0.05 points in either direction. That resolution catches
  a gained or lost true positive (about 0.31 points on the baseline side, 0.34
  on the mutated side) but not a single added false positive or false negative
  (about 0.03 points on either side).
- **Version coupling.** The ground truth moves with the ATLAS pin. A re-pin
  that changes the gold labels or the evaluated set fails `--check` until the
  baseline is regenerated in the same reviewed PR
  (`--write-baseline --write-docs`). A re-baseline is a reviewed decision,
  never a fix for a red gate.

### Findings at the first baseline (2026-12-01) -- dated record, do not regenerate

These sentences describe the tree on 2026-12-01 (ATLAS 2026.10). The generated
block below is the current source. If it disagrees with this section, the block
is right and this section is history.

1. **Every gated heuristic scores below the naive top-k baseline** on micro F1
   at both matching levels. The heuristics are sparse: they predict few
   techniques, with moderate precision and very low recall.
2. **Much of the error is granularity and coverage, not wrong direction.**
   Micro precision rises from `exact` to `parent` matching for every gated
   heuristic: `merge_text` 0.159 to 0.614, `merge_owasp` 0.169 to 0.393,
   `legacy_owasp` 0.158 to 0.289. The tables emit parent techniques (for
   example `AML.T0051`) where MITRE labels sub-techniques (`AML.T0051.001`).
   They also emit nothing for the reconnaissance, resource-development and
   staging steps that make up much of every gold set.
3. **The LLM07 cell (`LLM_TO_ATLAS["LLM07"] -> AML.T0058 -> AML.T0115.001`
   "Models", under "Publish Poisoned AI Artifacts") can be tested on few case
   studies, and those case studies are not the population it labels.**
   - OWASP LLM07 (2026) is *Misinformation*. Corpus-wide, most rows carrying
     LLM07 have a deepfake, misinformation or hallucination attack vector
     (`--corpus-impact` prints the breakdown).
   - MITRE labels the target technique on 3 of the 57 case studies.
   - With published OWASP inputs, the cell fires on 8 case studies and hits
     2: PoisonGPT and Malicious Models on Hugging Face, which really are
     poisoned-model publications. It misses on Tay Poisoning, ChatGPT Package
     Hallucination, the M365 Copilot transaction-hijacking case, the Bard
     conversation-exfiltration case, LLM Jacking and the ProKYC deepfake tool.
     It misses all six at `parent` level too.
   - On text-derived inputs, it fires on 10 and hits 1.

   The benchmark cannot validate the cell for its dominant corpus population;
   that needs the WS2-T2 annotation sample. The semantic-mismatch finding
   (PR-118 review A3) rests on the taxonomy definitions. This benchmark is
   consistent with it (precision 2/8 where it can be tested), but n is too
   small to carry it alone.

   *Update 2026-12-04 (W6 / audit R32; this note is added, the finding above is
   unchanged): the cell no longer exists.* A seeded, stratified, single-annotator
   sample of 30 of the rows that carried it found `AML.T0115.001` wrong on 30 of 30, and the
   alternative `AML.T0048.002` "Societal Harm" right on 7 (13 counting partial
   matches). LLM07 now maps to no ATLAS id in `merge_and_dedupe` (`parse_existing`
   keeps `AML.T0048.001`), the `scrape_aiid` `hallucinat` rule no longer emits
   `AML.T0058`, the `ingest_external` reverse map no longer sends it to LLM07, and
   the label left every row that carried it (count in the delta record). Each gated F1 fell by at most 0.62 points (within
   the 2-point tolerance; baseline not changed): the two hits above went with the
   misses. Sample, option scores and delta:
   `docs/audits/repo-audit-2026-12/W6-R32-sample-2026-12-04.md` and
   `W6-R32-delta-2026-12-04.md`.

<!-- benchmark_atlas:begin (generated by scripts/benchmark_atlas.py --write-docs; do not hand-edit) -->

Ground truth: MITRE ATLAS **2026.11** (`ingest/atlas/ATLAS-2026.11.yaml`, sha256 `e35c866d6a875864...`), 85 case studies in the release.
Evaluated (overlap): **n = 57** case studies; 154 distinct gold techniques; gold-set size median 8, min 1, max 17.
Excluded: 28 (listed at the end of this block).
Curator dependency (merge_owasp, legacy_owasp, published): 41 of the 57 have a hand-curated `ingest/atlas_incidents.json` row; 36 published rows carry OWASP codes, and on 30 of those the curated row itself carries OWASP codes. Those 30 hold 19 of merge_owasp's 23 exact TPs and 48 of legacy_owasp's 58. merge_text has no such dependency.

#### Headline, `exact` matching

| system | gated | micro P | micro R | micro F1 | macro F1 | labels | TP | FP | FN | empty preds | mean pred size |
|---|---|---|---|---|---|---|---|---|---|---|---|
| merge_text | yes | 0.176 | 0.013 | 0.024 | 0.007 | 155 | 6 | 28 | 451 | 23 | 0.60 |
| merge_owasp | yes | 0.167 | 0.050 | 0.077 | 0.016 | 156 | 23 | 115 | 434 | 21 | 2.42 |
| legacy_owasp | yes | 0.162 | 0.127 | 0.142 | 0.039 | 160 | 58 | 300 | 399 | 21 | 6.28 |
| merge_as_ingested | no | 0.298 | 0.037 | 0.066 | 0.003 | 154 | 17 | 40 | 440 | 0 | 1.00 |
| published | no | 0.210 | 0.149 | 0.174 | 0.065 | 159 | 68 | 256 | 389 | 0 | 5.68 |
| naive_top_k (k=8) | no | 0.235 | 0.234 | 0.234 | 0.020 | 154 | 107 | 349 | 350 | 0 | 8.00 |

naive_top_k techniques (exact): `AML.T0065`, `AML.T0015`, `AML.T0051.001`, `AML.T0053`, `AML.T0047`, `AML.T0048.003`, `AML.T0048.000`, `AML.T0012`

#### Headline, `parent` matching

| system | gated | micro P | micro R | micro F1 | macro F1 | labels | TP | FP | FN | empty preds | mean pred size |
|---|---|---|---|---|---|---|---|---|---|---|---|
| merge_text | yes | 0.735 | 0.057 | 0.106 | 0.022 | 101 | 25 | 9 | 413 | 23 | 0.60 |
| merge_owasp | yes | 0.415 | 0.128 | 0.195 | 0.040 | 101 | 56 | 79 | 382 | 21 | 2.37 |
| legacy_owasp | yes | 0.300 | 0.178 | 0.223 | 0.068 | 103 | 78 | 182 | 360 | 21 | 4.56 |
| merge_as_ingested | no | 0.298 | 0.039 | 0.069 | 0.005 | 101 | 17 | 40 | 421 | 0 | 1.00 |
| published | no | 0.395 | 0.240 | 0.298 | 0.115 | 102 | 105 | 161 | 333 | 0 | 4.67 |
| naive_top_k (k=8) | no | 0.309 | 0.322 | 0.315 | 0.037 | 101 | 141 | 315 | 297 | 0 | 8.00 |

naive_top_k techniques (parent): `AML.T0048`, `AML.T0051`, `AML.T0065`, `AML.T0015`, `AML.T0010`, `AML.T0017`, `AML.T0053`, `AML.T0043`

#### Regression gate (invariant 8): baseline ATLAS 2026.11, measured 2026-12-16, tolerance 2 points

`armed` = the baseline exceeds the tolerance, so a regression CAN exceed it. An unarmed metric cannot fail the gate even if it falls to 0. It is still published, but it guards nothing.

| system | level | metric | baseline | current | armed |
|---|---|---|---|---|---|
| merge_text | exact | micro_f1 | 0.0244 | 0.0244 | yes |
| merge_text | exact | macro_f1 | 0.0070 | 0.0070 | **no** |
| merge_text | parent | micro_f1 | 0.1059 | 0.1059 | yes |
| merge_text | parent | macro_f1 | 0.0219 | 0.0219 | yes |
| merge_owasp | exact | micro_f1 | 0.0771 | 0.0773 | yes |
| merge_owasp | exact | macro_f1 | 0.0159 | 0.0160 | **no** |
| merge_owasp | parent | micro_f1 | 0.1948 | 0.1955 | yes |
| merge_owasp | parent | macro_f1 | 0.0399 | 0.0402 | yes |
| legacy_owasp | exact | micro_f1 | 0.1411 | 0.1423 | yes |
| legacy_owasp | exact | macro_f1 | 0.0390 | 0.0395 | yes |
| legacy_owasp | parent | micro_f1 | 0.2219 | 0.2235 | yes |
| legacy_owasp | parent | macro_f1 | 0.0671 | 0.0678 | yes |

#### Mapping-table cells

`fires` = overlap case studies whose heuristic input carries the key (and, for seed cells, has no framework mapping at all, the only time the seed applies); `hits` = of those, how many MITRE labels with the cell's target (exact / parent). `pub` input = the published row's OWASP codes and attack_vector; `text` input = what merge_text derives from the case-study text. `-` = regime not applicable. Gold support = overlap case studies MITRE labels with the target (exact / parent); a cell can only be scored on the case studies where it fires.

| table | key | emits | target (pinned) | gold support | fires pub | hits pub | fires text | hits text |
|---|---|---|---|---|---|---|---|---|
| `merge_and_dedupe.LLM_TO_ATLAS` | LLM01 | AML.T0051 | `AML.T0051` LLM Prompt Injection | 1 / 23 | 19 | 1 / 15 | 16 | 1 / 16 |
| `merge_and_dedupe.LLM_TO_ATLAS` | LLM02 | AML.T0057 -> | `AML.T0085.002` Conversation Context and Memory | 0 / 4 | 17 | 0 / 3 | 4 | 0 / 0 |
| `merge_and_dedupe.LLM_TO_ATLAS` | LLM03 | AML.T0053 | `AML.T0053` AI Agent Tool Invocation | 13 / 13 | 16 | 6 / 6 | 0 | 0 / 0 |
| `merge_and_dedupe.LLM_TO_ATLAS` | LLM04 | AML.T0010 | `AML.T0010` Supply Chain Compromise | 1 / 15 | 18 | 1 / 12 | 4 | 0 / 4 |
| `merge_and_dedupe.LLM_TO_ATLAS` | LLM05 | AML.T0020 | `AML.T0020` Training Data Poisoning | 3 / 3 | 7 | 3 / 3 | 3 | 1 / 1 |
| `merge_and_dedupe.LLM_TO_ATLAS` | LLM06 | AML.T0029 | `AML.T0029` Denial of AI Service | 2 / 2 | 7 | 0 / 0 | 0 | 0 / 0 |
| `merge_and_dedupe.LLM_TO_ATLAS` | LLM08 | AML.T0056 -> | `AML.T0085.003` System Instructions | 0 / 4 | 2 | 0 / 0 | 0 | 0 / 0 |
| `merge_and_dedupe.LLM_TO_ATLAS` | LLM09 | AML.T0066 | `AML.T0066` Retrieval Content Crafting | 2 / 2 | 2 | 1 / 1 | 0 | 0 / 0 |
| `merge_and_dedupe.LLM_TO_ATLAS` | LLM10 | AML.T0050 | `AML.T0050` Command and Scripting Interpreter | 2 / 2 | 13 | 1 / 1 | 4 | 1 / 1 |
| `merge_and_dedupe.ASI_TO_ATLAS` | ASI01 | AML.T0051 | `AML.T0051` LLM Prompt Injection | 1 / 23 | 15 | 1 / 12 | 0 | 0 / 0 |
| `merge_and_dedupe.ASI_TO_ATLAS` | ASI02 | AML.T0053 | `AML.T0053` AI Agent Tool Invocation | 13 / 13 | 18 | 7 / 7 | 0 | 0 / 0 |
| `merge_and_dedupe.ASI_TO_ATLAS` | ASI03 | AML.T0012 | `AML.T0012` Valid Accounts | 9 / 9 | 7 | 3 / 3 | 0 | 0 / 0 |
| `merge_and_dedupe.ASI_TO_ATLAS` | ASI04 | AML.T0010 | `AML.T0010` Supply Chain Compromise | 1 / 15 | 18 | 1 / 12 | 0 | 0 / 0 |
| `merge_and_dedupe.ASI_TO_ATLAS` | ASI05 | AML.T0050 | `AML.T0050` Command and Scripting Interpreter | 2 / 2 | 11 | 1 / 1 | 0 | 0 / 0 |
| `merge_and_dedupe.ASI_TO_ATLAS` | ASI06 | AML.T0066 | `AML.T0066` Retrieval Content Crafting | 2 / 2 | 9 | 2 / 2 | 0 | 0 / 0 |
| `merge_and_dedupe.ASI_TO_ATLAS` | ASI07 | AML.T0053 | `AML.T0053` AI Agent Tool Invocation | 13 / 13 | 3 | 1 / 1 | 0 | 0 / 0 |
| `merge_and_dedupe.ASI_TO_ATLAS` | ASI08 | AML.T0048 | `AML.T0048` External Harms | 4 / 29 | 2 | 0 / 2 | 0 | 0 / 0 |
| `merge_and_dedupe.ASI_TO_ATLAS` | ASI09 | AML.T0048.003 | `AML.T0048.003` User Harm | 12 / 29 | 13 | 5 / 9 | 0 | 0 / 0 |
| `merge_and_dedupe.ASI_TO_ATLAS` | ASI10 | AML.T0048 | `AML.T0048` External Harms | 4 / 29 | 2 | 0 / 0 | 0 | 0 / 0 |
| `merge_and_dedupe._VECTOR_TO_ATLAS_SEED` | adversarial-input | AML.T0015 | `AML.T0015` Evade AI Model | 17 / 17 | 0 | 0 / 0 | 3 | 3 / 3 |
| `merge_and_dedupe._VECTOR_TO_ATLAS_SEED` | evasion | AML.T0015 | `AML.T0015` Evade AI Model | 17 / 17 | 0 | 0 / 0 | 0 | 0 / 0 |
| `parse_existing.LLM_TO_ATLAS` | LLM01 | AML.T0051 | `AML.T0051` LLM Prompt Injection | 1 / 23 | 19 | 1 / 15 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM01 | AML.T0051.000 | `AML.T0051.000` Direct | 7 / 23 | 19 | 3 / 15 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM01 | AML.T0051.001 | `AML.T0051.001` Indirect | 15 / 23 | 19 | 10 / 15 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM02 | AML.T0057 -> | `AML.T0085.002` Conversation Context and Memory | 0 / 4 | 17 | 0 / 3 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM02 | AML.T0024 | `AML.T0024` Exfiltration via AI Inference API | 1 / 1 | 17 | 0 / 0 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM03 | AML.T0053 | `AML.T0053` AI Agent Tool Invocation | 13 / 13 | 16 | 6 / 6 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM03 | AML.T0048 | `AML.T0048` External Harms | 4 / 29 | 16 | 0 / 9 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM04 | AML.T0010 | `AML.T0010` Supply Chain Compromise | 1 / 15 | 18 | 1 / 12 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM04 | AML.T0010.001 | `AML.T0010.001` Software | 5 / 15 | 18 | 5 / 12 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM04 | AML.T0010.003 | `AML.T0010.003` Model Repository | 4 / 15 | 18 | 4 / 12 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM05 | AML.T0018 | `AML.T0018` Manipulate AI Model Artifact | 0 / 4 | 7 | 0 / 3 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM05 | AML.T0019 -> | `AML.T0115.000` Datasets | 1 / 7 | 7 | 1 / 2 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM05 | AML.T0020 | `AML.T0020` Training Data Poisoning | 3 / 3 | 7 | 3 / 3 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM05 | AML.T0059 | `AML.T0059` Erode Dataset Integrity | 1 / 1 | 7 | 1 / 1 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM06 | AML.T0029 | `AML.T0029` Denial of AI Service | 2 / 2 | 7 | 0 / 0 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM06 | AML.T0034 | `AML.T0034` Cost Harvesting | 0 / 0 | 7 | 0 / 0 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM06 | AML.T0046 | `AML.T0046` Spamming AI System with Chaff Data | 0 / 0 | 7 | 0 / 0 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM07 | AML.T0048.001 | `AML.T0048.001` Reputational Harm | 2 / 29 | 8 | 2 / 7 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM08 | AML.T0056 -> | `AML.T0085.003` System Instructions | 0 / 4 | 2 | 0 / 0 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM08 | AML.T0067 | `AML.T0067` LLM Response Components Manipulation | 0 / 2 | 2 | 0 / 0 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM09 | AML.T0066 | `AML.T0066` Retrieval Content Crafting | 2 / 2 | 2 | 1 / 1 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM09 | AML.T0070 | `AML.T0070` RAG Poisoning | 3 / 3 | 2 | 2 / 2 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM10 | AML.T0050 | `AML.T0050` Command and Scripting Interpreter | 2 / 2 | 13 | 1 / 1 | - | - |
| `parse_existing.LLM_TO_ATLAS` | LLM10 | AML.T0060 | `AML.T0060` Publish Hallucinated Entities | 1 / 1 | 13 | 1 / 1 | - | - |
| `parse_existing.ASI_TO_ATLAS` | ASI01 | AML.T0051 | `AML.T0051` LLM Prompt Injection | 1 / 23 | 15 | 1 / 12 | - | - |
| `parse_existing.ASI_TO_ATLAS` | ASI02 | AML.T0053 | `AML.T0053` AI Agent Tool Invocation | 13 / 13 | 18 | 7 / 7 | - | - |
| `parse_existing.ASI_TO_ATLAS` | ASI02 | AML.T0050 | `AML.T0050` Command and Scripting Interpreter | 2 / 2 | 18 | 1 / 1 | - | - |
| `parse_existing.ASI_TO_ATLAS` | ASI03 | AML.T0012 | `AML.T0012` Valid Accounts | 9 / 9 | 7 | 3 / 3 | - | - |
| `parse_existing.ASI_TO_ATLAS` | ASI03 | AML.T0055 | `AML.T0055` Unsecured Credentials | 7 / 7 | 7 | 2 / 2 | - | - |
| `parse_existing.ASI_TO_ATLAS` | ASI04 | AML.T0010 | `AML.T0010` Supply Chain Compromise | 1 / 15 | 18 | 1 / 12 | - | - |
| `parse_existing.ASI_TO_ATLAS` | ASI04 | AML.T0010.001 | `AML.T0010.001` Software | 5 / 15 | 18 | 5 / 12 | - | - |
| `parse_existing.ASI_TO_ATLAS` | ASI05 | AML.T0050 | `AML.T0050` Command and Scripting Interpreter | 2 / 2 | 11 | 1 / 1 | - | - |
| `parse_existing.ASI_TO_ATLAS` | ASI05 | AML.T0011 | `AML.T0011` User Execution | 2 / 10 | 11 | 1 / 5 | - | - |
| `parse_existing.ASI_TO_ATLAS` | ASI05 | AML.T0049 | `AML.T0049` Exploit Public-Facing Application | 4 / 4 | 11 | 2 / 2 | - | - |
| `parse_existing.ASI_TO_ATLAS` | ASI06 | AML.T0066 | `AML.T0066` Retrieval Content Crafting | 2 / 2 | 9 | 2 / 2 | - | - |
| `parse_existing.ASI_TO_ATLAS` | ASI06 | AML.T0020 | `AML.T0020` Training Data Poisoning | 3 / 3 | 9 | 1 / 1 | - | - |
| `parse_existing.ASI_TO_ATLAS` | ASI06 | AML.T0059 | `AML.T0059` Erode Dataset Integrity | 1 / 1 | 9 | 0 / 0 | - | - |
| `parse_existing.ASI_TO_ATLAS` | ASI07 | AML.T0053 | `AML.T0053` AI Agent Tool Invocation | 13 / 13 | 3 | 1 / 1 | - | - |
| `parse_existing.ASI_TO_ATLAS` | ASI08 | AML.T0048 | `AML.T0048` External Harms | 4 / 29 | 2 | 0 / 2 | - | - |
| `parse_existing.ASI_TO_ATLAS` | ASI09 | AML.T0048.001 | `AML.T0048.001` Reputational Harm | 2 / 29 | 13 | 1 / 9 | - | - |
| `parse_existing.ASI_TO_ATLAS` | ASI09 | AML.T0048.003 | `AML.T0048.003` User Harm | 12 / 29 | 13 | 5 / 9 | - | - |
| `parse_existing.ASI_TO_ATLAS` | ASI10 | AML.T0048 | `AML.T0048` External Harms | 4 / 29 | 2 | 0 / 0 | - | - |
| `parse_existing.ATTACK_VECTOR_HINTS` | command-injection | AML.T0050 | `AML.T0050` Command and Scripting Interpreter | 2 / 2 | 0 | 0 / 0 | - | - |
| `parse_existing.ATTACK_VECTOR_HINTS` | data-exfiltration | AML.T0024 | `AML.T0024` Exfiltration via AI Inference API | 1 / 1 | 1 | 0 / 0 | - | - |
| `parse_existing.ATTACK_VECTOR_HINTS` | data-exfiltration | AML.T0025 | `AML.T0025` Exfiltration via Cyber Means | 9 / 9 | 1 | 1 / 1 | - | - |
| `parse_existing.ATTACK_VECTOR_HINTS` | data-exfiltration | AML.T0057 -> | `AML.T0085.002` Conversation Context and Memory | 0 / 4 | 1 | 0 / 1 | - | - |
| `parse_existing.ATTACK_VECTOR_HINTS` | deserialization | AML.T0010.001 | `AML.T0010.001` Software | 5 / 15 | 0 | 0 / 0 | - | - |
| `parse_existing.ATTACK_VECTOR_HINTS` | deserialization | AML.T0050 | `AML.T0050` Command and Scripting Interpreter | 2 / 2 | 0 | 0 / 0 | - | - |
| `parse_existing.ATTACK_VECTOR_HINTS` | indirect-prompt-injection | AML.T0051.001 | `AML.T0051.001` Indirect | 15 / 23 | 0 | 0 / 0 | - | - |
| `parse_existing.ATTACK_VECTOR_HINTS` | jailbreak | AML.T0054 | `AML.T0054` LLM Jailbreak | 5 / 5 | 0 | 0 / 0 | - | - |
| `parse_existing.ATTACK_VECTOR_HINTS` | memory-poisoning | AML.T0020 | `AML.T0020` Training Data Poisoning | 3 / 3 | 0 | 0 / 0 | - | - |
| `parse_existing.ATTACK_VECTOR_HINTS` | memory-poisoning | AML.T0066 | `AML.T0066` Retrieval Content Crafting | 2 / 2 | 0 | 0 / 0 | - | - |
| `parse_existing.ATTACK_VECTOR_HINTS` | prompt-injection | AML.T0051 | `AML.T0051` LLM Prompt Injection | 1 / 23 | 3 | 1 / 3 | - | - |
| `parse_existing.ATTACK_VECTOR_HINTS` | prompt-injection | AML.T0051.000 | `AML.T0051.000` Direct | 7 / 23 | 3 | 0 / 3 | - | - |
| `parse_existing.ATTACK_VECTOR_HINTS` | rce | AML.T0050 | `AML.T0050` Command and Scripting Interpreter | 2 / 2 | 1 | 1 / 1 | - | - |
| `parse_existing.ATTACK_VECTOR_HINTS` | rce | AML.T0049 | `AML.T0049` Exploit Public-Facing Application | 4 / 4 | 1 | 0 / 0 | - | - |
| `parse_existing.ATTACK_VECTOR_HINTS` | sandbox-escape | AML.T0050 | `AML.T0050` Command and Scripting Interpreter | 2 / 2 | 0 | 0 / 0 | - | - |
| `parse_existing.ATTACK_VECTOR_HINTS` | ssrf | AML.T0049 | `AML.T0049` Exploit Public-Facing Application | 4 / 4 | 0 | 0 / 0 | - | - |
| `parse_existing.ATTACK_VECTOR_HINTS` | supply-chain | AML.T0010 | `AML.T0010` Supply Chain Compromise | 1 / 15 | 4 | 0 / 4 | - | - |
| `parse_existing.ATTACK_VECTOR_HINTS` | tool-abuse | AML.T0053 | `AML.T0053` AI Agent Tool Invocation | 13 / 13 | 0 | 0 / 0 | - | - |

#### Per-technique, `exact` matching (gold support >= 1 or predicted by a gated system)

Columns per system: P / R / F1 (predicted count).

| technique | name | support | merge_text | merge_owasp | legacy_owasp | published |
|---|---|---|---|---|---|---|
| `AML.T0065` | LLM Prompt Crafting | 19 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0015` | Evade AI Model | 17 | 1.000 / 0.176 / 0.300 (3) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.565 / 0.765 / 0.650 (23) |
| `AML.T0051.001` | Indirect | 15 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.526 / 0.667 / 0.588 (19) | 0.533 / 0.533 / 0.533 (15) |
| `AML.T0053` | AI Agent Tool Invocation | 13 | 0.000 / 0.000 / 0.000 (0) | 0.368 / 0.538 / 0.438 (19) | 0.368 / 0.538 / 0.438 (19) | 0.368 / 0.538 / 0.438 (19) |
| `AML.T0047` | AI-Enabled Product or Service | 12 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0048.003` | User Harm | 12 | 0.000 / 0.000 / 0.000 (0) | 0.385 / 0.417 / 0.400 (13) | 0.385 / 0.417 / 0.400 (13) | 0.385 / 0.417 / 0.400 (13) |
| `AML.T0048.000` | Financial Harm | 10 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0012` | Valid Accounts | 9 | 0.000 / 0.000 / 0.000 (0) | 0.429 / 0.333 / 0.375 (7) | 0.429 / 0.333 / 0.375 (7) | 0.429 / 0.333 / 0.375 (7) |
| `AML.T0017` | Develop Capabilities | 9 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0025` | Exfiltration via Cyber Means | 9 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 1.000 / 0.111 / 0.200 (1) | 0.000 / 0.000 / 0.000 (1) |
| `AML.T0093` | Prompt Infiltration via Public-Facing Application | 9 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0042` | Verify Attack | 8 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.429 / 0.375 / 0.400 (7) |
| `AML.T0000` | Search Open Technical Databases | 7 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0051.000` | Direct | 7 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.158 / 0.429 / 0.231 (19) | 0.250 / 0.286 / 0.267 (8) |
| `AML.T0055` | Unsecured Credentials | 7 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.286 / 0.286 / 0.286 (7) | 0.375 / 0.429 / 0.400 (8) |
| `AML.T0068` | LLM Prompt Obfuscation | 6 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0079` | Stage Capabilities | 6 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0002.000` | Datasets | 5 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0010.001` | Software | 5 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.278 / 1.000 / 0.435 (18) | 0.333 / 1.000 / 0.500 (15) |
| `AML.T0021` | Establish Accounts | 5 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0031` | Erode AI Model Integrity | 5 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 1.000 / 0.200 / 0.333 (1) |
| `AML.T0040` | AI Model Inference API Access | 5 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (8) |
| `AML.T0048.004` | AI Intellectual Property Theft | 5 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0054` | LLM Jailbreak | 5 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0073` | Impersonation | 5 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0086` | Exfiltration via AI Agent Tool Invocation | 5 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0002.001` | Models | 4 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0010.003` | Model Repository | 4 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.222 / 1.000 / 0.364 (18) | 0.000 / 0.000 / 0.000 (5) |
| `AML.T0017.000` | Adversarial AI Attacks | 4 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0048` | External Harms | 4 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (4) | 0.000 / 0.000 / 0.000 (17) | 0.000 / 0.000 / 0.000 (17) |
| `AML.T0049` | Exploit Public-Facing Application | 4 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.182 / 0.500 / 0.267 (11) | 0.250 / 0.250 / 0.250 (4) |
| `AML.T0074` | Masquerading | 4 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0078` | Drive-by Compromise | 4 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0135` | Outputs from AI Models | 4 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0002` | Acquire Public AI Artifacts | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (1) |
| `AML.T0004` | Search Application Repositories | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0005` | Replicate AI Model Behavior | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0005.001` | Replicate Behavior from Model Outputs | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0010.005` | AI Agent Tool | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0011.002` | Poisoned AI Agent Tool | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0016.000` | Adversarial AI Attack Implementations | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0016.001` | Software Tools | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0016.002` | Generative AI | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.500 / 0.333 / 0.400 (2) |
| `AML.T0018.000` | Modify AI Model Weights | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0020` | Training Data Poisoning | 3 | 0.333 / 0.333 / 0.333 (3) | 0.429 / 1.000 / 0.600 (7) | 0.214 / 1.000 / 0.353 (14) | 0.375 / 1.000 / 0.545 (8) |
| `AML.T0035` | AI Artifact Collection | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0037` | Data from Local System | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0043.002` | Black-Box Transfer | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0043.003` | Manual Modification | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0044` | Full AI Model Access | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (2) |
| `AML.T0070` | RAG Poisoning | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 1.000 / 0.667 / 0.800 (2) | 0.000 / 0.000 / 0.000 (1) |
| `AML.T0072` | Cyber Communication Channel | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.333 / 0.333 / 0.333 (3) |
| `AML.T0077` | LLM Response Rendering | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0081` | Modify AI Agent Configuration | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0085.001` | AI Agent Tools | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 1.000 / 0.667 / 0.800 (2) |
| `AML.T0087` | Gather Victim Identity Information | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0112.000` | Local AI Agent | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0115.001` | Models | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0115.002` | AI Agent Tools | 3 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0001` | Search Open AI Vulnerability Analysis | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0003` | Search Victim-Owned Websites | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0007` | Discover AI Artifacts | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (1) |
| `AML.T0008` | Acquire Infrastructure | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (2) |
| `AML.T0008.002` | Domains | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0008.005` | AI Service Proxies | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0011` | User Execution | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.091 / 0.500 / 0.154 (11) | 0.100 / 0.500 / 0.167 (10) |
| `AML.T0011.000` | Unsafe AI Artifacts | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0011.001` | Malicious Package | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0018.001` | Modify AI Model Architecture | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0029` | Denial of AI Service | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (7) | 0.000 / 0.000 / 0.000 (7) | 0.000 / 0.000 / 0.000 (7) |
| `AML.T0041` | Physical Environment Access | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 1.000 / 0.500 / 0.667 (1) |
| `AML.T0043.000` | White-Box Optimization | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (1) |
| `AML.T0043.001` | Black-Box Optimization | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (1) |
| `AML.T0048.001` | Reputational Harm | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.143 / 1.000 / 0.250 (14) | 0.000 / 0.000 / 0.000 (1) |
| `AML.T0050` | Command and Scripting Interpreter | 2 | 0.250 / 0.500 / 0.333 (4) | 0.062 / 0.500 / 0.111 (16) | 0.045 / 0.500 / 0.083 (22) | 0.059 / 0.500 / 0.105 (17) |
| `AML.T0051.002` | Triggered | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0052` | Phishing | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0063` | Discover AI Model Outputs | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0066` | Retrieval Content Crafting | 2 | 0.000 / 0.000 / 0.000 (0) | 0.222 / 1.000 / 0.364 (9) | 0.222 / 1.000 / 0.364 (9) | 0.222 / 1.000 / 0.364 (9) |
| `AML.T0069.000` | Special Character Sets | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0069.001` | System Instruction Keywords | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0080.000` | Memory | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0080.001` | Thread | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0083` | Credentials from AI Agent Configuration | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0085.000` | RAG Databases | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0088` | Generate Deepfakes | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0092` | Manipulate User LLM Chat History | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0098` | AI Agent Tool Credential Harvesting | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0101` | Data Destruction via AI Agent Tool Invocation | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0105` | Escape to Host | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0110.000` | Definition and Instructions | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0143` | LLM Prompt Propagation | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0147.000` | Training on Poisoned Data | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0148` | Embed Malicious Code in AI Artifacts | 2 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0000.001` | Pre-Print Repositories | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0000.003` | Scan Databases | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0002.002` | AI Agent Configuration | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0005.000` | Replicate Behavior from Gathered AI Artifacts | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0006` | Active Scanning | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0006.003` | Probe AI Agent Trigger Channels | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0008.000` | AI Development Workspaces | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0008.001` | Consumer Hardware | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0008.003` | Physical Countermeasures | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0010` | Supply Chain Compromise | 1 | 0.000 / 0.000 / 0.000 (4) | 0.056 / 1.000 / 0.105 (18) | 0.056 / 1.000 / 0.105 (18) | 0.056 / 1.000 / 0.105 (18) |
| `AML.T0010.002` | Data Repository | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (1) |
| `AML.T0010.004` | Container Registry | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0011.003` | Malicious Link | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0013` | Discover AI Model Ontology | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0016` | Obtain Capabilities | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (1) |
| `AML.T0024` | Exfiltration via AI Inference API | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (17) | 0.000 / 0.000 / 0.000 (13) |
| `AML.T0036` | Data from Information Repositories | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0043` | Craft Adversarial Data | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (10) |
| `AML.T0043.004` | Insert Backdoor Trigger | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0048.002` | Societal Harm | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0051` | LLM Prompt Injection | 1 | 0.062 / 1.000 / 0.118 (16) | 0.053 / 1.000 / 0.100 (19) | 0.053 / 1.000 / 0.100 (19) | 0.053 / 1.000 / 0.100 (19) |
| `AML.T0052.000` | Spearphishing via Social Engineering LLM | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0059` | Erode Dataset Integrity | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.071 / 1.000 / 0.133 (14) | 0.000 / 0.000 / 0.000 (3) |
| `AML.T0060` | Publish Hallucinated Entities | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.077 / 1.000 / 0.143 (13) | 0.000 / 0.000 / 0.000 (3) |
| `AML.T0061` | LLM Prompt Self-Replication | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0062` | Discover LLM Hallucinations | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 1.000 / 1.000 / 1.000 (1) |
| `AML.T0064` | Gather RAG-Indexed Targets | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0067.000` | Source Attribution | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0067.002` | Action Summaries | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0069.002` | System Prompt | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0071` | False RAG Entry Injection | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0075` | Enterprise Resource Discovery | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0076` | Corrupt AI Model Files to Impair Scanning | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0082` | RAG Credential Harvesting | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0084.000` | Embedded Knowledge | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0084.001` | Tool Definitions | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0084.002` | Activation Triggers | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0084.003` | Call Chains | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0089` | Enterprise Environment Discovery | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0090` | OS Credential Dumping | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 1.000 / 1.000 / 1.000 (1) |
| `AML.T0091.000` | Application Access Token | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0094` | Delay Execution of LLM Instructions | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0095` | Search Open Websites/Domains | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0095.000` | Code Repositories | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0096` | AI Service API | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0097` | Virtualization/Sandbox Evasion | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0100` | AI Agent Clickbait | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0102` | Generate Malicious Commands | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0103` | Deploy AI Agent | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0106` | Exploitation for Credential Access | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0107` | Exploitation for Defense Evasion | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0108` | AI Agent | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0109` | AI Supply Chain Rug Pull | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0110.001` | Implementation | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0111` | AI Supply Chain Reputation Inflation | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0115.000` | Datasets | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.143 / 1.000 / 0.250 (7) | 0.143 / 1.000 / 0.250 (7) |
| `AML.T0132` | Misconfigured or Publicly Exposed AI Services | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0139` | Compromise Accounts | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0140` | Centralized AI Service Request Routing | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0146` | Transform AI Model for Attack Development | 1 | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) | 0.000 / 0.000 / 0.000 (0) |
| `AML.T0018` | Manipulate AI Model Artifact | 0 | - | - | 0.000 / 0.000 / 0.000 (7) | 0.000 / 0.000 / 0.000 (5) |
| `AML.T0034` | Cost Harvesting | 0 | - | - | 0.000 / 0.000 / 0.000 (7) | - |
| `AML.T0046` | Spamming AI System with Chaff Data | 0 | - | - | 0.000 / 0.000 / 0.000 (7) | - |
| `AML.T0067` | LLM Response Components Manipulation | 0 | - | - | 0.000 / 0.000 / 0.000 (2) | 0.000 / 0.000 / 0.000 (2) |
| `AML.T0085.002` | Conversation Context and Memory | 0 | 0.000 / 0.000 / 0.000 (4) | 0.000 / 0.000 / 0.000 (17) | 0.000 / 0.000 / 0.000 (17) | 0.000 / 0.000 / 0.000 (17) |
| `AML.T0085.003` | System Instructions | 0 | - | 0.000 / 0.000 / 0.000 (2) | 0.000 / 0.000 / 0.000 (2) | 0.000 / 0.000 / 0.000 (2) |

#### Excluded case studies

- 28: in the pinned release but not in ingest/atlas_full.json (not ingested): AML.CS0057, AML.CS0058, AML.CS0059, AML.CS0060, AML.CS0061, AML.CS0062, AML.CS0063, AML.CS0064, AML.CS0065, AML.CS0066, AML.CS0067, AML.CS0068, AML.CS0069, AML.CS0070, AML.CS0071, AML.CS0072, AML.CS0073, AML.CS0074, AML.CS0075, AML.CS0076, AML.CS0077, AML.CS0078, AML.CS0079, AML.CS0080, AML.CS0081, AML.CS0082, AML.CS0083, AML.CS0084

<!-- benchmark_atlas:end -->
