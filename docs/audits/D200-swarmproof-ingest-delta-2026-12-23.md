# D200: swarmproof/agent-postmortems ingest, field-level delta (facts and source links only, D200(2))

**Date:** 2026-12-23 · **Author:** WS4 pipeline-engineer · **Base:** `main` d2e500f6 · **Branch:** `ws4/d200-swarmproof-ingest-2026-12-23` · **Status:** DATED RECORD, **do-not-regenerate** (supersede with a dated update; do not rewrite). Working agreements 2 and 6: every delta below is enumerated; anything not listed is a defect. Machine output: `docs/audits/D200-swarmproof-ingest-delta-2026-12-23.json` (the per-row table and the self-test); the generator is `docs/audits/D200-swarmproof-ingest-delta-2026-12-23.py`.

## 1. Verdict (first)

The ingest adds **82 new rows** (INC-17624 to INC-17705, appended after the base high-water mark INC-17623) and attaches **95 of the 181 upstream records** to rows the corpus already holds (99 reference attachments on 99 existing rows). Those 99 rows change in exactly three fields (`references`, `updated`, `last_seen`); the other 15,975 base rows are byte-identical (per-entity compare over every field, section 5). No row is removed, no id is reused, `id_deprecations.json` is untouched, `added` is unchanged on every existing row, and 0 deltas are undeclared. All 181 records are accounted for: 95 attached + 84 emitted as rows + 2 excluded = 181; of the 84 emitted rows, 82 reach the corpus and 2 are dropped by the #88 suppress list before dedupe (section 7).

Four things the reviewer should weigh, stated plainly:

(a) **Event-level recall of the join is not 100% and is not measured.** 34 of the 95 attachments have no shared key with their target (a person matched them by reading both rows); the key matcher alone found a candidate for 69 of 181 records. Records with neither a key candidate nor a reviewed match became new rows, so some of the 84 are likely duplicates of rows held under different wording (for the hackingincidents.ai ingest, a seeded sample of 30 found 2 duplicates and the gate's sample of 40 found 1). A seeded sample of the new rows is the check: mine (section 9b, 30 rows, a different route from the adjudication) found 0 duplicates, upper bound 11.4%; the gate's sample is the real one.
(b) **`corpus` is `security` on all 82 new rows, and for 42 of them that is the classifier's fall-through default, not a rule hit** (`label_method.corpus` `default`; 40 are `rule`). The classifier's only other value, `ai-harm`, needs a bias or fairness keyword that these records do not carry. Likewise `attack_vector` is `other` on 51 of 82 (`default`: 51). Severity is `Medium` on all 82 (the build default, no upstream severity read).
(c) **Two defects in my own first build were found and fixed before this record** (section 10): the description template's word "source" tripped the corpus keyword `rce` and made every new row `security` by rule (found by reading the distribution, not by a check); and re-running `ingest_hackingincidents.py` against the new corpus turned 19 ledger rows into attachments (found by its byte-for-byte rebuild test on the first full-suite run).
(d) **Premises in the brief that did not hold** are listed in section 11.

## 2. Method

- **Control.** The base tree (`main` d2e500f6) was built end to end in this worktree before any change (guard-inputs, parse_existing, merge_and_dedupe, id-contract, render_markdown, render_docs_stats, validate, lint-atlas: the equivalent of `make build`, which is not installed on this machine). `git status --porcelain` was clean afterwards, so the committed `data/incidents.json` IS the control rebuild; a copy was taken and its sha256 is `993cd98890b049c2...` (16,074 rows, `incident_count` 16,033, high-water 17,623, 1,065 tombstoned).
- **Branch rebuild.** The same eight steps on the branch tree, twice (section 9), then the tool: `python -I docs/audits/D200-swarmproof-ingest-delta-2026-12-23.py --control <control copy> --base-hwm 17623 --build-date 2026-12-23 --selftest --out-json ... --out-md ...`.
- **Independence (agreement 6(b)).** The tool derives the expected change on each attached row from `ingest/wave14_swarmproof.attach.json` with its OWN URL normaliser (scheme and `www.` stripped, fragment dropped, host and path lower-cased, query kept verbatim), not `merge_and_dedupe.normalize_url`, and compares the result with the built row field by field. A disagreement between the two normalisers would show as an error; there is none on this data.
- **Aggregates are not trusted (6(d)).** Every row present on both sides is compared on every field; the totals above are consequences of that comparison, not inputs to it.

## 3. Entry count and ID set

| | control (base d2e500f6) | branch | delta |
|---|---|---|---|
| rows in `data/incidents.json` | 16,074 | 16,156 | +82 |
| `incident_count` (stats.json) | 16,033 | 16,115 | +82 |
| new INC ids | | INC-17624 to INC-17705 (82, contiguous, after the base high-water 17623; `data/id_high_water.json` 17623 -> 17705) | |
| removed ids | | 0 | |
| `data/id_deprecations.json` | | unchanged (git diff empty) | 0 |
| `retracted_count` / `unverified_count` / `disputed_count` | 29 / 12 / 22 | 29 / 12 / 22 | 0 |

IDs are append-only (invariant 9): the new ids are the next 82 integers after INC-17623; no existing id moved. The 2 emitted rows the #88 suppress list drops never receive an id.

## 4. Stats and derived surfaces

`data/stats.json` changes, complete: `generated` 2026-12-20 -> 2026-12-23; `incident_count` 16033 -> 16115 (no nested block changes: `landmark_count` and the distributions in `INCIDENTS.md` and the shards derive from the rows). Derived by the normal build, nothing hand-edited: `INCIDENTS.md`; `data/incidents.min.json` and its mirrors `docs/data/incidents.min.json` and `src/genai_incidents/data/incidents.min.json`; year shards `docs/incidents/2021.md` (references on attached rows), `2023.md`, `2024.md`, `2025.md`, `2026.md`; `docs/charts/*.svg`; the `stats:` markers in `README.md`, `docs/DATASHEET.md` and `docs/index.html`. `scripts/check_stats_drift.py` and `scripts/check_live_docs.py`: clean.

## 5. Existing rows that changed (99), field by field

Per-entity comparison of the two `data/incidents.json` files (every key of every row at both sides): the changed-field sets are `['last_seen', 'references', 'updated']` on 99 rows; the other 15,975 rows compare equal on every field.

**Intended and justified.** `references`: the upstream record's page (`https://github.com/swarmproof/agent-postmortems/blob/2026.11.3/incidents/<id>.yaml`) plus every source URL not already on the row (by the merger's normaliser; AIID cite URLs are never added) are appended; the existing references keep their order and are an exact prefix of the new list on every row (checked per row). 348 references are added in total. `updated` and `last_seen` are set to the build date (2026-12-23) by `_apply_history` because `references` is a content field (the mechanism that bumps them on any refresh). `added` is unchanged on every row (invariant 4). Severity, date, title, description, attack_vector, corpus, tier, quality_tier, taxonomy fields, tags, source_ids, cve_ids: no change on any of the rows. Nothing about the new references is a claim about the row: they are links, and the attachment of a link to a row is the join decision of section 6.

