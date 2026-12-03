# W4 export wave: field-level delta (2026-12-01)

Working agreement 2. Base = the exporters at `origin/main` 01da1eaa run on the
same `data/incidents.json`; new = this branch (`ws6/w4-export-api-wave-2026-12-01`).
This file is a dated record of what the wave moved; do not regenerate it as a source.

## Rows unchanged (exports only)

`sha256sum` of the data files before and after the rebuild, identical:

```
312964f68c79c45d956c3f2d54f84e79db63430f2ddf105ec3d771439e180be8 *data/incidents.json
789258829dcc4fd554a8ac4e907511db2e0cbe9e3c14b4c973141e3ea31aa64d *data/incidents.min.json
3a03dba0fd9b0248edbb40f0baef42937a8e8f134a49a5f07654b7b06f6af70e *data/stats.json
```

## Declared deltas (every row below is one of these, nothing else moved)

R03 per-technique URLs; R04 empty lists and nulls omitted; V2-N01 IRIs encoded;
V2-N02 `cve` references carry `external_id`; R44 `x_status` and the MISP status
tag; R02 `revoked: true` tombstones; the exporter-version bump (+1 ms STIX,
+1 s MISP); the TAXII README text (R61 and a tombstone section).
Derivation: `python scripts/audit/w4_export_delta.py <base> <new>`, which reads
only the two output trees.

Cross-checks against the audit's figures (re-derived here, not copied): 15,993 /
8,553 / 2,410 / 1,910 / 1,571 / 1,571 / 1,383 / 33 empty-list removals match
R04; 2,173 `cve` references match V2-N02; 116 incident SDOs with a changed URL
(175 URLs) match V2-N01 and no URL was dropped (136,198 incident external
references before and after); 22 disputed rows match R44; 54 attack-patterns,
54 distinct URLs (base: 1).

### STIX bundle (`data/incidents.stix.json`)

| object type | base | new | added | removed | revoked in new | common |
|---|---:|---:|---:|---:|---:|---:|
| attack-pattern | 54 | 58 | 4 | 0 | 4 | 54 |
| identity | 1 | 1 | 0 | 0 | 0 | 1 |
| relationship | 40370 | 42337 | 1967 | 0 | 1967 | 40370 |
| vulnerability | 9132 | 9132 | 0 | 0 | 0 | 9132 |
| x-genai-incident | 15999 | 16011 | 12 | 0 | 12 | 15999 |
| **all** | 65556 | 67539 | 1983 | 0 | 1983 | 65556 |

Ids added: 1983; of which `revoked: true` tombstones: 1983; live (not revoked): 0. Ids removed: 0.

Field-level changes on objects present in both builds (objects in which the path differs; list indexes collapsed):

| type | field path | objects changed | how |
|---|---|---:|---|
| attack-pattern | `external_references[].url` | 54 | value changed 54 |
| attack-pattern | `modified` | 54 | value changed 54 |
| identity | `modified` | 1 | value changed 1 |
| identity | `x_taxonomy_versions.capec` | 1 | removed 1 |
| relationship | `modified` | 40370 | value changed 40370 |
| vulnerability | `modified` | 9132 | value changed 9132 |
| x-genai-incident | `modified` | 15999 | value changed 15999 |
| x-genai-incident | `x_rejected_cve_ids` | 15993 | removed 15993 |
| x-genai-incident | `x_cve_ids` | 8553 | removed 8553 |
| x-genai-incident | `x_owasp_asi` | 2410 | removed 2410 |
| x-genai-incident | `external_references[].external_id` | 2173 | value changed 2173 |
| x-genai-incident | `x_owasp_llm` | 1910 | removed 1910 |
| x-genai-incident | `x_mitre_atlas` | 1571 | removed 1571 |
| x-genai-incident | `x_mitre_atlas_tactics` | 1571 | removed 1571 |
| x-genai-incident | `x_nist_ai_rmf` | 1383 | removed 1383 |
| x-genai-incident | `external_references[].url` | 116 | value changed 116 |
| x-genai-incident | `labels` | 33 | removed 33 |
| x-genai-incident | `x_status` | 22 | added 22 |

`modified` moves on common objects: 65556 with same date and ms delta 1.

Revoked objects whose id also exists un-revoked in the base build (must be 0): 0.

Live attack-patterns: 54, distinct ATLAS URLs: 54 (base: 1).

`x_status` values on new incident SDOs: {'disputed': 22}.

### TAXII collection (`taxii2/`)

Files: base 7, new 7; same file set: True.

| file | status |
|---|---|
| `README.md` | changed |
| `api/collections.json` | identical |
| `api/collections/05bbe2e9-68d9-5f6a-9649-bec972f4addf.json` | identical |
| `api/collections/05bbe2e9-68d9-5f6a-9649-bec972f4addf/manifest.json` | changed |
| `api/collections/05bbe2e9-68d9-5f6a-9649-bec972f4addf/objects.json` | changed |
| `api/root.json` | identical |
| `discovery.json` | identical |

Collection objects: base 65556, new 67539. Manifest records: base 65556, new 67539; manifest ids == object ids in new: True; revoked objects listed in the new manifest: 1983.

objects.json objects == bundle objects (new): True.

README.md diff (new vs base):

