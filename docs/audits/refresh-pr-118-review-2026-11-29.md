# Refresh PR #118 per-entity review (dated record, 2026-11-29; do not regenerate)

Reviewer: label-scientist (WS2). Read-only review. This file is the only change. Nothing was merged or pushed to `auto-refresh/data`, and the PR has no comments from this review.
PR #118: branch `auto-refresh/data`, head `d615ed9c`, base `14514c5b`. This is the first live run of D155 (AIID `rce` whole-word fix) and D156(a) (corpus-flip check).

## VERDICT: MERGEABLE WITH ADVISORIES

**UNEXPLAINED rows: none (0 of 172 changed rows, 0 of 9 added rows).**

- Every changed row is accounted for. 163 AIID-carrying rows changed, and each one is explained by D155 plus the merge's documented downstream steps (4b reclassify, 4c seed, `fill_taxonomy`, max-severity-on-merge).
- 9 non-AIID rows changed. Each is a CVE-sweep `status_reason.as_of` date bump with no status change.
- No field outside the D120 table moved on any AIID row. No `title`, `description`, `corpus`, `tier`, `quality_tier`, `status`, `references` or `retracted` change occurred anywhere in the corpus.
- No row was removed.
- All of my figures match the PR body's D120 report, per entity as well as in aggregate.

The advisories (§9) are pre-existing label-quality issues that this run exposes. None is a defect introduced by the PR.

## Method (different route from the workflow)

- The workflow's `aiid_change_report.py` was not used or read for figures.
- My script keys `data/incidents.json` by `id` at base and at head and compares **whole objects field by field**, with an absent key counted as a difference. It does the same for `ingest/aiid_full.json`, keyed by `source_id`.
- Attribution is per row. Each changed INC row has to have a changed AIID co-source in the snapshot, and every label it lost has to be exactly the D155 artifact set.
- Severity masking was checked per row against every other ingest file's severity for the row's co-sources.
- Upstream AIID text was read independently for a seeded sample: the `incidentdatabase.ai/cite/N` pages, fetched 2026-11-29.
- Reproduce: save the Appendix A script as `pr118_review.py` and run `python -I pr118_review.py <repo-checkout> <scratch-dir>`. It needs `git fetch origin auto-refresh/data` first, uses only `git show` on `14514c5b` and `d615ed9c`, and makes no network calls. Python 3.12.0. sha256 of the script as run: `cd97fe36a471e83948827303bbed0862c7a2862853ddc3eec6c45a8a6b5a92e9`.
- **Fire-proof (agreement 6).** I wrote a mutated copy of the head corpus with 4 deliberate corruptions:
  - title appended on non-AIID row INC-04853;
  - `corpus` flipped to `ai-harm` on AIID row INC-17223;
  - severity set to `Low` on INC-07705;
  - row INC-00001 deleted.

  The diff reported all four: `removed 1`, `title 1`, `corpus 1`, `severity 48`, and INC-04853 in the non-AIID list. The attribution step flagged INC-17223 (`field outside D155 set: corpus`) and INC-07705 (`severity move not mirrored by a co-source`). The real head then reproduced the numbers below.

## 1. Per-entity diff of base vs head

Output of the script for this section:

```
top-level changed: {'generated': ('2026-11-26', '2026-11-29'), 'incident_count': (15990, 15999)}
rows base 16031 head 16040 | added 9 removed 0 changed 172
changed AIID-carrying 163 (also OECD: 16 )
fields over AIID rows: {'last_seen': 163, 'updated': 163, 'owasp_asi': 154, 'attack_vector': 153, 'mitre_atlas': 111, 'owasp_llm': 111, 'nist_ai_rmf': 108, 'mitre_atlas_tactics': 106, 'severity': 47}
changed NON-AIID rows: 9
fields over ALL changed rows: {... the nine above ..., 'status_reason': 9}
```

| figure | PR body (D120) | this review | match |
|---|---|---|---|
| new rows (all AIID) | 9 | 9 (AIID-1830/1832/1834/1836/1838/1841/1842/1843/1845) | yes |
| AIID-carrying rows changed | 163 (16 also OECD) | 163 (16 also OECD) | yes |
| removed | 0 | 0 | yes |
| last_seen / updated | 163 / 163 | 163 / 163 | yes |
| owasp_asi | 154 | 154 | yes |
| attack_vector | 153 | 153 | yes |
| mitre_atlas / owasp_llm | 111 / 111 | 111 / 111 | yes |
| nist_ai_rmf | 108 | 108 | yes |
| mitre_atlas_tactics | 106 | 106 | yes |
| severity | 47, all High→Medium | 47, all High→Medium | yes |

- **Per-entity check of the PR tables.** The PR body's severity table lists the same 47 INC ids as my diff. Its attack_vector table lists 150 rows plus "... 3 more", out of 153. For all 197 listed (row, field) pairs, the before and after values equal mine. The truncation is presentational and the stated count of 153 is correct.
- **Non-AIID rows changed (9).** All 9 are outside the D120 table, by design: it covers AIID rows only. The only field that moved is `status_reason.as_of`, from 2026-10-09 to 2026-11-29. The code is unchanged and `status` is unchanged. Details are in §6.
  - INC-01560, INC-01561, INC-01562: retracted, `cve-rejected`.
  - INC-02311, INC-02800, INC-10046, INC-10209, INC-10347, INC-10413: disputed, `cve-disputed`.
