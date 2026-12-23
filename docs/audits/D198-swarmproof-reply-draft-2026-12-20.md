# D198 reply DRAFT for issue #148 (NOT POSTED; the user posts)

**Date:** 2026-12-20; adapted 2026-12-23 to user ruling D200 · DRAFT,
do-not-regenerate record. Earlier versions (before the ruling) are in git history
at 5ba77f0c, f70a07aa and abf7dcab; their "no decision has been made" status and
the decline body no longer apply. The evaluation is
`docs/audits/D198-swarmproof-source-eval-2026-12-20.md`. This draft carries no
personal details beyond the public repository owner handle. It commits to no date.

---

## Reply (adapted to D200: facts + links, built in-house)

Thanks, @MarouaBoud, for the detailed proposal and for the offer of an adapter.

We have reviewed `swarmproof/agent-postmortems` and plan to add it as an upstream
source, in a limited form: structured facts (identifiers, dates, incident type,
CVE ids) and links to your records and their cited sources. We will not copy the
free-text fields or your framework mappings. Your `mappings` use the 2025 edition
of the OWASP LLM Top 10, and ours use the 2026 edition, so those codes would not
carry across in any case.

A meaningful share of your records overlap with entries we already hold (for
example the ones you cross-reference to the AI Incident Database), so for those
the main gain is the extra source links. Roughly half we did not find in our
corpus, and those may become new entries.

On the adapter: thank you, but we will write it ourselves, so that fetching,
licence notes and our build stay in one place. The attribution will be recorded in
our `docs/SOURCE_LICENSES.md` alongside the change that adds the source.

Two questions, so that we honour your terms exactly:

1. `LICENSE-DATA` is the unmodified CC BY 4.0 text and names no licensor. What
   attribution string would you like for the data?
2. We plan to pin a tagged release asset (with `SHA256SUMS`) rather than `main`.
   Is that the copy you would recommend?

We will update this issue when the change lands.

---

## Factual sentences in this draft (for the foreman's string-check)

1. "plan to add it ... structured facts ... and links ... will not copy the
   free-text fields or your framework mappings": D200(2) on the board (option B:
   facts + links only, no upstream free text or labels).
2. "Your `mappings` use the 2025 edition ... ours use the 2026 edition": eval
   section 0.5 / upstream `schema/framework-mappings.yaml` line 13 "(2025)" (gate);
   `docs/DATA_DICTIONARY.md` line 45 (`owasp_llm` 2026).
3. "A meaningful share ... overlap ... for example the ones you cross-reference to
   the AI Incident Database": 8 of 8 feed AIID ids are corpus source ids (foreman
   [R], 2026-12-21).
4. "Roughly half we did not find in our corpus": eval line 50 (15 of 30 no match),
   gate seeded sample 14 of 30 (U3).
5. "we will write it ourselves": D200(2), the proposer's adapter PR declined.
6. "attribution will be recorded in our `docs/SOURCE_LICENSES.md` alongside the
   change that adds the source": invariant 10 (MASTER_IMPROVEMENT_PLAN.md).
7. "unmodified CC BY 4.0 text and names no licensor": gate R6 (byte-identical to
   the CC BY 4.0 legalcode.txt), U5.
8. "tagged release asset (with `SHA256SUMS`)": eval section 0 / reply questions;
   pin by sha256 per U6.

The free-text provenance question of the earlier draft is dropped: under D200 the
free-text fields are not ingested, so the answer no longer changes what we do.
