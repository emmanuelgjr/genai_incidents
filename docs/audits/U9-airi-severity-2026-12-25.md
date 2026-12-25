# U9: AIRI severity read on the wrong scale (dated record, 2026-12-25; do not regenerate)

**Approved by the user on 2026-12-25:** one severity-only correction to the frozen AIRI file, with the missing scores taken
from AIRI's public page. AIRI stays retired as a source (D108).

## Cause and fix

AIRI gives each incident a highest-severity score from 1 to 5. `scripts/ingest_airi_navigator.py` read it as 0 to 3.

| Score | AIRI's name | Rows in the file | Was read as | Now |
|---|---|---|---|---|
| 1 | Negligible | 296 | Medium | Low |
| 2 | Minor | 701 | High | Medium |
| 3 | Substantial | 302 | Critical | High |
| 4 | Severe | 145 | Medium (fallback) | Critical |
| 5 | Catastrophic | 13 | Medium (fallback) | Critical |

The committed file kept only the label, so 1, 4 and 5 could not be told apart. The scores were read from
`https://www.airi-navigator.com/incidents/high-severity`, saved once by hand on 2026-12-25 with `curl` rather than the
project's shared fetch helper; the site's robots.txt allows the page. The page's sha256 is in the JSON record. All 1,457 rows
are on the page, and every score explains the old label. `scripts/rescale_airi_severity.py` wrote the labels and stored each
score as `airi_severity`. The ingest now stops on a score outside 1 to 5.

One merge rule changed, for entries with an AIRI row only: a severity nobody assessed (`default`) no longer beats a stated
one. Without this, the AIID import's `Medium` placeholder hid every `Low`.

## Effect on `data/incidents.json`

16,151 rows before and after, same ID set. 1,267 rows changed, all with an AIRI row.

| Field | Rows | Detail |
|---|---|---|
| `severity` | 1,181 | High to Medium 593, Medium to Low 243, Critical to High 225, Medium to Critical 106, High to Critical 14 |
| `label_method` | 1,256 | the `severity` method only; AIRI's value is now `mapping-table`, since our table chooses the label |
| `updated`, `last_seen` | 1,181 each | follow the severity change |

Nothing else changed. On the 99 U8 entries with a severity answer, exact matches go from 35 to 44, too high from 55 to 36, too
low from 9 to 19, and two or more levels off from 22 to 15. That sample exposed the problem, so this is not an independent
test, and the published U8 figures still describe v2.15.0.

## Limits

- The merge keeps the higher of two stated severities. A keyword rule on AIID text ("dead", "millions") still outranks AIRI's
  score on 143 entries, 14 of which AIRI scores 1 and we publish as Critical. Another 32 entries sit above AIRI's level because
  a different source states a higher severity.
- AIRI's highest score covers direct harm only. On 313 incidents on the page, an indirect or inferred harm scores higher.
- AIRI's scores have not been reviewed here.
- The same problem exists outside AIRI. A general rule would change 8 more entries: a `Medium` placeholder hides a stated Low on
  INC-03148, INC-04258, INC-04528 and INC-07256, and ATLAS's constant `High` hides a stated Medium on INC-04792, INC-06373,
  INC-06406 and INC-06785. They are outside this approval and unchanged.
- The exception applies only once an AIRI row is one of the two being merged, so it depends on merge order in principle. No
  current entry is affected.

## Guard

`merge_and_dedupe.APPROVED_HELD_LABEL_CHANGES` pins the AIRI file's sha256 before and after, and allows only `severity` and
`airi_severity` to differ. Tests: `tests/test_u9_airi_severity.py`.
