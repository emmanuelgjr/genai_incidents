# Taxonomies

This dataset maps incidents to six taxonomies: four core (OWASP LLM Top 10 2026, OWASP Top 10 for Agentic Applications, NIST AI RMF, MITRE ATLAS), a companion MAESTRO architectural-layer mapping, and an experimental VERIS 1.4.1 crosswalk. A further companion code set, OWASP GenAI Data Security Risks and Mitigations 2026 (`owasp_dsgai`), is carried in the data but is not counted among the six. CVE-based entries also carry **CWE** and **CAPEC** codes. They don't compete — they describe **different facets** of the same incident.

An entry has a code only where something in it supports one. Many CVE entries, such as a flaw in a general-purpose library, have none.

## Quick chooser

| Question | Use |
|---|---|
| What kind of failure is this at the LLM layer? | **OWASP LLM Top 10** |
| What kind of failure is this at the agent layer? | **OWASP Top 10 for Agentic Applications (ASI)** |
| What organizational risk function should respond? | **NIST AI RMF** |
| What adversary tactic/technique was used? | **MITRE ATLAS** |
| Where in the architecture did it originate / impact? | **MAESTRO** (companion) |
| What coding or design weakness caused the flaw? | **CWE** (`cwe_ids`, mostly on CVE entries) |
| What general attack pattern exploits that weakness? | **CAPEC** (`capec_ids`, derived from the CWE) |
| What data was exposed, poisoned or mishandled? | **OWASP GenAI Data Security (DSGAI)** (companion, sparse) |
| What kind of harm or risk to people is this? | **MIT AI risk domains** (`mit_risk_domains`, AIID incidents only) |
| Does response get paged or queued — could the closing action be undone? | **Reversibility class** (landmark tier) |
| Which detection investment surfaced it? | **Discovery method** (landmark tier) |
| How severe is a vulnerability in an AI agent? | **OWASP AIVSS** (reference only, no entry is scored yet) |

## Side by side

Shares are of the entries that stand, measured on 2026-12-25 on v2.15.0 plus later changes. "Landmark" entries are the checked ones;
see [INCLUSION.md](../INCLUSION.md).

| Taxonomy | Describes | Publisher and edition | Licence | Share of all entries | Share of landmark | How a code gets here |
|---|---|---|---|---|---|---|
| **OWASP Top 10 for LLM Applications** | Risk in an LLM application | OWASP, 2026 | CC BY-SA 4.0 | 36% | 84% | Rules and mapping tables; some from the source |
| **OWASP Top 10 for Agentic Applications (ASI)** | Risk in an AI agent | OWASP, 2026 | CC BY-SA 4.0 | 37% | 81% | Rules and mapping tables; some from the source |
| **NIST AI RMF** | Which management task failed or should respond | NIST AI 100-1, 1.0 | See NIST's copyright statement | 48% | 88% | Mapping tables from the OWASP codes |
| **MITRE ATLAS** | What the attacker did to the AI system | MITRE, 2026.11 | Apache 2.0 | 66% | 84% | Mostly mapping tables |
| **CWE** | The weakness in the code or design | MITRE | MITRE terms of use | 48% | 1% | From the vulnerability record |
| **CAPEC** | The general attack pattern | MITRE | MITRE terms of use | 42% | 1% | Derived from the CWE |
| **MAESTRO** | Which layer of the system | See below, 1.0 | Not confirmed | 0.5% | 2% | From the source only |
| **OWASP DSGAI** | The risk to data | OWASP, 2026 | CC BY-SA 4.0 | 0.4% | 1.5% | From the source only |
| **MIT AI risk domains** | The kind of AI risk, in seven domains | MIT AI Risk Repository | CC BY 4.0 | 10% | 79% | Copied from AIID, where a model assigned it |
| **VERIS** | The incident in DBIR terms | VERIS 1.4.1 | See its repository | Export only | Export only | Our own table, from the attack type |

**What each is good for, and where it falls short**

