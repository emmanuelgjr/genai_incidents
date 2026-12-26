"""
Build a Hugging Face Datasets package for the incident corpus:

  dist/hf/incidents.parquet the rows with an explicit schema (what load_dataset reads)
  dist/hf/incidents.jsonl   the same rows, one incident per line (for line-oriented tools)
  dist/hf/README.md         dataset card (YAML front matter + usage)
  dist/hf/build_manifest.json, dist/hf/SHA256SUMS   provenance + integrity

Then optionally push to the Hub:

  HF_TOKEN=...  python scripts/export_huggingface.py --push --repo <user>/genai-incidents

`dist/` is a build artifact (gitignored). The JSONL is a flat projection of
data/incidents.json["incidents"]; the Parquet file holds the same rows with an
explicit schema, and `load_dataset("<repo>")` reads it. Do not load the JSONL
through `load_dataset("json", ...)` (HF-DATE: it infers dates as timestamps).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from entry_status import stands
from taxonomy_versions import as_text, taxonomy_versions

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "dist" / "hf"

# D191: the last release published under CC BY 4.0 / MIT (a fixed historical fact, passed
# in as a placeholder so the template carries no version literal: check_stats_drift).
LAST_CC_BY_RELEASE = "v2.14.0"

CARD = """\
---
license: cc-by-sa-4.0
language:
  - en
pretty_name: GenAI & Agentic AI Security Incidents
tags:
  - security
  - cybersecurity
  - ai-safety
  - ai-security
  - llm
  - agentic-ai
  - incidents
  - threat-intelligence
  - prompt-injection
  - owasp
  - mitre-atlas
  - nist-ai-rmf
task_categories:
  - text-classification
  - text-retrieval
size_categories:
  - {size_cat}
configs:
  - config_name: default
    data_files: incidents.parquet
{features_yaml}---

# GenAI & Agentic AI Security Incidents

**{count} records** of publicly disclosed security issues involving generative-AI and
agentic-AI systems: vulnerability disclosures (the largest category), real-world incidents,
research demonstrations, threat reports and red-team findings. Topics include prompt
injection, jailbreaks, data exfiltration, deepfakes, model and supply-chain compromise,
agent hijacking, and AI-enabled harms — cross-mapped to six taxonomies (four core, one companion, one experimental). Dataset version `{version}`.

Every applicable incident is tagged with four core taxonomies:

- **OWASP Top 10 for LLM Applications (2026)** — `LLM01`–`LLM10`
- **OWASP Top 10 for Agentic Applications (ASI)** — `ASI01`–`ASI10`
- **NIST AI RMF (AI 100-1)** — `GOVERN` / `MAP` / `MEASURE` / `MANAGE`
- **MITRE ATLAS** — techniques (`AML.T00xx`) and tactics (`AML.TA00xx`)

Plus, where available:

- **MAESTRO** architectural layers (`L1`–`L7`) — companion, carried where the upstream source provides it
- **VERIS 1.4.1** crosswalk (`veris:*` tags) — experimental, computed at export time from `attack_vector`, not a stored per-incident field
- **OWASP GenAI Data Security Risks & Mitigations 2026** (`owasp_dsgai`, `DSGAI01`–`DSGAI21`) — companion code set (OWASP, CC BY-SA 4.0), a stored per-incident field not counted among the six; sparse (seed-assigned, populated on well under 1% of rows), so an empty `owasp_dsgai` means "not mapped". Codes and titles: `mappings/owasp_dsgai_2026.json`
  The 21 DSGAI titles are CC BY-SA 4.0 (OWASP Foundation; [legalcode](https://creativecommons.org/licenses/by-sa/4.0/legalcode)); attribution is in `NOTICE-DATA`.

## Quickstart

```python
from datasets import load_dataset
ds = load_dataset("{repo}", split="train")

# prompt-injection incidents
ds.filter(lambda r: "LLM01" in (r["owasp_llm"] or []))

# only maintainer-reviewed entries
ds.filter(lambda r: r["quality_tier"] in ("reviewed", "curated"))

# the landmark tier -- the headline-citation set this project asks
# you to cite, rather than the full corpus (which is mostly CVE/advisory bulk)
ds.filter(lambda r: r["tier"] == "landmark")
```

## What's inside

Key fields per record (full reference in the data dictionary):

- `id`, `title`, `description`, `date`, `year`, `severity`
- `attack_vector` — normalised exploit/harm class (e.g. `prompt-injection`, `deepfake`, `rce`)
- `owasp_llm`, `owasp_asi`, `nist_ai_rmf`, `mitre_atlas`, `mitre_atlas_tactics` — framework mappings.
  Pinned taxonomy versions for this release: {taxonomy_versions}
- `cve_ids`, `cwe_ids`, `cvss_score` — where applicable
- `references` — source URLs · `source_ids` — upstream provenance
- `quality_tier` — `curated` / `reviewed` / `auto` (filter by vetting level)
- `tier` — `landmark` (the headline-citation set: rows that are hand-curated, catalogued
  in the AI Incident Database, AI-harm cases, or attack cases each checked against original
  reporting) or `feed` (everything else: mostly
  CVE/GHSA/OSV advisories, plus OECD AI Incidents and Hazards Monitor incident reports). A **different axis** from `quality_tier`, not a rename of it:
  most landmark rows qualify by being catalogued in the AI Incident Database, which
  says nothing about vetting level. Cite the landmark count, not the corpus total,
  when you mean "headline incidents"
- `corpus` — `security` or `ai-harm`
- `mit_risk_domains` — MIT AI risk domain of each AI Incident Database incident on the row, copied
  from that database. A model assigned it upstream and nobody here has checked it. Null means no
  label was given, not that no domain fits
- `impact_evidence` — which kinds of impact evidence the row holds, strongest first: `sourced`,
  `rated`, `technical`, or `not-assessed` when there is none. **Only `sourced` may be described as
  what happened.** `rated` is a language model's rating of the harm. `technical` is what a flaw
  could do. `not-assessed` does not mean there was no impact. Do not add levels together in one count
- `cia.observed`, `compliance`, `losses` — what a source reports, each with its link
- `cia.potential` — confidentiality, integrity or availability the flaw **could** affect according to
  `cvss_vector`. **It does not say that anything happened.** An empty list means the vector says
  none; null means the row has no vector
- `label_method` — how each label was assigned: `source-provided`, `rule`, `mapping-table`,
  `default`, `override` (or `assisted`, reserved). One method per scalar label and one per value
  of each list label, aligned with that list (`label_method.owasp_llm[i]` is about `owasp_llm[i]`).
  `default` means the pipeline could not show that any source, rule or table chose the value:
  usually its fallback, but on AIAAIC and AIRI rows a `Medium` recorded `default` may be a real
  rating it cannot tell apart from the fallback. `source-provided` on the hand-curated seed files
  means taken as written from a committed file, not copied from an upstream authority.
  A key is null when its label is empty, and the whole field is null on the few rows retained
  from a build that predates it
- `source_freshness` — null unless the row's upstream source has stopped refreshing (see below)
- `status` — null on a row that stands as published (absent from the full JSON).
  {disputed} of the rows above carry `status: disputed`: every CVE record they rest on is
  listed by the CVE Program as published but disputed. They are **counted** in the {count}
  and carry a lowered `confidence`. `status: retracted` rows are those whose CVEs the CVE Program
  rejected: they are outside the incident count, omitted from this export, and kept in the full JSON on
  GitHub, where they still resolve by ID.
  `status: unverified` means the row has no confirmed source (the maintainers could not confirm
  its references support it): it is excluded from the incident count, left out of this export,
  and kept in the full JSON on GitHub, where it still resolves by ID.

### Dates

Every date field whose values are all full ISO dates (`YYYY-MM-DD`; for example `added`, `updated`,
`first_seen`, `last_seen`, `disclosure_date`) is declared `date32`. In `incidents.parquet`, which
`load_dataset` reads, those fields are stored as dates, so `load_dataset` returns date values and
`.isoformat()` gives the `YYYY-MM-DD` string. In `incidents.jsonl` they are plain strings. A field with
any other value shape, such as `date` (which has partial values like `2023-04`), is a string in both files.
Every row carries every key; a key that does not apply to a row is null (absent from the full JSON).

### Loading the files directly

`load_dataset("{repo}")` and loading a downloaded copy of this folder read `incidents.parquet`, which
carries this card's schema inside the file, so nothing is inferred and every `date` comes back exactly
as it is in the JSONL. To load a downloaded file on its own, load the Parquet file:

```python
from datasets import load_dataset
ds = load_dataset("parquet", data_files="incidents.parquet", split="train")
```

`incidents.jsonl` holds the same rows and is meant for line-oriented tools (`json.loads` on each
line returns the plain strings). Do not pass it to `load_dataset("json", ...)`: that loader infers
column types chunk by chunk, reads a block of all-full-date `date` values as timestamps, and returns
`"2020-03-09 00:00:00"` for `"2020-03-09"`, or fails to load, depending on where the chunk boundaries
fall. Passing `features=` does not prevent this, because the cast happens after the inference.

### Source freshness

Some rows carry a non-null `source_freshness` object (`{{status, as_of, sources, review_by}}`). It says that
the **upstream source that supplied the row has stopped refreshing** — not that the row
was withdrawn, superseded, or is wrong. The two are independent facts, and the field
exists because conflating them is how a dataset comes to mislead without any single
value being false: this corpus is rebuilt from committed ingest snapshots, so a row keeps
being emitted long after its upstream download disappears. In particular
**`source_status: "active"` means *emitted on the latest build*, never *re-checked
against a live source*.** `sources` names the stale sources by their key in the
repository's published freshness registry (`data/source_freshness.json`), and `as_of` is
the earliest `last_success` date recorded there for those sources — a date taken from the
registry, **not** the build date. Everything that source contributed to the row,
including any taxonomy or risk-tier tags it supplied, is current through `as_of` and no
further. `review_by` is the date a human is due to re-decide whether that source is
refreshed or retired (the `until` of the registry hold); it is a declared date that
nothing evaluates, not a claim that anything happens then. (Exception, user ruling D124, 2026-10-13: AIRI Navigator was retired by D108 on 2026-10-13, so on its rows `review_by` is a date to re-check whether the site has returned, not an open decision.) A null `source_freshness` (absent from the full JSON) means no *tracked* source feeding the row is known to be
stale — not that the row has been verified current. Full definition, the registry's own
fields, and what the registry does and does not cover:
[`docs/DATA_DICTIONARY.md` → Source freshness](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/DATA_DICTIONARY.md#source-freshness),
which is authoritative; this is a summary of it.

## Sources & provenance

Aggregated and de-duplicated from AIID, OECD AI Incidents and Hazards Monitor, AIAAIC, MITRE ATLAS,
AVID, the hackingincidents.ai ledger of AI-assisted cyberattacks, the swarmproof/agent-postmortems
records of agent incidents and hazards, MIT AIRI Navigator
(retired 2026-10-13; its rows are kept and marked stale), NVD / GitHub Security Advisories / OSV, garak,
promptfoo, red-team benchmark catalogues, and researcher blogs / vendor threat reports.

## Intended uses & limitations

Built for security research, red-team scenario design, taxonomy / benchmark work, and
trend analysis. It is **not** an exhaustive census: coverage skews toward
English-language, publicly-reported events, and `auto`-tier rows are bulk-ingested
without individual review — filter on `quality_tier` for higher-confidence subsets. See
the datasheet for full scope, collection method, and limitations.

## Licensing

Data is released under **CC BY-SA 4.0** overall (`license: cc-by-sa-4.0` above; see
`LICENSE-DATA` and `NOTICE-DATA`, which ship in this repository beside `incidents.jsonl`). Releases up to and including {last_cc_by_release} were published under CC BY 4.0 and stay under it. A subset of entries that
cite the **AIAAIC Repository** — those whose description derives from
AIAAIC's sheet (`description_source == "aiaaic"`) plus a smaller set of hand-curated
rows whose title and categorical facts derive from AIAAIC directly (current count
audited in `docs/SOURCE_LICENSES.md` §1.1, not restated here to avoid drift) —
is under the same licence as the dataset (CC BY-SA 4.0) and keeps its attribution obligation to
AIAAIC. Each such row carries a
machine-readable `content_license` field (`source`, `license`, `attribution`,
`obligations`) naming AIAAIC as the attribution target; redistributing or adapting
one of those rows' content should honor that row's attribution obligation to AIAAIC. A separate, open question about an EU/UK *sui generis* database right
over the AIAAIC extraction is tracked in `NOTICE-DATA` (shipped in this repository) and in the source
repository's `docs/SOURCE_LICENSES.md` (§1.1) and is **not** resolved by this row-level marker.

Rows sourced from the **OECD AI Incidents and Hazards Monitor (AIM)** carry a
narrower, separate obligation: `description` on those rows is reduced to
structural facts and a source link only (never AIM's LLM-generated
`summary`/`evidences`, machine output derived from copyrighted third-party
news of unresolved ownership). A small number of rows instead ship another
source's description, where that source won the merge; every OECD AIM-sourced
row carries a per-entry citation (`OECD (year), AI Incidents and Hazards
Monitor, url (accessed on date)`) regardless of which description it ships.
The `title` field is not covered by the reduction and remains an open
question, tracked at the same posture as the AIAAIC headline question above.
Exact per-row counts and the merge-precedence exceptions: `title`'s in
`NOTICE-DATA`; `description`'s in `docs/SOURCE_LICENSES.md`'s OECD AIM
summary-of-outcomes row (§1.5 covers the full licensing analysis), in the
source repository.

Rows sourced from the **hackingincidents.ai ledger** (Unsupervised Learning, Daniel Miessler)
carry a narrower attribution obligation: rows whose `source_id` starts with `HIAI-` (these
carry a row-level `content_license` source `hackingincidents`), and existing rows that
gained ledger references (references only, no row-level marker), carry facts and source links only; the ledger's quote, summary and other free text are not
reproduced. The operator publishes the data under the MIT licence (Copyright (c) 2025 Daniel
Miessler) and asks for the citation "hackingincidents.ai, Unsupervised Learning, accessed
`<date>`". See `NOTICE-DATA` (shipped in this repository) and `docs/SOURCE_LICENSES.md` §1.9 in the source repository.

Rows sourced from the **swarmproof/agent-postmortems** records (Swarm Proof) carry a CC BY 4.0
attribution obligation: rows whose `source_id` starts with `SWARMPROOF-` (these carry a
row-level `content_license` source `swarmproof`), and existing rows that gained swarmproof
references (references only, no row-level marker), carry structured facts and source links
only; the operator's narrative text, severity and other labels, and framework mappings are not
reproduced. The operator publishes the data under CC BY 4.0; the attribution string is
provisional ("agent-postmortems, Swarm Proof (github.com/swarmproof/agent-postmortems), CC BY
4.0") and the operator has not confirmed it. See `NOTICE-DATA` (shipped in this repository)
and `docs/SOURCE_LICENSES.md` §1.10 in the source repository.

The **`harm_severity`** field carries ratings from the **MIT AI Incident Tracker** (MIT AI Risk
Initiative, airisk.mit.edu/ai-incident-tracker), used with attribution under the CC BY 4.0 licence its
page declares; MIT has not confirmed that this covers the address they came from. A language model
assigned the ratings and nobody here has reviewed them. Do not compare them with `severity`: the scale,
method and purpose differ, and only entries that cite an AI Incident Database incident have them. Ten
of the 13 category names are based on the CSET AI Harm Taxonomy. See `NOTICE-DATA` (shipped in this repository)
and `docs/SOURCE_LICENSES.md` §1.12 in the source repository.

The seven domain names in **`mit_risk_domains`** are from the **MIT AI Risk Repository** (MIT AI Risk
Initiative, airisk.mit.edu/risks), CC BY 4.0. Credit: Slattery et al. (2026), "The AI risk repository",
*Patterns* 7(5), https://doi.org/10.1016/j.patter.2026.101517. The label on each incident comes from
the AI Incident Database (CC BY-SA 4.0). See `NOTICE-DATA` and `docs/SOURCE_LICENSES.md` §1.13.

**AVID**'s MIT copyright and permission notice (`NOTICE-DATA`; `docs/SOURCE_LICENSES.md`
§6.1) must likewise accompany copies of AVID-derived content.

`NOTICE-DATA`, `LICENSE-DATA`, `LICENSES/Apache-2.0.txt` and `LICENSES/CC-BY-4.0.txt` ship in this repository beside
`incidents.jsonl`, byte-identical to the source repository's files and listed in
`SHA256SUMS`. They carry the MITRE CVE Terms of Use notice, the AVID MIT notice, the
hackingincidents.ai MIT notice, the swarmproof/agent-postmortems CC BY 4.0 notice, the MIT AI Incident Tracker and
MIT AI Risk Repository CC BY 4.0 attributions, the Apache-2.0
notices for MITRE ATLAS and garak text, and the NVD API and GitHub Advisory Database (CC BY 4.0) notices, which must accompany any
copy of the rows they cover. Row-level `content_license` markers are a convenience, not
the mechanism: rows carrying NVD, GitHub Advisory Database or OSV text may carry none.

Two entries (identified in `NOTICE-DATA`) carried description text taken from the
**OWASP Gen AI Security Project incident round-ups** (**CC BY-SA 4.0**) in
earlier releases; they were rewritten in the project's own wording on
2026-10-13, after the release of that date; data from that release and every earlier release still carries the original text. Separately, five mapping files in the source
repository (`mappings/owasp_asi_top10.json`, `mappings/owasp_dsgai_2026.json`,
`mappings/owasp_llm_top10_2026.json`, `mappings/owasp_llm_top10_2025.json`,
`mappings/owasp_llm_2025_to_2026.json`) are
CC BY-SA 4.0 (the same licence as the dataset, with attribution to OWASP) for the OWASP codes, names or titles and (LLM files) description
text; they are not part of this dataset. The `ingest/` upstream snapshots in the source
repository keep their own upstream terms and are not shipped here. `NOTICE-DATA`
(shipped in this repository) is the authoritative account.

## Links

- **Code & issues:** <https://github.com/emmanuelgjr/genai_incidents>
- **Field reference:** [`docs/DATA_DICTIONARY.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/DATA_DICTIONARY.md)
- **Provenance, scope & limitations:** [`docs/DATASHEET.md`](https://github.com/emmanuelgjr/genai_incidents/blob/main/docs/DATASHEET.md)
- **Build provenance:** `build_manifest.json` (commit, build time, counts, taxonomy versions), `SHA256SUMS` (`sha256sum -c`) and the licence notice files `NOTICE-DATA`, `LICENSE-DATA`, `LICENSES/Apache-2.0.txt` and `LICENSES/CC-BY-4.0.txt` ship beside `incidents.jsonl` in this repository
- **Citation:** [`CITATION.cff`](https://github.com/emmanuelgjr/genai_incidents/blob/main/CITATION.cff) · DOI [10.5281/zenodo.20248675](https://doi.org/10.5281/zenodo.20248675) (Zenodo concept DOI, always resolves to the latest release)

**Licence:** data **CC-BY-SA-4.0**. AIAAIC-derived rows are under the same licence as the dataset and keep their attribution obligation to AIAAIC (row-level `content_license`). Terms that travel with other specific rows or files: rows or text derived from the CVE Program (CVE Terms of Use), AVID (MIT), the hackingincidents.ai ledger (MIT), the swarmproof/agent-postmortems records (CC BY 4.0) and MITRE ATLAS and garak (Apache-2.0) carry upstream copyright and permission notices, reproduced in `NOTICE-DATA`, which ships in this repository with `LICENSE-DATA`, `LICENSES/Apache-2.0.txt` and `LICENSES/CC-BY-4.0.txt`; the OWASP mapping files (CC BY-SA 4.0, not part of this dataset) are in the source repository. See Licensing above. Code Apache-2.0.
"""


# --- D182: uniform schema -------------------------------------------------
# The `datasets` JSON loader fixes its schema from the first ~10 MB block and
# fails on any key (or nested struct field) that first appears later. v2.14.0
# shipped a key (`disclosure_date`) first seen at byte 38.6 MB, so
# load_dataset() raised. Two defences, both derived from the data (not a list
# of known keys, so a future sparse key is covered):
#   1. every row carries the union of all keys, null where absent;
#   2. the card declares explicit `dataset_info.features`, so the loader does
#      not infer a type at all (a null-only first block would otherwise infer
#      the null type and fail on the first real value).

_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _merge_type(a, b, path):
    """Merge two inferred type descriptors; a None descriptor means 'only nulls seen'."""
    if a is None:
        return b
    if b is None:
        return a
    if isinstance(a, dict) and isinstance(b, dict):
        out = dict(a)
        for k, v in b.items():
            out[k] = _merge_type(out.get(k), v, f"{path}.{k}") if k in out else v
        return out
    if isinstance(a, list) and isinstance(b, list):
        return [_merge_type(a[0], b[0], path + "[]")]
    if a == b:
        return a
    if {a, b} == {"int64", "float64"}:
        return "float64"
    if {a, b} == {"date32", "string"}:
        return "string"   # D183: one non-date value keeps the whole field string
    raise SystemExit(f"[hf] field {path} has inconsistent types {a!r} vs {b!r}; "
                     "cannot publish a typed schema")


def _infer(v, path):
    if v is None:
        return None
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, int):
        return "int64"
    if isinstance(v, float):
        return "float64"
    if isinstance(v, str):
        # D183: a field whose non-null values ALL are full ISO dates is typed
        # date32 (merge turns any mix into string). Without this the loader
        # infers timestamp and rewrites "2026-05-11" as "2026-05-11 00:00:00".
        return "date32" if _ISO_DATE.fullmatch(v) else "string"
    if isinstance(v, list):
        t = None
        for x in v:
            t = _merge_type(t, _infer(x, path + "[]"), path + "[]")
        return [t]
    if isinstance(v, dict):
        return {k: _infer(x, f"{path}.{k}") for k, x in v.items()}
    raise SystemExit(f"[hf] unsupported value type {type(v).__name__} at {path}")


def _finalise(t):
    """Unseen element/leaf types (only nulls or empty lists) fall back to string."""
    if t is None:
        return "string"
    if isinstance(t, list):
        return [_finalise(t[0])]
    if isinstance(t, dict):
        return {k: _finalise(t[k]) for k in sorted(t)}
    return t


def infer_features(rows):
    """Union schema over all rows: {key: type descriptor}, keys sorted."""
    sch = {}
    for r in rows:
        for k, v in r.items():
            sch[k] = _merge_type(sch.get(k), _infer(v, k), k)
    return {k: _finalise(sch[k]) for k in sorted(sch)}


def _unify(v, t):
    """Fill missing struct fields with None, recursively, so the typed
    structures are uniform too (key order sorted)."""
    if v is None:
        return None
    if isinstance(t, dict):
        return {k: _unify(v.get(k), t[k]) for k in sorted(t)}
    if isinstance(t, list):
        return [_unify(x, t[0]) for x in v]
    if t == "float64" and isinstance(v, int) and not isinstance(v, bool):
        return float(v)
    return v


def uniform_rows(rows):
    feats = infer_features(rows)
    return [{k: _unify(r.get(k), feats[k]) for k in feats} for r in rows], feats


def _feature_lines(name, t, ind):
    """Lines (no newlines) declaring one named feature in dataset_info YAML."""
    pad = "  " * ind
    out = [f"{pad}- name: {name}"]
    if isinstance(t, list):
        t = t[0] if not isinstance(t[0], list) else None
        if t is None:
            raise SystemExit("[hf] nested list-of-list unsupported")
        if isinstance(t, str):
            return out + [f"{pad}  list: {t}"]
        out.append(f"{pad}  list:")
        for k in sorted(t):
            out += _feature_lines(k, t[k], ind + 2)
        return out
    if isinstance(t, dict):
        out.append(f"{pad}  struct:")
        for k in sorted(t):
            out += _feature_lines(k, t[k], ind + 2)
        return out
    return out + [f"{pad}  dtype: {t}"]


def features_yaml(feats, n):
    lines = ["dataset_info:", "  config_name: default", "  features:"]
    for k in sorted(feats):
        lines += _feature_lines(k, feats[k], 2)
    lines += ["  splits:", "    - name: train", f"      num_examples: {n}"]
    return chr(10).join(lines) + chr(10)


# --- HF-DATE: Parquet with an explicit schema ------------------------------
# `datasets` reads JSONL in ~10 MB chunks through pyarrow.json.read_json with
# NO schema, and casts to the card's features only afterwards. A chunk whose
# `date` values are all full YYYY-MM-DD is inferred as timestamp[s] and comes
# back as "YYYY-MM-DD 00:00:00"; the raw-file load fails outright. Which chunk
# is affected depends on where byte boundaries fall, so no JSONL-side change
# can be made safe. Parquet carries its schema, so nothing is inferred: the
# card's `configs.data_files` points here, and incidents.jsonl ships unchanged
# for line-oriented tools.

def _arrow_type(t):
    import pyarrow as pa
    if isinstance(t, dict):
        return pa.struct([pa.field(k, _arrow_type(t[k])) for k in sorted(t)])
    if isinstance(t, list):
        return pa.list_(_arrow_type(t[0]))
    return {"string": pa.string(), "int64": pa.int64(), "float64": pa.float64(),
            "bool": pa.bool_(), "date32": pa.date32()}[t]


def _py_value(v, t):
    """JSON value -> the Python value pyarrow expects for descriptor t."""
    if v is None:
        return None
    if isinstance(t, dict):
        return {k: _py_value(v.get(k), t[k]) for k in sorted(t)}
    if isinstance(t, list):
        return [_py_value(x, t[0]) for x in v]
    if t == "date32":
        import datetime
        return datetime.date.fromisoformat(v)
    return v


def write_parquet(rows, feats, path):
    import pyarrow as pa
    import pyarrow.parquet as pq
    schema = pa.schema([pa.field(k, _arrow_type(feats[k])) for k in sorted(feats)])
    cols = {k: [_py_value(r.get(k), feats[k]) for r in rows] for k in feats}
    table = pa.Table.from_pydict(cols, schema=schema)
    pq.write_table(table, path, compression="zstd", row_group_size=2000)


def build(out_dir: Path) -> tuple[int, Path]:
    # NOTE FOR WS3-T6 (invariant 7, `description_safe`) -- read before you
    # change the line that writes each row.
    #
    # Today this dumps each row of data/incidents.json VERBATIM, so the HF
    # export is a full dump, not a sanitized variant; invariant 7's gate is
    # "WS3-T6 done" and WS3-T6 is not done. When you implement the sanitized
    # variant, the natural shape is an allow-list projection of fields --
    # and an allow-list projection is EXACTLY how `tier` was lost from
    # incidents.min.json for three months (WS6-T9). `tier` is the only way a
    # consumer can select the landmark subset README tells them to cite; it
    # is a derived enum with no upstream text, so nothing about invariant 7
    # argues for dropping it.
    #
    # tests/test_landmark_distribution.py::test_huggingface_jsonl_carries_tier
    # will fail if it goes missing. Do not silence it -- fix the projection.
    # Rationale in docs/specs/WS6-T9-landmark-distribution-2026-09-18.md sec 4.
    raw = json.loads((DATA / "incidents.json").read_text(encoding="utf-8"))
    incidents = raw.get("incidents", [])
    # WS4-T2/D130: retracted (all CVEs REJECTED) and unverified (no confirmed
    # primary source) entries stay in data/incidents.json so their IDs
    # resolve, but are not published into downstream feeds.
    incidents = [e for e in incidents if stands(e)]
    incidents, feats = uniform_rows(incidents)
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl = out_dir / "incidents.jsonl"
    with jsonl.open("w", encoding="utf-8", newline="\n") as fh:
        for inc in incidents:
            fh.write(json.dumps(inc, ensure_ascii=False, sort_keys=True) + "\n")
    write_parquet(incidents, feats, out_dir / "incidents.parquet")
    n = len(incidents)
    disputed = sum(1 for e in incidents if e.get("status") == "disputed")
    # Invariant 6: the card's counts come from data/stats.json; the rows just
    # written are the independent path that must agree with it.
    stats_path = DATA / "stats.json"
    if stats_path.exists():
        st = json.loads(stats_path.read_text(encoding="utf-8"))
        if (st.get("incident_count"), st.get("disputed_count")) != (n, disputed):
            raise SystemExit(
                f"[hf] data/stats.json says incident_count={st.get('incident_count')} "
                f"disputed_count={st.get('disputed_count')} but the exported rows give "
                f"{n}/{disputed} -- run scripts/render_markdown.py")
    size_cat = ("n<1K" if n < 1_000 else "1K<n<10K" if n < 10_000
                else "10K<n<100K" if n < 100_000 else "100K<n<1M")
    card = CARD.format(count=f"{n:,}", disputed=f"{disputed:,}", version=(st.get("version") if stats_path.exists() else None) or raw.get("version", "?"),
                       last_cc_by_release=LAST_CC_BY_RELEASE, size_cat=size_cat, features_yaml=features_yaml(feats, n), repo="emmanuelgjr/genai-incidents",
                       taxonomy_versions=as_text(taxonomy_versions()))
    (out_dir / "README.md").write_text(card, encoding="utf-8", newline="\n")
    # v2.13.0 item 8: provenance + integrity ride with the upload (the whole
    # folder is pushed). Manifest first so the sums cover it.
    import export_integrity as ei
    # D172 R1: the licence notices ride with the rows they cover. Copied before
    # the manifest/sums so SHA256SUMS lists them; a missing source fails the build.
    ei.copy_notices(out_dir)
    ei.write_manifest(out_dir)
    ei.write_sums(out_dir, "*")
    return len(incidents), jsonl


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--push", action="store_true", help="upload to the Hugging Face Hub")
    ap.add_argument("--repo", default="emmanuelgjr/genai-incidents")
    args = ap.parse_args()

    n, jsonl = build(OUT)
    print(f"[hf] wrote {n} records -> {jsonl} (+ README.md)")

    if args.push:
        import os
        token = os.environ.get("HF_TOKEN")
        if not token:
            print("[hf] HF_TOKEN not set; skipping upload", file=sys.stderr)
            sys.exit(1)
        from huggingface_hub import HfApi
        api = HfApi(token=token)
        # Only create the repo if it doesn't exist yet. Calling create_repo on
        # every publish (even with exist_ok=True) hits HF's repo-create rate
        # limit and 429s on repeated/automated runs; the lightweight existence
        # check avoids that. upload_folder uses separate, higher limits.
        if not api.repo_exists(args.repo, repo_type="dataset"):
            api.create_repo(args.repo, repo_type="dataset")
        api.upload_folder(folder_path=str(OUT), repo_id=args.repo, repo_type="dataset")
        print(f"[hf] pushed to https://huggingface.co/datasets/{args.repo}")


if __name__ == "__main__":
    main()