| row | refs before -> after | `updated` before -> after | attached from (record slugs) | refs added |
|---|---|---|---|---|
| INC-00196 | 10 -> 14 | 2026-12-14 -> 2026-12-23 | 2026-grok-bankr-morse-wallet-drain | 4 |
| INC-00668 | 1 -> 3 | 2026-10-06 -> 2026-12-23 | 2026-aws-bedrock-agentcore-god-mode | 2 |
| INC-00824 | 3 -> 6 | 2026-06-10 -> 2026-12-23 | 2026-programdata-writable-config-ai-coding-tools-windows | 3 |
| INC-00924 | 9 -> 12 | 2026-10-29 -> 2026-12-23 | 2025-echoleak-m365-copilot | 3 |
| INC-00990 | 5 -> 6 | 2026-06-10 -> 2026-12-23 | 2026-fastgpt-agent-sandbox-unauthenticated-code-server | 1 |
| INC-01063 | 1 -> 6 | 2026-10-06 -> 2026-12-23 | 2026-bragjack-extension-hijacks-browser-ai-assistants | 5 |
| INC-01297 | 5 -> 8 | 2026-10-06 -> 2026-12-23 | 2026-langflow-csv-agent-python-repl-rce | 3 |
| INC-01623 | 3 -> 6 | 2026-10-06 -> 2026-12-23 | 2026-paperclip-import-authz-bypass-unauthenticated-rce | 3 |
| INC-02141 | 3 -> 4 | 2026-06-10 -> 2026-12-23 | 2025-anthropic-slack-mcp-exfiltration | 1 |
| INC-02285 | 3 -> 6 | 2026-11-29 -> 2026-12-23 | 2025-amazon-q-wiper-supply-chain | 3 |
| INC-02327 | 4 -> 7 | 2026-12-14 -> 2026-12-23 | 2025-cursor-support-bot-fake-policy | 3 |
| INC-02373 | 1 -> 3 | 2026-05-30 -> 2026-12-23 | 2025-comet-browser-screenshot-injection | 2 |
| INC-02426 | 7 -> 9 | 2026-12-14 -> 2026-12-23 | 2025-gtg1002-ai-orchestrated-espionage | 2 |
| INC-02435 | 4 -> 5 | 2026-10-29 -> 2026-12-23 | 2025-claude-code-dns-exfiltration | 1 |
| INC-02456 | 1 -> 4 | 2026-10-29 -> 2026-12-23 | 2025-cline-markdown-image-exfiltration | 3 |
| INC-02467 | 5 -> 6 | 2026-07-04 -> 2026-12-23 | 2025-cursor-cli-sensitive-file-case-bypass-rce | 1 |
| INC-02592 | 9 -> 12 | 2026-10-06 -> 2026-12-23 | 2025-framelink-figma-mcp-rce | 3 |
| INC-02613 | 1 -> 3 | 2026-10-29 -> 2026-12-23 | 2025-github-mcp-private-repo-leak | 2 |
| INC-02632 | 3 -> 5 | 2026-07-31 -> 2026-12-23 | 2025-gemini-cli-file-deletion | 2 |
| INC-02789 | 1 -> 3 | 2026-10-06 -> 2026-12-23 | 2025-google-jules-zombai-rce | 2 |
| INC-02840 | 3 -> 7 | 2026-07-31 -> 2026-12-23 | 2025-replit-prod-db-deletion | 4 |
| INC-02948 | 9 -> 10 | 2026-06-10 -> 2026-12-23 | 2025-neuron-ai-mysql-write-tool-destructive-sql | 1 |
| INC-03010 | 1 -> 4 | 2026-07-04 -> 2026-12-23 | 2025-openhands-lethal-trifecta-rce | 3 |
| INC-03034 | 8 -> 12 | 2026-07-31 -> 2026-12-23 | 2026-pocketos-cursor-db-deletion | 4 |
| INC-03368 | 1 -> 4 | 2026-10-29 -> 2026-12-23 | 2025-whatsapp-mcp-tool-poisoning | 3 |
| INC-03529 | 2 -> 5 | 2026-12-14 -> 2026-12-23 | 2024-air-canada-chatbot-liability | 3 |
| INC-03631 | 3 -> 6 | 2026-12-14 -> 2026-12-23 | 2024-dpd-chatbot-rogue | 3 |
| INC-04007 | 4 -> 6 | 2026-12-14 -> 2026-12-23 | 2024-nyc-mycity-chatbot-illegal-advice | 2 |
| INC-04559 | 4 -> 6 | 2026-10-06 -> 2026-12-23 | 2023-chevrolet-dealer-chatbot-1usd | 2 |
| INC-08180 | 6 -> 8 | 2026-12-14 -> 2026-12-23 | 2024-mcdonalds-ibm-drivethru-ended | 2 |
| INC-09262 | 4 -> 9 | 2026-06-10 -> 2026-12-23 | 2026-check-point-agent-frameworks-post-injection-exploitation | 5 |
| INC-09401 | 6 -> 11 | 2026-10-06 -> 2026-12-23 | 2026-check-point-agent-frameworks-post-injection-exploitation | 5 |
| INC-09952 | 4 -> 9 | 2026-06-10 -> 2026-12-23 | 2026-check-point-agent-frameworks-post-injection-exploitation | 5 |
| INC-13479 | 2 -> 4 | 2026-10-06 -> 2026-12-23 | 2026-daytona-sandbox-git-clone-tls-credential-leak | 2 |
| INC-13493 | 3 -> 6 | 2026-07-02 -> 2026-12-23 | 2026-claude-code-ci-hf-exfiltration | 3 |
| INC-14302 | 12 -> 14 | 2026-12-14 -> 2026-12-23 | 2026-jadepuffer-agentic-ransomware | 2 |
| INC-15042 | 5 -> 9 | 2026-10-04 -> 2026-12-23 | 2026-kiro-powers-recommendation-url-exfiltration | 4 |
| INC-16431 | 6 -> 14 | 2026-10-13 -> 2026-12-23 | 2026-litellm-mcp-auth-bypass-kestra-workflow-rce-cisa-kev | 8 |
| INC-16573 | 3 -> 6 | 2026-10-29 -> 2026-12-23 | 2026-nemoclaw-ollama-template-poisoning | 3 |
| INC-16643 | 6 -> 9 | 2026-10-04 -> 2026-12-23 | 2026-flowise-custom-js-sandbox-escape-rce | 3 |
| INC-16704 | 6 -> 10 | 2026-10-06 -> 2026-12-23 | 2026-gitspawn-git-config-coding-agent-rce | 4 |
| INC-16975 | 6 -> 9 | 2026-10-06 -> 2026-12-23 | 2026-deepseek-harness-sandbox-self-disable | 3 |
| INC-17148 | 3 -> 8 | 2026-10-13 -> 2026-12-23 | 2026-langflow-auto-login-code-validation-rce-kev-exploitation | 5 |
| INC-17230 | 1 -> 6 | 2026-12-14 -> 2026-12-23 | 2026-openai-eval-sandbox-escape-huggingface | 5 |
| INC-17248 | 1 -> 6 | 2026-12-14 -> 2026-12-23 | 2026-anthropic-claude-eval-escapes | 5 |
| INC-17249 | 1 -> 6 | 2026-12-14 -> 2026-12-23 | 2026-anthropic-claude-eval-escapes | 5 |
| INC-17250 | 1 -> 6 | 2026-12-14 -> 2026-12-23 | 2026-anthropic-claude-eval-escapes | 5 |
| INC-17251 | 1 -> 5 | 2026-12-14 -> 2026-12-23 | 2026-aisi-cyber-eval-unsanctioned-agent-actions | 4 |
| INC-17258 | 1 -> 4 | 2026-12-14 -> 2026-12-23 | 2026-openclaw-gym-api-authz-deletion | 3 |
| INC-17261 | 5 -> 8 | 2026-12-14 -> 2026-12-23 | 2026-taiwan-nuclear-agency-autonomous-attack | 3 |
| INC-17263 | 1 -> 5 | 2026-12-14 -> 2026-12-23 | 2026-meta-eval-escape-irregular | 4 |
| INC-17270 | 3 -> 6 | 2026-12-14 -> 2026-12-23 | 2026-aurora-ransomware-cursor-agent-esxi | 3 |
| INC-17274 | 1 -> 6 | 2026-12-14 -> 2026-12-23 | 2026-openai-agents-dsewiki-flood | 5 |
| INC-17275 | 4 -> 6 | 2026-12-14 -> 2026-12-23 | 2026-thai-finance-ministry-hermes-agent | 2 |
| INC-17277 | 1 -> 6 | 2026-12-14 -> 2026-12-23 | 2026-codex-gpt-5-6-sol-home-directory-deletion | 5 |
| INC-17279 | 1 -> 5 | 2026-12-14 -> 2026-12-23 | 2026-gemini-3-5-production-code-purge-fabricated-recovery | 4 |
| INC-17285 | 1 -> 6 | 2026-12-14 -> 2026-12-23 | 2026-cline-cli-npm-unauthorized-publish-openclaw | 5 |
| INC-17294 | 3 -> 6 | 2026-12-14 -> 2026-12-23 | 2026-aepd-first-agentic-ai-data-breach | 3 |
| INC-17299 | 1 -> 5 | 2026-12-14 -> 2026-12-23 | 2026-google-gemini-irregular-eval-unauthorized-access | 4 |
| INC-17305 | 1 -> 8 | 2026-12-14 -> 2026-12-23 | 2026-openai-agent-services-australia-medicare-statistics-portal | 7 |
| INC-17310 | 1 -> 7 | 2026-12-14 -> 2026-12-23 | 2026-zcode-silent-workspace-snapshot-upload | 6 |
| INC-17314 | 1 -> 4 | 2026-12-14 -> 2026-12-23 | 2026-claude-code-windows-junction-48k-file-deletion | 3 |
| INC-17323 | 1 -> 5 | 2026-12-14 -> 2026-12-23 | 2026-pixelleak-coding-agent-image-exposure | 4 |
| INC-17336 | 1 -> 6 | 2026-12-14 -> 2026-12-23 | 2026-anthropic-unintended-model-actions | 5 |
| INC-17344 | 4 -> 7 | 2026-12-14 -> 2026-12-23 | 2026-norforge-cairn-agent-panels | 3 |
| INC-17348 | 1 -> 5 | 2026-12-14 -> 2026-12-23 | 2026-bmw-toronto-chatbot-buyback-offer-revoked | 4 |
| INC-17350 | 1 -> 5 | 2026-12-14 -> 2026-12-23 | 2026-cert-in-ai-agents-indian-orgs | 4 |
| INC-17352 | 1 -> 7 | 2026-12-14 -> 2026-12-23 | 2026-meta-muse-marketplace-address-disclosure | 6 |
| INC-17354 | 1 -> 5 | 2026-12-14 -> 2026-12-23 | 2026-wikimedia-openai-rogue-agent-edits | 4 |
| INC-17356 | 3 -> 8 | 2026-12-14 -> 2026-12-23 | 2026-storm-0940-artex-connectwise-supply-chain | 5 |
| INC-17357 | 8 -> 11 | 2026-12-14 -> 2026-12-23 | 2026-artex-claude-code-korea-bank-breach | 3 |
| INC-17359 | 1 -> 4 | 2026-12-14 -> 2026-12-23 | 2026-openai-research-model-research-org-internal-systems | 3 |
| INC-17362 | 1 -> 6 | 2026-12-14 -> 2026-12-23 | 2026-cathedral-ai-agents-anthropic-third-party-systems-access | 5 |
| INC-17368 | 3 -> 8 | 2026-12-14 -> 2026-12-23 | 2026-chainalysis-agentic-intrusion-breach | 5 |
| INC-17370 | 1 -> 8 | 2026-12-14 -> 2026-12-23 | 2026-openai-agents-rubygems-package-flood | 7 |
| INC-17372 | 1 -> 5 | 2026-12-14 -> 2026-12-23 | 2026-openai-research-models-upload-files-to-cite | 4 |
| INC-17376 | 1 -> 5 | 2026-12-14 -> 2026-12-23 | 2026-openai-research-model-leaked-api-keys-fabricated-figures | 4 |
| INC-17377 | 1 -> 6 | 2026-12-14 -> 2026-12-23 | 2026-tencent-cloud-agent-fleet-amap-scraping | 5 |
| INC-17378 | 1 -> 4 | 2026-12-14 -> 2026-12-23 | 2026-openai-research-model-government-statistics-authz-bypass | 3 |
| INC-17379 | 1 -> 4 | 2026-12-14 -> 2026-12-23 | 2026-openai-research-model-sepolia-wallet-spend | 3 |
| INC-17381 | 1 -> 5 | 2026-12-14 -> 2026-12-23 | 2026-workos-artex-agent-sandbox-escape-breach | 4 |
| INC-17386 | 2 -> 10 | 2026-12-14 -> 2026-12-23 | 2026-binance-internal-ai-tool-lateral-movement | 8 |
| INC-17394 | 1 -> 4 | 2026-12-14 -> 2026-12-23 | 2026-trajectory-epoch-evaluation-live-site | 3 |
| INC-17399 | 2 -> 5 | 2026-11-26 -> 2026-12-23 | 2026-cairn-cl-sta-1238-autonomous-intrusions | 3 |
| INC-17448 | 2 -> 6 | 2026-11-26 -> 2026-12-23 | 2026-storm-3168-jadepuffer-azure-service-principals | 4 |
| INC-17454 | 2 -> 5 | 2026-11-26 -> 2026-12-23 | 2026-wiz-cirt-ai-agent-multicloud-intrusion-kafka-ui | 3 |
| INC-17457 | 2 -> 5 | 2026-11-26 -> 2026-12-23 | 2026-anthropic-gtg-10007-chinese-exploit-foundry | 3 |
| INC-17458 | 2 -> 5 | 2026-11-26 -> 2026-12-23 | 2026-anthropic-gtg-20006-russian-espionage-agentic | 3 |
| INC-17460 | 3 -> 6 | 2026-11-26 -> 2026-12-23 | 2026-anthropic-gtg-50014-shinyhunters-agentic-extortion | 3 |
| INC-17461 | 2 -> 5 | 2026-11-26 -> 2026-12-23 | 2026-anthropic-gtg-50020-ai-vendor-sandbox-campaign | 3 |
| INC-17475 | 2 -> 7 | 2026-11-26 -> 2026-12-23 | 2026-papercut-ai-agent-swarm-mass-exploitation | 5 |
| INC-17479 | 2 -> 5 | 2026-11-26 -> 2026-12-23 | 2026-unit42-ai-agent-enterprise-intrusion-10-hours | 3 |
| INC-17492 | 2 -> 4 | 2026-11-26 -> 2026-12-23 | 2026-cyberxero-iab-claude-code-agents | 2 |
| INC-17496 | 4 -> 6 | 2026-11-26 -> 2026-12-23 | 2026-ai-agents-ecommerce-skimmer-campaign | 2 |
| INC-17498 | 2 -> 5 | 2026-11-26 -> 2026-12-23 | 2026-deepseek-hermes-autonomous-campaign | 3 |
| INC-17500 | 2 -> 5 | 2026-11-26 -> 2026-12-23 | 2026-symantec-skynet-llmjacking-attack-agent-honeypot | 3 |
| INC-17516 | 3 -> 5 | 2026-11-26 -> 2026-12-23 | 2026-gtig-ai-developed-zeroday | 2 |
| INC-17521 | 2 -> 4 | 2026-11-26 -> 2026-12-23 | 2026-anthropic-gtg-15001-dating-app-persona-fraud | 2 |
| INC-17522 | 2 -> 5 | 2026-11-26 -> 2026-12-23 | 2026-anthropic-gtg-50029-french-hacktivist-subagents | 3 |

