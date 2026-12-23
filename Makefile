.PHONY: feed-withdrawals guard-inputs benchmark-atlas self-check integrity verify-integrity package-manifest release-assets build validate lint-atlas atlas-fetch atlas-pin render merge install clean test stix taxii misp huggingface ingest-cve ingest-kev ingest-cve-rejections ingest-airi ingest-aiaaic ingest-aiid ingest-oecd-aim ingest-redteam ingest-avid ingest-hackingincidents ingest-swarmproof ingest-cvelistv5 ingest-arxiv ingest-all render-docs-stats check-stats-drift docs-data verify-docs-data check-dead-filters a11y id-contract

install:
	pip install -r requirements.txt

build: guard-inputs merge id-contract render render-docs-stats validate lint-atlas

# W1-4.1: refuse a well-formed SHORT merge input vs its previous committed version
# (baseline: $GENAI_OVERRIDE_BASELINE, else HEAD). Intended shrinks are acknowledged in
# data/input_shrink_acks.json. Offline; merge_and_dedupe.py enforces it again.
guard-inputs:
	python scripts/input_guard.py

# Published-ID contract (audit R06/R20/V1-N01/R17): every id in every v* tag is live or
# tombstoned, no duplicate ids, the high-water mark holds, a newly merged published id is
# acknowledged in data/id_merge_acks.json. Offline; needs full git history + tags.
# merge_and_dedupe.py enforces it again before its first write.
id-contract:
	python scripts/id_contract.py

test:
	pytest tests -q

# One pre-report command (W2): control bytes + mojibake, stats/live-doc drift, slim projection,
# declared-field delta vs origin/main, schema, doc-guard tests. Non-zero on any failure.
# `make self-check BASE=HEAD` names another baseline; `make self-check EXPORTS=1` also verifies the export trees.
self-check:
	python scripts/self_check.py --base-ref $(or $(BASE),origin/main) $(if $(EXPORTS),--with-exports,)

merge:
	python scripts/parse_existing.py
	python scripts/merge_and_dedupe.py

render:
	python scripts/render_markdown.py

# Template data/stats.json's counts into README/DATASHEET/site/CITATION.cff
# (WS6-T2, invariant 6). Reads stats.json written by `render`; never
# computes a count itself. Idempotent — safe to run every build.
render-docs-stats:
	python scripts/render_docs_stats.py

# CI gate for invariant 6: fails if any doc surface has drifted from
# data/stats.json, or carries a hardcoded total outside a stats:* marker.
check-stats-drift:
	python scripts/check_stats_drift.py

validate:
	python scripts/validate.py

# CI lint (v2.13.0 item 2): fails on any AML.* id in data/incidents.json or
# mappings/ that is absent from, or deprecated in, the pinned ATLAS release
# (mappings/mitre_atlas.json), and on a pin that no longer matches the committed
# snapshot under ingest/atlas/. Offline; part of `make build`.
lint-atlas:
	python scripts/lint_atlas_ids.py

# WS2-T1 / invariant 8: ATLAS ground-truth benchmark. Regenerates the block in
# docs/LABEL_QUALITY.md, then runs the CI gate (2-point F1 regression + doc drift).
benchmark-atlas:
	python scripts/benchmark_atlas.py --write-docs
	python scripts/benchmark_atlas.py --check

# NETWORK (not part of `make build`): pull the latest ATLAS release through
# ingest/common.py into ingest/atlas/ (+ sha256 provenance), then re-derive the
# pin offline. The monthly workflow .github/workflows/atlas-refresh.yml runs
# these, rebuilds, and opens a PR carrying the diff report.
atlas-fetch:
	python scripts/fetch_atlas.py

atlas-pin:
	python scripts/atlas_pin.py build --write

# CUT-TIME ONLY (not in `build`): append feed objects withdrawn since PREV_TAG to
# data/feed_withdrawals.json. Needs git tags; fails loudly without them.
feed-withdrawals: stix
	python scripts/feed_withdrawals.py --previous-tag "$(PREV_TAG)" --version "$(VERSION)" --date "$(DATE)" --reason "$(REASON)"

# STIX 2.1 bundle for threat-intel platforms (build artifact, not committed).
stix:
	python scripts/export_stix.py

# Static TAXII-compatible discovery document under docs/taxii2/ (Pages artifact, not committed).
taxii:
	python scripts/export_taxii.py

# MISP feed under docs/misp/ (Pages artifact, not committed).
misp:
	python scripts/export_misp.py

# WS6-T5: mirror data/incidents.min.json into docs/data/ (matching the Pages
# workflow), then split it into the trimmed core payload + lazy per-year
# detail shards the site actually fetches. Pages artifacts, not committed
# (see .gitignore) -- run this to reproduce docs/data/ for local testing.
docs-data:
	mkdir -p docs/data
	cp data/incidents.min.json docs/data/incidents.min.json
	python scripts/gen_docs_core_data.py
	python scripts/gen_site_feeds.py
	python scripts/gen_data_integrity.py

