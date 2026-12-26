# Data dictionary

Every incident in [`data/incidents.json`](../data/incidents.json) follows
[`schema/incident.schema.json`](../schema/incident.schema.json). Fields below; **R** = required.

## Identity & provenance
| Field | Type | Notes |
|---|---|---|
| `id` **R** | string | Incident id, `INC-#####`. The allocator never issues a retired number to a new entry, and every retired id this project has ever published has a record in [`data/id_deprecations.json`](../data/id_deprecations.json) (shape: [`schema/id_deprecations.schema.json`](../schema/id_deprecations.schema.json); fields: [ID deprecation records](#id-deprecation-records) below). **An id is not guaranteed to have named the same incident in every release.** *(Corrected 2026-10-10, user ruling D70: this row used to say "Never reused", which is false. See [`CORRECTIONS.md`](../CORRECTIONS.md).)* Across the release tags v2.0.0 to v2.12.0, 591 published ids carried more than one title (575 of them are live today). Some are retitles of the same incident. Others are a different incident: `INC-00004` was an MLflow command injection, then an MLflow path traversal, then a Dex XML-encoding issue. An audit of which is which is queued ([`docs/audits/ID-reuse-audit-spec-2026-10-10.md`](audits/ID-reuse-audit-spec-2026-10-10.md)). If you cite an id, record the release you took it from. `resolve_id()` returns one current id or `None`; `resolve_id_status(id, release=None)` says why, for every id, and never answers with silence. For a retired id with release-scoped records, `release=` gives the successor for that release. For a live id `release=` is ignored, so the API does not tell you what a live id meant in an older release. That release's `data/incidents.json` does. Policy: [`ID_POLICY.md`](ID_POLICY.md) §4 rule 1 and §8. Since v2.13.0 no published id is unrecorded: the 9 ids [`ID_POLICY.md`](ID_POLICY.md) §1.4(a) found without a tombstone carry one (`unrecorded-drop-v2.1.0`). `INC-03128`, `INC-08185`, `INC-00311` and `INC-01897` resolve to their identified successors `INC-14909`, `INC-14742`, `INC-14726` and `INC-14612`. `INC-00497`, `INC-08139` and `INC-00554` resolve per cited release. One split retirement, `INC-00754`, still has no single successor: `resolve_id()` returns `None`, and `resolve_id_status()` returns `group` with the set. |
| `source_ids` | string[] | Upstream ids this entry was consolidated from (e.g. `AIID-1234`, `CVE-2026-…`, `ATLAS-AML.CS0001`, `AIAAIC2257`). |
| `quality_tier` | enum | Vetting level: `curated` (hand-written/maintainer), `reviewed` (maintained catalogue, NVD-scored CVE, hand-picked, or human/assisted review), `auto` (bulk-ingested). Filter on this to control trust. |
| `tier` | enum | **landmark** (the headline-citation set: rows that are hand-curated, catalogued in the AI Incident Database, AI-harm cases, or attack cases each checked against original reporting) vs **feed** (every other row: mainly the CVE/GHSA/OSV vulnerability and advisory stream, plus `security`-corpus rows from other sources such as OECD). **Derived, recomputed every build** by `scripts/merge_and_dedupe.py::_derive_tier`, which is the definition of record: `landmark` iff `quality_tier == "curated"` **OR** `aiid_id` is present **OR** `corpus == "ai-harm"` **OR** a `source_ids` value starts with `CASE-` (added 2026-12-25, D216); everything else is `feed`. **Not a function of `quality_tier`** — they are different axes, and most landmark rows qualify only via `aiid_id`, so you cannot reconstruct this field from `quality_tier` (see [Reproducing the landmark count](#reproducing-the-landmark-count)). Cite the landmark count for headlines. *Corrected 2026-09-18 (WS6-T9): the previous wording also listed `category == "real-world"`, a criterion dropped from the code before #68 merged because it also tags exploited CVEs — read literally it described ~3.6x the rows the code marks. The old cross-reference to INCLUSION.md §5 was dropped for the same reason: §5 defines the split on `quality_tier`, a different and much larger set; reconciling §5 is an open maintainer item.* *Update 2026-10-11 (ruling D75): closed. [INCLUSION.md](../INCLUSION.md) §5 now describes `tier` by `_derive_tier`'s rule and states that most feed rows are `quality_tier: reviewed`; see [CORRECTIONS.md](../CORRECTIONS.md).* |
| `confidence` | enum | Rule-derived, not opinion: **high** = `curated`/`reviewed`, OR 2+ sources with a CVE; **medium** = 2+ sources, OR has a CVE/CVSS; **low** = a single `auto` source, no CVE. An entry tagged `ai-evidence:suspected` is `medium` at most (D218). A `status: disputed` entry is then lowered one level (high to medium, medium to low, low stays low), so a disputed entry is never `high`. |
| `source_count` | int | Number of distinct upstream sources corroborating the entry. |
| `source_status` | enum | **Emission status, not liveness status.** `active` (still emitted by a source this build) or `retained` (carried from a prior build after all its sources dropped it — see retain-on-drop). **`active` does not mean the upstream source is still alive or still refreshing successfully** — it means only that the entry appeared in this build's inputs, and a committed ingest snapshot re-emits its rows every build whether or not the source that produced them still exists. Freshness is a separate axis: see `source_freshness` and [Source freshness](#source-freshness) below. The two are independent — an entry can be active-and-fresh, active-and-stale, retained-and-fresh, or retained-and-stale. |
| `source_freshness` | object | Present when at least one source that contributed to the entry has **stopped refreshing successfully**: `{status: "stale", as_of: YYYY-MM-DD, sources: [<source key>…], review_by: YYYY-MM-DD}`. Derived — inherited by reference from [`data/source_freshness.json`](../data/source_freshness.json), never authored per row; each `sources` element is a key into that registry, where the full source record lives. `as_of` is the earliest `last_success` among the listed sources: the entry's content **from those sources** is current only through that date. `review_by` (v2.13.0, user ruling D57) is the earliest registry `hold.until` among the listed sources: the date by which a human has committed to re-decide those sources' future. (Exception, user ruling D124, 2026-10-13: AIRI Navigator, the only stale source today, was retired by D108 on 2026-10-13, which resolved its re-decide question. Its rows keep `review_by: 2027-01-07` unchanged as the date to re-check whether the site has returned, not an open decision.) It is **declarative** — the build never compares it with today, so a passed `review_by` reads as overdue rather than changing anything — and, like the rest of the marker, it is not a content field and never bumps `updated`. Only stale sources are listed, so a cross-listed entry with one dead and one healthy source names just the dead one. **Absence means no contributing source is registered stale — not that the entry is verified current, and not that its sources are tracked at all** (the registry's `coverage` names what nothing measures). |
| `status` | enum | Present only when the entry is **not** standing as published; **absence means it stands** (there is no `active` value, and this is not `source_status`). `retracted`: every CVE the entry carries is REJECTED by the CVE Program and the entry has no other evidence. The entry is never deleted and its ID keeps resolving, but it is **not counted** in the file's `incident_count` / `data/stats.json`, is omitted from `INCIDENTS.md` tables, the site and the STIX/MISP/TAXII/Hugging Face feeds, and keeps a bannered card in its year shard. `disputed` (v2.13.0): the entry rests only on CVE records that the CVE Program lists as PUBLISHED but disputed (a CNA or ADP `disputed` tag, or a `** DISPUTED **` description prefix; never a `cveMetadata.state`) and has no other evidence. It is NOT retracted: it stays in `incident_count`, in the tables and in every feed, and its `confidence` is lowered one level (user ruling D61). Setting or clearing `disputed` is a content change and bumps `updated`/`last_seen`. The slim `incidents.min.json` and its mirrors carry `status: disputed` on these rows; they carry no `confidence` field at all. An entry corroborated by another source that merely carries a disputed CVE is not status-marked. Derived by the merge from `ingest/cve_rejections.json`; never hand-authored. `unverified` (user ruling D130, additive): the entry's references were found not to be sources for it (a homepage, a paper that does not describe it) and no confirmed primary source was found after a documented effort. It is treated **exactly like `retracted`**: never deleted, ID keeps resolving, **not counted** in `incident_count` (counted in `unverified_count` instead), omitted from the `INCIDENTS.md` tables, the site and the STIX/MISP/TAXII/Hugging Face feeds, bannered **UNVERIFIED** on its year-shard card, and carried with its `status` on the slim `incidents.min.json`. It is set only by a reviewed decision in `data/curation_overrides.json` (`"status": "unverified", "status_reason": {"code": "no-confirmed-source", "as_of": "YYYY-MM-DD"}` on an override keyed by any of the entry's `source_ids`, with the sourcing effort recorded in its `_note`); any other `status` or shape in an override fails the build, and so does a status override whose key is no entry's `source_id` (a matched entry that a CVE rejection retracts is not an error: retracted wins). Re-applied every build, so removing the override restores the entry. Precedence: `retracted` wins over `unverified`, and `unverified` replaces `disputed`; an entry that would otherwise be disputed keeps the disputed one-level `confidence` lowering, so marking it unverified never raises its confidence. Setting or clearing it bumps `updated`/`last_seen` on entries built from this build's inputs; on a `source_status: retained` entry (carried forward from the previous build) the status is re-applied after `updated` is stamped, so there it does **not** bump `updated` (the same holds for a retraction reaching a retained entry). It never changes `quality_tier` (the D130(c) demotion is a separate override field). |
| `status_reason` | object | Present exactly when `status` is: `{code: "cve-rejected" | "cve-disputed" | "no-confirmed-source", as_of: YYYY-MM-DD}`, where `as_of` is the date the verdict was **last re-checked** (user ruling D62): for `cve-rejected` the earliest `checked` date among the entry's rejected CVEs, for `cve-disputed` the earliest `checked` date among its disputed CVEs, for `no-confirmed-source` (D130) the date the sourcing effort concluded, copied from the curation override. Because it means "last re-checked", it moves when an unchanged verdict is re-confirmed by the weekly sweep; it is deliberately not a content field, so that move does not bump `updated`. `code` is a controlled, additive vocabulary — today `cve-rejected` (with `status: retracted`), `cve-disputed` (with `status: disputed`) and `no-confirmed-source` (with `status: unverified`); a new code lands together with its schema enum value, this row and a `scripts/validate.py` rule. Treat an unrecognised code as opaque. Carried on `data/incidents.json` only; the slim `incidents.min.json` (and its mirrors) carries `status` and `rejected_cve_ids` on affected rows but not `status_reason`. The file envelope of both `data/incidents.json` and `incidents.min.json` carries `retracted_count` and `unverified_count` (always present, 0 included; user ruling D135); `incident_count + retracted_count + unverified_count` equals the number of entries in the file (enforced by `scripts/validate.py`, which also requires the key). `data/stats.json` and `build_manifest.json` carry `unverified_count` too. |
| `rejected_cve_ids` | string[] | Present on any entry carrying at least one REJECTED CVE: the rejected subset of `cve_ids`. On a retracted entry it equals `cve_ids`. On an entry that stands on other sources (an advisory aggregate, say) the rejected ids stay in `cve_ids` for traceability but are flagged here; do not treat them as valid identifiers of the incident. |
| `corpus` | enum | `security` (exploit/vuln/misuse) or `ai-harm` (societal harm without a security primitive). Unless a source or a curation override sets it, `merge_and_dedupe._classify_corpus` assigns it: a CVE id gives `security`; otherwise keyword rules over the title, the description (on AIAAIC rows, the captured seed facts instead) and the tags. On AIID rows the rules do not read the live `mit-risk-domain:*` tags, which AIID's automated classifier can change upstream. They read a frozen copy (`ingest/pins/aiid_mit_domain.json`, D189-F1), so an upstream reclassification updates `tags` but not `corpus`. An AIID record first ingested after the pin has no entry in it and contributes no MIT text. |
| `label_method` | object | How each label on the row was assigned: `source-provided`, `rule`, `mapping-table`, `default`, `override` or `assisted` (reserved; no row carries it yet). One method for each scalar label (`severity`, `attack_vector`, `category`, `corpus`, `quality_tier`), and one method **per value** for each list label, as an array aligned with the field's own array (`label_method.owasp_llm[i]` describes `owasp_llm[i]`). `default` means the pipeline could not show that any source, rule or table chose the value: usually its fallback, but on AIAAIC and AIRI rows a `Medium` recorded `default` may be a real rating that the committed inputs cannot tell apart from the fallback. Not a content field: it never bumps `updated`. Absent only on `retained` rows carried from a pre-C1 build. Full definition, per-source attribution and limits: [Label provenance](#label-provenance-label_method) below. |
| `added` / `updated` | date | First-added / last-content-change dates (content-gated, so unchanged entries don't churn). |
| `first_seen` / `last_seen` | date | Provenance aliases of `added` / `updated`. |

## Core description
| Field | Type | Notes |
|---|---|---|
| `title` **R** | string | ≥5 chars. |
| `description` **R** | string | ≥20 chars. |
| `description_provenance` | enum | `verbatim` \| `summary` \| `original` — how `description` was produced. `original` covers a mechanically composed, non-model, non-verbatim text (e.g. AIAAIC's facts-only categorical description). Set once by whichever entry survives dedup as the merge target; never overwritten by a later merge (excluded from `merge_into`'s union/absorb behaviour). |
| `description_source` | string | Slug naming which upstream source contributed the *current* `description` (e.g. `aiaaic`), meaningful only when `description_provenance` is set. Needed because `description`/provenance are sticky to the dedup target while `tags`/`source_ids` union across every absorbed duplicate — provenance alone can't say *which* source. |
| `date` **R** | string | `YYYY`, `YYYY-MM`, or `YYYY-MM-DD`. |
| `year` **R** | integer | 1980–2030. |
| `category` **R** | enum | `real-world`, `research`, `research-demonstrated`, `red-team`, `vulnerability-disclosure`, `threat-report`, `policy`, `regulatory`, `report`. |
| `severity` **R** | enum | `Critical`, `High`, `Medium`, `Low`, `Info`. |
| `harm_severity` | object[] | Direct-harm ratings copied from the MIT AI Incident Tracker, one record per AIID id on the entry. **Model-generated upstream, not reviewed by this project, not comparable with `severity`, and never an input to it.** Absence means no ratings were imported, not that there was no harm. Shape and limits: [MIT harm-severity ratings](#mit-harm-severity-ratings-harm_severity) below. |
| `mit_risk_domains` | object[] | MIT AI risk domain of each AIID incident on the entry, copied from AIID. **Assigned by a model upstream and not checked by this project.** Absence means no label was given, not that no domain fits. Shape and limits: [MIT risk domains](#mit-risk-domains-mit_risk_domains) below. |
| `attack_vector` | string | Controlled vocabulary (see schema `examples`): `prompt-injection`, `rce`, `data-exfiltration`, `deepfake`, `privacy-violation`, `algorithmic-bias`, `csam-generation`, `unsafe-advice`, `other`, … |
| `affected` | string | Vendor / product / organization / system affected (free text). |
| `impact` | string | Real-world consequence summary. |
| `cia` | object | Whether confidentiality, integrity or availability was affected: `observed` (a source says so, with its link) and `potential` (derived from `cvss_vector`: what the flaw could do, not what happened). **Absence means not recorded, not "no impact".** See [Reported impact](#reported-impact-cia-compliance-losses) below. |
| `compliance` | object[] | Laws or regimes a source names or, when it names no law, the authority notified or acting, each `cited`, `investigation` or `penalty`, with a link. **Absence means not recorded, not "no regime applies".** Same section. |
| `losses` | object[] | Loss types whose event a source reports, from a closed list of 12, each `reported` or `alleged`, with `cost_stated`, one line and a link. A record is not a measured financial loss. **Absence means not recorded, not "no loss".** Same section. |
| `impact_evidence` | enum[] | Which kinds of impact evidence the entry holds, strongest first: `sourced`, `rated`, `technical`, or `not-assessed` alone. On every entry. **Only `sourced` may be described as what happened.** See [Impact evidence](#impact-evidence-impact_evidence) below. |
| `reversibility_class` | enum | Reversibility of the incident's **closing action**, ordered least→most severe: `read-only` → `reversible` → `external-reversible` → `irreversible` (see [TAXONOMIES.md](TAXONOMIES.md#reversibility-class), #74). Landmark-tier only, assigned via `data/curation_overrides.json` where source evidence describes the closing action (evidence + review date in the override `_note`). **Absence means unassessed, not `read-only`.** |
| `discovery_method` | enum | How the incident was first surfaced: `security-researcher`, `actor-disclosure`, `customer-report`, `media-report`, `law-enforcement`, `internal-monitoring`, `internal-report`, `vendor-monitoring`, `other` (see [TAXONOMIES.md](TAXONOMIES.md#discovery-method); lineage: VERIS 1.4.1 `discovery_method`, flattened). Landmark-tier only, evidence-gated via `data/curation_overrides.json`. **Absence means unassessed, not internally detected.** |

## Framework mappings
| Field | Type | Notes |
|---|---|---|
| `owasp_llm` | enum[] | OWASP Top 10 for LLM Apps 2026 — `LLM01`–`LLM10`. Codes were renumbered from the 2025 edition on 2026-08-17; see [TAXONOMIES.md](TAXONOMIES.md#owasp-top-10-for-llm-applications-2026) for the crosswalk. |
| `owasp_asi` | enum[] | OWASP Top 10 for Agentic Applications (ASI) — `ASI01`–`ASI10`. |
| `owasp_dsgai` | string[] | OWASP GenAI Data Security Risks & Mitigations 2026 codes (`DSGAI01`-`DSGAI21`, companion; seed-assigned and sparse, empty means not mapped). Vocabulary: `mappings/owasp_dsgai_2026.json`; see [`TAXONOMIES.md`](TAXONOMIES.md). |
| `nist_ai_rmf` | string[] | NIST AI RMF subcategories, e.g. `MEASURE-2.7`, `MAP-3.5`. |
| `mitre_atlas` | string[] | MITRE ATLAS technique ids, e.g. `AML.T0051`, `AML.T0048.003`. |
| `mitre_atlas_tactics` | string[] | ATLAS tactic ids, e.g. `AML.TA0011` (Impact). Derived from techniques (subtechniques inherit the parent's). |
| `maestro_layers` | object[] | MAESTRO architectural-layer mapping (companion; `{layer, label, role, notes}`). |

## Vulnerability metadata
| Field | Type | Notes |
|---|---|---|
| `cve_ids` | string[] | `CVE-YYYY-NNNN…`. |
| `cwe_ids` | string[] | `CWE-NNN`. |
| `capec_ids` | string[] | `CAPEC-NNN` attack patterns, **derived** from `cwe_ids` via the authoritative CWE→CAPEC map (`mappings/cwe_capec.json`, built by `scripts/build_cwe_capec.py` from MITRE's CAPEC corpus). The complete, uncapped union — a broad CWE legitimately implies many patterns — so high-CWE records carry many CAPECs by design. Fully reconstructable from `cwe_ids` + the map; denormalised here for convenience. |
| `purl` | string[] | Package-URLs (`pkg:type/namespace/name`) **derived** from structured GHSA/OSV `affected` identifiers (e.g. `pip/foo` → `pkg:pypi/foo`, `maven/g:a` → `pkg:maven/g/a`). Entity-resolution anchor for the affected package; absent when `affected` is free-text. Only ecosystems with an official purl type are emitted. |
| `cvss_score` | number | 0–10. |
| `cvss_vector` | string | Full CVSS vector string. |
| `aiid_id` | integer | AI Incident Database numeric id where cross-listed. |
| `disclosure_date` | string | Public disclosure date when distinct from `date`. |
| `exploited_in_wild` | boolean | `true` when one of the entry's `cve_ids` appears in the CISA Known Exploited Vulnerabilities (KEV) catalog. Set by `scripts/merge_and_dedupe.py` (step 4e) from the committed snapshot `ingest/cisa_kev.json`, never the live CISA feed. **Present only when true**: absence means no listed CVE is in the snapshot, not that the entry was checked and found unexploited, and entries without a CVE never carry it. Content field (a change bumps `updated`). |
| `kev_date_added` | string | `YYYY-MM-DD`. The earliest KEV `dateAdded` among the entry's CVEs that are in the catalog. Set in the same step as `exploited_in_wild`, and present only alongside it. Content field. |

## Evidence
| Field | Type | Notes |
|---|---|---|
| `references` **R** | object[] | ≥1 `{title, url, type}`; `type` ∈ news/advisory/research/vendor/blog/cve/report/paper/regulatory/disclosure/legal/… |
| `mitigations` | string[] | Defensive measures / remediation. |
| `tags` | string[] | Free-form, incl. `sector-*` and `juris-*` facets and source tags (`aiaaic`, `atlas`, …). On `CASE-2026-` rows, `ai-role:attacker-tool`, `ai-role:target` and `ai-role:entry-point` say what part AI played, `ai-evidence:stated-by-source` means the victim, a vendor or an authority states it as fact, and `ai-evidence:suspected` means it is a belief, an assessment or not confirmed by the victim. Neither means it was proven. Source tags double as the row selectors in the freshness registry (see [Source freshness](#source-freshness)), so a tag like `airi-navigator` or `oecd-aim` identifies which upstream emitted the row. Content a source supplied is only as current as that source: the EU AI Act risk-tier tags (`eu-ai-act-*`) are AIRI-derived, so on any entry carrying them their as-of date is that entry's `source_freshness.as_of`, not the build date. |

## Licensing
| Field | Type | Notes |
|---|---|---|
| `content_license` | object | Row-level license-obligation marker: this entry's content derives from an upstream source whose license imposes obligations (attribution, possibly share-alike) on the row itself, over and above the repository's own `LICENSE-DATA`. Present on 3,767 rows as measured 2026-10-12, from three sources (`content_license.source`): `cve` 2,171, `aiaaic` 1,517, `avid` 79. For AIAAIC it is present on every entry that cites an AIAAIC source: the rows whose description derives from AIAAIC's sheet (`description_source == "aiaaic"`) plus the hand-curated rows whose title and categorical facts derive from AIAAIC directly, not via that field (D11(b) row-level containment; see `docs/specs/WS0-T3-marker-shape-2026-07-27.md`; extended to the hand-curated set by E16/D18, 2026-07-29) — the audited AIAAIC count is in `docs/SOURCE_LICENSES.md` §1.1. The counts here are a dated measurement and will drift; `data/incidents.json` is authoritative. Shape: `{source, license, license_url?, attribution, attribution_url?, obligations}` where `obligations` is a non-empty subset of `["attribution", "share-alike"]`. Source-generic by design — a future source with row-level obligations reuses the same field, keyed by its own `source` value. Set at ingest — historically in lockstep with `description_source` for sheet-derived rows, independently for the hand-curated set — and excluded from `merge_into`'s key lists, so it is sticky to the dedup target and never overwritten by a later merge. Carried in full on `data/incidents.json` and the HuggingFace export; carried on `data/incidents.min.json` — and its two mirrors, `docs/data/incidents.min.json` and `src/genai_incidents/data/incidents.min.json` — only on marked rows (never emitted as `null` on unmarked rows); mirrored per-row on the STIX bundle as `x_content_license`. STIX emits it on the exact same set of SDOs the field covers on `data/incidents.json` — an exact match, not a heuristic-inflated count. **Absence means no row-level obligation is known for this entry — not that the entry is unencumbered.** |

## Source freshness

**Freshness is a property of the source, not of the row.** Whether an entry is
*emitted* (`source_status`) and whether the source that fed it is still
*refreshing* are two independent facts, and conflating them is how a dataset
comes to describe itself falsely without any single field being wrong: a
committed ingest snapshot keeps re-emitting its rows long after the upstream
download disappears, so every one of those rows stays honestly `active` while
its content quietly ages.

[`data/source_freshness.json`](../data/source_freshness.json) is the published
registry of that second fact — one record per tracked source, validated against
[`schema/source_freshness.schema.json`](../schema/source_freshness.schema.json).
It is a **curated input**, like `data/curation_overrides.json`: hand-authored,
reviewed, and read by the build — not a generated artifact. It has to be, because
it carries facts no counter holds: `stale_since` comes from run-log evidence, a
`hold` records a human decision and its deadline, `row_marker` declares how rows
are selected, and `coverage` states what nothing measures. Nothing in the build
writes it.

**Its machine-derivable half is checked, not trusted.** `scripts/validate.py`
holds the registry to the provenance claim in `observed_from`, whose vocabulary
is **closed**: exactly two values are legitimate, each enumerated in
`PROVENANCE_CONTEXTS` in `scripts/validate.py` with what it means and what the
checker does for it, and mirrored as an `enum` in the schema (a test fails if
the two drift). The check reports one of three outcomes, on its own
`source freshness provenance:` line of the build output:

| `observed_from` | Outcome | What the build did |
|---|---|---|
| `main:ingest/_state/source_health.json` | **VERIFIED** | Compared in full against that file: source key sets must agree and every `status` and `last_success` must match, so a forged status, a back-dated `last_success`, or a newly tracked source left unregistered fails. A named copy that isn't there also fails — "unreadable here" is not a licence to skip. |
| `refresh-state:ingest/_state/source_health.json` | **NOT COMPARABLE HERE** | Shape validated, values **not** compared: the authoritative counter is not in a `main` checkout and reaching it needs network, which the build path forbids. A *recognised offline context with a stated reason* — not a pass, and reported differently from one. |
| anything else | **FAILED** | An unrecognised, misspelt, or empty claim fails. A provenance claim nothing can check is not a weaker check, it is no check. Adding a legitimate context is a deliberate three-place edit (schema enum, `PROVENANCE_CONTEXTS`, this table) in one PR. |

The distinction is deliberate and it is *why* the vocabulary is closed. When
`observed_from` was free text, any value that failed to name the in-repo copy
made the whole comparison vanish and reported nothing, so a one-line edit to a
hand-authored JSON file silently deleted the check and "checked and matched" was
indistinguishable from "not checked at all".

VERIFIED means *the registry matches the copy it says it read*. It does **not**
mean the registry is current, because that copy is stale by design. Currency is
the separate weekly reconciliation described below, which is **planned, not yet implemented**.

| Registry field | Notes |
|---|---|
| `observed_at` | Date of the source-health snapshot the registry was last reconciled against — **not** the build date and not today. An artifact dated by its input reads as visibly old when it is old, instead of reading as current and being wrong. |
| `observed_from` | Which copy of `ingest/_state/source_health.json` those values came from, named precisely enough to judge their strength (see the three-copies note below). One of the two enumerated values in the outcome table above — **not** free text, and anything else fails validation. |
| `coverage` | What the registry speaks for, and — the part that matters — what it does not. Four sources are tracked: AIAAIC, OECD AIM (refreshed weekly, but its inputs are held under the OECD/AIID freeze), CISA KEV, and AIRI Navigator (retired 2026-10-13, D108, so no longer refreshed; its rows stay and are marked stale). The AIID snapshot is refreshed weekly (D114) but has no health counter and is not tracked; the CVE/GHSA/OSV enrichment caches, the ATLAS/AVID/garak imports, the hackingincidents.ai ledger (manual re-pin, not in the weekly refresh) and `legacy_consolidated.json` are static or manual, with no health tracking. **Absence from the registry means nothing is measured, not that a source is healthy.** |
| `sources.<key>.status` | `ok` \| `degraded` \| `stale`, the same vocabulary `scripts/check_source_health.py` assigns. Only `stale` propagates to rows: `degraded` is a below-threshold blip, and letting it mark rows would churn a field across thousands of entries on a flaky week. Retiring a source is not a freshness value: it stops the fetch (D108, `RETIRED_SOURCES`), and its rows are kept and stay marked `stale`. Removing rows would be a corpus action (status + tombstone, Invariant 3) — which is why the enum needs no fourth member for it. |
| `sources.<key>.last_success` | The as-of date for everything that source contributed. |
| `sources.<key>.stale_since` | The first *failed* refresh after `last_success` — when the source broke, as opposed to when it crossed the threshold or when anyone noticed. Set from run-log evidence; omitted rather than guessed. |
| `sources.<key>.paused` | CI alerting is muted for this source. **A pause silences the alert, never the freshness claim** — a paused stale source still reads `stale` and still marks its rows. |
| `sources.<key>.hold` | An open retire/replace/restore/keep decision *with the date it becomes live* (`{decision, until, note}`). Dated by construction, so an open-ended hold cannot be expressed as a resolved one. **Required on every `stale` source** (v2.13.0, user ruling D57; enforced by the registry schema, which `scripts/validate.py` applies). `until` is the source's **review date**: rows inherit it as `source_freshness.review_by`, and there is deliberately no separate `review_by` field in the registry (design note `docs/audits/ws3-v2130-review-by-design-2026-10-09.md`). Declarative, never wall-clock-checked by the build. When `until` passes, the hold is replaced by the decision that resolved or re-deferred it, naming the lapsed hold in its `note` (AIRI: D8, until 2026-08-28, lapsed; replaced by D57, until 2027-01-07; then D108 retired the source on 2026-10-13 and, by user ruling D124, resolved the D57 hold: the rows stay marked stale, and `until` stays 2027-01-07 as the date to re-check whether the site has returned, because rows inherit it as `review_by`). |
| `sources.<key>.row_marker` | How rows the source contributed to are found: `{kind: "tag", value: "<tag>"}`, or an explicit `null` plus a `row_marker_note` saying why the source does not propagate. Enrichment-only sources take the `null` path: CISA KEV adds fields to rows other sources created, so if it went stale the damage would be missing flags on rows nobody can enumerate — marking the few rows that *do* carry KEV data would point at the wrong set. |

**Resolution.** A row is contributed to by source *S* when it carries *S*'s
`row_marker` tag. Its `source_freshness` marker is emitted when at least one
such *S* is `stale`, listing exactly those sources with `as_of` = the earliest
`last_success` among them. Everything on the row is reconstructable from the
registry plus the row's tags; nothing is authored per row. **Declaring the next
dead source is a status flip in the registry — no schema change, no new field,
no migration.**

**Three copies of the health state exist and only one of them is publishable.**
`refresh-state:ingest/_state/source_health.json` is the authoritative machine
counter (high-churn, unreviewed by design, per decision D5).
`main:ingest/_state/source_health.json` is a bootstrap fallback that goes stale
**by design** — also D5, an accepted consequence of keeping unattended writes
off `main`. `data/source_freshness.json` is the reviewed publication. **The
build reads the registry and must never read the counter**: a build reading a
`main` checkout's counter would republish a deliberately-stale file as current,
which is a fresh instance of the very failure this registry closes. **The
counter is meant to keep the registry honest via a weekly reconciliation check
— comparing source keys, `status`, and `last_success` at the one point in
`auto-refresh.yml` where the authoritative counter is in the tree, and failing
loudly on divergence — but that check is not implemented yet** (D8 application
spec §6b, tracked as a follow-up; `check_registry_provenance()`, run at build
time, is the weaker offline-only check that exists today — see the outcome
table above). Until
the reconciliation check lands, an out-of-date registry is caught only when a
human notices, not automatically. (Checked 2026-10-13: nothing merged that day
implements it. The refresh drift gate compares rendered doc stats to
`data/stats.json`, not the counter to the registry. When the reconciliation is
built it must treat a retired source as expected: the live counter stamps AIRI
`retired` over `stale` each run, D108, while the registry keeps `stale`.) The counter itself is never the thing that
ships.

## Curation-override keys that delete (D139)

`data/curation_overrides.json` entries normally *set* a field. Two keys remove
instead; both are instructions, never copied onto the row, re-applied on every
build, and checked up front even when their key matches no row. Any failure
aborts the build (nothing is written).

| Key | Effect | The build fails when |
|---|---|---|
| `"references_remove": ["<url>", ...]` | Drops those URLs from the row's references after they are assembled from all sources; remaining references keep their order and upstream additions survive. Matching is **exact string** equality on `url` (no trailing-slash, case or scheme folding: a near-miss is a different reference); every occurrence is removed. | a listed URL is not on the row (upstream changed it, or it is mistyped), with the one retained-row exception below; the row would be left with no reference; the override also carries `references`; the list is empty, has duplicates, or has a non-string or whitespace-padded item; its key is no entry's `source_id` |
| `"fields_clear": ["<field>", ...]` | Removes the field from the row. Clearing an already-absent field is a no-op (the goal state holds, and the override stays retirable once the value's own source goes away). A JSON `null` value is **not** a clear. | a field is not in the allowlist (`discovery_method`, `reversibility_class`, `mitre_atlas_tactics`, `cia`, `compliance`, `losses`: optional labels that are in the content-field set, so a change bumps `updated`); the same override also sets that field; the list is empty or has duplicates; its key is no entry's `source_id` |

**Retained rows (step 6c, user rulings D140 and D141).** A row whose upstream source dropped it is carried forward verbatim from the working-tree `data/incidents.json`, so it bypasses the normal override step; both keys are re-applied to it afterwards. For `references_remove` on a retained row, a listed URL that is not on the row is accepted only if (a) the same row (matched by `id`, which is stable) carries it in `<baseline>:data/incidents.json`, i.e. this change removes it, or (b) `<baseline>:data/curation_overrides.json` already lists that exact URL under the same key, i.e. it was removed earlier. Anything else (a mistyped URL, one that was never there) fails the build, so it cannot pass forever. The test is per URL and per key: re-keying a URL makes it new again, and a URL on a different row does not count. When the baseline has no such file, there is no git metadata, or the key is not in it, nothing is accepted (strict); a shallow or unreadable repository fails closed, as the D71 baseline does. `data/incidents.json` at the baseline is large; it is read once, and only when a retained row has a missing listed URL. The baseline revision is `$GENAI_OVERRIDE_BASELINE` when set, otherwise `HEAD`. It is resolved on every build, before any row is looked at: a set variable that is empty, does not resolve to a commit, or has no git metadata fails the build with `[FATAL] D140`, never falling back to `HEAD`. Per job:

| Job | Baseline | Effect |
|---|---|---|
| local build | `HEAD` (last commit) | an override you have just added is new; rule (a) lets a correct removal pass a second build before you commit |
| weekly refresh (`auto-refresh.yml`) | `HEAD` = the merged `main` it checked out, before the refresh commit | removals already merged are accepted by rule (b); a hand edit in the job is strict |
| `atlas-refresh.yml`, `cve-enrich.yml` | `HEAD` (variable unset), same reasoning | as above |
| PR CI (`validate.yml`, `pull_request`) | `HEAD^1`, the PR base of the merge commit | what the PR adds is new, so it must satisfy (a) or (b) against the base |
| push to `main` (`validate.yml`) | `github.event.before`, the previous tip of `main` (correct for a multi-commit fast-forward push, where `HEAD^1` would already hold the override). There is no fallback: a new-branch push (all-zero SHA), a force-push whose old tip is gone from the clone, or an empty/missing `before` SHA makes the job fail with an `::error::` (fail closed, D141) | as PR CI |
| dispatched CI (`validate.yml`, `workflow_dispatch`, run by the `dispatch-pr-ci` job of `auto-refresh.yml`, `atlas-refresh.yml` and `cve-enrich.yml` on `auto-refresh/data`, `atlas-refresh/monthly` and `cve-enrich/data`, via `.github/workflows/dispatch-pr-ci.yml`) | `origin/main`, the tip of `main` (what `HEAD^1` is in a PR run) | fails closed (`::error::`, exit 1) if `origin/main` does not resolve; there is no push `before` SHA and no fallback to `HEAD`. It checks out the branch head, not a merge with `main`, so it does not see interactions with newer `main` commits |

The never-empty rule applies to retained rows too, and active rows keep the strict check. `fields_clear` runs after the pinned-ATLAS refresh that union-adds `mitre_atlas_tactics`, so a tactics clear holds; `updated` moves only on the net change. The "matches no entry" check runs after retention, so an upstream drop of a row never breaks the build.

`id`, `status`, `quality_tier`, required schema fields and `references` can never
be cleared: demote through the `quality_tier` override, use `references_remove`
for references. `maestro_layers` is not clearable because it is not a content
field (a change would not bump `updated`).

## Label provenance (`label_method`)

Added by C1 (2026-12, the audit/accuracy/labels plan; audit register R41). Each row's
`label_method` records, for every labelled value, which kind of code path assigned it. It is
written by the build: `scripts/merge_and_dedupe.py` records the method at each line that
assigns a label, `scripts/parse_existing.py` does the same for the legacy trackers, and
`scripts/label_provenance.py` attributes the values that arrive already labelled in a
committed `ingest/*.json` file to the ingest code that produced them.

**Methods.**

| Method | Meaning | Examples |
|---|---|---|
| `source-provided` | Copied from the row's input record; no pipeline rule, table or default chose it. Includes a 1:1 rename of the same attribute into this vocabulary. | NVD `baseSeverity`; GHSA's rating (`MODERATE` is renamed `Medium`); MITRE's own case-study techniques and tactics; codes in a hand-curated input file |
| `rule` | A deterministic rule over the row's own content: a keyword, regex or name pattern, a condition on other fields, or a per-source constant that is an assessment. | the attack-vector regexes; OECD/AIID keyword tables; `quality_tier` and `corpus` classifiers; every NVD row is `vulnerability-disclosure` |
| `mapping-table` | A crosswalk from another label or an upstream category value. | OWASP to ATLAS/NIST (`fill_taxonomy`); attack_vector to OWASP; CWE to attack_vector; ATLAS technique to tactic (pinned release); AIAAIC ethical issue or AIRI subdomain to OWASP; AIRI's 1-5 severity score to `severity` |
| `default` | The pipeline could not show that any source, rule or table chose the value: a fallback branch, an unconditional placeholder that fires on every row regardless of content, or a value the committed inputs cannot tell apart from one (see the ambiguity rule below). | `severity: Medium` when no severity was found; `attack_vector: other`; `corpus: security` when no keyword fired |
| `override` | Set by [`data/curation_overrides.json`](../data/curation_overrides.json). | a maintainer's severity or `quality_tier` decision |
| `assisted` | Reserved for model-proposed labels applied through the override path (plan C4). | none yet |

**Granularity.** Scalars carry one method. List labels carry one method per value, as an
array index-aligned with the field: read them together with
`zip(row["owasp_llm"], row["label_method"]["owasp_llm"])`. A key is present exactly when
its field is non-empty, and the array has exactly as many items as the field
(`scripts/validate.py::check_label_method`). Per value, because rows mix paths inside one
list. An aligned array rather than a `{code: method}` map, because a map keyed by code is a
struct with one column per distinct code in Arrow, Hugging Face or SQL.

**Rules for combining paths.**
- Within one row's build, the first code path that assigns a value fixes its method. A later
  additive path that re-asserts the value does not change it. An override replaces.
- When two input rows merge into one entry, a value both carry keeps the stronger method, in
  the order `default` < `mapping-table` < `rule` < `assisted` < `source-provided` < `override`.
  `severity` follows the value merge keeps (the higher one); on a tie the stronger method wins.
  So a member's own lower rating (for example an AIAAIC `Low`) can lose to another member's
  defaulted `Medium`, and the row then reads `default`. Entries with an AIRI rating are the
  exception: when either row being merged carries one, a `default` severity does not beat a stated one.
- Where the committed inputs cannot tell two paths apart, the weaker method is recorded,
  with one exception: an NVD severity on a row with a CVSS score reads `source-provided`
  even when NVD gave no `baseSeverity` and the ingest derived it from the score's CVSS band
  (`scripts/ingest_cve_nvd_expanded.py`, the threshold fallback in `nvd_to_record`); the
  committed row cannot say which happened. The weaker-method cases are: AIAAIC
  `severity: Medium` (a table cell or the fallback; the deciding cell is not committed),
  OECD `corpus: security` without a security keyword in the committed title or tags (keyword
  hit or fall-through; the narrative is not committed), AIAAIC OWASP codes produced by both
  the ethical-issue table and the headline keywords, and legacy-tracker LLM codes whose
  condition includes an ASI-column test.

**What a consumer can learn.** Whether the pipeline can show that anything assessed a
value (`default` says it cannot), whether a human decided it (`override`), and whether it came from the upstream
record or from this project's heuristics (`rule`, `mapping-table`).

**What a consumer cannot learn.**
- Whether a heuristic label is *correct*. `rule` and `mapping-table` name the route, not
  its accuracy; measured error rates are in [`LABEL_QUALITY.md`](LABEL_QUALITY.md).
- The chain behind a `mapping-table` value. A value mapped from a defaulted label reads
  `mapping-table` even when that label is weak, so read the source label's own method too.
- How a hand-curated input file's author chose a value. For the nine hand-curated files
  (`ingest/aiaaic_incidents.json`, `aiid_incidents.json`, `arxiv_incidents.json`,
  `atlas_incidents.json`, `avid_owasp_incidents.json`, `cve_incidents.json`,
  `research_incidents.json`, `threat_reports_incidents.json`,
  `ai_attack_cases_2026.json`) and `legacy/incidents.json`,
  `source-provided` means "as written in that committed file". See the next paragraph.
- Which upstream source supplied a value on a merged row. `source_ids` lists the members.
- Out of scope: `tier` and `confidence` (each is computed by one documented rule, after
  every override, so the method would always be `rule`); `tags`, `impact` and `mitigations`
  (free text or an uncontrolled vocabulary).

**Hand-curated seed files (user ruling D186).** The files listed above, except
`ai_attack_cases_2026.json`, were hand-curated when the dataset was seeded (first committed 2026-05-12, and
`aiaaic_incidents.json` on 2026-05-13), possibly with model help; how each label in them
was chosen is not recorded. For these files `source-provided` describes the code path,
a value taken as written from a committed file. It does **not** mean the value was copied
from an upstream authority, and it can disagree with one. Measured 2026-12-03: of the 134
rows in `ingest/cve_incidents.json`, 126 have their CVE id as a record in
`ingest/cve_nvd_expanded.json` (116 created from NVD, 10 from GHSA); of those 126, 68 carry
a different CVSS score and 35 a different severity, reading GHSA's `Moderate` as `Medium`. For example, `CVE-2024-31462` is curated `High` 7.5 where NVD has
`Medium` 6.3. Merge keeps the higher severity, so the curated value ships, as `INC-04223`,
labelled `source-provided`.

`ai_attack_cases_2026.json` was added on 2026-12-25 (D215). Its attack types were chosen with AI assistance from the cited
reporting, not copied from a source. It gives no severity, so those rows carry the `default` `Medium`.

**Retained rows.** A row carried verbatim from an earlier build after all its sources
dropped it (`source_status: retained`) keeps the `label_method` it was published with. The
rows retained before C1 have none, because their inputs are no longer committed and their
provenance cannot be re-derived. `validate.py` allows the field to be absent only on those
rows.

**Not a content field.** `label_method` is outside the `updated` snapshot, like
`source_freshness`: adding it, or a change to the attribution with no label change, does not
bump `updated`/`last_seen`. A label change still bumps them through the label itself.

**Where it ships.** The full JSON and the Hugging Face export. Not `incidents.min.json`,
STIX, MISP or TAXII.

**Per-source attribution** (`scripts/label_provenance.py::INGEST_ATTRIBUTION`; a committed
ingest file missing from this table fails `tests/test_label_method.py`):

| Input file | Producing code | Attribution |
|---|---|---|
| `cve_nvd_expanded.json`, `wave12_cvelistv5.json`, `wave12_avid.json` | `ingest_cve_nvd_expanded.py::map_owasp_and_atlas` (reused by `ingest_cvelistv5.py`, `ingest_avid.py`) | OWASP/ATLAS codes: the build runs the current rule over the committed row and ignores codes stored in it. A code the attack vector alone gives is `mapping-table`; one that also needed the title, description, affected product, malware tag or CVSS vector is `rule`. No code is a `default`. `severity`: the record's CVSS rating `source-provided` (NVD with a score, GHSA's own rating, cvelistV5/AVID `baseSeverity`); NVD without a score and every OSV-created row are `default`. `attack_vector`, `category`, `quality_tier`: `rule`. |
| `oecd_aim_full_incidents.json` | `ingest_oecd_aim.py` keyword table and severity lists | codes, vector, category `rule`; `severity` High/Critical `rule`, Medium `default`; `corpus` see the ambiguity rule above |
| `aiid_full.json` | `scrape_aiid.py` `TAXONOMY_RULES` / `severity_for` | codes, vector, category `rule`; `severity` Medium `default`, else `rule` |
| `aiid_oecd_relationships.json` | `ingest_external.py` bridge placeholders | `severity` `default`; `category` `rule` |
| `airi_navigator_incidents.json` | `ingest_airi_navigator.py` `SUBDOMAIN_MAP` / `SEVERITY_MAP` | codes, vector and `severity` `mapping-table`. AIRI's score is kept in the file as `airi_severity`: 1 Negligible is `Low`, 2 Minor `Medium`, 3 Substantial `High`, 4 Severe and 5 Catastrophic `Critical` |
| `aiaaic_sheet_incidents.json` | `ingest_aiaaic_sheet.py` ethical-issue tables, headline keywords, consequence table | codes `mapping-table` or `rule` per value; `severity` Critical/High `mapping-table`, Medium `default`; vector, category `rule` |
| `wave13_hackingincidents.json` | `ingest_hackingincidents.py` `ROLE_VECTOR` | vector `mapping-table`; corpus, `quality_tier`, category `rule` |
| `wave14_swarmproof.json` | `ingest_swarmproof.py` (`incident_type` to category) | category and `quality_tier` `rule`; `severity` `default` (Medium); vector and corpus from the merger's own classifiers, no OWASP / ATLAS / NIST code is emitted by the ingest (a row that carries one aborts the build: no attribution) |
| `garak_probes.json`, `promptfoo_plugins.json` | `ingest_external.py` probe/plugin name rules | codes, vector, category `rule`; `severity` `default` |
| `atlas_full.json` | `ingest_external.py::ingest_atlas` | techniques, tactics, category `source-provided`; OWASP `mapping-table`; `severity` High `default`, Critical `rule`; vector `mapping-table` from the techniques, else `default` |
| `redteam_benchmarks.json` | `ingest_redteam_benchmarks.py` hand table | codes and vector `source-provided`; `severity` `default`; category `rule` |
| `wave12_arxiv.json` | `ingest_arxiv_oaipmh.py` | category, `quality_tier` `rule` |
| the nine hand-curated files above | none | `source-provided` |

Values the merge itself adds or replaces are recorded where it does so: `normalize_entry`
(the severity and category fallbacks, the attack-vector classifier), step 4b (classifier
`rule`, CWE table `mapping-table`, `other` `default`), `seed_frameworks_from_vector` and
`fill_taxonomy` (`mapping-table`), `apply_curation_overrides` (`override`), step 5 (the
`quality_tier` and `corpus` classifiers), `merge_into` (the combining rules) and the
retained-row ATLAS refresh.

**Verify.** `python scripts/validate.py` checks shape and coverage.
`python -m pytest tests/test_label_method.py` checks each code path on a tmp build, proves
the build stops when one assignment is removed, and re-derives expected methods from the
raw inputs by a separate route, row by row over the committed corpus. Per-field counts at
introduction: [`docs/audits/repo-audit-2026-12/C1-label-method-delta-2026-12-03.md`](audits/repo-audit-2026-12/C1-label-method-delta-2026-12-03.md).

## MIT harm-severity ratings (`harm_severity`)

The MIT AI Incident Tracker uses a language model to rate how severe the harm was in each AI
Incident Database (AIID) incident. `harm_severity` copies its 13 **direct** ratings and its own
highest score (user ruling D210). Indirect ratings and upstream narrative text are not carried.

**Limits.**
- A model assigned the ratings. This project has not reviewed them.
- They are not comparable with `severity`, which has a different scale, method and purpose.
- They never feed `severity`, `corpus`, `tier`, `quality_tier`, `confidence`, `attack_vector`,
  tags or any taxonomy code.
- Only entries with an AIID id can have them, so they cannot rank the whole dataset.
- Upstream re-rates incidents. Each record is a copy as of its `retrieved` date.

**Shape.** An array with one record per AIID id. An entry that covers several AIID incidents has
several records, never merged or averaged. Records are in ascending `aiid_id` order. An AIID id
without a record has no imported ratings.

| Key | Type | Notes |
|---|---|---|
| `aiid_id` | integer | The incident rated: 23 means the `AIID-23` element of `source_ids`. The entry's top-level `aiid_id` holds only one id, so the two can differ. |
| `upstream_set` | enum | `incidents-arcola` (current pilot set, 13 categories, documented scale 1 to 5) or `incidents` (older set, 10 categories, scale 0 to 5). The two can rate the same incident differently. |
| `retrieved` | date | UTC date the ratings were fetched. |
| `model` | string | Upstream `model`. |
| `prompt_version` | string or null | Upstream `promptVersion`; null when upstream gives none. |
| `classified_at` | string | Upstream `classifiedAt`, a UTC timestamp. |
| `confidence` | string | Upstream `confidence`, e.g. `High`. Unrelated to the entry's own `confidence`. |
| `highest_severity_score` | integer 0-5 | Upstream `highestSeverityScore`, its highest direct rating in any one category. Copied, not computed here. Categories measure different harms, so use it for sorting, not as an overall severity. |
| `ratings` | object | The 13 ratings below. All 13 keys are always present and at least one is rated. |

**Rating values.** 1 Negligible, 2 Minor, 3 Substantial, 4 Severe, 5 Catastrophic.

| Value | Meaning |
|---|---|
| `0` | Upstream returned a literal 0. In the older set that means no harm; the pilot set documents no meaning for it. |
| `null` | **Not rated**: upstream returned null or left the category out. |

**Categories.** `physical_harm`, `psychological_harm`, `infrastructure_damage`, `property_damage`,
`financial_loss`, `environmental_damage`, `toxic_or_malicious_content`, `differential_treatment`,
`human_and_civil_rights`, `democratic_norms`, `epistemic_harm`, `privacy`,
`child_sexual_exploitation_and_abuse`.

**Verify.** `python scripts/validate.py` checks the shape, the record order, and that every
`aiid_id` is in `source_ids`. `python -m pytest tests/test_harm_severity.py` shows each rule
rejecting a bad record.

## MIT risk domains (`mit_risk_domains`)

The MIT AI Risk Repository sorts AI risks into seven domains. The AI Incident Database (AIID)
publishes a domain for its incidents, and this field copies it (user ruling D222).

**Limits.**
- An automated classifier assigned the labels upstream. **This project has not checked them.**
- Only entries whose AIID incident has a label carry the field. No domain is guessed for other
  entries, so **absence means no label was given**, not that no domain fits.
- The field never feeds `severity`, `corpus`, `tier`, `quality_tier`, `confidence`, `attack_vector`,
  tags or any taxonomy code. `corpus` does use an older, frozen copy of the same AIID labels
  (`ingest/pins/aiid_mit_domain.json`), so agreement between the two is not independent evidence.
- AIID re-runs its classifier, so a label can change in a weekly refresh. While the tags stay, that moves
  `updated`, because the tag changes too. The field on its own does not move it.

**Shape.** An array with one record per labelled AIID id, in ascending order. An entry that covers
several AIID incidents has several records, and their domains can differ.

| Key | Type | Notes |
|---|---|---|
| `aiid_id` | integer | The incident labelled: 23 means the `AIID-23` element of `source_ids`. |
| `domain` | enum | MIT's domain number and name, from the list below. |

| Domain |
|---|
| `1. Discrimination and Toxicity` |
| `2. Privacy & Security` |
| `3. Misinformation` |
| `4. Malicious Actors & Misuse` |
| `5. Human-Computer Interaction` |
| `6. Socioeconomic & Environmental Harms` |
| `7. AI system safety, failures, and limitations` |

The names are spelled as in AIID's own data (`Risk Domain` in the snapshot of 2026-09-28, checked on 2026-12-25).

**Where it appears.** The full JSON and the Hugging Face export. The `mit-risk-domain:*` tags hold
the same labels without the AIID id. They stay for one more release; use the field instead.

**Verify.** `python scripts/validate.py` checks that every entry has exactly the labels in the
committed AIID snapshot. `python -m pytest tests/test_mit_risk_domains.py` shows it rejecting a
missing, extra and wrong domain.

## Reported impact (`cia`, `compliance`, `losses`)

Three optional fields for what a source reports about the effect of one incident (user ruling
D215). **If a field, key or value is absent, it is not recorded. It does not mean there was no
impact, no loss or no regulator involved**, so do not count absences as zeros. The one exception is
`potential`: a property missing from that list means the CVSS vector gives it no impact.

`observed`, `compliance` and `losses` are recorded only when a source says so. They are never
inferred from the attack type. The free-text `impact` field is separate and unchanged.

**`cia`**: `confidentiality`, `integrity` and `availability`, under two keys that must not be combined.

| Key | Type | Meaning |
|---|---|---|
| `observed` | object[] | What a source says was affected in this incident. One record per `property`, with its `source`. |
| `potential` | string[] | What the flaw **could** affect, derived from the entry's `cvss_vector`. **Not evidence that anything was affected.** On every entry that has a vector, and on no other. An empty list means the vector says none. |

`potential` lists a property when the vector's base impact on it is above None. CVSS 3.0 and 3.1 give
one value per property (`C`, `I`, `A`). CVSS 4.0 gives two, and either one counts: the vulnerable system
(`VC`, `VI`, `VA`) or a subsequent system, meaning one behind it (`SC`, `SI`, `SA`). Temporal, threat and
environmental metrics are ignored. A vector that cannot be parsed stops the build.

**`compliance`**: one record per regime and status. When the source names no law, the record names the
authority that was notified or is acting. This project never fills in the law itself (user ruling D221).

| Key | Type | Notes |
|---|---|---|
| `regime` | string | The law or regime as commonly named, e.g. `GDPR`. When the source names no law, the authority, with what it covers in plain words, e.g. `Finland personal data breach reporting (Data Protection Ombudsman)`. Free text, so one regime can appear under two spellings across entries. |
| `status` | enum | `cited` (the source names the regime without reporting an investigation or penalty), `investigation` (an authority opened an investigation or proceeding) or `penalty` (a fine, sanction or order). |
| `source` | URL | See below. |

**`losses`**: one record per loss type. A record says that a source reported the event the loss type
covers, not that this project measured a financial loss. Business interruption, supplier business
interruption and breach response costs apply to any system, not only AI (user ruling D220).

| Key | Type | Notes |
|---|---|---|
| `type` | enum | One of the 12 names below. |
| `status` | enum | `reported` (the source states the event as fact) or `alleged` (a claim that is not established, such as a pending lawsuit). |
| `cost_stated` | boolean | `true` when the source mentions lost revenue, extra cost, a refund, a charge or another amount or expense tied to that loss, including a charge the company gave up, such as a waived late fee. `false` when it reports the event without a cost, which does not mean there was none. **Do not read a record with `false` as a proven financial loss.** |
| `summary` | string | One line, 10 to 240 characters, in this project's own words. |
| `source` | URL | See below. |

| Loss type | What it covers |
|---|---|
| Privacy liability | Claims and settlements from people whose personal data was exposed or misused |
| Regulatory fines and penalties | Enforcement action and the cost of responding to it, for example under GDPR, Swiss revDSG, HIPAA, CCPA or the EU AI Act |
| Breach response costs | Work to respond to a breach, and what it costs: investigation and forensics, notification, legal advice, credit monitoring, credential rotation |
| Business interruption | Services down or degraded, and the revenue lost and extra cost that follow |
| Supplier business interruption | The same when the outage or compromise is at a supplier, such as a model provider, plugin or data supplier |
| Data and model restoration | Recovering or rebuilding data, indexes and embeddings; retraining or re-validating models |
| Intellectual property loss | Trade secrets, proprietary data or models disclosed or copied, and the competitive advantage lost |
| Third-party liability | Claims from customers or partners harmed by wrong outputs, wrong actions or a failure to deliver |
| Content and media liability | Claims over what the system produced or was trained on: defamation, copyright or licence breaches |
| Contractual penalties | Service credits, breach-of-contract damages, payment card assessments |
| Fraud and extortion | Financial theft, account takeover, ransom or blackmail demands |
| Reputational harm | Lost customers, lost deals and the cost of rebuilding trust after a public incident |

**`source`** is exactly the `url` of one of the entry's `references`, so the title and type of the
source are there.

**Where they appear.** The full JSON and the Hugging Face export. Not in `incidents.min.json`, the
site's CSV download, STIX, TAXII or MISP. A change to `observed`, `compliance` or `losses` moves the
entry's `updated` date; a change to `potential` alone does not.

**Verify.** `python scripts/validate.py` checks the shape, that nothing is repeated within an entry,
and that every `source` is one of its references. `python -m pytest tests/test_impact_fields.py`
shows each rule rejecting a bad record.

## Impact evidence (`impact_evidence`)

Every entry says what kind of evidence it has about impact (user ruling D219). Levels are listed
strongest first and are never merged.

| Level | Means | Where the evidence is |
|---|---|---|
| `sourced` | A source says or alleges what happened | `cia.observed`, `compliance`, `losses` |
| `rated` | A third party's language model rated the harm in this incident | `harm_severity` |
| `technical` | A CVSS vector says what the flaw could affect, not what happened | `cia.potential` |
| `not-assessed` | None of these. Always alone | none |

**How to read it.**
- **Only `sourced` may be described as what happened**, and only as what the source says.
- A level says that evidence exists, not that there was an impact. A rating can be negligible, and a vector
  can say none.
- `not-assessed` does not mean there was no impact.
- Do not add levels together in one count. An entry can hold more than one level.
- The field never feeds `severity`, `corpus`, `tier`, `quality_tier`, `confidence`, `attack_vector`,
  tags or any taxonomy code, and it does not move `updated`.

**Entries that do not stand.** Retracted and unverified entries follow the same rule, because the level
describes the evidence on the record, not whether the record stands; `status` says that. Count levels on
standing entries only. Retained entries are recomputed too, from the values they were published with.

**Where it appears.** The full JSON and the Hugging Face export (which leaves out retracted and
unverified entries). Not in `incidents.min.json`, the site, STIX, TAXII or MISP.

**Verify.** `python scripts/validate.py` recomputes the levels and `cia.potential` for every entry.
`python -m pytest tests/test_impact_levels.py` shows it rejecting wrong values on published entries.

## Reproducing the landmark count

README tells readers to cite the **landmark** count rather than the full
corpus when they mean "headline incidents." A figure a consumer is told to
cite must be selectable from the artifact they actually hold, so `tier` is
carried by every variant this project distributes:

| Variant | Where `tier` appears |
|---|---|
| `data/incidents.json` | `tier` |
| `data/incidents.min.json` (+ the site and PyPI copies of it) | `tier` |
| `docs/data/incidents.core.json` (site initial payload) | `tier` |
| Hugging Face `incidents.parquet` and `incidents.jsonl` | `tier` |
| `data/incidents.stix.json` / TAXII mirror | `x_tier` |
| MISP feed | `genai-incidents:tier="…"` tag |
| `data/stats.json` | `landmark_count` (the published total) |
| Site CSV export (`docs/app.js`) | **not yet** — see the carry-in note below |

Counting `tier == "landmark"` in any of those must give the same number as
`data/stats.json`'s `landmark_count`. `tests/test_landmark_distribution.py`
is the gate: it fails if a variant drops the field, and it fails if a new
distribution producer appears without declaring what it does with `tier`.

**Do not substitute `quality_tier`.** It is a vetting axis, not a notability
axis, and it selects a different — much larger — set. Most landmark rows are
landmark because they carry an `aiid_id`, which says nothing about
`quality_tier`.

**Carry-in status.** The mechanism above shipped in WS6-T9. It was held
behind the `data/` freeze; the freeze lifted with the WS4-T21/D28 47-split
remediation (2026-09-18), which was also the first rebuild after WS6-T9
landed — so the *committed* slim artifacts carry `tier` now: `data/incidents.min.json`
(and the site and PyPI copies of it), the Hugging Face export, the STIX
bundle (as `x_tier`) and the MISP feed all carry it as of that rebuild. The
landmark count is reproducible from any of them, not `data/incidents.json`
alone. The site's **CSV export** is the one remaining gap — it needs one
further change (a `tier` row in `docs/app.js`'s `CSV_COLUMNS`), deliberately
sequenced after the rebuild so it did not ship a blank column in the
meantime; `tests/test_landmark_distribution.py` holds that one variant as
strict-xfail until the change lands, so the day it starts carrying the field
is the day the test demands its marker be removed. Every other variant's
former strict-xfail marker was already removed when the freeze lifted, and
the gate confirmed each fired correctly before its own deletion. See
[`docs/specs/WS6-T9-landmark-distribution-2026-09-18.md`](specs/WS6-T9-landmark-distribution-2026-09-18.md).

## ID deprecation records

`data/id_deprecations.json` is `{"deprecations": [record, ...]}`, **append-only**:
a record is never edited or removed, and file order is decision order. Shape:
[`schema/id_deprecations.schema.json`](../schema/id_deprecations.schema.json),
enforced by `scripts/validate.py` together with the cross-record rules below.

| Field | Type | Meaning |
|---|---|---|
| `from` **R** | string | The retired id. May appear in more than one record. |
| `into` **R** | null \| string \| string[] | `null`: no successor (terminal). A string: one successor, which may itself be retired (follow the chain). An array: every successor of a split. |
| `reason` **R** | enum | `merged`, `transitive-merge`, `out-of-scope`, `orphaned-ingest-source-retired`, `split`, `resplit`; since v2.13.0 also `successor-identified` (one successor identified for a previously fanned-out id), `release-scoped` (only with `valid_for_releases`), `release-dependent` (the unscoped record of an id whose meaning depended on the release), `unrecorded-drop-v2.1.0` (published in v2.0.0, dropped in v2.1.0 before tombstones existed; `into` must be `null`). |
| `date` **R** | `YYYY-MM-DD` | When the record was decided (appended), not the incident date. |
| `retired_source_ids` | string[] | Source keys the retired row held, persisted at retirement (WS4-T15); feeds the coverage check. |
| `retired_cve_ids` | string[] | CVE ids the retired row held, same provenance. |
| `valid_for_releases` | string[] (`vX.Y.Z`) | **Release-scoped record (v2.13.0, D49).** `into` (a single id) is this id's successor only for a citation taken from one of these releases. Only ever on appended records. |

**Which record answers.** For a given `from`, the **last record without
`valid_for_releases`** is authoritative. Cross-record rules (`validate.py`):
every `into` chain reaches a live entry or an `into: null` record; an id that
has release-scoped records has an **unscoped record after them** (so a reader
applying "last record wins" to every record still gets the release-independent
answer); one id's release-scoped records cover disjoint releases.

Verify:

```bash
python scripts/validate.py   # shape + cross-record rules; "integrity: ... all deprecations resolve."
python -m pytest -q tests/test_resolve_id_status.py
```

## Version labels (D132)

- `version` (top-level of `data/incidents.json` and the slim `incidents.min.json`): the plain **release-line** version (e.g. `2.13.0`). It does not change between cuts, so it is not a data-state marker.
- `version_label` (slim `incidents.min.json` and the site's `incidents.core.json`): the **data state**. Equal to `version` only when `incidents` are exactly the last release's rows; otherwise `<release>+main` (e.g. `2.13.0+main`). The site header prints it beside the counts.
- `data/stats.json` `version`: the same label. `data/stats.json` `last_release`: the last release's own `version`, `released` date, `tag`, `rows_sha256` (digest of its `incidents` rows) and counts (`incident_count`, `retracted_count`, `unverified_count`, `disputed_count`, `landmark_count`).
- `data/last_release.json`: the committed source of `last_release`, written at each cut by `scripts/mark_release.py`. Rule, cut order and limits: [`VERSIONING.md`](VERSIONING.md#the-main-label-d132).

## Access
- **Python:** `pip install genai-incidents` → `load_incidents()` (in every PyPI release up to and including v2.13.0 it takes no argument and returns every row; from v2.14.0 it is `load_incidents(include_retracted=False)` and by default returns only rows that stand: it drops `status: retracted` and `status: unverified`, keeps `disputed`, so its length equals `incident_count`; `include_retracted=True` returns every row), `query(...)` (in every release up to and including v2.14.0 it returns every row, including `retracted` and `unverified`; after v2.14.0 it takes `include_retracted=False` and by default returns only rows that stand, like `load_incidents()`, so `len(list(query()))` equals `incident_count`; `include_retracted=True` restores every row), `by_id()` and `by_cve()` (every row; `by_id` ignores case and surrounding whitespace; accessors return copies), `resolve_id()`, `resolve_id_group()` (all live successors of a retired id, a list; `load_deprecations()` values are `str | list[str]`), `resolve_id_status(id, release=None)` (a typed `IdStatus`: `live`, `retracted`, `unverified`, `successor`, `group`, `release-dependent`, `pre-tombstone`, `withdrawn` or `unknown`; v2.13.0, with `retracted`/`unverified` and `standing`/`row_status` added after v2.14.0).
- **Hugging Face:** `load_dataset("emmanuelgjr/genai-incidents")` reads `incidents.parquet` (explicit schema, so dates are never inferred as timestamps); `incidents.jsonl` carries the same rows for line-oriented tools and should not be passed to `load_dataset("json", ...)`.
- **STIX 2.1:** `…github.io/genai_incidents/data/incidents.stix.json`. The OWASP LLM `external_references` `source_name` is edition-qualified and currently `owasp-llm-top10-2026` (it was `owasp-llm-top10-2025` until 2026-10-01 13:43 UTC, the Pages deploy of `7dc80602`); the edition is derived from the crosswalk `mappings/owasp_llm_2025_to_2026.json` (`to_version`).
- **STIX properties added in v2.13.0:** `x_source_freshness` `{status, as_of, sources, review_by}` appears only on incident SDOs whose row carries a `source_freshness` marker (never null, never in `labels`). `modified` is now derived from the entry's `updated` date plus the exporter version (millisecond field), so it moves when the entry's content fields change (`updated`) or the exporter version is bumped. A change to an exported field outside the content set (`source_freshness` only; D81 moved `tier`, `quality_tier`, `corpus` and `content_license` into it) does not move `updated`, so it reaches `modified` only through an `EXPORTER_VERSION` bump; rule and what bumps what: [`VERSIONING.md`](VERSIONING.md#what-bumps-what-in-the-exports-v2130-item-8).
- **STIX/TAXII properties added in v2.15.0 (EXPORTER_VERSION 2):** `x_status` (`"disputed"`) on disputed rows, absent on every other row; per-technique ATLAS URLs (`https://atlas.mitre.org/techniques/<technique id>`; before this every attack-pattern pointed at `.../techniques/AML`); empty lists and nulls are omitted, so `x_cve_ids`, `x_owasp_llm`, `labels` and the like are absent rather than `[]` on rows that have none; reference URLs are percent-encoded and an unusable URL is dropped; a `cve` reference carries `external_id`. **`revoked: true` tombstones:** an object a previous release published and a later release dropped is re-published with the same `id`, the original `created`, a later `modified`, `revoked: true` and `x_withdrawn_in` / `x_withdrawn_reason`, and stays in the TAXII manifest (v2.14.0's 12 `unverified` incident objects, their relationships and 4 attack-patterns; ledger `data/feed_withdrawals.json`, derived by `scripts/feed_withdrawals.py`).
- **Withdrawal ledger `data/feed_withdrawals.json`:** `{"schema": 1, "withdrawals": [{"version", "date", "reason", "objects": [...]}]}`; each object entry holds the last published `id`, `type`, `created`, `modified` and the properties a tombstone needs. Append-only: a test compares it with the baseline commit (`GENAI_LEDGER_BASELINE`, set per event in `validate.yml`: the PR base, the pre-push commit on a push, `origin/main` on a dispatch; `origin/main` when run locally without it, and skipped while that commit has no ledger); the build only reads it, never needs git tags. It is written by the cut-time tool `make feed-withdrawals PREV_TAG=<previous tag> VERSION=<cut> DATE=<cut date> REASON=...` (`scripts/feed_withdrawals.py`), which diffs the previous release's bundle against the current one and fails if the tag is missing.
- **MISP `status` tag (EXPORTER_VERSION 2):** attributes of a `disputed` row carry `genai-incidents:status="disputed"`.
- **MISP:** attributes of a marked row carry `genai-incidents:source-freshness`, `genai-incidents:source-as-of` and `genai-incidents:source-review-by` machinetags; each event's `timestamp` is the newest `updated` among its incidents (per incident falling back to `added`) plus `EXPORTER_VERSION` plus `(taxonomy revision - 1)` seconds, so a subscribed MISP re-pulls an event when an incident's content fields change, when `EXPORTER_VERSION` is bumped, or when the pinned taxonomy versions change.
- **Taxonomy versions (`taxonomy_versions`):** the pinned edition of each of these external taxonomies (`atlas`, `capec`, `maestro`, `nist_ai_rmf`, `owasp_asi`, `owasp_dsgai`, `owasp_llm`, `veris`; `null` where a taxonomy carries no pinned release), derived from `mappings/*.json` by `scripts/taxonomy_versions.py`. It is published in `data/stats.json` (`taxonomy_versions`), in `build_manifest.json`, in `genai_incidents.taxonomy_versions()`, on the STIX `identity` object as `x_taxonomy_versions` (a taxonomy with no pinned version is omitted there, because STIX 2.1 forbids `null`), and on every MISP event as one `genai-incidents:taxonomy-<name>="<version>"` machinetag per non-null taxonomy (underscores become hyphens, e.g. `genai-incidents:taxonomy-owasp-llm`). Code lists such as `LLM03` or `AML.T0058` are only meaningful against these pins. `owasp_dsgai` (the companion OWASP GenAI Data Security Risks and Mitigations code set, `mappings/owasp_dsgai_2026.json` `version`) was added after v2.13.0 under user ruling D133: it is required in `schema/build_manifest.schema.json`, so a manifest stamped before it (v2.13.0) lacks it and fails the current schema, as it already does for `unverified_count` (see `docs/VERSIONING.md`). `maestro` (the `maestro_layers` field; `mappings/maestro_layers.json` `version`, `"1.0"`) and `nist_ai_rmf` (the `nist_ai_rmf` field; `mappings/nist_ai_rmf.json` `version`, `"1.0"`) were added after it under user ruling D146-2, with the same rule: both are required in the manifest schema, so every manifest stamped before D146-2 (including v2.13.0's) lacks them and fails the current schema. The NIST value is a short machine version; the descriptive edition ("AI 100-1, January 2023") is that file's `edition` field and is not published in `taxonomy_versions`. MISP tags: `genai-incidents:taxonomy-maestro="1.0"`, `genai-incidents:taxonomy-nist-ai-rmf="1.0"`.
- **Integrity and provenance (v2.13.0):** every served tree (`data/` incl. the STIX bundle, `taxii2/`, `misp/`) carries a `SHA256SUMS` (`sha256sum -c`) and a `build_manifest.json`; the same manifest ships in the GitHub Release assets, the Hugging Face dataset and the PyPI package (`genai_incidents.build_manifest()`). Fields: `commit`, `built_at` (the committer date of `commit`, not the wall clock), `built_at_basis`, `dirty`, `version`, `incident_count`, `retracted_count`, `unverified_count` (D130; absent from manifests stamped before it was added), `disputed_count`, `landmark_count`, `taxonomy_versions`; counts and taxonomy versions are copied from `data/stats.json`. `disputed_count` is a **subset** of `incident_count` (disputed entries stay counted); `retracted_count` and `unverified_count` are outside it (`incident_count + retracted_count + unverified_count` = entries in `data/incidents.json`); never add `disputed_count` to anything.
- **CSV / min JSON / per-year markdown:** see the [site](https://emmanuelgjr.github.io/genai_incidents/) and [`docs/`](.).
