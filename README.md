<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/emmanuelgjr/genai_incidents/main/docs/assets/readme/banner-dark.svg">
  <img src="https://raw.githubusercontent.com/emmanuelgjr/genai_incidents/main/docs/assets/readme/banner-light.svg" alt="GenAI & Agentic AI Security Incidents" width="100%">
</picture>

**One queryable index of AI security incidents, vulnerabilities, and red-team findings,<br>normalized onto the OWASP Top 10 for LLM Applications, the OWASP Top 10 for Agentic Applications, NIST AI RMF, and MITRE ATLAS.**

[![Incidents](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Femmanuelgjr%2Fgenai_incidents%2Fmain%2Fdata%2Fstats.json&query=%24.incident_count&label=incidents&color=0b6b6b&logo=databricks&logoColor=white)](https://emmanuelgjr.github.io/genai_incidents/)
[![Validate dataset](https://github.com/emmanuelgjr/genai_incidents/actions/workflows/validate.yml/badge.svg)](https://github.com/emmanuelgjr/genai_incidents/actions/workflows/validate.yml)
[![PyPI version](https://img.shields.io/pypi/v/genai-incidents?logo=pypi&logoColor=white&label=pypi)](https://pypi.org/project/genai-incidents/)
[![Python versions](https://img.shields.io/pypi/pyversions/genai-incidents?logo=python&logoColor=white)](https://pypi.org/project/genai-incidents/)
[![Hugging Face dataset](https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-dataset-yellow)](https://huggingface.co/datasets/emmanuelgjr/genai-incidents)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.20248675.svg)](https://doi.org/10.5281/zenodo.20248675)
[![License: Apache-2.0 (code)](https://img.shields.io/badge/code-Apache--2.0-blue.svg)](https://github.com/emmanuelgjr/genai_incidents/blob/main/LICENSE)
[![License: CC-BY-SA-4.0 (data)](https://img.shields.io/badge/data-CC--BY--SA--4.0-lightgrey.svg)](https://github.com/emmanuelgjr/genai_incidents/blob/main/LICENSE-DATA)

[**🔎 Browse the site**](https://emmanuelgjr.github.io/genai_incidents/) · [**⚡ Quick start**](#-quick-start) · [**📚 Docs**](#-documentation--policies) · [**📝 Cite**](#how-to-cite) · [**🤝 Contribute**](#-contributing)

<a href="https://emmanuelgjr.github.io/genai_incidents/#flow"><img src="https://raw.githubusercontent.com/emmanuelgjr/genai_incidents/main/docs/assets/tour/flow.gif" alt="Recording of the website's flow chart: entries flow from their source, through the type of attack, to a severity. Selecting the AI Incident Database and then Critical narrows the chart to those entries." width="800"></a>

<sub>The <a href="https://emmanuelgjr.github.io/genai_incidents/">website</a> on 23 December 2026: where cases come from, what kind of attack they are, and how severe. Most labels are set by automatic rules.</sub>

</div>

---

**genai_incidents** is a consolidated, machine-readable index of publicly disclosed security incidents, vulnerabilities, and red-team findings involving generative-AI and agentic-AI systems. It pulls together AIID, OECD AIM, AIAAIC, MITRE ATLAS, the hackingincidents.ai ledger, the swarmproof/agent-postmortems records, NVD/GHSA/OSV, and researcher and vendor write-ups and maps them onto the same security taxonomies, so you can query and pivot across sources that don't share a schema.

| If you are… | …use it to |
|---|---|
| 🧯 **AppSec / threat-intel** | triage AI-related CVEs and vendor advisories, and pull the corpus into OpenCTI or MISP |
| 🎯 **A red-teamer** | scope attack classes against the OWASP Top 10 for LLM Applications, the OWASP Top 10 for Agentic Applications and MITRE ATLAS |
| 🔬 **A researcher** | track incident trends with IDs that are never reissued once retired and resolve after a merge, a DOI, and a published evidence trail |

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/emmanuelgjr/genai_incidents/main/docs/assets/readme/how-it-works-dark.svg">
  <img src="https://raw.githubusercontent.com/emmanuelgjr/genai_incidents/main/docs/assets/readme/how-it-works-light.svg" alt="How it works: public sources are collected, normalized onto one schema, deduplicated, mapped to OWASP, NIST and MITRE ATLAS, validated, and shipped as a website, JSON, PyPI, Hugging Face, STIX/TAXII and MISP" width="100%">
</picture>
</p>

> ⚠️ **Important — read this before citing a number.** genai_incidents is **not** a complete census of every AI incident. Most taxonomy and severity labels are assigned by deterministic heuristics, not human review. A count like "N incidents tagged LLM01" is a labeling artifact of what the heuristics matched across whichever sources happened to be aggregated — it is not a measured rate of how often that failure mode occurs in the real world. This is the datasheet's own warning, not a paraphrase of it: see [Limitations & biases](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/DATASHEET.md#limitations--biases) for the full statement and known gaps.

---

## 📊 At a glance

<table>
<tr>
<td align="center"><b><!-- stats:incident_count -->16,132<!-- /stats:incident_count --></b><br><sub>incidents<br>of which <!-- stats:disputed_count -->22<!-- /stats:disputed_count --> CVE-disputed, still counted</sub></td>
<td align="center"><b><!-- stats:landmark_count -->2,145<!-- /stats:landmark_count --></b><br><sub><code>tier: landmark</code></sub></td>
<td align="center"><b><!-- stats:year_min -->1983<!-- /stats:year_min -->–<!-- stats:year_max -->2026<!-- /stats:year_max --></b><br><sub>coverage</sub></td>
<td align="center"><b>6</b><br><sub>taxonomies (4 core)</sub></td>
<td align="center"><b>v<!-- stats:version -->2.15.0+main<!-- /stats:version --></b><br><sub>built <!-- stats:generated -->2026-12-26<!-- /stats:generated --></sub></td>
</tr>
</table>

The landmark tier is the headline-citation set: rows that are hand-curated, catalogued in the AI Incident Database, AI-harm cases, or attack cases each checked against original reporting. Every other row is the feed, mainly the CVE/GHSA/OSV advisory stream plus OECD-sourced rows. It is a derived field and is not the same axis as `quality_tier` (see `docs/DATA_DICTIONARY.md`'s `tier` field for the exact definition). Cite the landmark count, not the full corpus, when you mean "headline incidents."

<details>
<summary><b>How rows are counted, and what <code>load_incidents()</code> returns</b></summary>

**Counts and statuses:** the headline count (<!-- stats:incident_count -->16,132<!-- /stats:incident_count -->) is the incidents that stand. Retracted and unverified rows are kept, not deleted: <!-- stats:retracted_count -->29<!-- /stats:retracted_count --> are `status: retracted` (their CVEs were rejected) and <!-- stats:unverified_count -->12<!-- /stats:unverified_count --> are `status: unverified` (no confirmed source), both outside that count, so `incident_count + retracted_count + unverified_count` equals the number of rows in `data/incidents.json` and the slim `incidents.min.json`. `disputed` rows are counted.

**Python behaviour change (in v2.14.0; in v2.13.0 and earlier `load_incidents()` takes no argument and returns every row):** `load_incidents()` returns only rows that stand (it drops `retracted` and `unverified`, so its length equals `incident_count`); pass `include_retracted=True` for every row. In v2.14.0 `query()`, `by_id()` and `by_cve()` search every row; from v2.15.0 `query()` takes `include_retracted=False` and by default also drops `retracted` and `unverified` (`include_retracted=True` restores every row), while `by_id()` and `by_cve()` still search every row.

</details>

<p align="center">
  <img src="https://raw.githubusercontent.com/emmanuelgjr/genai_incidents/main/docs/charts/year_bar.svg" alt="Entries per year" width="760">
</p>
<p align="center">
  <img src="https://raw.githubusercontent.com/emmanuelgjr/genai_incidents/main/docs/charts/owasp_llm.svg" alt="Entries by OWASP LLM Top 10 (2026) code" width="49%">
  <img src="https://raw.githubusercontent.com/emmanuelgjr/genai_incidents/main/docs/charts/severity_stack.svg" alt="Severity composition, last 12 years" width="49%">
</p>
<p align="center"><sub>Charts are regenerated on every build. They show what the aggregated sources contain and what the heuristics matched — <b>not</b> real-world rates (see the note above).</sub></p>

### 👀 Explore it

<p align="center">
  <a href="https://emmanuelgjr.github.io/genai_incidents/#q=EchoLeak"><img src="https://raw.githubusercontent.com/emmanuelgjr/genai_incidents/main/docs/assets/tour/find.gif" alt="Recording of the website: typing EchoLeak in the search box, opening the entry, and reading its severity, its labels and how each was set, down to the link to the source" width="800"></a>
</p>

- **Search** by product, vendor, CVE or keyword, and **share** any entry or filtered view by its link.
- **Follow the flow** from source to attack type to severity, and select a block to filter the table.
- **See how each label was set:** given by the source, set by a person, or set by a rule.
- **Take it with you:** export the rows you filtered as CSV, or follow new landmark cases in the [Atom feed](https://emmanuelgjr.github.io/genai_incidents/feed.xml).

---

## ⚡ Quick start

**Python**

```bash
pip install genai-incidents
```

```python
from genai_incidents import query, by_cve, resolve_id

for inc in query(severity="Critical", attack_vector="prompt-injection", year=2026):
    print(inc["id"], "-", inc["title"])

print(by_cve("CVE-2026-21520"))   # all incidents that list this CVE
print(resolve_id("INC-00139"))    # follow merge history to the current canonical INC
```

**Hugging Face**

```python
from datasets import load_dataset
ds = load_dataset("emmanuelgjr/genai-incidents")
```

**Raw JSON**

```bash
curl -sL https://raw.githubusercontent.com/emmanuelgjr/genai_incidents/main/data/incidents.json -o incidents.json
```

### Every way to get it

| Channel | Where | Freshness |
|---|---|---|
| 🔎 **Website** | <https://emmanuelgjr.github.io/genai_incidents/> — filterable, searchable, deep-linkable | rebuilt when a push to `main` touches the corpus or an exporter |
| 📄 **Raw JSON** | [`data/incidents.json`](https://github.com/emmanuelgjr/genai_incidents/blob/main/data/incidents.json) (full) · [`data/incidents.min.json`](https://github.com/emmanuelgjr/genai_incidents/blob/main/data/incidents.min.json) (slim) · [`schema/incident.schema.json`](https://github.com/emmanuelgjr/genai_incidents/blob/main/schema/incident.schema.json) | **always current** — the authoritative copy |
| 🛰️ **STIX 2.1** | <https://emmanuelgjr.github.io/genai_incidents/data/incidents.stix.json> — `x-genai-incident` SDOs linked to MITRE ATLAS `attack-pattern`s and CVE `vulnerability`s | rebuilt when a push to `main` touches the corpus or an exporter |
| 📡 **TAXII 2.1 (static)** | <https://emmanuelgjr.github.io/genai_incidents/taxii2/discovery.json> — a read-only static mirror of the STIX collection ([usage + caveats](https://emmanuelgjr.github.io/genai_incidents/taxii2/README.md)) | rebuilt when a push to `main` touches the corpus or an exporter |
| 🛡️ **MISP feed** | <https://emmanuelgjr.github.io/genai_incidents/misp/> (Format: *MISP Feed*) — year-events with `genai-incidents:*` / `mitre-atlas:*` / VERIS 1.4.1 `veris:*` tags | rebuilt when a push to `main` touches the corpus or an exporter |
| 📦 **PyPI** | `pip install genai-incidents` | snapshot per release |
| 🤗 **Hugging Face** | [`emmanuelgjr/genai-incidents`](https://huggingface.co/datasets/emmanuelgjr/genai-incidents) | snapshot per release |
| 🪪 **DOI** | [`10.5281/zenodo.20248675`](https://doi.org/10.5281/zenodo.20248675) (concept DOI — always the latest release; see [How to cite](#how-to-cite)) | per release |

<p align="center">
  <img src="https://raw.githubusercontent.com/emmanuelgjr/genai_incidents/main/docs/assets/readme/stix-excerpt.png" alt="An excerpt of the STIX 2.1 bundle: the x-genai-incident object for INC-00924 (EchoLeak) with its JSON fields, and a graph linking it by 'uses' relationships to four MITRE ATLAS attack-patterns and by 'exploits' to CVE-2025-32711" width="100%">
</p>
<p align="center"><sub>A real excerpt from the published STIX 2.1 bundle (INC-00924, captured 2026-09-30; elided fields shown as <code>…</code>). Each incident is an <code>x-genai-incident</code> SDO linked to MITRE ATLAS <code>attack-pattern</code>s and CVE <code>vulnerability</code> objects.</sub></p>

<details>
<summary><b>Staleness details per channel</b> — know which build you're getting before you rely on freshness</summary>

Every distribution channel ships from the same corpus, but not necessarily the same **build** of it.

**PyPI.** The package bundles a snapshot of the slim dataset (`incidents.min.json` + `id_deprecations.json`) taken at that release's build time and publishes on a tagged GitHub release (or a maintainer-triggered manual run) — `pip install` gives you the corpus as of the version you installed, not a live feed. The package's own release version and the dataset's content-vintage are not yet decoupled (that split — `data_version` distinct from code `__version__`, with a `fetch_latest()` to pull current data on demand — is planned but not shipped); today they're the same string. If you need current data, don't assume a `pip install` a week ago is still current — re-pull, or use one of the other channels.

**Hugging Face.** Published by `make huggingface` on each GitHub release (or manually via `workflow_dispatch`) — refreshed on releases, not continuously. Same vintage characteristics as the PyPI package.

**STIX / TAXII / MISP.** All rebuilt automatically by the Pages deploy workflow on every push to `main` that touches the corpus or an exporter script — the closest thing to "live" this project offers, though it is a rebuild-on-push, not a continuous feed. Build any of them locally with `make stix` / `make taxii` / `make misp`. In the STIX and TAXII objects, the OWASP LLM `external_references` `source_name` is edition-qualified (`owasp-llm-top10-<edition>`, read it from `taxonomy_versions`, do not hardcode it); see [`docs/DATA_DICTIONARY.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/DATA_DICTIONARY.md).

**Raw JSON.** [`data/incidents.json`](https://github.com/emmanuelgjr/genai_incidents/blob/main/data/incidents.json) is the authoritative, always-current copy; the site and the STIX/TAXII/MISP exports all build from this file. [`data/id_deprecations.json`](https://github.com/emmanuelgjr/genai_incidents/blob/main/data/id_deprecations.json) resolves citations of merged-away IDs. If you need the current corpus rather than a point-in-time snapshot, pull from `data/incidents.json` on `main` (or the site/STIX/TAXII/MISP exports, which build from it), not from PyPI or Hugging Face.

</details>

---

## 🚨 Latest release

**<!-- stats:release_version -->2.15.0<!-- /stats:release_version --> — released <!-- stats:release_date -->2026-12-24<!-- /stats:release_date -->.** More honest labels, new entries, a new licence and a rebuilt website. As of the release: <!-- stats:release_incident_count -->16,110<!-- /stats:release_incident_count --> incidents that stand, <!-- stats:release_retracted_count -->29<!-- /stats:release_retracted_count --> retracted, <!-- stats:release_landmark_count -->2,123<!-- /stats:release_landmark_count --> landmark; the headline counts at the top of this page are the release's.

- **Taxonomy filters return far fewer entries.** Codes that had been set by default or by a faulty rule are gone, so many CVE entries now have none.
- **New licence:** CC BY-SA 4.0 for the data and Apache-2.0 for the code. Earlier releases keep their CC BY 4.0 and MIT terms.
- **Python:** `query()` now skips retracted and unverified entries by default, as `load_incidents()` does. Pass `include_retracted=True` for every row.
- **STIX and TAXII:** clients will re-import every object once. Objects withdrawn since v2.13.0 are now marked `revoked: true`.
- **STIX and TAXII:** empty properties are now left out instead of sent as `[]`, so allow for missing keys.
- **New field `label_method`** says how each label was assigned. It is in `data/incidents.json` and the Hugging Face dataset only.

Full notes: [`docs/releases/v2.15.0.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/releases/v2.15.0.md).

<details>
<summary><b>Earlier releases: v2.14.0, v2.13.0, v2.12.0, v2.11.0 and v2.10.0</b></summary>

**Previous release, v2.14.0 (2026-11-30):** 374 new rows (186 from a new source, the hackingincidents.ai ledger, the rest AIAAIC and AIID refreshes), a new `status: unverified` (12 rows, counted outside `incident_count`), and a licence-notice correction.

**Behaviour changes for consumers:** `load_incidents()` now returns only counted rows by default (it drops `retracted` and `unverified`; pass `include_retracted=True` for every row, while in v2.14.0 `query()`, `by_id()`, `by_cve()` and `resolve_*()` read every row); MITRE ATLAS moves from 2026.09 to 2026.10 (the number of rows whose `mitre_atlas` changes is given in the release notes); 163 AIID rows lose attack-vector and framework labels that a substring bug in `scripts/scrape_aiid.py` had assigned; 43 rows are demoted to `quality_tier: auto` and nine rows leave the landmark tier; STIX `identity` and MISP timestamps move (a client that dedupes on `id`+`modified` will re-import).

**Feed correction (added after release):** "none removed" is true of the dataset rows and was false of the STIX/TAXII feeds. v2.14.0 dropped the incident objects of the 12 `unverified` rows, the relationships that went with them and with changed ATLAS mappings, and 4 attack-patterns from the bundle without a `revoked` marker (counts in `CORRECTIONS.md`). They are re-published as `revoked: true` tombstones (same id, later `modified`) from the first release after v2.14.0; see [`CORRECTIONS.md`](CORRECTIONS.md).

**Licence notices (as of v2.14.0; the licences change after it, see Licensing below):** the dataset stayed CC BY 4.0, but `NOTICE-DATA`, `LICENSE-DATA` and the Apache-2.0 text now ship in every distributed copy, and the package licence expression is `MIT AND CC-BY-4.0`; the published 2.9.0 to 2.13.0 wheels and sdists and Zenodo record 23328791 carried `LICENSE-DATA` and `NOTICE-DATA` but not the Apache-2.0 text, and the Hugging Face dataset, the Release assets, Pages and the STIX, TAXII and MISP downloads never carried any of the three (see the D172 row in `CORRECTIONS.md`). See [`docs/releases/v2.14.0.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/releases/v2.14.0.md) for the full disclosure and the re-derivation recipe for every figure.

**Previous release, v2.13.0 (2026-10-13):** export integrity (`SHA256SUMS` covers the STIX bundle, TAXII collection and MISP feed; `build_manifest.json` on every channel; Release assets), MITRE ATLAS 2026.06 to 2026.09 (`AML.T0058` and `AML.T0019` replaced by `AML.T0115.*`; filters on the old ids must change), 22 entries resting only on upstream-disputed CVEs marked `status: disputed`, `load_deprecations()` changed for five keys (use `resolve_id()` or `resolve_id_status()`), and the ASI mapping renamed to "OWASP Top 10 for Agentic Applications" (2026 edition; at that release the mapping file was CC BY-SA 4.0 for the OWASP codes and names and the dataset was CC BY 4.0). No entry was added or removed in v2.13.0. See [`docs/releases/v2.13.0.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/releases/v2.13.0.md).

**Previous release, v2.12.0 (2026-10-04):** three new sources (AVID, cvelistV5 with the huntr CNA slice, arXiv cs.CR metadata; all `quality_tier: auto`, `tier: feed`, not human-reviewed) and a retraction mechanism: entries whose CVEs the CVE Program REJECTED are `status: retracted` (nothing deleted). **Breaking for some consumers:** `incident_count` counts only incidents that stand, and `retracted_count` is published beside it; at v2.12.0 `load_incidents()` and the slim JSON included the retracted rows (the slim JSON still carries every row, `retracted` and `unverified` included, so filter on `status`; from v2.14.0 (D134), `load_incidents()` drops `retracted` and `unverified` rows unless called with `include_retracted=True`). The STIX/TAXII OWASP LLM `source_name` became `owasp-llm-top10-2026` (re-import advised). See [`docs/releases/v2.12.0.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/releases/v2.12.0.md).

**Previous release, v2.11.0 (2026-10-01):** a 47-split remediation (board ruling D28) undid a query-string over-merge in `normalize_url()`, growing the corpus by 301 entries; four IDs were permanently retired (`INC-00311`, `INC-00554`, `INC-00754`, `INC-01897`) and a fifth, `INC-07738`, stops resolving to itself via an ordinary merge. Every retired ID still resolves through [`data/id_deprecations.json`](https://github.com/emmanuelgjr/genai_incidents/blob/main/data/id_deprecations.json) (nine pre-tombstone IDs are a known exception, [`docs/ID_POLICY.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/ID_POLICY.md) §1.4(a)). Twelve IDs change their `resolve_id()` answer — **if you cached old mappings, re-resolve them** — and `load_deprecations()` values are now `str | list[str]`, so upgrade the package and data together. See [`docs/releases/v2.11.0.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/releases/v2.11.0.md).

**Previous release, v2.10.0 (2026-09-18):** A **silent breaking change for anyone matching on `owasp_llm` code strings**: every code was migrated from the OWASP Top 10 for LLM Applications 2025 edition to the 2026 edition. The code space is identical before and after, so `LLM03` is still valid and now means *Excessive Agency* instead of *Supply Chain* — nothing errors, nothing fails validation. Concretely: a filter on `LLM03` matched roughly eight times as many rows at v2.9.0 as it matches today — the release notes give both exact counts and the command to re-derive them. Data at or before v2.9.0, including its Zenodo deposits, carries 2025 codes; the crosswalk is [`mappings/owasp_llm_2025_to_2026.json`](https://github.com/emmanuelgjr/genai_incidents/blob/main/mappings/owasp_llm_2025_to_2026.json). Also fixed eight weeks of silently-dead weekly refreshes, an 800 KB page truncation that dropped ~38 incidents per run, and the OECD crawl budget. **Exactly one corpus row changed, at the time of that cut** — `INC-11516`'s description had the query string of an expired pre-signed URL removed. The v2.10.0 release notes are at [`docs/releases/v2.10.0.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/releases/v2.10.0.md); [`CHANGELOG.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/CHANGELOG.md) carries both entries.

</details>

---

## ✨ How it differs from AIID, AVID and MIT's AI risk work

AIID and AVID collect AI incidents, reports and vulnerabilities, and the MIT AI Risk Initiative classifies risks and rates AIID incidents. This dataset draws on all three (see [`docs/SOURCE_LICENSES.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/SOURCE_LICENSES.md)) rather than replacing them. What this project adds is normalization onto security-oriented taxonomies (OWASP Top 10 for LLM Applications, OWASP Top 10 for Agentic Applications, NIST AI RMF, MITRE ATLAS) across sources that don't share a common schema. For a sourced comparison, including where another dataset is the better choice, see [Related work](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/RELATED_WORK.md). For the taxonomies side by side, see [Taxonomies](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/TAXONOMIES.md#side-by-side).

Beyond the obvious title/description/severity fields, a few worth knowing about before you build on this data:

- 🔗 **Tombstones, never deletions** — merged or withdrawn IDs are never dropped; they redirect (or terminate) via [`data/id_deprecations.json`](https://github.com/emmanuelgjr/genai_incidents/blob/main/data/id_deprecations.json), so a citation of any ID this project has ever published resolves to something, never to silence. `resolve_id()` returns one ID or `None`; `resolve_id_status(id, release=None)` says why for every ID: a single successor, a split group with its set, a successor per cited release, or an explicit withdrawal (since v2.13.0; [`ID_POLICY.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/ID_POLICY.md) §8). See [`docs/ID_POLICY.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/ID_POLICY.md) for the ID-stability commitment.
- 🏷️ **`content_license`** — a row-level marker on entries whose upstream source imposes its own attribution/share-alike obligation on that specific row, carried through the full JSON, the Hugging Face export, and the STIX bundle (as `x_content_license`). Its absence means no *known* obligation, not a guarantee the row is unencumbered.
- 🕰️ **`source_status` / `source_freshness`** — whether a row is still *emitted* by a build and whether the upstream source that fed it is still *refreshing* are tracked as two separate, independent facts. A committed ingest snapshot keeps re-emitting its rows every build even after the source that produced them goes dark, so a row being present is never itself a freshness claim — `source_freshness` is the field that actually says so, and it's published at [`data/source_freshness.json`](https://github.com/emmanuelgjr/genai_incidents/blob/main/data/source_freshness.json).
- ✅ **`quality_tier` / `confidence`** — vetting level (`curated` / `reviewed` / `auto`) and a rule-derived confidence tier, so you can filter to only human/assisted-reviewed entries instead of the full heuristic-labeled corpus.
- 🧾 **A public evidence trail** — [`docs/audits/`](https://github.com/emmanuelgjr/genai_incidents/tree/main/docs/audits/) is unusual for a dataset repo, and deliberately so: rather than folding a licensing ruling or a data-migration rationale into a doc that then has to be kept perpetually current, each is a dated, standalone record of what was true and why a decision was made — worth a look if you want the reasoning behind a change, not just its result.

Full field reference: [`docs/DATA_DICTIONARY.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/DATA_DICTIONARY.md).

### 🧭 Taxonomies mapped

An entry has a code only where something in it supports one. Many CVE entries, such as a flaw in a general-purpose library, have none.

| Taxonomy | Codes | Status |
|---|---|---|
| **OWASP Top 10 for LLM Applications (2026)** | `LLM01`–`LLM10` | core |
| **OWASP Top 10 for Agentic Applications (ASI)** | `ASI01`–`ASI10` | core |
| **NIST AI Risk Management Framework (AI 100-1)** | `GOVERN` / `MAP` / `MEASURE` / `MANAGE` subcategories | core |
| **MITRE ATLAS** | tactics (`AML.TA00xx`) and techniques (`AML.T00xx`) | core |
| **MAESTRO** architectural layers | `L1`–`L7` | companion — carried on entries whose upstream source already provides a MAESTRO mapping; not populated on every entry |
| **VERIS 1.4.1 crosswalk** | `veris:*` tags in the MISP export | experimental — a hand-curated crosswalk from `attack_vector`, emitted at export time only, not a stored per-incident schema field |

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/emmanuelgjr/genai_incidents/main/docs/assets/readme/taxonomy-map-dark.svg">
  <img src="https://raw.githubusercontent.com/emmanuelgjr/genai_incidents/main/docs/assets/readme/taxonomy-map-light.svg" alt="One entry, six taxonomies: INC-00924 (EchoLeak) with its OWASP LLM 2026, OWASP ASI, NIST AI RMF and MITRE ATLAS codes (core), MAESTRO layers (companion) and VERIS crosswalk (experimental)" width="100%">
</picture>
</p>

See [`docs/TAXONOMIES.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/TAXONOMIES.md) for a chooser table and the full code lists.

### 🎯 What counts as an incident?

Every entry must satisfy three gates, defined precisely in [`INCLUSION.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/INCLUSION.md) — the authoritative scope contract this project's own ingesters and reviewers decide against, not a keyword list. In gist (not a substitute for the real thing):

1. a real **AI-nexus** — the AI/ML system is the target, the vector, or a material enabler of harm, not an incidental mention;
2. **security or safety relevance** — a vulnerability, exploit, attack, misuse, or real-world harm, not a feature or benchmark;
3. **at least one citable primary source**.

Broad fairness/bias-only harms with no security primitive are out of scope; see `INCLUSION.md` for the full definition and worked examples.

---

## 🌐 Sources aggregated

Each entry retains links back to the originating advisory, post, or paper. Headline sources: **AIID**, **OECD AIM**, **AIAAIC**, **MITRE ATLAS**, **AVID**, **hackingincidents.ai**, **swarmproof/agent-postmortems**, **MIT AI Incident Tracker** (harm ratings only), **NVD / GHSA / OSV / CISA KEV**, **garak**, **promptfoo**, plus dozens of researcher blogs, vendor threat reports, and academic papers.

<details>
<summary><b>Full source list, with per-source handling</b></summary>

- **OWASP GenAI Security Project** — incident roundups + Top 10 references
- **AI Incident Database (AIID)** ([incidentdatabase.ai](https://incidentdatabase.ai/), [github.com/responsible-ai-collaborative/aiid](https://github.com/responsible-ai-collaborative/aiid)) — ingested via AIID's official weekly snapshot archive (not per-page scraping); title + structured facts only, no verbatim narrative retained
- **OECD AI Incidents Monitor (AIM)** ([oecd.ai/en/incidents](https://oecd.ai/en/incidents)) — cross-listed against AIID via the official AIID-OECD bridge file; `title`/`summary` are LLM-generated (OpenAI o3-mini) from third-party news of unresolved copyright status, so `description` is reduced to structural facts + link and carries a per-entry OECD attribution (decision E21); `title` itself remains an open question — see [`NOTICE-DATA`](https://github.com/emmanuelgjr/genai_incidents/blob/main/NOTICE-DATA) and `docs/SOURCE_LICENSES.md` §1.5
- **AIAAIC** ([aiaaic.org](https://www.aiaaic.org/aiaaic-repository)) — AI, Algorithmic, and Automation Incidents and Controversies; a CC BY-SA 4.0 source reduced to title/headline + categorical facts + link (decision D2), with row-level attribution/share-alike honored via a per-entry marker and an open database-right question — see [`NOTICE-DATA`](https://github.com/emmanuelgjr/genai_incidents/blob/main/NOTICE-DATA) and `docs/SOURCE_LICENSES.md` §1.1
- **MITRE ATLAS** ([atlas.mitre.org](https://atlas.mitre.org/), [github.com/mitre-atlas/atlas-data](https://github.com/mitre-atlas/atlas-data)) — all case studies parsed from the YAML corpus
- **AVID** — AI Vulnerability Database ([avidml.org](https://avidml.org/)) — MIT; the AVID copyright and permission notice travels with it in [`NOTICE-DATA`](https://github.com/emmanuelgjr/genai_incidents/blob/main/NOTICE-DATA); `docs/SOURCE_LICENSES.md` §6.1
- **hackingincidents.ai** ([hackingincidents.ai](https://hackingincidents.ai/); Unsupervised Learning, Daniel Miessler) — a ledger of AI-assisted cyberattacks; facts + link only (the ledger's quote, summary and other free text are not reproduced), MIT with attribution; manual re-pin, not in the weekly refresh — see [`NOTICE-DATA`](https://github.com/emmanuelgjr/genai_incidents/blob/main/NOTICE-DATA) and `docs/SOURCE_LICENSES.md` §1.9
- **swarmproof/agent-postmortems** ([github.com/swarmproof/agent-postmortems](https://github.com/swarmproof/agent-postmortems); Swarm Proof) — a ledger of agent incidents and hazards; structured facts + source links only (its narrative text, severity and other labels, and framework mappings are not reproduced), CC BY 4.0 with attribution; pinned to one release (2026.11.3), manual re-pin, not in the weekly refresh — see [`NOTICE-DATA`](https://github.com/emmanuelgjr/genai_incidents/blob/main/NOTICE-DATA) and `docs/SOURCE_LICENSES.md` §1.10
- **MIT AI Incident Tracker** ([airisk.mit.edu/ai-incident-tracker](https://airisk.mit.edu/ai-incident-tracker); MIT AI Risk Initiative) — model-generated harm ratings for AIID incidents, copied into `harm_severity` on existing entries and not reviewed here; CC BY 4.0 as its page declares, not confirmed for the address the ratings came from; not in the weekly refresh — see [`NOTICE-DATA`](https://github.com/emmanuelgjr/genai_incidents/blob/main/NOTICE-DATA) and `docs/SOURCE_LICENSES.md` §1.12
- **CSET-AIID Harm Taxonomy** ([github.com/georgetown-cset/CSET-AIID-harm-taxonomy](https://github.com/georgetown-cset/CSET-AIID-harm-taxonomy)) — controlled vocabulary reference
- **NVD / CVE.org / GitHub Security Advisories / OSV.dev / CISA KEV** — AI/ML/LLM/agent CVEs pulled via REST API across a broad, actively-maintained keyword list
- **NVIDIA garak** ([github.com/NVIDIA/garak](https://github.com/NVIDIA/garak)) — one entry per LLM vulnerability scanner probe (canonical attack classes)
- **promptfoo** ([github.com/promptfoo/promptfoo](https://github.com/promptfoo/promptfoo)) — one entry per red-team plugin/strategy
- **ModelOriented/CVE-AI** ([github.com/ModelOriented/CVE-AI](https://github.com/ModelOriented/CVE-AI)) — XAI-based AI model validation findings
- **Researcher and vendor blogs** — Embrace The Red, Tenable, Palo Alto Unit 42, Trail of Bits, Aim Security, Noma Security, Wiz Research, Lakera, Invariant Labs, PromptArmor, Pillar Security, Token Security, HiddenLayer, Robust Intelligence, Protect AI, Cato Networks CTRL, Endor Labs, Sysdig, Zenity Labs, JFrog, Datadog Security Labs, Reco, AppOmni, BeyondTrust, Oasis Security, Mindgard, Koi Security, Imperva, Sonar, Oligo Security, OX Security, SentinelOne, Check Point Research, Trend Micro, Tinfoil Security, ZeroPath, Cymulate, MaccariTA, and others.
- **Vendor threat reports** — Anthropic, OpenAI, Google Threat Intelligence (GTIG/TAG/Mandiant), Microsoft Threat Intelligence (MTAC/MSRC), AWS Security Bulletins, CrowdStrike, Recorded Future.
- **Academic papers** — selected USENIX Security / NDSS / S&P / CCS / arXiv entries with concrete adversarial PoCs.

</details>

If a source is missing or mis-attributed, open an issue or PR. **One tracked source is retired** (MIT AIRI Navigator's public bulk download was withdrawn; it was retired on 2026-10-13 under board ruling D108 and is no longer fetched. Its rows are kept, unshrunk, and marked stale) — see [`data/source_freshness.json`](https://github.com/emmanuelgjr/genai_incidents/blob/main/data/source_freshness.json) for the reviewed, published status of every source this project actively monitors.

---

## 🧱 Reference

<details>
<summary><b>Schema (summary)</b></summary>

See [`schema/incident.schema.json`](https://github.com/emmanuelgjr/genai_incidents/blob/main/schema/incident.schema.json) for the canonical version, and [`docs/DATA_DICTIONARY.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/DATA_DICTIONARY.md) for the complete field-by-field reference (identity/provenance, quality/freshness, licensing, and evidence fields are not shown below to keep this summary short).

```jsonc
{
  "id": "INC-00001",                 // incident ID; a past release may have used it for a different incident (CORRECTIONS.md, 2026-10-10) — see docs/ID_POLICY.md §4 and §8
  "source_ids": ["AIID-123", "CVE-2025-..."],
  "cve_ids": ["CVE-2025-..."],
  "cwe_ids": ["CWE-918"],
  "cvss_score": 9.8,
  "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
  "aiid_id": 1234,                   // canonical AIID numeric ID when applicable
  "title": "...",
  "date": "2025-09",
  "disclosure_date": "2025-10-02",   // separate from incident date when known
  "year": 2025,
  "category": "real-world | research | red-team | vulnerability-disclosure | threat-report | policy",
  "description": "...",
  "attack_vector": "prompt-injection | rce | supply-chain | data-exfiltration | ...",
  "affected": "vendor/product",
  "impact": "...",
  "severity": "Critical | High | Medium | Low | Info",
  "owasp_llm": ["LLM01", "LLM06"],
  "owasp_asi": ["ASI01", "ASI02"],
  "nist_ai_rmf": ["MEASURE-2.7", "MAP-3.5"],
  "mitre_atlas": ["AML.T0051", "AML.T0051.001"],
  "mitre_atlas_tactics": ["AML.TA0004"],
  "maestro_layers": [{"layer":"L3","label":"Agent Frameworks & Tooling","role":"origin"}],
  "mitigations": ["..."],
  "references": [
    {"title":"Vendor advisory","url":"https://...","type":"vendor"}
  ],
  "tags": ["mcp","supply-chain"],
  "added": "2026-05-16",             // stable across re-runs
  "updated": "2026-05-16",           // only bumped when content actually changes
  "quality_tier": "curated | reviewed | auto",   // vetting level — see docs/DATA_DICTIONARY.md
  "content_license": null            // present only when this row owes an upstream attribution/share-alike obligation
}
```

</details>

<details>
<summary><b>Repository layout</b></summary>

```
.
├── data/
│   ├── incidents.json          ← the full, authoritative dataset (use this)
│   ├── incidents.min.json      ← slim variant: id, title, taxonomy mappings, primary reference
│   ├── stats.json              ← the single source of every published count (invariant 6)
│   ├── id_deprecations.json    ← merged/withdrawn ID redirects and tombstones
│   ├── source_freshness.json   ← reviewed registry of which sources have stopped refreshing
│   └── legacy_consolidated.json ← intermediate output from the legacy parser
├── schema/
│   └── incident.schema.json    ← JSON Schema for one incident
├── mappings/
│   ├── owasp_llm_top10_2026.json
│   ├── owasp_llm_top10_2025.json
│   ├── owasp_llm_2025_to_2026.json ← crosswalk for the v2.10.0 code migration
│   ├── owasp_asi_top10.json
│   ├── nist_ai_rmf.json
│   ├── mitre_atlas.json            ← the pinned ATLAS release (technique/tactic names, deprecations)
│   ├── atlas_id_translations.json  ← old → new ATLAS id translations used by the ATLAS refresh
│   ├── cwe_capec.json
│   ├── cwe_attack_vector.json
│   ├── veris.json
│   └── maestro_layers.json
├── legacy/                     ← original source files (preserved verbatim)
├── ingest/                     ← per-source aggregator outputs (CVE, AIID, ATLAS, etc.)
│   └── atlas/                  ← the fetched upstream ATLAS release (ATLAS-<release>.yaml) + sha256 provenance
├── scripts/
│   ├── parse_existing.py             ← parse legacy/ → data/legacy_consolidated.json
│   ├── ingest_external.py            ← parse cloned source repos under ../_external/ → ingest/*.json
│   ├── ingest_aiid_snapshot.py       ← AIID official weekly snapshot (sanctioned bulk channel) → ingest/aiid_full.json
│   ├── scrape_aiid.py                ← RETIRED per-page scrape (kept only as a reused parsing-logic library; disabled in Makefile)
│   ├── ingest_airi_navigator.py      ← MIT FutureTech AI Risk Navigator CSV → ingest/airi_navigator_incidents.json
│   ├── ingest_aiaaic_sheet.py        ← AIAAIC Repository public Google Sheet → ingest/aiaaic_sheet_incidents.json
│   ├── ingest_oecd_aim.py            ← OECD AI Incidents Monitor (large page crawl) → ingest/oecd_aim_full_incidents.json
│   ├── ingest_cve_nvd_expanded.py    ← pull AI-relevant CVEs from NVD/GHSA/OSV → ingest/cve_nvd_expanded.json
│   ├── ingest_cisa_kev.py            ← CISA Known Exploited Vulnerabilities catalog (enrichment only)
│   ├── merge_and_dedupe.py           ← merge legacy + ingest/* → data/incidents.json
│   ├── render_markdown.py            ← data/incidents.json → INCIDENTS.md + data/stats.json + docs/charts/*.svg
│   ├── render_docs_stats.py          ← templates data/stats.json's counts into README/DATASHEET/site/CITATION.cff (invariant 6)
│   ├── check_stats_drift.py          ← CI gate: fails on a stats.json/corpus mismatch, a doc count out of sync with stats.json, an unmarked hardcoded total, or a stale version literal (Latest-release line, pyproject, .zenodo.json, CITATION.cff, USER_AGENT, INCIDENTS.md, HF card)
│   ├── fetch_atlas.py                ← the ONE network step of the ATLAS refresh → ingest/atlas/ (via ingest/common.py)
│   ├── atlas_pin.py                  ← offline: derive mappings/mitre_atlas.json from the fetched release
│   ├── atlas_entry_delta.py          ← per-entry before/after delta report for an ATLAS refresh
│   ├── lint_atlas_ids.py             ← `make lint-atlas`: no ATLAS id absent from, or deprecated in, the pinned release
│   ├── export_stix.py / export_taxii.py / export_misp.py / export_huggingface.py  ← format exporters
│   └── validate.py                   ← validate JSON against schema
├── INCIDENTS.md                ← rendered index: unified table, newest-first
├── docs/incidents/<year>.md    ← per-year detail shards linked from INCIDENTS.md
├── docs/audits/                ← dated project decision records (licensing, data, conduct)
├── tests/                      ← pytest suite for merge/render/export/ingest-conduct helpers
├── LICENSE                     ← Apache-2.0 (covers code in scripts/, schema/, src/)
├── LICENSE-DATA                ← CC-BY-SA-4.0 (covers the dataset under data/) — see Licensing below for exceptions
├── TRADEMARK.md                ← project name and endorsement policy (forks welcome)
└── README.md
```

</details>

<details>
<summary><b>Regenerating the dataset</b></summary>

```bash
pip install -r requirements.txt
make build      # parse legacy, merge + dedupe, render, template doc stats (invariant 6), validate, lint-atlas
make test       # pytest tests/
make ingest-all # (heavy: refresh AIID/AIAAIC/OECD AIM/NVD from network; AIRI retired, D108)
```

Or run the steps individually:

```bash
python scripts/parse_existing.py     # legacy/ -> data/legacy_consolidated.json
python scripts/merge_and_dedupe.py   # legacy + ingest/* -> data/incidents.json
python scripts/render_markdown.py    # data/incidents.json -> INCIDENTS.md + docs/incidents/<year>.md + data/stats.json
python scripts/render_docs_stats.py  # data/stats.json -> templated counts in README/DATASHEET/site/CITATION.cff
python scripts/check_stats_drift.py  # CI gate: fails on stats/corpus mismatch, doc-count drift, an unmarked hardcoded total or a stale version literal
python scripts/validate.py           # schema check
```

Dedupe keys (first hit wins): (a) matching `cve_ids`, (b) matching `source_ids` (with `AIID-N-OECD` canonicalised to `AIID-N`), (c) matching normalized reference URL, (d) fuzzy title match within ±1 year — (c) and (d) are weak keys and refuse to fire across two entries with disjoint CVE sets. After each merge the indices are reindexed so transitive dupes (entry A absorbs CVE-3, then entry B with CVE-3 already exists → B is merged into A as well) all collapse. Merges union taxonomy mappings, references, tags, CVE/CWE IDs, and source IDs; take the highest severity; prefer the more-specific date (YYYY-MM-DD beats year-only) and reject future-year dates.

`added` and `updated` are preserved from the previous output; `updated` only bumps when an entry's content actually changes. That keeps `make build` deterministic for CI drift checks.

</details>

<details>
<summary><b>Adding entries</b></summary>

Two paths:

1. **Report it**: open a [new incident](https://github.com/emmanuelgjr/genai_incidents/issues/new?template=new_incident.yml) or a [data correction](https://github.com/emmanuelgjr/genai_incidents/issues/new?template=data_correction.yml). Include at least one source link.
2. **Automated**: drop a JSON array of raw entries into `ingest/<your_source>.json` (any reasonable shape — see `scripts/merge_and_dedupe.py` `normalize_entry` for the field tolerance), then re-run merge + render.

Do not edit `data/*.json` by hand: the build writes those files from `ingest/`, so a manual edit is lost. Always run `scripts/validate.py` before committing.

</details>

<details>
<summary><b>Taxonomy mapping sources</b></summary>

The mapping files in `mappings/` document the controlled vocabulary used in this dataset. They are derived from the original sources:

- OWASP LLM Top 10 (2026): <https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/>
- OWASP Top 10 for Agentic Applications (ASI), the `ASI01`–`ASI10` codes ("OWASP Top 10 For Agentic Applications 2026", Version 2026 / December 2025): <https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/>
- OWASP "Agentic AI – Threats and Mitigations" v1.1 (December 2025), the separate foundational taxonomy the Top 10 relies upon: <https://genai.owasp.org/resource/agentic-ai-threats-and-mitigations/>
- NIST AI Risk Management Framework (AI 100-1): <https://www.nist.gov/itl/ai-risk-management-framework>
- NIST AI 600-1 Generative AI Profile: <https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf>
- MITRE ATLAS: <https://atlas.mitre.org/>
- MAESTRO (companion): <https://genai.owasp.org/resource/genai-security-project-maestro/>
- OWASP AIVSS v1.0 (severity scoring for AI agents; reference only, no entry is scored yet): <https://aivss.owasp.org>

When a framework releases a new version, update the mapping JSON in `mappings/` and re-run merge + validate.

</details>

---

## 📚 Documentation & policies

| | |
|---|---|
| Provenance, composition, limitations (Datasheets for Datasets) | [`docs/DATASHEET.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/DATASHEET.md) |
| Per-source license/ToS audit — every upstream, its terms, this project's remediation | [`docs/SOURCE_LICENSES.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/SOURCE_LICENSES.md) |
| How the CC-BY-SA-4.0 data grant applies, and where it doesn't | [`NOTICE-DATA`](https://github.com/emmanuelgjr/genai_incidents/blob/main/NOTICE-DATA) |
| Attribution notice for the Apache-2.0 code (section 4(d)) | [`NOTICE`](https://github.com/emmanuelgjr/genai_incidents/blob/main/NOTICE) |
| Incident ID stability policy (tombstones, redirects always honored; ID-width decision still pending) | [`docs/ID_POLICY.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/ID_POLICY.md) |
| Ingestion conduct — rate limits, robots.txt, identification | [`docs/INGESTION_CONDUCT.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/INGESTION_CONDUCT.md) |
| Field reference | [`docs/DATA_DICTIONARY.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/DATA_DICTIONARY.md) |
| Taxonomy detail and chooser table | [`docs/TAXONOMIES.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/TAXONOMIES.md) |
| Scope contract — what's in/out, and why | [`INCLUSION.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/INCLUSION.md) |
| Methodology paper | [`docs/paper/genai-incidents-methods.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/paper/genai-incidents-methods.md) |
| **Public evidence trail** — dated audits, delta reports, and rulings behind licensing/data/conduct decisions | [`docs/audits/`](https://github.com/emmanuelgjr/genai_incidents/tree/main/docs/audits/) |
| Corrections & scope disputes — open a [data correction](https://github.com/emmanuelgjr/genai_incidents/issues/new?template=data_correction.yml) or [scope dispute](https://github.com/emmanuelgjr/genai_incidents/issues/new?template=scope_dispute.yml); accepted changes logged in | [`CORRECTIONS.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/CORRECTIONS.md) |
| Changelog | [`CHANGELOG.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/CHANGELOG.md) |

---

## 🤝 Contributing

PRs welcome — corrections, missing incidents, and new sources especially. Please:

- Add at least one verifiable URL per entry.
- Map to the four core taxonomies where applicable (MAESTRO and VERIS are not contributor-set — see CONTRIBUTING.md). If unsure, leave the field empty rather than guess.
- Run `scripts/validate.py` and `scripts/render_markdown.py` before opening a PR.
- For incidents you authored or first reported, that's totally fine — but please link the canonical writeup.

Found something wrong in an existing entry? Open a [data correction](https://github.com/emmanuelgjr/genai_incidents/issues/new?template=data_correction.yml) or a [scope dispute](https://github.com/emmanuelgjr/genai_incidents/issues/new?template=scope_dispute.yml).

---

## ⚖️ Licensing

**Apache-2.0** for code (`scripts/`, `schema/`, `src/genai_incidents/`) — [`LICENSE`](https://github.com/emmanuelgjr/genai_incidents/blob/main/LICENSE), attribution notice in [`NOTICE`](https://github.com/emmanuelgjr/genai_incidents/blob/main/NOTICE). **CC-BY-SA-4.0** for the dataset and documentation (`data/`, `INCIDENTS.md`, `mappings/`, `docs/`) — [`LICENSE-DATA`](https://github.com/emmanuelgjr/genai_incidents/blob/main/LICENSE-DATA). In plain terms: use, copy, cite and build on the data freely, including commercially, with credit; if you share a modified version of the dataset itself, share it under the same licence. The licence states the scope of its ShareAlike condition in section 3(b): it applies "if You Share Adapted Material You produce"; read the licence text for what counts as Adapted Material. Forks are welcome, but must not use the project name or imply endorsement: see [`TRADEMARK.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/TRADEMARK.md). This summary is not legal advice; the licence texts govern.

**Licence change (decision D191, 2026-12-14).** The licence files a copy carries decide its terms. Copies carrying the Apache-2.0 `LICENSE` and the CC BY-SA 4.0 `LICENSE-DATA` (the commit that adds these licence files, and every later commit and release) are under Apache-2.0 and CC BY-SA 4.0. Copies carrying the earlier MIT `LICENSE` and CC BY 4.0 `LICENSE-DATA` (every release up to and including v2.14.0, on GitHub, PyPI, Hugging Face and Zenodo, and the main branch before that commit) stay under the MIT and CC BY 4.0 terms they carry; CC BY 4.0 states its grant to be irrevocable (section 2(a)(1)), and the MIT text does not use that word. See the `[2.15.0]` entry of [`CHANGELOG.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/CHANGELOG.md).

**How GitHub shows this (2026-12-14).** GitHub's licence detector shows this dual-licensed repository as "Other" rather than naming one licence. The code is Apache-2.0 ([`LICENSE`](https://github.com/emmanuelgjr/genai_incidents/blob/main/LICENSE)) and the data is CC BY-SA 4.0 ([`LICENSE-DATA`](https://github.com/emmanuelgjr/genai_incidents/blob/main/LICENSE-DATA)); the machine-readable SPDX expression, `Apache-2.0 AND CC-BY-SA-4.0`, is the `license` field in [`pyproject.toml`](https://github.com/emmanuelgjr/genai_incidents/blob/main/pyproject.toml).

Neither licence is the whole story:

- **Two verbatim text bodies are Apache-2.0, not CC-BY-SA-4.0, and are not relicensed by it**: MITRE ATLAS case-study text and NVIDIA garak probe docstrings, each reproduced under its own upstream license with its own attribution requirement that stays attached to that material specifically.
- **hackingincidents.ai-derived rows carry an MIT attribution obligation.** Rows whose `source_id` starts with `HIAI-` (these carry a row-level `content_license` source `hackingincidents`), and the 81 existing rows that gained ledger references (references only, no row-level marker), carry facts and source links only from the hackingincidents.ai ledger (Unsupervised Learning, Daniel Miessler); the ledger's quote, summary and other free text are not reproduced. The operator publishes the data under the MIT licence (Copyright (c) 2025 Daniel Miessler) and asks for the citation "hackingincidents.ai, Unsupervised Learning, accessed `<date>`". See [`NOTICE-DATA`](https://github.com/emmanuelgjr/genai_incidents/blob/main/NOTICE-DATA) and `docs/SOURCE_LICENSES.md` §1.9.
- **swarmproof/agent-postmortems-derived rows carry a CC BY 4.0 attribution obligation.** Rows whose `source_id` starts with `SWARMPROOF-` (these carry a row-level `content_license` source `swarmproof`), and the existing rows that gained swarmproof references (references only, no row-level marker), carry structured facts and source links only from the Swarm Proof agent-postmortems records; its narrative text, severity and other labels, and framework mappings are not reproduced. The operator publishes the data under CC BY 4.0; the attribution string is provisional ("agent-postmortems, Swarm Proof (github.com/swarmproof/agent-postmortems), CC BY 4.0") and the operator has not confirmed it. See [`NOTICE-DATA`](https://github.com/emmanuelgjr/genai_incidents/blob/main/NOTICE-DATA) and `docs/SOURCE_LICENSES.md` §1.10.
- **`harm_severity` ratings carry a CC BY 4.0 attribution obligation.** They come from the MIT AI Incident Tracker under the licence its page declares; MIT has not confirmed that this covers the address they came from. A language model assigned them and nobody here has reviewed them. See [`NOTICE-DATA`](https://github.com/emmanuelgjr/genai_incidents/blob/main/NOTICE-DATA) and `docs/SOURCE_LICENSES.md` §1.12.
- **The domain names in `mit_risk_domains` carry a CC BY 4.0 attribution obligation.** They are from the MIT AI Risk Repository; credit Slattery et al. (2026), [doi.org/10.1016/j.patter.2026.101517](https://doi.org/10.1016/j.patter.2026.101517). The labels come from AIID, which assigned them with a model; this project has not checked them. Full notice: [`NOTICE-DATA`](https://github.com/emmanuelgjr/genai_incidents/blob/main/NOTICE-DATA).
- **AVID-derived rows carry an MIT notice obligation.** AVID's MIT copyright and permission notice (Copyright (c) 2022 AI Vulnerability Database (AVID)) must accompany copies; it covers AVID-authored content only. See [`NOTICE-DATA`](https://github.com/emmanuelgjr/genai_incidents/blob/main/NOTICE-DATA) and `docs/SOURCE_LICENSES.md` §6.1.
- **Five mapping files carry OWASP material under CC BY-SA 4.0, with attribution to OWASP**, the same licence as the dataset. `mappings/owasp_asi_top10.json` carries the OWASP ASI codes and risk names, from the OWASP Top 10 for Agentic Applications (Version 2026, December 2025); the descriptions in it are this project's own paraphrase. `mappings/owasp_dsgai_2026.json` carries the 21 OWASP DSGAI codes and short risk titles, from "OWASP GenAI Data Security Risks & Mitigations 2026" (no OWASP description text is carried). `mappings/owasp_llm_top10_2026.json`, `mappings/owasp_llm_top10_2025.json` and the crosswalk `mappings/owasp_llm_2025_to_2026.json` carry OWASP Top 10 for LLM Applications codes, names and description or scope text; a rewrite of that description and scope text as this project's own paraphrase was planned for the release after v2.13.0 and has not been done; until it is, the OWASP attribution stays on these files as described here. Releases up to and including v2.14.0 carried the project's own content in these files under CC BY 4.0. See [`NOTICE-DATA`](https://github.com/emmanuelgjr/genai_incidents/blob/main/NOTICE-DATA).
- **Two rows carried OWASP Gen AI incident round-up text (CC BY-SA 4.0) up to and including v2.13.0**: `INC-02646` and `INC-03233`. Their descriptions were rewritten in the project's own wording on 2026-10-13 (D97); data from those releases still carries the original text.
- **`ingest/` keeps each upstream's own terms.** The upstream snapshots under `ingest/*.json` are neither CC BY-SA 4.0 nor Apache-2.0; they stay under their sources' terms (`LicenseRef-upstream-terms`). The exceptions are the project-authored provenance files, `ingest/_state/*`, `ingest/README.md` and `ingest/cve_rejections.json` (CC BY-SA 4.0), and `ingest/atlas/ATLAS-*.yaml` (Apache-2.0). None of the `ingest/` snapshots is in the PyPI wheel or sdist or the Hugging Face dataset (the sdist picks up only `ingest/README.md`); it is in the repository and therefore in its source archives, including each Zenodo deposit. See [`.reuse/dep5`](https://github.com/emmanuelgjr/genai_incidents/blob/main/.reuse/dep5).
- **AIAAIC-derived rows (a CC BY-SA 4.0, share-alike source) carry a row-level `content_license` marker** — machine-readable, naming AIAAIC as the attribution/share-alike target on the specific rows it applies to, mirrored into the STIX export as `x_content_license`. Since D191 the dataset is itself CC BY-SA 4.0, so these rows are under the same licence as the rest; the attribution to AIAAIC stays on each row, and the open database-right question about AIAAIC (E13) is not decided by the licence change.
- **The OECD AI Incidents and Hazards Monitor (AIM) is, with AIAAIC and AIID, one of three upstream sources whose row text could not simply be carried under the source's own licence grant.** Its `description` field on AIM-sourced rows is reduced to structural facts and a source link rather than AIM's own LLM-generated summary text, and every AIM-sourced row carries a per-entry OECD attribution citation. The `title` field on those same rows is **not** covered by that reduction and remains a separate, open question.
- **AIID, despite also being a CC BY-SA source, is a resolved question, not an open one** for the population this project ships — the legal analysis concludes no row-level marker is owed there. The two sources reach different outcomes under the same kind of license grant for reasons specific to each maker's legal situs, not because one was treated more carefully than the other.

None of the above is exhaustive, and stating exact per-source row counts here would only drift out of sync with the audit that actually tracks them. [`NOTICE-DATA`](https://github.com/emmanuelgjr/genai_incidents/blob/main/NOTICE-DATA) and [`docs/SOURCE_LICENSES.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/SOURCE_LICENSES.md) are the authoritative, currently-maintained accounts of every source's terms, this project's remediation for each, and the current per-source figures — read those, not this summary, before making a decision that depends on the details.

---

## How to cite

- **Citing the dataset as a whole** (statistics, trend analysis, benchmark construction, or other aggregate use): cite this repository using the preferred citation in [`CITATION.cff`](https://github.com/emmanuelgjr/genai_incidents/blob/main/CITATION.cff), or the DOI badge above.
- **Citing an individual incident**: cite that incident's own primary source, not this repository. Every incident entry links to its underlying source(s) in its References section — use that link (or, for AIID-derived entries, the AIID citation URL already shown on the entry) as the citation. Citing genai_incidents alone for a single incident credits this aggregator instead of the reporter, researcher, or outlet who actually surfaced it.
- **Concept DOI vs. version DOI**: the DOI badge and `CITATION.cff` (`10.5281/zenodo.20248675`) are Zenodo's **concept DOI** — it always resolves to the latest release, and is the one to cite for general or ongoing use. Cite a release's own **version-specific DOI** only when deliberately pinning to that exact version (e.g. reproducing a result against a specific snapshot); see that release's own Zenodo record for its version DOI.