- **Changes outside the D120 field set on AIID rows:** none.

## 2. Attribution of every changed row

### Snapshot level (`ingest/aiid_full.json`, 1,726 → 1,735 rows)

```
snapshot rows: base 1726 head 1735 | added [9 ids above] removed [] changed 167
snapshot fields changed: {'attack_vector': 161, 'mitre_atlas': 167, 'owasp_asi': 167, 'owasp_llm': 167, 'severity': 145}
  snapshot owasp_llm (removed, added): {(('LLM10',), ()): 167}
  snapshot owasp_asi (removed, added): {(('ASI05',), ()): 167}
  snapshot mitre_atlas (removed, added): {(('AML.T0050',), ()): 167}
  snapshot attack_vector: {('rce', 'other'): 159, ('rce', 'model-poisoning'): 1, ('rce', 'tool-abuse'): 1} | severity: {('High', 'Medium'): 145}
  snapshot changed rows WITHOUT attack_vector move: {'AIID-571','AIID-768','AIID-1210','AIID-1356','AIID-1804','AIID-1805': all 'data-exfiltration'}
  changed snapshot rows with a whole-word rce term in title: []
  base snapshot rce rows: 170
  rce left in head snapshot: AIID-443, 537, 891, 947, 994, 1201, 1578, 1615, 1661
```

- Every one of the 167 changed snapshot rows has exactly the D155 artifact signature: it loses LLM10, ASI05 and AML.T0050, and gains no label. 161 of them move off `rce`, and 145 go from High to Medium.
- No AIID title or description changed. There is no upstream content change in the 167; only labels moved.
- 6 rows kept a non-`rce` vector (`data-exfiltration`) but lost the artifact labels. This is the AIID-768 pattern the D155 audit described: the `rce` rule fires as a secondary match.
- **The 9 rows still on `rce` are all the `ransom` rule.** It was out of D155's scope and is kept by design.
  - 6 match `ransom` in the title, the set the D155 audit named.
  - 3 are AIID-443, 947 and 994. Their fetched AIID descriptions contain "ransomware" or "ransom".
  - **Premise correction to the D155 audit:** its "124 description-decided rows" include these 3. 121 of the 124 changed, and 3 kept `rce` through `ransom` in their descriptions. The accounting reconciles: 170 = 161 + 9.

### Corpus level: 163 AIID-carrying INC rows

```
AIID rows failing the strict D155 signature: 0 {}
attack_vector transitions (corpus): {('rce','other'): 89, ('rce','deepfake'): 40, ('rce','privacy-violation'): 6, ('rce','unsafe-advice'): 5, ('rce','misinformation'): 4, ('rce','algorithmic-bias'): 3, ('rce','hallucination'): 3, ('rce','model-poisoning'): 1, ('rce','csam-generation'): 1, ('rce','tool-abuse'): 1}
fully masked snapshot changes (INC unchanged): {'AIID-198': ['INC-08162'], 'AIID-951': ['INC-02125'], 'AIID-1501': ['INC-07828']}
```

The strict signature each row had to pass:
- it has a changed AIID co-source;
- only the 9 D120 fields moved, and not only timestamps;
- attack_vector moved only *from* `rce`;
- severity moved only from High to Medium, and only when a co-source's severity also dropped;
- removals are exactly LLM10 / ASI05 / AML.T0050 / MEASURE-2.7 (the NIST image of LLM10 and ASI05) / AML.TA0005 (the tactic of AML.T0050).

**All 163 pass.** Classification: **163 D155-explained, 0 upstream-content, 0 UNEXPLAINED.**

**Rows that gained a label (3).** Every gain is the merge's step **4c** (`seed_frameworks_from_vector` + `fill_taxonomy`, `scripts/merge_and_dedupe.py` at "4c) Backfill framework mappings"), not step 4b. It fires because D155 left these rows with no framework mapping at all:

| INC | attack_vector | added | derivation |
|---|---|---|---|
| INC-02781 | rce → deepfake | LLM07, AML.T0115.001, MEASURE-2.8, AML.TA0003 | deepfake → LLM07 (`_VECTOR_TO_OWASP_LLM`); LLM07 → AML.T0058 (`LLM_TO_ATLAS`) → AML.T0115.001 (`mappings/atlas_id_translations.json`); LLM07 → MEASURE-2.8 (`LLM_TO_NIST`) |
| INC-17333 | rce → deepfake | same as above | same |
| INC-17358 | rce → unsafe-advice | MEASURE-2.6 | `_VECTOR_TO_NIST_SEED["unsafe-advice"]` |

- The other 37 rce→deepfake rows already carried their deepfake labels from co-sources, so 4c did not fire for them.
- On 24 rows `mitre_atlas_tactics` became absent rather than `[]`. That matches the corpus convention: 1,568 head rows have no tactics key and an empty `mitre_atlas`, and none has an empty tactics list where one is not expected.

**Fully masked (3).** For AIID-198, AIID-951 and AIID-1501 the snapshot changed but the INC row did not. Each INC row has other co-sources (OECD, or other AIID ids) that still supply the same labels and severity. This is expected.