# CI gate: every served tree's SHA256SUMS must match the files it lists and
# list everything served, and its build_manifest.json must satisfy the schema.
# Run `make docs-data` (docs/data only) or `make integrity` (all three) first.
verify-docs-data:
	python scripts/verify_data_integrity.py

# v2.13.0 item 8: export the STIX bundle, the static TAXII collection and the
# MISP feed, then write build_manifest.json + SHA256SUMS into docs/data,
# docs/taxii2 and docs/misp (in that order: the sums must cover the exports).
# Release/export step only -- NOT part of `make build` (the manifest carries the
# commit, which cannot be inside committed files). Run `make docs-data` first
# for the site's core/detail shards if you want them hashed too.
integrity: stix taxii misp
	python scripts/gen_data_integrity.py
	python scripts/verify_data_integrity.py --require docs/data,docs/taxii2,docs/misp

verify-integrity:
	python scripts/verify_data_integrity.py

# The PyPI channel: stamp the package data with build_manifest.json (gitignored;
# hatch ships it via [tool.hatch.build] artifacts). publish.yml runs this before
# `python -m build`.
package-manifest:
	python scripts/export_integrity.py manifest --out src/genai_incidents/data/build_manifest.json

# The GitHub-release channel: dist/release/ = STIX bundle + TAXII/MISP zips +
# incidents.min.json + build_manifest.json + SHA256SUMS. release-assets.yml
# uploads it; run this to reproduce the upload locally.
release-assets: integrity
	python scripts/package_release_assets.py

# CI gate (WS6-T5 design pass): fails if a static filter <select> in
# docs/index.html (severity/corpus/quality) reads an incident field that is
# absent from EVERY row in docs/data/incidents.core.json -- the "Tier
# filter" defect class, where a control is offered but can never match
# anything. Run `make docs-data` first.
check-dead-filters: docs-data
	python scripts/check_dead_filters.py

