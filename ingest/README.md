# `ingest/`

Each `*.json` file here is a per-source aggregator output — a top-level JSON array of incident-shaped objects in a tolerant input schema (it doesn't need to match `schema/incident.schema.json` exactly; `scripts/merge_and_dedupe.py` normalizes on the way in).

## Adding a new source

1. Create `ingest/<source>.json` containing a JSON array of raw entries. Minimum per entry:

   ```jsonc
   {
     "source_id": "<unique-id-from-the-source>",
     "title": "...",
     "date": "YYYY-MM",
     "year": YYYY,
     "description": "...",
     "references": [{"url": "https://..."}]  // at least one URL required
   }
   ```

   All other fields (taxonomies, severity, etc.) are optional but encouraged.

   **Every row needs a stable upstream identity.** After normalization a row must carry at least one source id (`source_id`, or a `source_ids` / `extra_source_ids` list of strings) or at least one well-formed CVE id (`cve_id`, `cve_ids`). Without one, the INC-id would be keyed to nothing and re-minted on every build, so `merge_and_dedupe.py` stops with a `[FATAL] R20` error naming the ingest file, the row's title and its first reference URL (`_require_identity_key`). This is checked per row as the merger reads each file, so one keyless row from a new or changed ingest script fails `make build` and the weekly refresh; it does not skip the row. The id must be the upstream's own, and must not change between runs (a hash of today's text or a counter is not stable). Rows the normalizer already drops (for example: no `http` reference URL, a title under 5 characters, a description still under 20 characters after it is padded with the row's `impact` and title, no year) are never checked.

2. Run `python scripts/merge_and_dedupe.py` — the normalizer will:
   - Coerce to the canonical schema
   - Backfill MITRE ATLAS / NIST AI RMF from OWASP codes if you didn't provide them
   - Dedupe by CVE → reference URL → fuzzy title match
   - Assign stable `INC-NNNNN` IDs

3. Run `python scripts/validate.py` and `python scripts/render_markdown.py`.

## Current source files

| File | Source | Notes |
|---|---|---|
| `aiid_incidents.json` | AI Incident Database security-relevant subset | Some entries also reference vendor/research writeups for verification |
| `aiid_full.json` | AI Incident Database, via AIID's official weekly snapshot channel (`scripts/ingest_aiid_snapshot.py`, `make ingest-aiid`) | Facts + link only — title + structured facts (date/entities/MIT taxonomy); AIID's own narrative `description` is used only as an ephemeral classification signal, never persisted. See `docs/audits/WS0-T4-aiid-snapshot-swap-2026-07-18.md`. |
| `pins/aiid_mit_domain.json` | Frozen copy of `aiid_full.json`'s `mit-risk-domain:*` tags at commit `ae16b9b8` (`scripts/build_aiid_mit_domain_pin.py`) | Not a row source. The `corpus` classifier reads it instead of the live tags (D189-F1). Refreshes do not regenerate it; change it only under a ruling. |
| `atlas_incidents.json` | MITRE ATLAS case studies + adversarial-ML research cited in ATLAS | All entries map at least one ATLAS technique |
| `avid_owasp_incidents.json` | AVID + OWASP GenAI Project incident roundups | AVID taxonomy codes (`S/E/P-####`) preserved in `avid_categories` |
| `cve_incidents.json` | NVD-verified CVEs affecting AI/ML/LLM/agent stacks (2022-2026) | Every entry has a verified CVE ID and NVD URL |
| `research_incidents.json` | Researcher and vendor security blog disclosures | Embrace The Red, Tenable, Unit 42, etc. |
| `bounty_incidents.json` | HackerOne / huntr.dev / Bugcrowd disclosed AI bounties | _(may be present)_ |
| `arxiv_incidents.json` | arXiv + venue papers demonstrating concrete AI attacks | _(may be present)_ |
| `wave12_avid.json` | AVID (`avidml/avid-db`, MIT), via the GitHub tarball (`scripts/ingest_avid.py`, `make ingest-avid`) | CVE-derived and third-party reports only; the 556 automated garak scan results are excluded (INCLUSION.md section 3). MIT provenance per row in `content_license`. |
| `wave12_cvelistv5.json` | CVE Program record dump (`CVEProject/cvelistV5`, CVE ToU), AI-relevance filtered, huntr CNA tagged (`scripts/ingest_cvelistv5.py`, `make ingest-cvelistv5`) | New CVEs only; REJECTED records never emitted. Filter: `scripts/ai_relevance.py`. |
| `wave12_arxiv.json` | arXiv cs.CR metadata via OAI-PMH (CC0), deterministic attack-on-GenAI filter (`scripts/ingest_arxiv_oaipmh.py`, `make ingest-arxiv`) | Metadata only, never full text. Complements, does not reproduce, `arxiv_incidents.json`. |
| `wave13_hackingincidents.json` | hackingincidents.ai ledger (MIT), pinned STRIPPED snapshot `ingest/snapshots/hackingincidents/incidents.json` (only the fields the ingest reads; raw sha256 in the provenance file; `--from-file` also accepts the raw download, verified against that sha256) (`scripts/ingest_hackingincidents.py`, `make ingest-hackingincidents`, offline) | NEW rows only (186 at the 2026-11-24 snapshot). Facts + link: `quote`, `summary`, `confidence_reason` and `outcome` are never read into a row (D160); `description` is a deterministic template. Ledger rows already in the corpus (111: 70 by URL or AIID join, 41 by a hand-reviewed title match, `REVIEWED_MATCHES` in the script) are not rows here: they are in `wave13_hackingincidents.attach.json` (references added to the existing row by the merger's `_apply_reference_attachments`, which touches nothing else; the same file lists `fold_exempt_urls` so the ledger's per-actor splits of one vendor report are not URL-folded into one row). `.provenance.json` is the pin (sha256, fetched UTC, `updated`) and the measurements. |
| `wave14_swarmproof.json` | swarmproof/agent-postmortems (Swarm Proof; CC BY 4.0 as stated by the operator), release 2026.11.3, pinned STRIPPED snapshot `ingest/snapshots/swarmproof/incidents.json` (only the fields the ingest reads; the raw download's sha256 is verified against the digest GitHub reports for the release asset and recorded in the provenance file; `--from-file` also accepts the raw download, verified against that sha256) (`scripts/ingest_swarmproof.py`, offline; `--fetch` writes the raw bytes OUTSIDE the repository) | NEW rows only (79 at the 2026.11.3 pin, 77 of which reach the corpus: 2 carry a CVE id in the #88 suppress list, reported per record in the provenance `review`). Structured facts + link only (D200(2)): the operator's narrative text, labels (severity, status, confidence, attack vector, failure classes, tags) and framework mappings are never read; `description` is a deterministic template. Records whose event the corpus already holds (100 of 181: 105 attachments, 6 of the 100 `probable`) are not rows here: they are in `wave14_swarmproof.attach.json` (references added to the existing row by the merger's `_apply_reference_attachments`; the same file lists `fold_exempt_urls`). Every key candidate and every event no key can find is decided individually, by an AI agent under review, in `REVIEWED_MATCHES` / `REVIEWED_NEW` / `EXCLUDED` (INCLUSION.md gate 2: 2 excluded) or the run aborts. `.provenance.json` is the pin (tag, commit, sha256, fetched UTC) and the measurements and the per-record review. |
| `*.provenance.json` | Per-ingest provenance (release tag, hashes, window, yields, skipped-and-why) | Not sources: the merger reads them as zero rows. |
| `threat_reports_incidents.json` | Vendor TI reports (Anthropic, OpenAI, GTI, MSTIC, etc.) | Each named operation/actor is split into its own entry |
| `ai_attack_cases_2026.json` | Late-2026 attacks where AI was the attacker's tool or the target, checked against original reporting | 22 rows. No severity: no source rates these cases. `ai_attack_cases_2026.attach.json` adds sources to INC-17591. Evidence: `docs/audits/import-ai-attack-cases-2026-12-25.json` |

## Licensing of the files in `ingest/`

The `*.json` files here are third-party upstream snapshots, or hand-curated
records derived from third-party sources. **They stay under each upstream's own
terms.** They are not covered by this project's CC BY-SA 4.0 data grant
(`LICENSE-DATA`) or its Apache-2.0 code licence (`LICENSE`), and no specific
licence (CC0, CC BY or other) is claimed for them. Some hand-curated files also contain
the maintainers' own short summaries and links; the file as a whole is still
marked with the upstream terms. In `.reuse/dep5` they carry the identifier
`LicenseRef-upstream-terms` (explained in `LICENSES/LicenseRef-upstream-terms.txt`).
The terms per source, and what this project does with each, are in
[`docs/SOURCE_LICENSES.md`](../docs/SOURCE_LICENSES.md); the notices the upstreams
require to travel with copies are in [`NOTICE-DATA`](../NOTICE-DATA).
`UNKNOWN` in `docs/SOURCE_LICENSES.md` means no rights are claimed, not that rights
are granted.

Project-authored files here keep the project's licences: `*.provenance.json`
(per-ingest provenance), `_state/` (source-health and probe state) and this
`README.md`, and `cve_rejections.json` (D104), are CC BY-SA 4.0; `common.py` and `__init__.py` are Apache-2.0. The pinned MITRE
ATLAS snapshot `atlas/ATLAS-*.yaml` is Apache-2.0 (its own `.reuse/dep5` stanza).

`merge_and_dedupe.py` reads `ingest/*.json` only (`INGEST.glob("*.json")`), so this
`README.md` is never parsed as a source.

| File | Upstream | `docs/SOURCE_LICENSES.md` |
|---|---|---|
| `aiaaic_incidents.json`, `aiaaic_sheet_incidents.json` | AIAAIC Repository (CC BY-SA 4.0) | §1.1 |
| `aiid_full.json` | AI Incident Database, official snapshot | §1.2a |
| `aiid_incidents.json` | AI Incident Database, hand-curated rows | §1.2, §1.2a |
| `aiid_oecd_relationships.json` | AIID repo data file (ID and URL pairs) | §1.3 |
| `airi_navigator_incidents.json` | MIT FutureTech AIRI Navigator | §1.4 |
| `oecd_aim_full_incidents.json` | OECD AI Incidents and Hazards Monitor | §1.5 |
| `avid_owasp_incidents.json` | AVID (`AVID-*` rows) and OWASP Gen AI round-ups (`OWASP-*` rows) | §6.1, §1.6 |
| `research_incidents.json` | Researcher and vendor security blogs | §1.7 |
| `threat_reports_incidents.json` | Vendor threat-intelligence reports | §1.8 |
| `ai_attack_cases_2026.json`, `ai_attack_cases_2026.attach.json` | Victim notices, regulators, vendors and news | §1.11 |
| `cisa_kev.json` | CISA Known Exploited Vulnerabilities | §2.1 |
| `cve_incidents.json`, `cve_nvd_expanded.json` | NVD, GitHub Security Advisories, OSV | §2.2, §2.3, §2.4 |
| `cve_rejections.json` | CVE Program record state (cvelistV5); project-derived state (check dates, dispute signals), no CVE text, CC BY-SA 4.0 (D104) | §2.5 |
| `mit_harm_severity.json` | MIT AI Incident Tracker: model-generated harm ratings per AIID incident, attached to existing entries, never a row or an input to `severity` | §1.12 |
| `wave12_cvelistv5.json` | CVE Program (cvelistV5, CVE Terms of Use) | §6.2 |
| `atlas_full.json`, `atlas_incidents.json` | MITRE ATLAS (Apache-2.0) | §3.1 |
| `garak_probes.json` | NVIDIA garak | §3.3 |
| `promptfoo_plugins.json` | promptfoo | §3.4 |
| `cve_ai_curated.json` | ModelOriented/CVE-AI | §3.5 |
| `redteam_benchmarks.json` | Academic red-team benchmark citations | §4 |
| `arxiv_incidents.json`, `wave12_arxiv.json` | arXiv papers and cs.CR metadata | §6.3 |
| `wave12_avid.json` | AVID (`avidml/avid-db`, MIT) | §6.1 |
| `wave13_hackingincidents.json`, `.attach.json` | hackingincidents.ai ledger (MIT, facts + link only) | §1.9 |
| `wave14_swarmproof.json`, `.attach.json` | swarmproof/agent-postmortems (CC BY 4.0, facts + link only) | §1.10 |

## File order is load-bearing

`merge_and_dedupe.py` reads `ingest/*.json` in **sorted name order**, and a
reference-URL key goes to the first row that claims it. A new-source file that
sorts *before* an existing source can take that key from a grandfathered
multi-CVE entry and split it (measured 2026-10-03: ten entries, aborted by the
WS4-T19 split guard). New-source files therefore carry a `wave12_` prefix so
they sort after every existing source, and each new-source ingest skips any
row the merger would fold into an existing entry (`scripts/corpus_overlap.py`).
Keep both properties when adding a source.

## Re-running `ingest-cvelistv5` changes the data unless pinned

`make ingest-cvelistv5` with no arguments fetches the NEWEST baseline asset, so the output (and the
corpus) changes. The committed `wave12_cvelistv5.json` is pinned to release `cve_2026-10-03_1400Z`, asset
`2026-10-03_all_CVEs_at_midnight.zip.zip` (sha256 `2fa5d5e25b35...`, in the provenance file). To reproduce it
from a cached copy:

```
python scripts/ingest_cvelistv5.py --from-file ingest/_cache/cvelistv5/2026-10-03_all_CVEs_at_midnight.zip.zip     --release-tag cve_2026-10-03_1400Z
```

Run `make ingest-avid` first (cvelistV5 reads its AVID-to-CVE crosswalk), and against the pre-ingest corpus
(`git checkout <base> -- data/`): both scripts skip anything already in `data/incidents.json`.

## Don't

- Don't paste full HTML scrapes here. Summarize.
- Don't include entries without a verifiable URL.
- Don't worry about deduping against the rest of the dataset — the merger handles that.