## 3. The 34 predicted rows (D155 counterfactual)

```
predicted 34 changed 34 did not change []
  attack_vector: predicted 32 actual 32 missing [] unpredicted []
  last_seen: predicted 34 actual 34 missing [] unpredicted []
  mitre_atlas: predicted 18 actual 18 missing [] unpredicted []
  mitre_atlas_tactics: predicted 17 actual 17 missing [] unpredicted []
  nist_ai_rmf: predicted 17 actual 17 missing [] unpredicted []
  owasp_asi: predicted 32 actual 32 missing [] unpredicted []
  owasp_llm: predicted 18 actual 18 missing [] unpredicted []
  severity: predicted 12 actual 12 missing [] unpredicted []
  av transitions on the 32: {('rce','other'): 23, ('rce','privacy-violation'): 3, ('rce','algorithmic-bias'): 2, ('rce','deepfake'): 2, ('rce','unsafe-advice'): 2}
  AIID rows changed outside the 34: 129
```

- **The D155 counterfactual's prediction holds per row and per field.** All 34 predicted rows changed. Each field moved on exactly the predicted rows. The attack_vector transition counts equal the audit's (23/3/2/2/2).
- The other 129 changed rows are the description-decided and non-derivable remainder, for which the D155 audit named this refresh as the only authority.
- The 7 non-derivable rows resolved as follows:

| AIID | INC | INC fields moved (besides timestamps) | INC severity |
|---|---|---|---|
| 444 | INC-07705 | attack_vector, owasp_asi | Critical (kept) |
| 1008 | INC-02230 | attack_vector, mitre_atlas, tactics, nist, owasp_asi, owasp_llm, severity | High → Medium |
| 1106 | INC-02389 | attack_vector, mitre_atlas, tactics, nist, owasp_asi, owasp_llm | Critical (kept) |
| 1204 | INC-02395 | attack_vector (→ model-poisoning), mitre_atlas, tactics, owasp_asi, owasp_llm | Critical (kept) |
| 1414 | INC-01696 | attack_vector (→ deepfake) | Critical (kept) |
| 1431 | INC-02635 | attack_vector (→ unsafe-advice) | Critical (kept) |
| 1588 | INC-17223 | attack_vector, mitre_atlas, tactics, nist, owasp_asi, owasp_llm, severity | High → Medium |

For the kept Critical values, the D155 audit's reading holds: they come from description terms on the `severity_for` Critical list, not from `rce`.

## 4. Severity (47 rows, all High→Medium)

- All 47 have a co-source whose snapshot severity went from High to Medium.
- None of the 47 has a whole-word `rce`, "remote code", "command injection" or "sandbox escape" in its title. The full list of titles is in the script output.
- The titles show the artifact directly: "**Reinfo-rce-ment** Learning" (INC-07518), "**Fo-rce-d** to Retake NAPLAN" (INC-03246), "**Divo-rce**" (INC-17319, INC-17321), "**Reinfo-rce-d**" (INC-07737, INC-17387), "Non-Law-**Enfo-rce**" (INC-17226), "**Sou-rce-s**" (INC-03111), "**Fo-rce-d** Scamming" (INC-17223).

**Upstream text check.** I drew 10 rows with `random.Random(20261129).sample` from the sorted 47, fetched their AIID pages on 2026-11-29, extracted the description section, and searched it. This is a different evidence route from the committed templated descriptions, which carry no upstream text.

| INC | AIID | whole-word rce / remote code / cmd inj / sandbox escape | words containing `rce` in the description |
|---|---|---|---|
| INC-02230 | 1008 | none | enforcement |
| INC-02264 | 1197 | none | resources |
| INC-03546 | 852 | none | sources |
| INC-03768 | 796 | none | sources |
| INC-07518 | 65 | none | reinforcement |
| INC-07614 | 260 | none | sources |
| INC-17226 | 1595 | none | enforcement |
| INC-17287 | 1682 | none | resources |
| INC-17349 | 1773 | none | resources |
| INC-17365 | 1792 | none | reinforced |

- **10 of 10 have no real RCE term, and in all 10 the upstream description has an in-word `rce`.** That is positive evidence that the old High came from the substring bug.
- **No row lost High for a legitimate reason** within the sample. The other 37 have no qualifying term in the title. Their descriptions were not fetched, so for those 37 that claim rests on the title check plus the snapshot signature.
- The 98 snapshot High→Medium drops that did *not* reach the corpus are all held High or Critical by a co-source:
  - 82 by the held AIRI file (`airi_navigator_incidents.json`) alone;
  - 8 by OECD;
  - 8 by combinations or another AIID co-source.

  0 have no such co-source. See A2.

## 5. The 9 new rows