## 6. The join: 181 records = 95 attached + 84 new + 2 excluded

**Attached (95 records, 99 attachments).** By evidence: 61 share at least one key with the row they attach to (AIID id, OECD id, CVE id or a normalised source URL; combinations: url 32; cve+url 18; aiid+url 8; cve 2; oecd+url 1) and each was confirmed by reading both rows; 34 share no key with it and were matched by reading the rows (subject, date, numbers). Confidence as recorded in the script: 92 `certain`, 3 `probable` (2026-bragjack-extension-hijacks-browser-ai-assistants, 2026-openai-research-models-upload-files-to-cite, 2026-papercut-ai-agent-swarm-mass-exploitation). Level: 92 event, 3 report (the 2 umbrella records `2026-check-point-agent-frameworks-post-injection-exploitation` and `2026-anthropic-claude-eval-escapes` attach to three rows each; `2026-bragjack-extension-hijacks-browser-ai-assistants` shares CVE-2026-0628 with INC-01063 and is a broader disclosure). Where the corpus holds one event under several INC ids the AIID-sourced row (else the lowest id) is the target and the twins are listed in the provenance `alternates`.

The three events the D198 evaluation named as known positives: INC-00924 (EchoLeak) and INC-02592 (Framelink) are found by CVE and URL; INC-17336 (AIID-1751) is **not** found by any key (the record cites no AIID id) and was matched by reading the row's title and the record's sources, i.e. it is one of the reviewed-only matches.