# axe-core + Lighthouse accessibility gates + the 380px layout check
# (WS6-T5). Requires `make docs-data`, Node, and `npm install` in
# tests/a11y/ first; serves docs/ on :8123 for the duration of the checks.
a11y: docs-data
	python -m http.server 8123 --directory docs & \
	SERVER_PID=$$!; \
	sleep 1; \
	( cd tests/a11y && node check_axe.js http://127.0.0.1:8123/ \
	  && node check_lighthouse.js http://127.0.0.1:8123/ \
	  && node check_narrow_viewport.js http://127.0.0.1:8123/ ); \
	STATUS=$$?; \
	kill $$SERVER_PID; \
	exit $$STATUS

# Hugging Face dataset package (dist/hf/); add --push with HF_TOKEN set to upload.
huggingface:
	python scripts/export_huggingface.py

# Pull AI/ML/LLM/agent CVEs from NVD + GHSA + OSV.
# Output: ingest/cve_nvd_expanded.json
# Cached responses are stored under ingest/_cache/{nvd,ghsa,osv}/ so the
# script is restartable.  Requires `gh` CLI to be authenticated.
ingest-redteam:
	python scripts/ingest_redteam_benchmarks.py

ingest-cve:
	python scripts/ingest_cve_nvd_expanded.py

# Refresh the CISA Known Exploited Vulnerabilities snapshot.
# Output: ingest/cisa_kev.json
ingest-kev:
	python scripts/ingest_cisa_kev.py

# Record CVE Program state (PUBLISHED/REJECTED) for every corpus CVE so the merge
# can retract entries whose CVEs were REJECTED (WS4-T2). Full sweep is ~2 h at
# the 1 s/host default; routine runs pass --max-requests / --nvd-modified-days.
# Output: ingest/cve_rejections.json
ingest-cve-rejections:
	python scripts/ingest_cve_rejections.py

# Pull the MIT FutureTech AI Risk Navigator dataset (wraps AIID with extra
# taxonomy and authoritative incident dates).
# RETIRED 2026-10-13 (D108): the download has 404ed since 2026-05-31, so this is
# NOT part of ingest-all or the weekly refresh. Kept standalone only so a human
# can probe whether the site has returned: it exits non-zero WITHOUT touching the
# committed snapshot when it parses 0 entries. To revive AIRI, see the note on
# RETIRED_SOURCES in scripts/check_source_health.py.
# Output: ingest/airi_navigator_incidents.json
ingest-airi:
	python scripts/ingest_airi_navigator.py

# Pull the canonical AIAAIC Repository spreadsheet (~2,200 rows).
# Output: ingest/aiaaic_sheet_incidents.json
ingest-aiaaic:
	python scripts/ingest_aiaaic_sheet.py

# Scrape the OECD AI Incidents Monitor (10k+ pages from the sitemap).
# Cached under ingest/_cache/oecd_aim/ so the script is restartable.
# Override OECD_AIM_LIMIT to control how many URLs to fetch (0 = all).
# Output: ingest/oecd_aim_full_incidents.json
ingest-oecd-aim:
	python scripts/ingest_oecd_aim.py

# Pull AIID data from AIID's own sanctioned bulk-access channel (the
# official weekly snapshot at incidentdatabase.ai/research/snapshots/,
# served from R2) instead of the prohibited high-volume per-page scrape.
# Swap-half of WS0-T4 / decision D1 (2026-07-18). Never extracts
# reports.csv/reports.bson (the `reports.text` field is excluded from
# AIID's CC-BY-SA grant) and persists facts + link only -- see the
# script's module docstring and docs/audits/WS0-T4-aiid-snapshot-swap-2026-07-18.md.
# Output: ingest/aiid_full.json (+ ingest/aiid_full.provenance.json).
ingest-aiid:
	python scripts/ingest_aiid_snapshot.py

# Source-expansion wave 1 / wave 2 (docs/specs/source-expansion-evaluation.md
# section 5.3). Each target is one rate-limited fetch through ingest/common.py
# and writes a committed ingest/*.json; `make build` only ever reads those
# committed files. Deliberately NOT part of ingest-all or the weekly
# auto-refresh: adding them there is a separate decision. The wave12_ file
# prefix is load-bearing: merge_and_dedupe reads ingest/*.json in sorted name
# order and URL keys go to the first row that claims them, so new-source files
# must sort AFTER every existing source (see ingest/README.md).
#
# AVID (MIT): GitHub tarball of avidml/avid-db -> ingest/wave12_avid.json
ingest-avid:
	python scripts/ingest_avid.py

# hackingincidents.ai ledger (MIT; D159/D160/D161: facts + link only). OFFLINE rebuild
# from the pinned snapshot in ingest/snapshots/hackingincidents/ -- no network. Writes
# ingest/wave13_hackingincidents.json (new rows), .attach.json (references attached to
# existing rows) and .provenance.json. Same output whether run against the pre-ingest
# corpus or after it (idempotent). Re-pinning from the live site is the only network
# path, a deliberate and reviewed refresh that is not scheduled:
#   python scripts/ingest_hackingincidents.py --fetch
ingest-hackingincidents:
	python scripts/ingest_hackingincidents.py

# swarmproof/agent-postmortems (CC BY 4.0; D198/D200: structured facts + source links only). OFFLINE
# rebuild from the pinned stripped snapshot in ingest/snapshots/swarmproof/ -- no network. Writes
# ingest/wave14_swarmproof.json (new rows), .attach.json (references attached to existing rows) and
# .provenance.json. Re-pinning is the only network path, a deliberate and reviewed refresh that is not
# scheduled (the raw download goes OUTSIDE the repository, then is stripped and pinned offline):
#   python scripts/ingest_swarmproof.py --fetch --save-raw <dir outside the repo>
#   python scripts/ingest_swarmproof.py --from-file <dir>/incidents.raw.json --record-pin <UTC> \
#       --release-json <dir>/release.json --tree-json <dir>/tree.json
ingest-swarmproof:
	python scripts/ingest_swarmproof.py

# CVE Program record dump (CVE-TOU), AI-relevance filtered, huntr CNA tagged
# inside it. Streams the ~620 MB baseline asset to ingest/_cache/ (gitignored).
# Output: ingest/wave12_cvelistv5.json (+ .provenance.json)
ingest-cvelistv5:
	python scripts/ingest_cvelistv5.py

# arXiv cs.CR descriptive metadata via OAI-PMH (CC0), deterministic
# attack-on-GenAI filter. Output: ingest/wave12_arxiv.json (+ .provenance.json)
ingest-arxiv:
	python scripts/ingest_arxiv_oaipmh.py

# Refresh every external source. Heavy: NVD/GHSA, AIAAIC, AIID, OECD AIM. (AIRI retired, D108.)
ingest-all: ingest-cve ingest-kev ingest-cve-rejections ingest-aiaaic ingest-aiid ingest-oecd-aim
# D1/E1/WS0-T4 (2026-07-16): AIID's Terms of Use prohibit high-volume/bot
# access; scrape_aiid.py ran ThreadPoolExecutor(max_workers=12) against
# per-incident pages, an active ToS violation. Disabled here (stop-half of
# WS0-T4) and superseded by `ingest-aiid` above (swap-half, landed
# 2026-07-18). scripts/scrape_aiid.py is kept in the repo, unused except
# as a reused-function library for ingest_aiid_snapshot.py (TAXONOMY_RULES /
# severity_for / is_security_relevant); its own network-fetching main()
# must stay disabled here permanently.
#	python scripts/scrape_aiid.py

# data/incidents.json is deliberately NOT removed: it is the committed source of record for stable
# INC-ids (merge_and_dedupe recovers ids only from the previous corpus, and since W1-IDC refuses to
# build when data/id_high_water.json exists but data/incidents.json is missing). The other three
# are regenerated by `make build` from it (incidents.min.json by merge, INCIDENTS.md by render) or
# untracked scratch (legacy_consolidated.json).
clean:
	rm -f data/incidents.min.json data/legacy_consolidated.json INCIDENTS.md