| INC | AIID | date | corpus | tier | attack_vector | severity | owasp_llm / asi / atlas / nist | title (abridged) |
|---|---|---|---|---|---|---|---|---|
| INC-17581 | 1830 | 2026-11-08 | security | landmark | deepfake | Medium | LLM07 / ASI09 / T0048, T0048.003, T0115.001 / MAP-3.5, MEASURE-2.8 | AI impersonation of actor convinced a fan of a relationship |
| INC-17582 | 1832 | 2026-11-05 | security | landmark | other | Medium | - | Autonomous shuttle nearly struck a schoolgirl |
| INC-17583 | 1834 | 2026-09-18 | security | landmark | other | Medium | - | Registrar customer data exposure in cyberattack involving AI tool |
| INC-17584 | 1836 | 2026-11-17 | security | landmark | other | Medium | - | NSA classified network disrupted during AI-prompted patching |
| INC-17585 | 1838 | 2026-01-20 | security | landmark | other | Medium | - / - / T0048 / - | AI Overviews falsely linked publishers to fraud |
| INC-17586 | 1841 | 2025-08-06 | security | landmark | misinformation | Medium | LLM07 / - / T0115.001 / MEASURE-2.8 | Grok false funding claim |
| INC-17587 | 1842 | 2025-05-26 | security | landmark | other | Medium | - | Chatbot wrong roaming advice |
| INC-17588 | 1843 | 2026-06-01 | security | landmark | deepfake | Medium | LLM07 / ASI09 / T0048, T0048.003, T0115.001 / MAP-3.5, MEASURE-2.8 | Investment scam with AI imitation of an economist |
| INC-17589 | 1845 | 2022-12-19 | security | landmark | privacy-violation | Medium | - / - / T0048 / - | University required facial recognition for exams |

Sanity check:
- No new row has `rce`, and no title contains an in-word `rce`. D155 is in effect on admission.
- Severity Medium is consistent with `severity_for`: no title hits the High or Critical lists.
- `landmark` / `reviewed` match the convention: all 1,473 AIID-only base rows are `landmark` / `reviewed`.
- All 9 are `security`. Under the D153 / R1 definition (security = exploit, vuln or misuse), INC-17581, 17583, 17584 and 17588 plausibly are security. INC-17582 (shuttle near-miss), INC-17585 and 17586 (false claims), INC-17587 (bad advice) and INC-17589 (facial-recognition mandate) have no security primitive. They fall through to the `_classify_corpus` default. This is the known open issue from `docs/audits/aiid-corpus-classifier-2026-11-24.md`, held under D154 (see A4). It is not a flip, so D158 / D156(a) correctly did not fire.

## 6. Non-AIID files

**`ingest/cve_rejections.json`**
- `fetched` moved from 2026-11-22 to 2026-11-29. The id set is unchanged at 9,169.
- 1,200 CVEs were re-checked (the run stopped at max-requests). All 1,200 had last been checked on 2026-10-09; this is the rolling oldest-first window.
- 0 changes in `state`, `disputed`, `date_rejected` or `nvd_vuln_status`; only `checked` moved. This agrees with the sweep audit `docs/audits/cve-sweep/2026-11-29.md`: 0 state changes, 0 new REJECTED, 0 new DISPUTED, 0 NVD disagreements.
- Per entity, the re-checked REJECTED/disputed CVEs land on 11 rows:
  - 9 rows get only the `status_reason.as_of` bump. These are the 9 non-AIID rows in §1, and the bump follows the `checked` date of the row's sole CVE.
  - INC-01723 (CVE-2025-34351 REJECTED) and INC-02515 (CVE-2025-63386/7/8 disputed) stay unflagged, as on main. Both have other live evidence, which is the documented design (`docs/audits/rejected-cve-reconcile-delta-2026-10-03.md`; PROGRESS "INC-02515 and INC-01723 have other evidence").
  - No row was re-checked without being bumped.
- **Result: no new retraction and no status change.** Of the 1,200 re-checked, 5 are `NOT_IN_CVELIST` (INC-10517, 10584, 10585, 10334, 10462). That is unchanged and moved no data.

**`ingest/cisa_kev.json`**
- catalogVersion moved from 2026.11.20 to 2026.11.27. 18 CVEs were added and 0 removed.
- 1 was modified: CVE-2024-10441 `knownRansomwareCampaignUse` changed from Unknown to Known.
- **No corpus row carries any of the 19.** KEV-flagged rows are 19 before and 19 after, and no `exploited_in_wild` or `kev_date_added` value changed. Data effect: none.

**`docs/audits/cve-sweep/2026-11-29.{md,json}`** are new generated sweep records, consistent with the snapshot diff above.

The derived files are consistent:
- the three `incidents.min.json` copies are byte-identical (blob `87bbdc9c`);
- the min diff is 9 added, 0 removed, and 163 changed, all inside my full-diff set;
- README, `docs/index.html` and DATASHEET change only the count, landmark and generated tokens.

## 7. D156(a) corpus flips

`corpus` changed on **0** rows by my whole-object compare, matching the PR body's "Corpus flips: 0". No `tier`, `quality_tier`, `status` or `retracted` changed either. The missing needs-ruling label is correct.

This check can fail: the fire-proof run's corpus mutation on INC-17223 surfaced as `corpus 1` and as an attribution failure.

## 8. Stats

| | base | head |
|---|---|---|
| rows in `data/incidents.json` | 16,031 | 16,040 (+9) |
| `incident_count` | 15,990 | 15,999 (+9) |
| `landmark_count` | 2,080 | 2,089 (+9: all 9 new rows are `landmark`, and no existing row changed tier) |
| retracted / unverified / disputed | 29 / 12 / 22 | 29 / 12 / 22 |
| `generated` | 2026-11-26 | 2026-11-29 |