```diff
--- base
+++ new
@@ -35,4 +35,5 @@
-in the millisecond field, e.g. `2026-01-04T00:00:00.001Z`. `updated` moves
-when the entry's content fields change (not when `tier`, `quality_tier`, `corpus`,
-`content_license` or `source_freshness` change: those reach `modified` only through
-an exporter-version bump), so an entry with no content change keeps a
+in the millisecond field, e.g. `2026-01-04T00:00:00.002Z`. `updated` moves
+when the entry's content fields change (`tier`, `quality_tier`, `corpus` and
+`content_license` are content fields and move `updated`, and so `modified`; only
+a change to `source_freshness` alone does not, and surfaces only via an
+exporter-version bump), so an entry with no content change keeps a
@@ -42,0 +44,12 @@
+
+## Withdrawn objects (`revoked`)
+
+An object a previous release published and a later release stopped publishing is
+re-published with the **same `id`**, `revoked: true`, the original `created`, a
+later `modified`, and `x_withdrawn_in` / `x_withdrawn_reason`, and it stays in
+`manifest.json`. v2.14.0 dropped 12 incident SDOs (the `unverified` rows, D130),
+1,967 relationships and 4 attack-patterns without such a marker; they are
+tombstoned here from the first release after v2.14.0 (the ledger is `data/feed_withdrawals.json`, derived
+by `scripts/feed_withdrawals.py`; see `CORRECTIONS.md`). A consumer should treat
+a `revoked: true` object as withdrawn. `disputed` rows are not withdrawn: they
+carry `x_status: "disputed"`.
```

### MISP feed (`misp/`)

Events: base 31, new 31; event uuids identical: True.

Attributes: base 102748, new 102748. Event `timestamp` delta (seconds) -> events: {1: 31}.

Changes: none.

Attribute tag changes (tag predicate -> attributes): `+ genai-incidents:status`: 151.

`hashes.csv` identical: True.

`misp/manifest.json`: 31 `timestamp` fields changed, each equal to its event's own timestamp (+1 s); nothing else in it changed.

`misp/README.md` (a generated file, not an event or attribute; the "Changes: none" line above covers events and attributes only, and this was missing from the first version of this record): **changed**, declared. Derived from the `scripts/export_misp.py` source diff against `origin/main` (the base output tree was not kept): the paragraph on source-freshness tags gains "Attributes of a `disputed` row carry `genai-incidents:status=\"disputed\"`" and "A MISP feed has no withdrawal mechanism, so rows withdrawn from the feeds (`retracted`, `unverified`) simply stop appearing. The STIX bundle and TAXII collection carry `revoked: true` tombstones only for objects a previous release published and a later one dropped (since v2.14.0: the `unverified` rows; the `retracted` rows are not in the withdrawal ledger)." Measured: the 12 revoked incident SDOs are exactly the 12 `unverified` rows (0 retracted).


## Tombstones

Source: `data/feed_withdrawals.json`, derived by `scripts/feed_withdrawals.py`
from the v2.13.0 and v2.14.0 bundles (each built with `git archive <tag>` and that
tag's own exporter). Re-derived counts: relationship 1,967, x-genai-incident 12,
attack-pattern 4 (the register's figures hold). Each tombstone keeps the id and
`created`; `modified` is `2026-11-30T00:00:00.002Z` or the last published value
plus 1 ms, always strictly later (tested). The v2.14.0 bundle equals the current
build's live objects (0 ids differ), so nothing else is missing from the ledger.
The MISP feed has no withdrawal mechanism; its 12 unverified rows' attributes
simply are not there (already true at v2.14.0, documented in the MISP README).

## How the next release's withdrawals get appended (foreman ruling, 2026-12-02)

The build READS the committed ledger only and needs no tags or history, so shallow
CI checkouts are fine. Appending is a cut-time step run by whoever executes
`docs/VERSIONING.md` step 3: `make feed-withdrawals PREV_TAG=<previous tag>
VERSION=<cut> DATE=<cut date> REASON="..."`, committed with the cut. It builds the
previous bundle from `git archive <tag>`, fails loudly if the tag is missing, and
is idempotent (re-running with v2.13.0 as the previous tag appended 0 objects).
Append-only is enforced by `check_append_only` (unit-tested; fires when an entry is
removed or edited: "1 object ids missing") and, against `origin/main`, by a test
that skips until the ledger exists on main.

## Fire-proofs (agreement 6): each check fails when its fix is reverted

Each line mutates the source, runs the named test, and restores the file with
`git checkout`.

```
FIRES | R03 URL back to .../techniques/AML | ['1 failed in 0.16s']
FIRES | R04 no pruning (empty lists/nulls back) | ['1 failed in 0.17s']
FIRES | V2-N01 IRI not encoded | ['1 failed in 0.17s']
FIRES | V2-N02 cve ref without external_id | ['1 failed in 0.17s']
FIRES | R44 x_status not emitted (STIX) | ['1 failed in 0.17s']
FIRES | R44 status tag not emitted (MISP) | ['1 failed in 0.21s']
FIRES | R02 tombstones not emitted | ['1 failed in 0.15s']
FIRES | R02 tombstone modified not bumped (== last published) | ['1 failed in 0.15s']
FIRES | R61 README claim reverted | ['1 failed in 0.19s']
FIRES | R43 query() unfiltered again | ['1 failed in 1.01s']
FIRES | R62 shared dict returned by query() | ['1 failed in 1.03s']
FIRES | R62 non-standing reported live | ['1 failed in 0.75s']
```

The three validator-test mutations were also run on the validator test alone
(not under `-x`): no pruning, unencoded IRIs and a `cve` reference without
`external_id` each fail `test_generated_bundle_is_valid_stix_by_the_reference_validator`.
`scripts/validate_stix_bundle.py` on a bundle with one injected `labels: []`
exits 1 ("1 invalid"); on the real bundle it reports 67,539 objects, 0 invalid.
