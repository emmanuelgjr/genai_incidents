# R37: false `rce` labels on OECD rows (dated record, 2026-12-23; do not regenerate)

**Ruling D214 (user, 2026-12-23), closing RU-06:** one label-only change to the frozen OECD file is approved, to remove the
false "remote code execution" labels. OECD stays held otherwise (D114).

## Cause and fix

`scripts/ingest_oecd_aim.py` tested `"rce" in text`, which is true for "source", "force" and "enforcement". A hit set
`attack_vector: rce`, `LLM10`, `ASI05` and at least High severity; the merge then added `AML.T0050`. The rule now matches
`\brce\b` or "code execution". The AIID copy of this bug was D155.

`scripts/relabel_oecd_rce.py` applies the fix to the committed rows, offline and once. Its docstring gives the rules.
Evidence is each row's own codes, its title and its article titles, because the page text was never kept.

## Effect

| | Before | After |
|---|---|---|
| Rows in `data/incidents.json` | 16,074 | 16,074 (same ID set) |
| OECD-only rows labelled `rce` | 1,372 | 13 |
| All rows labelled `rce` | 2,177 | 818 |

1,853 of 4,160 ingest rows changed; they feed 1,825 dataset rows. No other dataset row changed.

| Field | Rows | Detail |
|---|---|---|
| `attack_vector` | 1,359 | all from `rce`: 1,066 to `other`, 131 `privacy-violation`, 45 `misinformation`, 34 `supply-chain`, 83 to ten others |
| `owasp_asi` | 1,823 | `ASI05` removed |
| `owasp_llm` | 1,776 | `LLM10` removed; the merge then added `LLM06` on 3 and `LLM07` on 2 |
| `mitre_atlas` | 1,774 | `AML.T0050` removed; `AML.T0029` added on 3 |
| `nist_ai_rmf`, `mitre_atlas_tactics` | 1,722 each | follow the codes above |
| `severity` | 1,197 | all High to Medium |
| `description` | 1,359 | the template names the vector |
| `label_method`, `updated`, `last_seen` | 1,825 each | follow the change |

Not changed: titles, dates, references, `added`, `corpus`, `tier`, `status`. 157 changed rows are landmark rows.

## Limits

- An incident whose page text did mention code execution, but whose titles do not, loses the label.
- Severity went to Medium where no title supports High. Medium is the default, not an assessment.
- "Ransomware" still maps to `rce` by a separate rule, left alone as in D155. Of the 13 rows still labelled `rce`, 3 name
  code execution in a title, 2 name ransomware, and 8 carry `ASI05` without `LLM10`, which only the "ransomware" rule
  produces. Those 8 have no title support, and several look like general cybersecurity news. They are a separate question.
- The ingest's relevance filter also contains `rce`. It is an admission filter, not a label, and is unchanged.
- Earlier corpus values may carry the same bug. They are outside this ruling.

## Guard

`merge_and_dedupe.APPROVED_HELD_LABEL_CHANGE` pins the file's sha256 before and after. The build accepts the change only for
those exact bytes, and only if every field outside the five label fields is identical. Any other edit to a held file is
refused as before. Per-row before and after values are in `R37-oecd-rce-relabel-2026-12-23.json`.