15,999 + 29 + 12 = 16,040, which equals the row count.

## 9. Advisories (not defects of this PR)

- **A1. Correct the D155 audit's split** with a dated update; do not rewrite it (agreement 4). Of the "124 description-decided" rows, 3 (AIID-443, 947, 994) are `ransom`-by-description and correctly stayed `rce`. Measured outcome: 167 snapshot rows changed (161 off `rce`), 145 High→Medium, and 9 `rce` rows remain, all from the `ransom` rule.
- **A2. D155's published effect is partly masked by held co-sources.**
  - Of the 166 INC rows linked to a D155-changed snapshot row, 55 still carry LLM10 and AML.T0050, and 12 still carry ASI05.
  - 98 snapshot severity drops do not reach the corpus. 82 of those are held by the frozen AIRI file alone, which an AIID refresh can never clear.
  - Those AIRI rows probably carry the same `rce` substring artifact. That is unmeasured here.
  - None of the 166 is still `attack_vector: rce`.
  - This was a "known, not fixed" item in the D155 audit. It now has a measured size and deserves its own task.
- **A3. LLM07 → AML.T0058 → AML.T0115.001 ("Publish Poisoned Models") is a semantic mismatch.**
  - In this repo's 2026 OWASP mapping, LLM07 is "Misinformation" (`mappings/owasp_llm_2025_to_2026.json`).
  - `LLM_TO_ATLAS["LLM07"] = ["AML.T0058"]` therefore stamps "Publish Poisoned Models" on every misinformation or deepfake row that `fill_taxonomy` touches. In the head corpus, 2,571 rows carry AML.T0115.001, and all of them carry LLM07; 1,197 of the 1,295 deepfake rows are among them.
  - The 3 step-4c rows in §2 and 2 of the 9 new rows inherit it.
  - The mapping table predates this PR. My reading may be wrong if the table is meant to be keyed to another OWASP edition, but its own comment calls LLM07 "Misinformation". Route to WS2 as a mapping-table review.
- **A4. The new-row corpus default.** `_SECURITY_KEYWORDS_FOR_CORPUS` still contains bare `"rce"`, and the no-keyword fallthrough returns `security` (held under D154). 5 of the 9 new rows look like `ai-harm` under D153 / R1. D156(a) and D158 only flag *flips*, so new-row corpus assignments are never surfaced for review. Consider extending the flag to new rows.
- **A5. Rubric question, not D155.** Several rows that fell to Medium are security-flavoured but have no RCE: INC-17321 (agents attempted to hack an archives site), INC-14469 (account takeovers), INC-17376 and INC-17377 (agents used exposed credentials). Whether these merit High is a WS2-T5 severity-rubric question. The old High was an artifact, so Medium is the correct output of the current rules.
- **A6. Presentation.** The D120 attack_vector table truncates at 150 of 153 ("... 3 more"). The count is right, but a per-row reviewer has to go to the files for the last 3.

## Appendix A: review script (as run; sha256 `cd97fe36…5a92e9`)

