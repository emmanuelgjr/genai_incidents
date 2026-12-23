# Contributing

Thanks for helping grow this dataset. A few ground rules:

## Every incident needs a source

No exceptions. If you can't link to a public advisory, vendor post, news article, paper, or researcher writeup, the entry doesn't go in. Anonymous tips and "I heard about this" don't belong here — open an issue instead and the maintainer can chase it down.

## Taxonomy mapping

Map each entry to the four core per-incident taxonomy fields below, **where appropriate**. MAESTRO and VERIS are not contributor-set: MAESTRO is inherited only from certain upstream sources, and VERIS is computed automatically at export time — see TAXONOMIES.md. If an incident is purely a generic CVE in an LLM-adjacent component with no agentic dimension, leave `owasp_asi` empty rather than guessing.

- `owasp_llm`: OWASP Top 10 for LLM Applications 2026 — `LLM01`–`LLM10`
- `owasp_asi`: OWASP Top 10 for Agentic Applications (ASI) — `ASI01`–`ASI10`
- `nist_ai_rmf`: AI 100-1 subcategory codes (`GOVERN-1.1`, `MEASURE-2.7`, etc.) — pick the most relevant 1–4
- `mitre_atlas`: ATLAS technique IDs (`AML.T0051`, including subtechniques like `AML.T0051.001`)

## Workflow

1. Fork and branch.
2. Drop a JSON array into `ingest/<your_source>.json` and let the merger normalize it. Do not edit `data/*.json` by hand: the build writes those files. A file dropped under `ingest/` is not covered by this project's CC-BY-SA-4.0 grant: it keeps its upstream source's own terms (see `.reuse/dep5` and `docs/SOURCE_LICENSES.md`), so do not add one without recording those terms. Every row in such a file needs a stable upstream `source_id` (or a CVE id); a row with neither stops the merge with a `[FATAL] R20` error naming the file and the row (see `ingest/README.md`).
3. Run:
   ```bash
   python scripts/merge_and_dedupe.py
   python scripts/validate.py
   python scripts/render_markdown.py
   ```
4. Commit the regenerated `data/incidents.json`, `data/incidents.min.json`, and `INCIDENTS.md` alongside your changes.
5. Open a PR with a one-line summary of what was added/changed.

## Quality bar

- Descriptions: 1–3 sentences, factual, no editorializing.
- Severity should reflect the **demonstrated** impact, not the theoretical worst case. Use `Critical` only for CVSS ≥9.0 or evidence of in-the-wild exploitation with significant blast radius.
- For CVEs, always link the NVD page and the canonical vendor advisory.
- For researcher disclosures, link the original blog post — not just the news writeup.

## Don't

- Don't synthesize incidents you can't source.
- Don't paste long quoted blocks from the source articles — describe the incident in your own words, then link.
- Don't include incidents that are pure fairness/bias harms with no security primitive. Those belong in other databases (AIID, AVID full set) and aren't this dataset's scope.

## License

By contributing, you agree to license your contributions under the project's dual license: code under Apache-2.0 (`LICENSE`), data under CC-BY-SA-4.0 (`LICENSE-DATA`). Contributions are accepted under the same licences the project uses (inbound = outbound); this covers copies carrying the Apache-2.0 `LICENSE` and CC-BY-SA-4.0 `LICENSE-DATA`, while copies carrying the earlier MIT and CC-BY-4.0 files (releases up to and including v2.14.0) stay under the terms they carry. Only submit material you have the right to license that way: your own work, or text whose upstream terms you record (see `docs/SOURCE_LICENSES.md`). Two groups of files do not follow that grant and are governed by `.reuse/dep5` instead: drop-ins under `ingest/` (upstream terms), and the OWASP mapping files, which carry OWASP material under CC-BY-SA-4.0 with attribution to OWASP (`mappings/owasp_asi_top10.json`, `mappings/owasp_dsgai_2026.json`, `mappings/owasp_llm_top10_2026.json`, `mappings/owasp_llm_top10_2025.json`, `mappings/owasp_llm_2025_to_2026.json`). Contributions do not grant any right to use the project name beyond what `TRADEMARK.md` allows. See `NOTICE-DATA`.
