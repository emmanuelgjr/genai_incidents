# Which taxonomies should we add? Review of 2026-12-25

Dated record: do not regenerate. The live comparison of what we already use is in [TAXONOMIES.md](../TAXONOMIES.md).

**Answer: add one, test two, wait on two.** A new taxonomy is worth adding only if it describes entries we cannot describe today, if
its codes can be assigned from evidence, and if its licence allows it.

## The gap

Measured on 16,132 standing entries at `fe22e28d`:

- 4,462 have no code from our four core taxonomies. 2,174 of those have no CWE either.
- 2,008 of the 4,462 are real-world events. Most come from the OECD monitor.
- 223 of the 2,145 landmark entries have no core code.

These are mostly harms to people, and attacks where AI was the tool and the target was not an AI system. Our security taxonomies do not
describe either.

## Recommendation

| Taxonomy | Verdict | Why |
|---|---|---|
| **MIT AI risk domains** (7 domains) | **Add now** | We already hold a label on 1,687 landmark entries, hidden in tags. It covers 157 of the 223 landmark entries that have no core code. MIT states CC BY 4.0. |
| **NIST AI 100-2 E2025** (attacks on AI) | **Test next** | 30 official ids, from evasion to indirect prompt injection. It is more precise than our attack type, but fits only 683 entries at most. |
| **MITRE ATT&CK** (v20.2) | **Test on a small set** | ATLAS covers attacks on AI. ATT&CK also covers attackers who use AI (`T1588.007`). About 200 entries fit: 186 from the hackingincidents.ai ledger and 14 checked attack cases. |
| **EU AI Act serious incidents** (Article 73) | **Wait** | High value for compliance, but we found only a draft of the guidance, and some high-risk rules were postponed. |
| **OWASP MCP Top 10** | **Wait** | Still a beta. Its page states CC BY-NC-SA 4.0, which does not fit our CC BY-SA 4.0 data. 808 entries mention MCP, so it is worth another look when final. |

**Not suitable as incident labels:** the CSA AI Controls Matrix, Google SAIF and ISO/IEC 42001 list what an organisation should do, not what
happened. Cisco's AI security framework covers much of the same ground as ATLAS, NIST and OWASP, and is one vendor's. The OECD
reporting framework is a list of 29 reporting criteria; use it to check our fields, not as codes.

## How to add each one

**MIT risk domains**
1. Add a field filled only from the label the source gives. Keep the old tags for a release, so nobody's filter breaks.
2. Say on every surface that a model assigned the label and that we have not checked it.
3. Do not guess a domain for other entries. OECD entries need their own evidence first.
4. Check whether the source's subdomain and cause (who, on purpose or not, before or after release) can be carried too.

**NIST AI 100-2**
1. Start with the attack types that have one clear match: indirect prompt injection `NISTAML.015`, evasion `.022`, backdoor `.023`, model
   extraction `.031`, membership inference `.033`.
2. `prompt-injection` (354 entries) does not say whether it was direct (`.018`) or indirect (`.015`), so it needs reading, not a rule.
3. Our attack type matched a person's label on 48 of 100 entries. A code derived from it inherits that error, so measure before
   publishing.

**MITRE ATT&CK**
1. Record a technique only when the entry's own source describes it.
2. Test on the 22 checked attack cases first, since their sources are saved.

## Problems found on the way

- CWE and CAPEC codes were on almost half the entries but missing from the taxonomy page. Fixed.
- 1,383 entries have EU AI Act risk-level tags (`eu-ai-act-*`) that no page explained. They came from the MIT navigator, a retired
  source. They are a model's guess at a legal category, so they should not be shown as a compliance finding.
- We credit MAESTRO to OWASP. The Cloud Security Alliance published it in February 2025, and its top layer is not the "Human Factors &
  UX" of our edition. Check the credit, the layer names and the licence.

## Sources, read or searched on 2026-12-25

Opened: [MIT AI Risk Initiative](https://airisk.mit.edu/) (licence line in the footer),
[NIST AI 100-2 E2025](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-2e2025.pdf) (ids read from the PDF),
[OWASP MCP Top 10](https://owasp.org/www-project-mcp-top-10/),
[ATT&CK terms](https://attack.mitre.org/resources/legal-and-branding/terms-of-use/) and
[versions](https://attack.mitre.org/resources/versions/).

Seen only in search results, so check before relying on them:
[EU draft guidance on serious incidents](https://digital-strategy.ec.europa.eu/en/consultations/ai-act-commission-issues-draft-guidance-and-reporting-template-serious-ai-incidents-and-seeks),
[CSA AI Controls Matrix v1.1](https://cloudsecurityalliance.org/artifacts/ai-controls-matrix-v1-1),
[Cisco framework](https://arxiv.org/html/2512.12921),
[OECD reporting framework](https://doi.org/10.1787/f326d4ac-en),
[CSA article on MAESTRO](https://cloudsecurityalliance.org/articles/agentic-ai-threat-modeling-framework-maestro),
[CWE terms](https://cwe.mitre.org/about/termsofuse.html). Google SAIF and ISO/IEC 42001 were judged from general knowledge.