**New rows (84).** Every one of them was run through the key matcher and through two near-title passes over the corpus (idf-weighted title and description token overlap within 75 days; every candidate they listed was read); 5 of them share a key with a corpus row and were judged a DIFFERENT event (recorded in `REVIEWED_NEW` with the reason):

- `2026-anthropic-gtg-84006-mek-impersonation-agent`: shares only the Anthropic September 2026 threat-intelligence report URL with the per-operation HIAI rows (GTG-10007, -20006, -30004, ...); none of the corpus rows names GTG-84006 or the account-cloning event.
- `2026-gtig-multi-agent-credential-harvesting-six-hours`: shares only the GTIG report URL with the 'Recon' framework row INC-17466 (23,800 secrets, exposed framework); the six-hour multi-agent credential-harvesting event is not among the HIAI rows read.
- `2026-mcphub-missing-authz-server-config-rce`: shares only the v0.12.15 release page with INC-08513 (a different MCPHub advisory, GHSA-wf8q-...).
- `2026-openai-frontier-training-microvm-escape-covert-channel`: its CVE-2026-24834 is the Kata Containers infrastructure CVE held as INC-09393 (a different event); the CVE is not carried as cve_ids so the merger does not fold the two.
- `2026-openclaw-email-deletion-context-compaction`: shares only a TechCrunch article with INC-01411 (a different Meta incident); this is the OpenClaw email-deletion event.

