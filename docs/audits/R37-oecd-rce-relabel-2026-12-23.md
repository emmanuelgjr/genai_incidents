# R37: false `rce` labels on OECD rows (dated record, 2026-12-23; do not regenerate)

**Ruling D214 (user, 2026-12-23), closing RU-06:** one label-only change to the frozen OECD file is approved, to remove the
false "remote code execution" labels. OECD stays held otherwise (D114).

## Cause and fix

`scripts/ingest_oecd_aim.py` tested `"rce" in text`, which is true for "source", "force" and "enforcement". A hit set
`attack_vector: rce`, `LLM10`, `ASI05` and at least High severity; the merge then added `AML.T0050`. The rule now matches
`\brce\b`, "code execution" and "arbitrary code" or "arbitrary command". The AIID copy of this bug was D155.

`scripts/relabel_oecd_rce.py` applies the fix to the committed rows, once and offline. Its docstring gives the rules.

**Evidence:** the title, the article titles, the row's own codes, and OECD's summary. The summary left the current file on
2026-07-30 (E21), so it is read from git history at `fe732a14`. As E21 requires, only labels derived from it are written,
never its text.

## Effect

| | Before | After |
|---|---|---|
| Rows in `data/incidents.json` | 16,074 | 16,074 (same ID set) |
| OECD-only rows labelled `rce` | 1,372 | 18 |
| All rows labelled `rce` | 2,177 | 823 |

1,848 of 4,160 ingest rows changed; they feed 1,820 dataset rows. No other dataset row changed.

| Field | Rows | Detail |
|---|---|---|
| `attack_vector` | 1,354 | all from `rce`: 947 to `other`, 201 to `privacy-violation`, 83 to `misinformation`, 35 to `supply-chain`, 88 to 11 others |
| `owasp_asi` | 1,813 | `ASI05` removed |
| `owasp_llm` | 1,772 | `LLM10` removed from 1,772; the merge then added `LLM07` on 3 and `LLM04` on 1 |
| `mitre_atlas` | 1,765 | `AML.T0050` removed from 1,765; `AML.T0015` and `AML.T0010` added on 1 each |
| `nist_ai_rmf` | 1,713 | follows the codes above |
| `mitre_atlas_tactics` | 1,715 | follows the codes above |
| `severity` | 1,053 | all High to Medium |
| `description` | 1,354 | the template names the vector |
| `label_method`, `updated`, `last_seen` | 1,820 each | follow the change |

Not changed: titles, dates, references, `added`, `corpus`, `tier`, `status`. 157 changed rows are landmark rows.

## First version withdrawn

The first version (`e05ac7f2`, never merged) used titles alone. Its review found false `dos` labels from the Portuguese and
Spanish word "dos", real code-execution labels removed, and at least 67 severities lowered against the summary's evidence. It
also said OECD's text was never kept, which was wrong. This version replaces it.

## Limits

- The ingest also read OECD's longer "evidences" text, which was never committed. A label that only that text supported is
  lost, and High drops to Medium where no remaining evidence supports it. Medium is the default, not an assessment.
- 6 of the 18 rows still labelled `rce` have evidence of code execution. The other 12 come from the separate "ransomware"
  rule, left alone as in D155; several look like general cybersecurity news.
- The ingest's relevance filter also contains `rce`. It is an admission filter, not a label, and is unchanged.
- Earlier corpus values may carry the same bug. They are outside this ruling.

## Guard

`merge_and_dedupe.APPROVED_HELD_LABEL_CHANGE` pins the file's sha256 before and after. The build accepts the change only for
those exact bytes, and only if every field outside the five label fields is identical. Any other edit to a held file is
refused as before. Per-row before and after values are in `R37-oecd-rce-relabel-2026-12-23.json`.