```python
"""PR #118 per-entity review (label-scientist, 2026-11-29). Read-only.
Usage: python -I pr118_review.py <repo> <scratch-dir>   (scratch-dir receives git-show extracts)
Method: key rows by id, compare whole objects field by field (NOT aiid_change_report.py)."""
import json, sys, subprocess, collections, re, os
REPO, D = sys.argv[1], sys.argv[2]
BASE, HEAD = '14514c5b', 'd615ed9c'
os.makedirs(D, exist_ok=True)


def show(rev, path):
    p = os.path.join(D, rev + '_' + path.replace('/', '_'))
    if not os.path.exists(p):
        out = subprocess.run(['git', '-C', REPO, 'show', f'{rev}:{path}'], capture_output=True, check=True).stdout
        open(p, 'wb').write(out)
    return json.load(open(p, encoding='utf-8'))


C = collections.Counter
is_aiid = lambda e: any(str(s).startswith('AIID-') for s in e.get('source_ids', []))
L_ = lambda x: x if isinstance(x, list) else []  # '<absent>' key == empty list
sd = lambda v: (tuple(sorted(set(L_(v[0])) - set(L_(v[1])))), tuple(sorted(set(L_(v[1])) - set(L_(v[0])))))

Bd, Hd = show(BASE, 'data/incidents.json'), show(HEAD, 'data/incidents.json')
B = {e['id']: e for e in Bd['incidents']}
H = {e['id']: e for e in Hd['incidents']}
assert len(B) == len(Bd['incidents']) and len(H) == len(Hd['incidents'])

print('== 1. per-entity diff')
print('top-level changed:', {k: (Bd[k], Hd[k]) for k in Bd if k != 'incidents' and Bd[k] != Hd[k]})
added, removed = sorted(set(H) - set(B)), sorted(set(B) - set(H))
ch = {}
for i in sorted(set(B) & set(H)):
    if B[i] != H[i]:
        ch[i] = {k: (B[i].get(k, '<absent>'), H[i].get(k, '<absent>'))
                 for k in sorted(set(B[i]) | set(H[i])) if B[i].get(k, '<absent>') != H[i].get(k, '<absent>')}
print('rows base', len(B), 'head', len(H), '| added', len(added), 'removed', len(removed), 'changed', len(ch))
aiid_ch = [i for i in ch if is_aiid(B[i])]
non = [i for i in ch if not is_aiid(B[i])]
print('changed AIID-carrying', len(aiid_ch), '(also OECD:',
      sum(1 for i in aiid_ch if any(s.startswith('OECD-') for s in B[i]['source_ids'])), ')')
print('fields over AIID rows:', dict(C(k for i in aiid_ch for k in ch[i]).most_common()))
print('changed NON-AIID rows:', len(non))
for i in non:
    print('  ', i, B[i]['source_ids'], ch[i])
print('fields over ALL changed rows:', dict(C(k for i in ch for k in ch[i]).most_common()))

print('== 2. attribution')
sb = {e['source_id']: e for e in show(BASE, 'ingest/aiid_full.json')}
sh = {e['source_id']: e for e in show(HEAD, 'ingest/aiid_full.json')}
sch = {k: {f: (sb[k].get(f), sh[k].get(f)) for f in sorted(set(sb[k]) | set(sh[k])) if sb[k].get(f) != sh[k].get(f)}
       for k in sb if k in sh and sb[k] != sh[k]}
print('snapshot rows: base', len(sb), 'head', len(sh), '| added', sorted(set(sh) - set(sb)), 'removed', sorted(set(sb) - set(sh)), 'changed', len(sch))
print('snapshot fields changed:', dict(C(f for v in sch.values() for f in v)))
for f in ['owasp_llm', 'owasp_asi', 'mitre_atlas']:
    print(f'  snapshot {f} (removed, added):', dict(C(sd(v[f]) for v in sch.values() if f in v)))
print('  snapshot attack_vector:', dict(C(v['attack_vector'] for v in sch.values() if 'attack_vector' in v)),
      '| severity:', dict(C(v['severity'] for v in sch.values() if 'severity' in v)))
print('  snapshot changed rows WITHOUT attack_vector move:', {k: sb[k]['attack_vector'] for k, v in sch.items() if 'attack_vector' not in v})
pat = re.compile(r'\brce\b|remote code|command injection|sandbox escape', re.I)
print('  changed snapshot rows with a whole-word rce term in title:', [k for k in sch if pat.search(sb[k]['title'])])
print('  base snapshot rce rows:', sum(1 for e in sb.values() if e['attack_vector'] == 'rce'))
print('  rce left in head snapshot:', {k: e['title'][:70] for k, e in sh.items() if e['attack_vector'] == 'rce'})

inc_of = collections.defaultdict(list)
for i, e in B.items():
    for s in e['source_ids']:
        if s.startswith('AIID-'):
            inc_of[s].append(i)
ALLOWED = {'last_seen', 'updated', 'owasp_asi', 'attack_vector', 'mitre_atlas', 'owasp_llm',
           'nist_ai_rmf', 'mitre_atlas_tactics', 'severity'}
REMOVE = [('owasp_llm', 'LLM10'), ('owasp_asi', 'ASI05'), ('mitre_atlas', 'AML.T0050'),
          ('nist_ai_rmf', 'MEASURE-2.7'), ('mitre_atlas_tactics', 'AML.TA0005')]
fails, adds = {}, collections.defaultdict(list)
for i in aiid_ch:
    d = ch[i]
    trig = [s for s in B[i]['source_ids'] if s in sch]
    why = []
    if not trig:
        why.append('no changed AIID co-source')
    if set(d) - ALLOWED:
        why.append('field outside D155 set: %s' % sorted(set(d) - ALLOWED))
    if set(d) <= {'last_seen', 'updated'}:
        why.append('timestamps only')
    if 'attack_vector' in d and d['attack_vector'][0] != 'rce':
        why.append('attack_vector not from rce')
    if 'severity' in d and (tuple(d['severity']) != ('High', 'Medium') or not any('severity' in sch[s] for s in trig)):
        why.append('severity move not mirrored by a co-source')
    for f, rm in REMOVE:
        if f in d:
            r, a = sd(d[f])
            if r != (rm,):
                why.append(f'{f} removed {r}')
            if a:
                adds[i].append((f, a))
    if why:
        fails[i] = why
print('AIID rows failing the strict D155 signature:', len(fails), fails)
print('AIID rows that GAINED a label:', len(adds))
for i, a in adds.items():
    left = sorted((set(B[i]['owasp_llm']) - {'LLM10'}) | (set(B[i]['owasp_asi']) - {'ASI05'})
                  | (set(B[i]['mitre_atlas']) - {'AML.T0050'}))
    nist_left = sorted(set(B[i].get('nist_ai_rmf') or []) - {'MEASURE-2.7'})
    print('  ', i, 'av', ch[i]['attack_vector'], '| owasp/atlas left after D155 removal:', left,
          '| nist left:', nist_left, '| added:', a)
print('attack_vector transitions (corpus):', dict(C(tuple(ch[i]['attack_vector']) for i in aiid_ch if 'attack_vector' in ch[i])))
print('fully masked snapshot changes (INC unchanged):', {s: inc_of[s] for s in sch if not any(x in ch for x in inc_of[s])})

order = ['Info', 'Low', 'Medium', 'High', 'Critical']
idx = collections.defaultdict(list)
for f in sorted(os.listdir(os.path.join(REPO, 'ingest'))):
    if (not f.endswith('.json') or f in ('aiid_full.json', 'cisa_kev.json', 'cve_rejections.json')
            or 'provenance' in f or 'attach' in f):
        continue
    try:
        d = show(HEAD, 'ingest/' + f)
    except Exception:
        continue
    rows = d if isinstance(d, list) else ((d.get('incidents') or d.get('entries') or []) if isinstance(d, dict) else [])
    for r in rows if isinstance(rows, list) else []:
        if isinstance(r, dict) and r.get('source_id'):
            idx[r['source_id']].append((f, r.get('severity') or 'Medium'))
mask, bad = C(), []
for s, v in sch.items():
    if 'severity' not in v:
        continue
    for i in inc_of[s]:
        if H[i]['severity'] == 'Medium':
            continue
        lvl = order.index(H[i]['severity'])
        who = sorted({f for x in H[i]['source_ids'] for (f, sv) in idx.get(x, []) if order.index(sv) >= lvl}
                     | ({'aiid_full (other AIID co-source)'} if any(x in sh and order.index(sh[x]['severity']) >= lvl for x in H[i]['source_ids']) else set()))
        if who:
            mask[tuple(who)] += 1
        else:
            bad.append(i)
print('snapshot High->Medium kept High/Critical at INC level:', sum(mask.values()), 'held by', dict(mask), '| with no co-source at that level:', bad)

print('== 3. D155 predicted 34')
P = {'attack_vector': '07518 05776 06995 05636 05656 05085 07706 05063 05456 04942 04429 05447 04040 04734 02287 02965 03246 02839 03111 03109 02369 03155 02724 07737 14317 17226 17292 17300 17319 17321 17358 17387',
     'last_seen': '07518 05776 06995 05636 05656 05085 07706 05063 05456 07318 04942 04429 05447 04040 04734 04530 02287 02965 03246 02839 03111 03109 02369 03155 02724 07737 14317 17226 17292 17300 17319 17321 17358 17387',
     'mitre_atlas': '05776 05656 04734 04530 02965 02839 03111 03109 02369 03155 07737 17226 17292 17300 17319 17321 17358 17387',
     'mitre_atlas_tactics': '05776 04734 04530 02965 02839 03111 03109 02369 03155 07737 17226 17292 17300 17319 17321 17358 17387',
     'nist_ai_rmf': '05776 04734 04530 02965 02839 03111 03109 02369 03155 07737 17226 17292 17300 17319 17321 17358 17387',
     'owasp_asi': '07518 05776 06995 05636 05656 05085 07706 05063 07318 04942 04429 05447 04040 04734 04530 02287 02965 03246 02839 03111 03109 02369 03155 02724 07737 17226 17292 17300 17319 17321 17358 17387',
     'owasp_llm': '05776 05656 04734 04530 02965 02839 03111 03109 02369 03155 07737 17226 17292 17300 17319 17321 17358 17387',
     'severity': '07518 07318 03246 03111 03155 07737 17226 17292 17300 17319 17321 17387'}
P = {f: {'INC-' + x for x in v.split()} for f, v in P.items()}
P34 = P['last_seen']
print('predicted', len(P34), 'changed', len(P34 & set(ch)), 'did not change', sorted(P34 - set(ch)))
for f, ids in P.items():
    act = {i for i in P34 if i in ch and f in ch[i]}
    print(f'  {f}: predicted {len(ids)} actual {len(act)} missing {sorted(ids - act)} unpredicted {sorted(act - ids)}')
print('  av transitions on the 32:', dict(C(tuple(ch[i]['attack_vector']) for i in P['attack_vector'] if 'attack_vector' in ch.get(i, {}))))
print('  AIID rows changed outside the 34:', len(set(aiid_ch) - P34))
for s in ['AIID-444', 'AIID-1008', 'AIID-1106', 'AIID-1204', 'AIID-1414', 'AIID-1431', 'AIID-1588']:
    print('  non-derivable', s, '->', inc_of[s], '| snapshot fields:', sorted(sch.get(s, {})),
          '| INC fields:', [sorted(set(ch.get(i, {})) - {'last_seen', 'updated'}) for i in inc_of[s]],
          '| INC sev', [(B[i]['severity'], H[i]['severity']) for i in inc_of[s]])

print('== 4. severity')
sev = sorted(i for i in ch if 'severity' in ch[i])
print('n', len(sev), dict(C(tuple(ch[i]['severity']) for i in sev)))
for i in sev:
    print('  ', i, [s for s in B[i]['source_ids'] if s in sch and 'severity' in sch[s]], '|', H[i]['title'][:95])

print('== 5. new rows')
for i in added:
    e = H[i]
    print('  ', i, e['source_ids'], e.get('date'), e.get('corpus'), e.get('tier'), e.get('quality_tier'), e['attack_vector'], e['severity'],
          e.get('owasp_llm'), e.get('owasp_asi'), e.get('mitre_atlas'), e.get('nist_ai_rmf'), e.get('status'), '|', e['title'][:90])

print('== 6. CVE / KEV')
cb, cc = show(BASE, 'ingest/cve_rejections.json'), show(HEAD, 'ingest/cve_rejections.json')
strip = lambda r: {k: v for k, v in r.items() if k != 'checked'}
rech = [k for k in cb['states'] if cb['states'][k].get('checked') != cc['states'][k].get('checked')]
print('cve fetched', cb['fetched'], '->', cc['fetched'], '| ids same', set(cb['states']) == set(cc['states']),
      '| non-checked field changes', sum(1 for k in cb['states'] if strip(cb['states'][k]) != strip(cc['states'][k])),
      '| rechecked', len(rech), dict(C(cc['states'][k]['state'] + ('/disputed' if cc['states'][k].get('disputed') else '') for k in rech)),
      '| prior check dates', dict(C(cb['states'][k].get('checked') for k in rech)))
flag = {k for k in rech if cc['states'][k]['state'] == 'REJECTED' or cc['states'][k].get('disputed')}
for e in Hd['incidents']:
    hit = sorted(set(e.get('source_ids', [])) & flag)
    if hit:
        print('   rechecked rejected/disputed CVE on', e['id'], hit, '| status', e.get('status'), '| status_reason', B[e['id']].get('status_reason'), '->', e.get('status_reason'))
kb, kh = show(BASE, 'ingest/cisa_kev.json'), show(HEAD, 'ingest/cisa_kev.json')
vb, vh = kb['vulnerabilities'], kh['vulnerabilities']
newk = sorted(set(vh) - set(vb))
modk = sorted(k for k in set(vb) & set(vh) if vb[k] != vh[k])
print('kev', kb['catalogVersion'], '->', kh['catalogVersion'], '| new', len(newk), newk, '| removed', len(set(vb) - set(vh)),
      '| modified', {k: (vb[k], vh[k]) for k in modk})
touch = [e['id'] for e in Hd['incidents'] if set(e.get('cve_ids') or []) & (set(newk) | set(modk))]
print('corpus rows carrying a new/modified KEV CVE:', touch, '| kev-flagged rows base/head:',
      sum(1 for e in B.values() if e.get('exploited_in_wild')), sum(1 for e in H.values() if e.get('exploited_in_wild')))

print('== 7. corpus flips: rows with corpus change', [i for i in ch if 'corpus' in ch[i]],
      '| tier/quality_tier/status/retracted changes', [i for i in ch if set(ch[i]) & {'tier', 'quality_tier', 'status', 'retracted'}])
sb_, sh_ = show(BASE, 'data/stats.json'), show(HEAD, 'data/stats.json')
print('== 8. stats', {k: (sb_.get(k), sh_.get(k)) for k in sb_ if sb_.get(k) != sh_.get(k)},
      '| head status', dict(C(e.get('status') for e in H.values())),
      '| landmark rows base/head', sum(1 for e in B.values() if e.get('tier') == 'landmark'), sum(1 for e in H.values() if e.get('tier') == 'landmark'),
      '| new rows landmark', sum(1 for i in added if H[i].get('tier') == 'landmark'))
```