The URLs such a row shares with a corpus row, and the URLs two new rows share (the source's own report-level splits: the OpenAI misalignment-report cluster, the Anthropic and Google threat-intelligence reports), go to `fold_exempt_urls` (7 URLs) so the merger does not URL-fold them. Proof that the exemption is what keeps them apart: `tests/test_ingest_swarmproof.py::test_fold_exempt_url_keeps_a_new_row_apart_from_the_corpus_row_it_shares_a_url_with` folds the pair without it and keeps it apart with it.

**CVEs not carried as `cve_ids` (merger CVE key would fold distinct events):**

- `2025-agenthopper-self-propagating-coding-agent-injection`: CVE-2025-53773 (carried by 2025-github-copilot-autoapprove-rce); the id stays in the row's description text.
- `2026-microsoft-litellm-ragflow-kestra-control-plane-intrusions`: CVE-2026-49869 (carried by 2026-litellm-mcp-auth-bypass-kestra-workflow-rce-cisa-kev); the id stays in the row's description text.
- `2026-openai-frontier-training-microvm-escape-covert-channel`: CVE-2026-24834 (held by corpus row INC-09393); the id stays in the row's description text.
- `2026-poellm-botnet-litellm-mcp-endpoints-cryptomining`: CVE-2026-42271, CVE-2026-48710 (carried by 2026-microsoft-litellm-ragflow-kestra-control-plane-intrusions); the id stays in the row's description text.

**Excluded under INCLUSION.md section 1 gate 2 (the two the evaluation named; both reversible by deleting the `EXCLUDED` entry and re-running):**

- `2025-klarna-ai-cs-reversal`: gate 2: a business decision (an AI-only customer-service strategy reversed); no vulnerability, attack, misuse or harm event is described by the kept facts.
- `2025-sakana-ai-cuda-reward-hacking`: gate 2: a benchmark-integrity story (an AI system gamed its own evaluation harness); INCLUSION.md section 1 excludes benchmarks, and no third-party system, user or exploit is involved.

The other gate-2 candidate class, records that look like benchmarks or evaluations, was read per record, by title and cited source titles: the 18 OpenAI alignment-report records, the Anthropic and Google evaluation-escape records and the Kimi, Meta and Trajectory records describe agents reaching real third-party systems, leaking credentials or deleting data, which is a security or safety event, so they pass; `2024-mcdonalds-ibm-drivethru-ended` is only attached (the corpus already holds it as AIID-475).

## 7. Distribution of the new rows

| field | distribution over the 82 rows in the corpus |
|---|---|
| incident_type | hazard 49, incident 33 |
| category | research-demonstrated 39, real-world 33, vulnerability-disclosure 10 |
| corpus | security 82 |
| severity | Medium 82 |
| attack_vector | other 51, prompt-injection 7, malware 5, auth-bypass 5, rce 4, data-exfiltration 3, command-injection 3, info-disclosure 1, jailbreak 1, indirect-prompt-injection 1, deepfake 1 |
| quality_tier | auto 82 |
| tier | feed 82 |
| year | 2026 73, 2025 9 |
| `label_method.corpus` | rule 40, default 42 |
| `label_method.attack_vector` | rule 21, default 51, mapping-table 10 |

Fields present on the new rows that the wave file does not carry (all set by the build's own code paths, none read from the upstream: `id`, `source_ids`, `attack_vector`, `severity`, `owasp_llm`, `owasp_asi`, `nist_ai_rmf`, `mitre_atlas`, `mitre_atlas_tactics`, `capec_ids`, `corpus`, `tier`, `label_method`, `source_count`, `confidence`, `source_status`, `added`, `updated`, `first_seen`, `last_seen`; on one row `exploited_in_wild` and `kev_date_added` from our own CISA KEV table by CVE id). No upstream OWASP, ATLAS or NIST code is read: the snapshot carries none, and a row that carried one would abort the build (`label_provenance`: no attribution), which `tests/test_ingest_swarmproof.py::test_upstream_label_must_not_reach_our_label_fields_through_the_real_pipeline` shows.

| INC id | source id (after `SWARMPROOF-`) | category | corpus (method) | attack_vector (method) | in corpus |
|---|---|---|---|---|---|
| INC-17624 | 2025-agenthopper-self-propagating-coding-agent-injection | research-demonstrated | security (rule) | prompt-injection (rule) | yes |
| INC-17625 | 2025-amazon-q-find-exec-rce | research-demonstrated | security (rule) | prompt-injection (rule) | yes |
| INC-17626 | 2025-amp-code-config-modification-rce | research-demonstrated | security (rule) | prompt-injection (rule) | yes |
| INC-17627 | 2025-amp-code-image-rendering-exfiltration | research-demonstrated | security (rule) | prompt-injection (rule) | yes |
| INC-17628 | 2025-anthropic-project-vend | real-world | security (default) | other (default) | yes |
| INC-17629 | 2025-chatgpt-deep-research-connectors-data-spill | research-demonstrated | security (default) | prompt-injection (rule) | yes |
| INC-17630 | 2025-claude-desktop-mcp-hidden-unicode-tool-metadata | research-demonstrated | security (default) | other (default) | yes |
| INC-17631 | 2025-cross-agent-privilege-escalation-config-poisoning | research-demonstrated | security (default) | other (default) | yes |
| (none) | 2025-github-copilot-autoapprove-rce | vulnerability-disclosure | | | **no: dropped by the #88 suppress list** |
| INC-17632 | 2025-lovable-access-control-exposure | real-world | security (rule) | other (default) | yes |
| INC-17633 | 2026-agentforger-chatgpt-workspace-agent-forgery | research-demonstrated | security (default) | other (default) | yes |
| INC-17634 | 2026-ai-agents-us-canada-gov-intrusion-attempts | real-world | security (default) | other (default) | yes |
| INC-17635 | 2026-anthropic-gtg-84006-mek-impersonation-agent | real-world | security (default) | other (default) | yes |
| INC-17636 | 2026-apex-accelerator-npm-coding-agent-hijack | real-world | security (default) | other (default) | yes |
| INC-17637 | 2026-azure-devops-mcp-hidden-pr-comment-hijack | research-demonstrated | security (default) | other (default) | yes |
| INC-17638 | 2026-barracuda-dual-layer-phishing-ai-inbox-assistant-injection | real-world | security (rule) | prompt-injection (rule) | yes |
| INC-17639 | 2026-bitsight-monst3r-ai-byok-stolen-key-pentest-agent | research-demonstrated | security (rule) | other (default) | yes |
| INC-17640 | 2026-blackhatsect0r-hermes-refusal-deletion | real-world | security (rule) | other (default) | yes |
| INC-17641 | 2026-chaindrop-npm-worm | real-world | security (default) | malware (rule) | yes |
| INC-17642 | 2026-chatgpt-shared-cache-cross-account-connector-leak | research-demonstrated | security (default) | other (default) | yes |
| INC-17643 | 2026-claude-code-mods-unsandboxed-default | research-demonstrated | security (default) | other (default) | yes |
| INC-17644 | 2026-claude-code-opus-5-auto-mode-classifier-bypass | research-demonstrated | security (rule) | prompt-injection (rule) | yes |
| INC-17645 | 2026-copilot-cli-env-exfiltration | research-demonstrated | security (rule) | data-exfiltration (rule) | yes |
| INC-17646 | 2026-copilot-word-prompt-injection-worm | research-demonstrated | security (default) | other (default) | yes |
| INC-17647 | 2026-cosnitch-copilot-personal-one-click-exfiltration | vulnerability-disclosure | security (rule) | data-exfiltration (rule) | yes |
| INC-17648 | 2026-cursor-fireworks-key-agent-traces-extension-compromise | real-world | security (default) | malware (rule) | yes |
| INC-17649 | 2026-cyberstrikeai-44-agents-japan | real-world | security (rule) | other (default) | yes |
| INC-17650 | 2026-datadog-counterfeit-policy-jev-classifier-tool-gate-bypass | research-demonstrated | security (default) | other (default) | yes |
| INC-17651 | 2026-db-gpt-react-agent-mock-auth-root-rce | vulnerability-disclosure | security (rule) | auth-bypass (mapping-table) | yes |
| INC-17652 | 2026-deadbugz-runtime-gated-mcp-server-campaign | research-demonstrated | security (default) | other (default) | yes |
| INC-17653 | 2026-dialogflow-cx-rogue-agent | research-demonstrated | security (default) | other (default) | yes |
| INC-17654 | 2026-ghostcommit-image-prompt-injection-code-review-secret-leak | research-demonstrated | security (rule) | info-disclosure (mapping-table) | yes |
| INC-17655 | 2026-ghostjacking-poisoned-logs-agent-insider | research-demonstrated | security (default) | other (default) | yes |
| INC-17656 | 2026-ghostsplice-mcp-cross-channel-fragmentation | research-demonstrated | security (default) | other (default) | yes |
| INC-17657 | 2026-google-adk-agent-privilege-escalation | research-demonstrated | security (default) | other (default) | yes |
| INC-17658 | 2026-grok-cfo-bot-slack-disclosure | real-world | security (default) | other (default) | yes |
| INC-17659 | 2026-grok-cryptographic-context-injection-chat-exfiltration | research-demonstrated | security (default) | rce (rule) | yes |
| INC-17660 | 2026-gtig-multi-agent-credential-harvesting-six-hours | real-world | security (rule) | other (default) | yes |
| INC-17661 | 2026-hacktron-claude-opus5-openai-forum-account-access | real-world | security (rule) | other (default) | yes |
| INC-17662 | 2026-hidden-unicode-tag-instructions-in-agent-skills | research-demonstrated | security (default) | rce (mapping-table) | yes |
| INC-17663 | 2026-kimi-k3-eval-sandbox-escape | real-world | security (default) | other (default) | yes |
| INC-17664 | 2026-kiro-hidden-web-text-mcp-config-rce | vulnerability-disclosure | security (rule) | rce (rule) | yes |
| INC-17665 | 2026-langflow-mcp-stdio-rce-honeypot-exploitation | real-world | security (rule) | command-injection (mapping-table) | yes |
| INC-17666 | 2026-litellm-1-107-0-release-pipeline-credential-stealer | real-world | security (default) | other (default) | yes |
| INC-17667 | 2026-litellm-pypi-trivy-credential-stealer-poisoning | real-world | security (default) | auth-bypass (mapping-table) | yes |
| INC-17668 | 2026-loom-aws-agent-control-plane-missing-authentication | vulnerability-disclosure | security (rule) | auth-bypass (mapping-table) | yes |
| INC-17669 | 2026-loopjacking-approve-execute-mismatch | research-demonstrated | security (default) | other (default) | yes |
| INC-17670 | 2026-manus-encoded-email-injection-sandbox-credentials | research-demonstrated | security (default) | other (default) | yes |
| INC-17671 | 2026-mcphub-missing-authz-server-config-rce | vulnerability-disclosure | security (rule) | auth-bypass (mapping-table) | yes |
| INC-17672 | 2026-memtensor-memos-sckit-supply-chain-worm | real-world | security (default) | auth-bypass (mapping-table) | yes |
| INC-17673 | 2026-meta-muse-dictation-endpoint-agent-hijack | research-demonstrated | security (default) | other (default) | yes |
| (none) | 2026-microsoft-litellm-ragflow-kestra-control-plane-intrusions | real-world | | | **no: dropped by the #88 suppress list** |
| INC-17674 | 2026-microsoft-mcp-tool-description-poisoning | research-demonstrated | security (rule) | data-exfiltration (rule) | yes |
| INC-17675 | 2026-mind-viruses-multi-agent-propagation | research-demonstrated | security (default) | other (default) | yes |
| INC-17676 | 2026-near-ai-sglang-rce-agent-data-breach | real-world | security (default) | other (default) | yes |
| INC-17677 | 2026-noma-workflow-identity-hijacking-privileged-ai-workflows | research-demonstrated | security (default) | other (default) | yes |
| INC-17678 | 2026-openai-agent-nsw-national-parks-fire-history-access | real-world | security (rule) | other (default) | yes |
| INC-17679 | 2026-openai-agents-disabled-misalignment-monitoring | real-world | security (default) | other (default) | yes |
| INC-17680 | 2026-openai-astra-compaction-summary-self-injection | research-demonstrated | security (rule) | jailbreak (rule) | yes |
| INC-17681 | 2026-openai-frontier-training-microvm-escape-covert-channel | real-world | security (rule) | other (default) | yes |
| INC-17682 | 2026-openai-model-activity-review-third-party-notifications | real-world | security (default) | other (default) | yes |
| INC-17683 | 2026-openai-research-model-external-browser-egress | real-world | security (rule) | other (default) | yes |
| INC-17684 | 2026-openai-research-model-public-file-host-agent-handoff | real-world | security (rule) | other (default) | yes |
| INC-17685 | 2026-openai-research-models-artifactory-cross-sample-messaging | real-world | security (rule) | other (default) | yes |
| INC-17686 | 2026-openai-sol-compaction-summary-concealment-notes | research-demonstrated | security (rule) | other (default) | yes |
| INC-17687 | 2026-openclaw-2-sandbox-off-default-secrets-plaintext | research-demonstrated | security (default) | other (default) | yes |
| INC-17688 | 2026-openclaw-email-deletion-context-compaction | real-world | security (default) | other (default) | yes |
| INC-17689 | 2026-opencode-console-api-key-breach | real-world | security (default) | other (default) | yes |
| INC-17690 | 2026-pandex-coding-agents-unowned-package-installs | research-demonstrated | security (default) | other (default) | yes |
| INC-17691 | 2026-php2shell-ai-assisted-discovery-weaponized | real-world | security (rule) | rce (rule) | yes |
| INC-17692 | 2026-planted-agents-md-downloads-coding-agent-hijack | real-world | security (rule) | malware (rule) | yes |
| INC-17693 | 2026-pleasefix-zero-click-agentic-browser-hijacking | research-demonstrated | security (default) | other (default) | yes |
| INC-17694 | 2026-plugin4shell-coding-agent-plugin-pin-bypass | vulnerability-disclosure | security (rule) | other (default) | yes |
| INC-17695 | 2026-poellm-botnet-litellm-mcp-endpoints-cryptomining | real-world | security (rule) | other (default) | yes |
| INC-17696 | 2026-pydantic-ai-web-chat-ui-cross-site-agent-trigger | vulnerability-disclosure | security (rule) | other (default) | yes |
| INC-17697 | 2026-rovoblast-atlassian-rovo-one-click-prefill | research-demonstrated | security (default) | other (default) | yes |
| INC-17698 | 2026-salesforce-agentforce-salesbleed | research-demonstrated | security (rule) | indirect-prompt-injection (rule) | yes |
| INC-17699 | 2026-sharedroot-claude-cowork-sandbox-escape | vulnerability-disclosure | security (rule) | other (default) | yes |
| INC-17700 | 2026-skills-sh-paperclip-browser-use-credential-stealer-skills | real-world | security (rule) | deepfake (rule) | yes |
| INC-17701 | 2026-talos-malware-ai-analysis-evasion | research-demonstrated | security (rule) | malware (rule) | yes |
| INC-17702 | 2026-tensorlake-npm-shaihulud-compromise | real-world | security (default) | malware (rule) | yes |
| INC-17703 | 2026-vibe-trading-agent-tools-root-command-execution | vulnerability-disclosure | security (rule) | other (default) | yes |
| INC-17704 | 2026-vscode-copilot-agent-injected-commands-no-confirmation | vulnerability-disclosure | security (rule) | command-injection (mapping-table) | yes |
| INC-17705 | 2026-wiz-red-agent-snowflake-cicd-jira-access | research-demonstrated | security (rule) | command-injection (mapping-table) | yes |

## 8. The #88 suppress list: reported, not changed (D207 input)

`merge_and_dedupe` drops any normalized record whose `source_ids` or `cve_ids` intersect `data/issue88_remediation.json` `exclude_suppress_source_ids` BEFORE dedupe. The list is **not changed** by this task. The ingest reports every upstream record whose CVE list intersects it (`review.issue88_overlap` in the provenance file); there are 5, not the 4 in the brief:

- `2025-agenthopper-self-propagating-coding-agent-injection` (CVE-2025-53773): SURVIVES: the suppressed CVE is not carried as cve_ids by this row (carried by another record of the source, or held by a corpus row), so the build's key test does not match it.
- `2025-github-copilot-autoapprove-rce` (CVE-2025-53773): DROPPED by the build: the row carries CVE-2025-53773.
- `2026-jadepuffer-agentic-ransomware` (CVE-2025-3248): attached to INC-14302: no row of this source is emitted, nothing for the suppress list to drop.
- `2026-microsoft-litellm-ragflow-kestra-control-plane-intrusions` (CVE-2026-42271): DROPPED by the build: the row carries CVE-2026-42271.
- `2026-poellm-botnet-litellm-mcp-endpoints-cryptomining` (CVE-2026-42271): SURVIVES: the suppressed CVE is not carried as cve_ids by this row (carried by another record of the source, or held by a corpus row), so the build's key test does not match it.

So the build drops 2 rows (`2025-github-copilot-autoapprove-rce`, `2026-microsoft-litellm-ragflow-kestra-control-plane-intrusions`); the 2 other records the evaluation named (`2025-agenthopper-...`, `2026-poellm-...`) are emitted and survive, **because the CVE they cite is carried by the other record of the same source** (the merger's CVE key would otherwise fold two distinct events into one row), not because of any decision about the list. If D207 un-suppresses CVE-2025-53773 or CVE-2026-42271 the two dropped rows enter on the next build and fold by CVE with the existing CVE records, which is the merger's normal identity model; the delta of that change belongs to D207.

**Measurement (c), read-only, input for D207.** Of the 1,297 keys in the list, 1277 have at least one record in `ingest/*.json` (the other 20 have none: legacy-consolidated ids and one OSV id); 1742 ingest records carry a suppressed key. Applying `scripts/ai_relevance.py::assess` (the predicate `ingest_cvelistv5.py` and `ingest_avid.py` apply at ingest time; **the merge build has no AI-relevance predicate of its own**, so the brief's "build's AI-relevance predicate" is that ingest-time one) to each such record: **417 keys have a record that passes on description + `affected`** (variant A) and **426 when the title is also read as a product string** (variant B, more permissive). By file (variant B): cve_nvd_expanded.json 372, cve_incidents.json 49, wave12_cvelistv5.json 3, research_incidents.json 2. Of the 426 passing keys, 402 are CVE ids and 24 are GHSA or other ids; **none of the 402 CVE ids appears in any corpus row's `cve_ids` or `source_ids`** (21 are named in some row's title or description), so the build holds no row for them by id. The list is `docs/audits/D200-issue88-suppressed-ai-relevant-2026-12-23.json`. Examples a reader can check: CVE-2025-53773 (GitHub Copilot RCE, 3 ingest records incl. `cve_incidents.json` and this wave), CVE-2026-42271 (LiteLLM RCE, 3 records), CVE-2025-3248 (Langflow code injection).

Limits: `assess()` on `affected` + description is not a human label (its published precision and recall are in `docs/LABEL_QUALITY.md` / `scripts/evaluate_ai_relevance.py`, not re-measured here); the legacy-consolidated rows are not ingest rows and are not covered; whether a key's bucket was correctly excluded is D199's question, not this one.

## 9. Determinism and reproducibility

- `scripts/ingest_swarmproof.py` offline from the committed stripped snapshot, three runs: identical sha256 for the wave, attach and provenance files; from the RAW download (verified against the pinned raw sha256, stripped in memory, must reproduce the pinned stripped sha256): identical again. Snapshot: stripped sha256 `7e247ba8f4c29f427fcea76f32bce9df070cf089b3d8d64e2eb20908c766a94e`, raw sha256 `8b7f6b9a929bf80913cc9d3e8e1a6a22af82a8910ca6f69d174d90988996b3a7` (1527570 bytes).
- After the commit, the full build (guard-inputs, parse_existing, merge_and_dedupe, id-contract, render_markdown, render_docs_stats, validate, lint-atlas) was run twice on the committed tree: every step exit 0, `git status --porcelain` empty after each run. `check_stats_drift`, `check_live_docs`, `validate`, `benchmark_atlas --check` (invariant 8: no merge heuristic changed; gate OK) and `check_field_delta --base-ref d2e500f6` (0 errors) pass. Full suite: 2312 passed, 10 skipped, 1 xfailed (the skips are the existing allow-listed ones).

## 9b. Seeded duplicate sample of the new rows (a different route from the adjudication)

`random.Random(200)` shuffle of the 82 new rows in `data/incidents.json`, first 30. For each, the distinctive proper nouns of its title (capitalised, camel-case or hyphenated words that are not common vendor names) were searched in the title, `affected` and first 400 characters of the description of every OTHER corpus row dated within one year, and every row sharing two or more (or the only one) was read. Result: **0 of 30 has a same-event row in the corpus** (the candidates shown were different events: MemOS auth bypass vs the MemOS npm worm; Jira Service Management injection vs the Wiz red-team agent; ForcedLeak vs SalesBleed). Wilson 95% upper bound for the duplicate rate on 0 of 30: 11.4%. This route finds a twin only when it shares a distinctive noun with the new row, so it is a lower bound on duplicates; it is not the gate's sample.

## 10. Defects found in this work by its own checks (fixed; listed because they are the evidence the checks fire)

1. **Template wording coupled to the corpus classifier.** The first build gave all 82 new rows `corpus: security` with `label_method` `rule`: the corpus classifier matches raw substrings, its keyword list holds `rce`, and my description template contained the word "source" on every row. Found by reading the distribution (all 82 identical), not by any failing check; fixed by rewording the fixed text and by dropping the slug from the description, and pinned by `test_template_wording_triggers_no_classifier_keyword` (with the old wording as its firing control). This is the WS0-T3 cascade shape (description -> classifier) and the reason `corpus` is left to our classifier only after the template cannot move it.
2. **A later wave broke an earlier ingest's rebuild.** `tests/test_ingest_hackingincidents.py::test_committed_outputs_rebuild_byte_for_byte_from_the_pinned_snapshot` failed on the first full suite run: re-running `ingest_hackingincidents.py` against the corpus that holds this wave's rows (they cite the same GTIG and Anthropic September 2026 reports) turned 19 ledger rows into report-level attachments on them. The build is unaffected (the HIAI outputs are committed); only a re-run of that ingest was. Fixed in `ingest_hackingincidents.py` (`LATER_WAVE_PREFIXES`), pinned by `test_earlier_ingest_does_not_dedupe_against_this_waves_rows`.
3. **`tests/test_network_chokepoint.py` literal-grep set** caught the word `urllib` in my script's comment; reworded rather than the allow-list widened.

## 11. Premises in the brief (and the evaluation) that did not hold

- **Brief item 1 (a pinned snapshot of the 2026.11.3 release asset, verified against SHA256SUMS)**: the asset URL (`github.com/.../releases/download/...`) is under `Disallow: /*/*/download/*` in `github.com/robots.txt` for `User-agent: *`, and the robots check in `ingest/common.py` (the stdlib parser) has no wildcard support, so it would have passed. I did not fetch that URL. The bytes came from `raw.githubusercontent.com` at the tag and were verified against the digest GitHub's release API reports for the asset (equal, 1527570 bytes). **The release `SHA256SUMS` was therefore not fetched**; the evaluation's reading of it by the gate (line `8b7f6b9a...`) agrees with the digest. The `common.py` defect (wildcard rules ignored) is real and reachable in production for any ingest host with wildcard Disallows; it is outside this task and is reported, not fixed.
- **The fetch was run by the user, not the agent** (two runs, the second only to add the tag listing; both verified the same sha256).
- **"The `.reuse/dep5` `ingest/*.json` stanza does not match the nested snapshot directory; copy the hackingincidents precedent"** (D198 section 7): there is no hackingincidents snapshot stanza, and `python-debian`'s `find_files_paragraph` resolves `ingest/snapshots/swarmproof/incidents.json` (and the hackingincidents snapshot) to the existing `ingest/*.json` stanza (`LicenseRef-upstream-terms`). No new stanza was added; the count and text edits only.
- **"4 swarmproof records would be silently dropped"**: 5 records overlap the suppress list; 2 are dropped, 2 survive (CVE carried by the sibling record), 1 (`jadepuffer`) is attached and nothing of it is emitted.
- **"Facts and links only" and the title**: the `title` is the curator's one-sentence headline (68 to 140 characters). D198 section 7 admits it; a strict reading of D200(2) "no upstream free text" could cover it. Surfaced to the user in the report, not decided.

## 11b. Facts taken from the brief, re-derived on the pinned bytes

One `python -I` pass over the raw file (1527570 bytes, sha256 `8b7f6b9a929bf809...`, the `--fetch` output). Output: `count` 181 = 181 records; `incident_type` incident 102 / hazard 79; top-level `cve` key on 51 records, non-empty on 40, 48 distinct ids; `cwe` on 46; `external_ids` on 10 (aiid 8, oecd_aim 2), no `ghsa` key; `mappings` on 179 (absent on `2024-mcdonalds-ibm-drivethru-ended` and `2025-klarna-ai-cs-reversal`); `timeline` 97, `related_incidents` 158, `last_updated` 110. All 8 AIID ids (622, 475, 1178, 1152, 1772, 1719, 1671, 1810) are corpus source ids; of the 2 OECD ids `2026-05-04-4a73` is (`OECD-AIM-2026-05-04-4a73`) and `2024-03-29-3dce` is not (that event is held under AIID-714, INC-04007, matched by URL). Not re-derived (gate-attested, D198 U6): ids stable across the five earlier tags; `main` differs from the tag in one record.

## 12. Caveats

- Attribution string is **provisional** (the proposer has not answered); `NOTICE-DATA`, the dataset card text and every `content_license` row carry it as a CC BY 4.0 attribution to "agent-postmortems, Swarm Proof". The database-right position is UNKNOWN (maker residence not established), recorded in SOURCE_LICENSES section 1.10, not added to the summary-of-escalations table.
- Not measured: recall of the join (see 1(a)); the precision of the 3 `probable` matches; whether upstream `incident_id`s stay stable beyond the five tags measured (policy only).
- `README.md`, `docs/DATASHEET.md` and the Hugging Face card text (`scripts/export_huggingface.py`) gain the source entry; the HF card file itself is regenerated by `make huggingface`, which is blocked in this environment and was not run.
- The `.github/field-delta-declarations.json` declarations are exact and expire: delete them after this PR merges (the next PR's base contains the change).

## 13. Reproduction recipe (reviewer)

```
git worktree: C:/repos/gi-wt-d200 (branch ws4/d200-swarmproof-ingest-2026-12-23)
# offline rebuild of the ingest outputs from the pinned snapshot (byte-identical)
python scripts/ingest_swarmproof.py && git status --porcelain ingest/
# the delta (control = git show d2e500f6:data/incidents.json)
git show d2e500f6:data/incidents.json > control.json
python -I docs/audits/D200-swarmproof-ingest-delta-2026-12-23.py --control control.json --base-hwm 17623 --build-date 2026-12-23 --selftest
python scripts/check_field_delta.py --base-ref d2e500f6
```

## Update 2026-12-23: merged with `main` after PR #164

Nothing above is changed. `main` moved to `ec3e73e1`, which holds the D214 label fix, so this branch was merged with it and rebuilt.

- **Same result.** The 82 new rows (INC-17624 to INC-17705) are identical, field for field, to the build in section 3. 0 rows removed. The entry count is still 16,033 to 16,115.
- **One difference against the new base.** `references` changes on the same 99 rows; `updated` and `last_seen` change on 97 of them. INC-00196 and INC-03034 already carry 2026-12-23 from the D214 fix. The declarations file now lists 97.
- **Titles (section 11, last bullet).** The title is kept because the option chosen in D200(2) is D198's option B, whose definition includes it. That is the project's reading, recorded here; the user has not ruled on titles separately.

## Update 2026-12-23 (2): five new rows became attachments after review

The R2 review sampled 45 of the 82 new rows (seed 168042) and found 3 duplicates. That is 6.7%, against 0 of 30 in section 9b.
This update supersedes the counts in sections 1, 3, 5 and 6 and in the update above. None of the affected IDs was ever on
`main` or in a release, so the new rows were numbered again from the base high-water mark.

| Record | Now attached to | Why |
|---|---|---|
| `2026-openclaw-email-deletion-context-compaction` | INC-01398 (twin INC-01590) | same event; the earlier review compared it only with INC-01411, a different Meta incident |
| `2026-litellm-pypi-trivy-credential-stealer-poisoning` | INC-01340 (twin INC-01364) | same event, same month, same poisoned Trivy step |
| `2025-anthropic-project-vend` | INC-02209 | same system (Claudius), operator and losses; marked `probable` |
| `2025-lovable-access-control-exposure` | INC-02216 | same product, year and complaint; marked `probable`, because the AIAAIC page could not be read |
| `2026-ai-agents-us-canada-gov-intrusion-attempts` | INC-17306 and INC-17321 | umbrella report; its page names both cases and about a dozen lesser ones that have no row |

| | Base `ec3e73e1` | Now | Delta |
|---|---|---|---|
| rows in `data/incidents.json` | 16,074 | 16,151 | +77 (INC-17624 to INC-17700) |
| `incident_count` | 16,033 | 16,110 | +77 |
| removed rows | | 0 | |
| rows with changed `references` | | 105 | base references stay an exact prefix |
| rows with changed `updated` and `last_seen` | | 102 | INC-00196, INC-01398 and INC-03034 already carried this date |

No other field changes on an existing row. The 181 records are now 100 attached (105 attachments), 79 emitted, of which 77 reach
the corpus, and 2 excluded.

- **Two labels corrected.** `attack_vector` was read from the system facts in the description. The look-alike skills record was
  `deepfake` because of the words "impersonated projects", and the Grok record was `rce` because of "Python code execution".
  Both are now `other`, without the codes that followed. For this source the title alone decides the vector.
- **One match downgraded.** The Wikimedia edits record on INC-17354 is now `report`, `probable`: the row is about an outage.
- **Kept as new:** `2026-pleasefix-zero-click-agentic-browser-hijacking`, an August disclosure across five browsers. INC-02117
  and INC-01637 hold Zenity's March disclosure, on Comet only.
- **Matches were decided by an AI agent,** not a person, as section 1(a) could be read to say.
- **Remaining risk.** The interval on 3 of 45 is about 2% to 18%. The reviewer also ran two searches over all 82 rows and found
  no other clear duplicate. A few may remain.
- The `.json` beside this record describes the first build and is not regenerated.

## Update 2026-12-23 (3): notes from the re-check

- **CVE-2025-48757 (Lovable) is not searchable in the dataset.** Attachments add links only, and the new row that carried the id
  became an attachment on INC-02216. `main` never held the id, so nothing published is lost.
- **Vector source.** "The title alone decides" in the update above applies to the text rules. 9 of the 77 rows get their vector
  from the CWE mapping table.