| Taxonomy | Best for | Weak at |
|---|---|---|
| OWASP LLM and Agentic | Talking to developers and product teams | Harm to people, and attacks where AI is only the attacker's tool |
| NIST AI RMF | Reporting to risk and governance teams | Detail: the codes follow from the OWASP ones, so they add little new evidence |
| MITRE ATLAS | Threat hunting, red teaming | Ordinary web flaws in AI products, and attackers who use AI against non-AI systems |
| CWE and CAPEC | Finding and fixing the flaw in software | Real-world incidents, which rarely have a CVE |
| MAESTRO, DSGAI | Architecture and data reviews | Statistics: too few entries have a code |
| MIT AI risk domains | Sorting incidents by kind of harm, including the many with no security code | Vulnerabilities, which have none, and detail: seven broad groups that nobody here has checked |
| VERIS | Comparing with breach data | AI-specific causes |

**How far to trust the codes.** Most are set by rules, not read by a person. On MITRE's own case studies, 21% of the ATLAS techniques we
publish match MITRE's and we find 15% of the techniques MITRE lists. The other taxonomies have not been measured. See
[LABEL_QUALITY.md](LABEL_QUALITY.md), and check `label_method` on the entry before you rely on a code.

**MIT AI risk domains.** The [MIT AI Risk Repository](https://airisk.mit.edu/risks) sorts AI risks into seven domains. We copy the label
that the AI Incident Database gives its incidents into `mit_risk_domains`. A model assigned the labels there and we have not checked
them. The older `mit-risk-domain:*` tags stay for one more release. It is a companion set, not one of the six taxonomies above. Values
and limits: [data dictionary](DATA_DICTIONARY.md#mit-risk-domains-mit_risk_domains).

The [taxonomy review of 2026-12-25](audits/taxonomy-review-2026-12-25.md) covers the taxonomies we looked at and did not add.

---

## OWASP Top 10 for LLM Applications (2026)

Source: <https://genai.owasp.org/resource/owasp-genai-llm-top-10-2026/> · canonical text: <https://github.com/GenAI-Security-Project/GenAI-LLM-Top10/tree/main/2026/final> · licensed CC BY-SA 4.0 (the codes, names and description text in `mappings/owasp_llm_top10_2026.json` are from, or in part follow, the OWASP text; a rewrite of the descriptions as this project's own paraphrases was planned for the release after v2.13.0 and has not been done; until it is, the OWASP attribution stays on the files as described in NOTICE-DATA; the files are CC BY-SA 4.0, the same licence as the dataset since D191). The 2025 edition, <https://genai.owasp.org/llm-top-10/>, kept in `mappings/owasp_llm_top10_2025.json`, and the crosswalk `mappings/owasp_llm_2025_to_2026.json` carry the same CC BY-SA 4.0 licence and the same caveat. See `NOTICE-DATA` and [`SOURCE_LICENSES.md`](SOURCE_LICENSES.md) §3.7.

Failure-mode catalog focused on LLM-based applications regardless of agency.

| Code | Name | 2025 code |
|---|---|---|
| LLM01 | Prompt Injection | LLM01 |
| LLM02 | Sensitive Information Disclosure | LLM02 |
| LLM03 | Excessive Agency | LLM06 |
| LLM04 | Supply Chain | LLM03 |
| LLM05 | Data and Model Poisoning | LLM04 |
| LLM06 | Unbounded Consumption | LLM10 |
| LLM07 | Misinformation | LLM09 |
| LLM08 | Hidden Context Exposure | LLM07 (*System Prompt Leakage*) |
| LLM09 | Vector and Embedding Weaknesses | LLM08 |
| LLM10 | Improper Output Handling | LLM05 |

**Use it when:** the incident involves an LLM API, RAG system, or LLM-backed feature — even if the system has no agent loop.

> **Reading data published before 2026-08-17.** The 2026 edition reuses the same
> code space (`LLM01`–`LLM10`) with **different meanings**, so a bare `LLM03` is
> ambiguous unless you know which edition produced it. Releases up to and
> including **v2.9.0** (and their Zenodo DOIs) carry **2025** codes; every release
> after that carries 2026 codes. The third column above is the crosswalk, also
> available machine-readable at
> [`mappings/owasp_llm_2025_to_2026.json`](../mappings/owasp_llm_2025_to_2026.json),
> with the retired catalog kept at
> [`mappings/owasp_llm_top10_2025.json`](../mappings/owasp_llm_top10_2025.json).
>
> The migration renumbered codes only. Several 2026 entries **widened their
> scope** (LLM08 now covers all non-user-facing context, not just the system
> prompt; LLM01 covers cross-modal injection; LLM10 covers insecure generated
> code). Incidents that would newly qualify under a widened entry were **not**
> added — that is annotation work, not renumbering. See
> [the migration delta](audits/owasp-llm-2026-migration-delta-2026-08-17.md).

---

## OWASP Top 10 for Agentic Applications (ASI)

Source: "OWASP Top 10 For Agentic Applications 2026", OWASP Gen AI Security Project - Agentic Security Initiative, Version 2026 / December 2025: <https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/> · licensed CC BY-SA 4.0 (the codes and risk names below are reproduced from it; the descriptions in `mappings/owasp_asi_top10.json` are this project's own paraphrase)

Related, cited separately: OWASP "Agentic AI - Threats and Mitigations" v1.1 (December 2025), the foundational taxonomy the Top 10 maps to and relies upon: <https://genai.owasp.org/resource/agentic-ai-threats-and-mitigations/>. The `ASI01`-`ASI10` codes belong to the Top 10, not to Threats and Mitigations.

Failure-mode catalog focused on **agentic** systems — agents with planning loops, tool use, memory, and inter-agent communication.

| Code | Name |
|---|---|
| ASI01 | Agent Goal Hijack |
| ASI02 | Tool Misuse & Exploitation |
| ASI03 | Identity & Privilege Abuse |
| ASI04 | Agentic Supply Chain Vulnerabilities |
| ASI05 | Unexpected Code Execution (RCE) |
| ASI06 | Memory & Context Poisoning |
| ASI07 | Insecure Inter-Agent Communication |
| ASI08 | Cascading Failures |
| ASI09 | Human-Agent Trust Exploitation |
| ASI10 | Rogue Agents |

**Use it when:** the system exhibits agentic properties — tool invocation, autonomous planning, memory, or multi-agent orchestration. Don't force-fit ASI codes onto purely-LLM incidents.

---

## NIST AI Risk Management Framework (AI 100-1)

Source: <https://www.nist.gov/itl/ai-risk-management-framework>

Edition pinned here: **1.0**, NIST AI 100-1 of January 2023 (`mappings/nist_ai_rmf.json`: field `version` is `1.0`, field `edition` is the descriptive "AI 100-1, January 2023"; the machine-readable value is `taxonomy_versions.nist_ai_rmf` in `data/stats.json`).

Risk-management framework, not a failure catalog. Four functions:

| Function | Description |
|---|---|
| GOVERN | A culture of risk management is cultivated and present |
| MAP | Context and risks related to context are identified |
| MEASURE | Risks are assessed, analyzed, or tracked |
| MANAGE | Risks are prioritized and acted upon |

Each function has subcategories with stable identifiers (e.g., `MEASURE-2.7` "AI system security and resilience are evaluated and documented").

**Use it when:** you want to surface **which control area should have caught or contained** the incident. For an indirect prompt injection that exfiltrates data: `MEASURE-2.7` (security testing missed this), `MAP-2.1` (the deployment context wasn't well-understood), `MANAGE-2.3` (no incident-response procedure).

A companion **AI 600-1 Generative AI Profile** maps GenAI-specific risks to the same subcategory IDs — see <https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf>.

---

## MITRE ATLAS

Source: <https://atlas.mitre.org/>

Adversary-centric taxonomy of tactics and techniques against ML/AI systems, modeled after MITRE ATT&CK. Tactics use `AML.TA00xx` IDs; techniques use `AML.T00xx` (with optional `.NNN` subtechnique suffix).

Key LLM-era techniques used heavily in this dataset:

| Technique | Name |
|---|---|
| `AML.T0010` | Supply Chain Compromise |
| `AML.T0018` | Manipulate AI Model Artifact |
| `AML.T0020` | Training Data Poisoning |
| `AML.T0024` | Exfiltration via AI Inference API |
| `AML.T0048` | External Harms |
| `AML.T0051` | LLM Prompt Injection (`.000` Direct, `.001` Indirect, `.002` Triggered) |
| `AML.T0053` | AI Agent Tool Invocation |
| `AML.T0054` | LLM Jailbreak |
| `AML.T0066` | Retrieval Content Crafting |
| `AML.T0070` | RAG Poisoning |
| `AML.T0085` | Data from AI Services (`.002` Conversation Context and Memory, `.003` System Instructions; the successors of `AML.T0057` LLM Data Leakage and `AML.T0056` Extract LLM System Prompt, both retired in ATLAS 2026.10) |

**Use it when:** you want to communicate the incident in adversarial-emulation terms — what an attacker is **doing**, not what is **broken**.

See `mappings/mitre_atlas.json` (pinned at ATLAS v2026.11; the machine-readable value is `taxonomy_versions.atlas` in `data/stats.json`) for the full technique list used here.

---

## MAESTRO architectural layers (companion)

Source: <https://genai.owasp.org/resource/genai-security-project-maestro/>

Companion model that describes **where in the AI/agent architecture** an incident originates, impacts, or could be controlled. Used by the legacy `incidents.json` source and preserved on those entries.

Edition pinned here: **1.0** (`mappings/maestro_layers.json`, field `version`; the machine-readable value is `taxonomy_versions.maestro` in `data/stats.json`).

| Layer | Name |
|---|---|
| L1 | Foundation Models |
| L2 | Data Operations |
| L3 | Agent Frameworks & Tooling |
| L4 | Deployment & Infrastructure |
| L5 | Evaluation & Observability |
| L6 | Security & Compliance |
| L7 | Human Factors & UX |

The `role` field on a MAESTRO mapping indicates whether the layer was the `origin`, `impact`, `blind-spot`, `control`, `amplifier`, or `propagation` vector.

---

## OWASP GenAI Data Security Risks and Mitigations (DSGAI) (companion)

Source: *OWASP GenAI Data Security Risks & Mitigations 2026*, OWASP Gen AI Security Project, Data Security Initiative, resource page dated 2026-03-17: <https://genai.owasp.org/resource/owasp-genai-data-security-risks-mitigations-2026/>. Edition pinned here: **2026** (`mappings/owasp_dsgai_2026.json`, field `version`; the machine-readable value is `taxonomy_versions.owasp_dsgai` in `data/stats.json`). Licensed [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/legalcode) (the OWASP site states CC BY-SA 4.0 for its content, and the initiative repository carries the same licence); the codes `DSGAI01`-`DSGAI21` and the 21 short risk titles below are reproduced from OWASP and attributed to it, no description text is carried. See `NOTICE-DATA`.

**How the titles were confirmed (fetched 2026-10-28).** The whitepaper PDF sits behind a download form and was not read. The titles are taken from OWASP's own repository file [`data_validation/reference_data/dsgai_entries.json`](https://github.com/GenAI-Security-Project/GenAI-Data-Security-Initiative/blob/main/data_validation/reference_data/dsgai_entries.json) in the `GenAI-Security-Project/GenAI-Data-Security-Initiative` repository (blob `e4be4a8eefe58f994adb36497c45b32bc141d392`, last changed 2026-03-24), whose `SOURCES.md` labels it "OWASP GenAI Data Security Risks and Mitigations 2026"; the repository README lists the same 21 entries. The edition is therefore confirmed from the primary organisation's repository and resource page, not from the PDF.

**Tier: companion.** Same tier as MAESTRO, for the same reasons: the codes are not computed by any classifier in this repository (they are not derived by `parse_existing.py` or `merge_and_dedupe.py` beyond passing them through and unioning them on a merge), they are not contributor-set (see CONTRIBUTING.md), and they are populated on a small minority of rows, so a missing `owasp_dsgai` means "not mapped", never "no data-security risk". It is not core (core fields are populated across the corpus by a rule or a source mapping) and it is not experimental (it is a stored per-incident field, not an export-time crosswalk like VERIS). It is carried in the data but is **not** one of the six taxonomies counted in the README headline.

**How codes are assigned.** Provenance, not a rule: the codes arrive from the original seed file (`legacy/incidents.json`, its `owasp_entries` array, which `scripts/parse_existing.py` splits into `owasp_llm`, `owasp_asi` and `owasp_dsgai`) and were assigned by hand there (the seed was committed 2026-05-12, after the OWASP guide was published). No ingester and no description classifier writes this field. Rows relabelled by the D130-2L re-derivation had codes removed by the D130-2L relabel overrides (see CHANGELOG), so a code that survived on such a row was kept deliberately, while a code on a row that was never re-reviewed is the seed's judgement and has not been independently re-checked against the incident text. Treat it as a hint, not an assessment. The field is a plain array (`^DSGAI[0-9]{2}$` in `schema/incident.schema.json`), and a test (`tests/test_owasp_dsgai_vocab.py`) fails if any row carries a code that is not in the vocabulary below.

**Coverage in the corpus** (as of this commit): 75 rows carry at least one code (162 code assignments; 69 standing rows, 6 `unverified`). Derive it with:

```bash
python -c "import json,collections; d=json.load(open('data/incidents.json',encoding='utf-8')); d=d.get('incidents',d) if isinstance(d,dict) else d; c=collections.Counter(x for e in d for x in e.get('owasp_dsgai') or []); print(sum(1 for e in d if e.get('owasp_dsgai')), sum(c.values()), sorted(c.items()))"
```

All 21 vocabulary codes occur; no corpus code is outside the vocabulary. The per-code count in the table is the number of rows carrying it (standing and `unverified` together).

| Code | Title (OWASP, 2026) | Rows |
|---|---|---|
| `DSGAI01` | Sensitive Data Leakage | 29 |
| `DSGAI02` | Agent Identity & Credential Exposure | 8 |
| `DSGAI03` | Shadow AI & Unsanctioned Data Flows | 5 |
| `DSGAI04` | Data, Model & Artifact Poisoning | 11 |
| `DSGAI05` | Data Integrity & Validation Failures | 10 |
| `DSGAI06` | Tool, Plugin & Agent Data Exchange Risks | 3 |
| `DSGAI07` | Data Governance, Lifecycle & Classification for AI Systems | 3 |
| `DSGAI08` | Non-Compliance & Regulatory Violations | 18 |
| `DSGAI09` | Multimodal Capture & Cross-Channel Data Leakage | 8 |
| `DSGAI10` | Synthetic Data, Anonymization & Transformation Pitfalls | 5 |
| `DSGAI11` | Cross-Context & Multi-User Conversation Bleed | 5 |
| `DSGAI12` | Unsafe Natural-Language Data Gateways (LLM-to-SQL/Graph) | 2 |
| `DSGAI13` | Vector Store Platform Data Security | 7 |
| `DSGAI14` | Excessive Telemetry & Monitoring Leakage | 9 |
| `DSGAI15` | Over-Broad Context Windows & Prompt Over-Sharing | 7 |
| `DSGAI16` | Endpoint & Browser Assistant Overreach | 4 |
| `DSGAI17` | Data Availability & Resilience Failures in AI Pipelines | 12 |
| `DSGAI18` | Inference & Data Reconstruction | 2 |
| `DSGAI19` | Human-in-the-Loop & Labeler Overexposure | 7 |
| `DSGAI20` | Model Exfiltration & IP Replication | 3 |
| `DSGAI21` | Disinformation & Integrity Attacks via Data Poisoning | 4 |

**Use it when:** you want the data-layer view of an incident (what data was exposed, poisoned, leaked or mishandled), alongside the LLM and agent-layer views. **Do not use it** as a complete data-security classification: it is sparse and was seeded, not computed.

---

## Reversibility class

Proposed in [#74](https://github.com/emmanuelgjr/genai_incidents/issues/74) (lineage: OWASP AISVS C09-02 reversibility-classification gating). Severity says how bad; `reversibility_class` says whether incident response gets **paged or queued** — the same attack vector routes very differently depending on what the closing action could undo.

Four **ordered** classes, least → most severe:

| Rank | Class | Meaning |
|---|---|---|
| 1 | `read-only` | No state mutation — the agent observed, read, summarized, or inferred but did not act on external systems. |
| 2 | `reversible` | Mutation undoable in-session or by trivial in-system action (file recoverable from trash, internal-only draft). |
| 3 | `external-reversible` | Mutation undoable only via an external compensating action (refund, retraction, correction outreach, manual cleanup). |
| 4 | `irreversible` | No compensating action possible (unrecoverable deletion, funds transferred, content published and indexed). |

Scope rules (precision-over-coverage):
- **Landmark tier only** — enforced as a `validate.py` integrity invariant. `tier` is re-derived each build, so a labeled entry drifting out of the landmark set fails CI rather than shipping a stale judgment.
- **Evidence-gated** — assigned via `data/curation_overrides.json` only where the source evidence describes the closing action, with evidence and review date in the override `_note`. Feed/auto entries stay empty rather than guessing.
- **Absence means unassessed, not `read-only`.**
- The JSON-schema enum carries no order — consumers must rank explicitly (alphabetical sorting puts `irreversible` between the two reversible classes).

Boundary rules (settled in [#74](https://github.com/emmanuelgjr/genai_incidents/issues/74) on INC-03152, the Replit prod-DB deletion):
- **Realized outcome, not intrinsic risk.** Classes describe what the closing action could actually undo per the documented outcome: `irreversible` requires that *no compensating action was possible* — an action that succeeded rules it out, however catastrophic the mutation could have been. Counterfactual severity is already carried by `severity` and `attack_vector`; misleading recoverability claims by the agent belong in the `_note` evidence.
- **Vantage point is the acting agent's session, not the vendor's infrastructure.** `reversible` is reserved for undo available within the acting system's own session or controls and trivially exercised (trash restore, unsent internal draft). Ask **"who had to act?"** — if recovery needed anyone or anything outside the acting agent's session (a human operator, vendor tooling, backups), it is `external-reversible`, even when the tooling is platform-native.

---

## Discovery method

Lineage: [VERIS 1.4.1](https://github.com/vz-risk/veris) `discovery_method`, flattened from its external/internal/partner varieties and AI-adapted (`media-report` has no VERIS parent — journalist investigations surface many AI incidents). Severity says how bad, reversibility says paged-or-queued; `discovery_method` says **which detection investments actually surface GenAI incidents** — e.g. how many landmark incidents were found by external researchers versus the operator's own telemetry.

| Value | Meaning (VERIS parent) |
|---|---|
| `security-researcher` | External researcher / bug bounty (Ext — Security researcher) |
| `actor-disclosure` | The attacker announced, leaked, or extorted (Ext — Actor disclosure) |
| `customer-report` | Affected user or customer reported it (Ext — Customer) |
| `media-report` | Journalist or media investigation surfaced it (AI adaptation) |
| `law-enforcement` | Law enforcement or regulator notified the operator (Ext — Law enforcement) |
| `internal-monitoring` | Operator telemetry: logs, guardrails, anomaly detection (Int — Log review / monitoring) |
| `internal-report` | Reported by an employee or insider (Int — Reported by employee) |
| `vendor-monitoring` | Platform or model-provider abuse detection (Partner — Monitoring service) |
| `other` | Known channel not listed above |

Scope rules — identical to [Reversibility class](#reversibility-class): **landmark tier only** (validate.py integrity invariant), **evidence-gated** via `data/curation_overrides.json` (the source must state the discovery channel; evidence + review date in the override `_note`), and **absence means unassessed, not internally detected**.

---

## VERIS crosswalk (export-only)

Source: <https://github.com/vz-risk/veris> (VERIS 1.4.1 — the incident vocabulary behind the Verizon DBIR and VCDB)

Not a per-incident schema field: a hand-curated crosswalk in [`mappings/veris.json`](../mappings/veris.json) from the controlled `attack_vector` vocabulary to VERIS enum paths, emitted as `veris:*` machinetags in the MISP feed (`scripts/export_misp.py`). Anchored on VERIS 1.4.1's GenAI enums (`action.hacking.variety` "Prompt injection", asset "S - LLM application"). It makes incidents legible to DBIR-contributor and risk-quantification consumers without adding schema surface.

Curation rules: closest defensible enum only — values with no honest VERIS equivalent (`algorithmic-bias`, `adversarial-input`, `other`) stay unmapped; the LLM-application asset tag is attached only to vectors that by definition target an LLM/agent app. Deliberately **not** derived by chaining ATLAS→ATT&CK→VERIS: only ~20% of ATLAS techniques have ATT&CK anchors, and none of the AI-native ones do.

**Use it when:** consuming the MISP feed alongside VERIS-coded corpora (DBIR, VCDB) or FAIR-style risk tooling. Note MISP's bundled `veris` taxonomy predates VERIS 1.4.1, so the AI-specific tags render as plain tags until upstream refreshes it.

---

## OWASP AIVSS (severity scoring, reference only)

Source: *Agentic AI Vulnerability Scoring System v1.0*, OWASP, published 2026-12-22: <https://aivss.owasp.org>, repository
<https://github.com/OWASP/www-project-artificial-intelligence-vulnerability-scoring-system>. The specification is licensed
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Its licence file says that storing AIVSS values, vectors and scores
with attribution is intended use.

AIVSS is not a taxonomy and not a source of incidents. It takes a CVSS v4.0 score and raises it when the flaw is worse because an AI
agent is involved. Five properties decide that: whether text can steer the agent, whether its memory persists, whether the
effect spreads to other agents, whether it games its reward, and how open its extensions are.

**No entry carries an AIVSS score today.** Someone has to judge those five properties for each attack path, so a score cannot be
derived from the fields we hold. Few entries have both a CVSS v4.0 vector and an agent-related attack type, so a small pilot on
those is planned first (plan U11). AIVSS scores vulnerabilities, not real-world harm, so it will never feed `severity`.

---

## How they map to each other

The frameworks overlap deliberately. A single incident often hits **several** codes across taxonomies. Example: ShadowLeak (zero-click ChatGPT Deep Research data exfiltration).

| Taxonomy | Mapping for ShadowLeak |
|---|---|
| OWASP LLM | `LLM01` (indirect prompt injection), `LLM02` (sensitive info disclosure), `LLM03` (excessive agency through connectors) |
| OWASP ASI | `ASI01` (goal hijack), `ASI02` (tool misuse — connectors), `ASI09` (human-agent trust exploitation) |
| NIST AI RMF | `MEASURE-2.7` (security testing gap), `MAP-3.5` (human oversight), `GOVERN-6.1` (third-party connector risk) |
| MITRE ATLAS | `AML.T0051.001` (LLM Prompt Injection — indirect), `AML.T0085.002` (Data from AI Services — Conversation Context and Memory), `AML.T0048` (External Harms) |
| MAESTRO | `L3` origin (connectors), `L5` blind-spot (no telemetry to catch this), `L6` impact (compliance/data) |

Don't pick favorites. Use them together.