## Appendix B: AIID page check (sha256 `c080239e…c7c61`)

Fetch: `for n in 1008 1197 852 796 65 260 1595 1682 1773 1792 443 947 994; do curl -sL -m 40 -o web/$n.html https://incidentdatabase.ai/cite/$n/; done`, then `python -I web_check.py web <ids>`. Pages were fetched 2026-11-29, are untrusted input, and are not committed (upstream content).

```python
import re,sys,html,os
D=sys.argv[1]
W=re.compile(r'\brce\b|remote code|command injection|sandbox escape',re.I)
for n in sys.argv[2:]:
    t=open(os.path.join(D,n+'.html'),encoding='utf-8',errors='replace').read()
    m=re.search(r'description-section"[^>]*>(.*?)</div>',t,re.S)
    desc=html.unescape(re.sub(r'<[^>]+>',' ',m.group(1))).strip() if m else ''
    if not desc:
        m=re.search(r'<meta[^>]*content="([^"]*)"[^>]*name="description"',t) or re.search(r'<meta[^>]*name="description"[^>]*content="([^"]*)"',t)
        desc=html.unescape(m.group(1)) if m else ''
    sub=sorted({w.lower() for w in re.findall(r'\w*rce\w*',desc,re.I)})
    print(f'AIID-{n}: desc_len={len(desc)} whole-word={W.findall(desc)} rce-substring-words={sub}')
    print('   ',desc[:230].replace('\n',' '))
```

## Addendum (same day): staleness against the moved `main`

`main` advanced 8 commits past the PR base while this review ran: `14514c5b..9c1b8961`, the D176/D177 notice-test work and board entries. Two files overlap with the PR: `README.md` and `docs/DATASHEET.md`. `git merge-tree --write-tree origin/main d615ed9c` is clean (rc 0). The merged tree differs from `origin/main` in exactly the PR's 35 files, with the same +29,536/-24,059 shortstat as `14514c5b..d615ed9c`, so a merge would not revert the newer `main` work. In `README.md`, the merged-tree diff is only the `stats:` tokens. **A7:** following the PR body's own guidance, confirm that the dispatched "Validate dataset" and integrity runs are green against the merge result before merging. The alternative is to re-run the workflow. That would re-fetch upstream and may change the row set this review certified.
