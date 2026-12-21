# D198 reply DRAFT for issue #148 (NOT POSTED; the user posts)

**Date:** 2026-12-20, revised after gate-d198 bounce #1 · DRAFT, do-not-regenerate
record. The audit (`docs/audits/D198-swarmproof-source-eval-2026-12-20.md`) leaves
the decision to ingest, and the choice of option, to the user. This draft
commits to nothing and states no general claim about this project's ingest
practice (the first version did, and the gate refuted it). It carries no personal
details beyond the public repository owner handle. Pick ONE body after ruling.

---

## Body 1 (questions only; no commitment)

Thanks, @MarouaBoud, for the detailed proposal and for the offer of an adapter.

We have read `swarmproof/agent-postmortems`. No decision has been made on whether
to add it as a source, so this is a set of observations and questions.

What we noted:

- The data licence is stated consistently as CC-BY-4.0 (README, `LICENSE-DATA`,
  ADR-0009) and the code as Apache-2.0.
- A meaningful share of the records overlap with entries we already hold, for
  example the ones you cross-reference to the AI Incident Database. If we did
  proceed, our evaluation suggests the value would be primary-source links for
  the records we already hold, and possibly new entries for roughly half of the
  records, which we did not find in our corpus, and that we would keep to
  structured facts and links.
- Your `mappings` use the 2025 edition of the OWASP LLM Top 10. Ours use the 2026
  edition, so we would not copy those codes across.

Questions, so that we honour your terms exactly if we proceed:

1. `LICENSE-DATA` is the unmodified CC BY 4.0 text and names no licensor. What
   attribution string would you like for the data?
2. For the free-text fields (`summary`, `trigger`, `root_cause`, `detection`,
   `prevention` and similar): are they in your own words, or can they include text
   drafted by the optional auto-draft layer, or passages taken from the cited pages?
3. If we used a tagged release asset (with `SHA256SUMS`) as a pin, is that the copy
   you would recommend rather than `main`?

On the adapter: we have not decided anything yet, including who would write one.
Thank you again for the offer; we will update this issue when there is a decision.

---

## Body 2 (use only if the user rules "decline")

Thanks, @MarouaBoud, for the proposal and for the offer of an adapter. We have
looked at `swarmproof/agent-postmortems` and, after review, have decided not to add
it as an upstream source for now. [Reason: for this repository's maintainer to state;
the evaluation does not supply one for this body.] This is not a judgement on the quality of your project. We are happy to
reopen the question if circumstances change.

---

## Factual sentences about OUR repo remaining in this draft (for the foreman's string-check)

1. Body 1: "A meaningful share of the records overlap with entries we already hold,
   for example the ones you cross-reference to the AI Incident Database." (Eval:
   8 of 8 cited AIID ids are corpus source ids; gate: 72 of 181 share a hard id or
   normalised URL.)
2. Body 1: "Ours [OWASP LLM mappings] use the 2026 edition." (`docs/DATA_DICTIONARY.md`
   line 45: `owasp_llm` is the 2026 edition, renumbered 2026-08-17.)
3. Body 1: "No decision has been made on whether to add it as a source" and "we have
   not decided anything yet, including who would write one." (Status claim; true
   until the user rules.)
4. Body 2: "overlap with records we already hold." (Same as 1.)

The conditional sentences ("If we did proceed, our evaluation suggests...", "we
would keep to structured facts and links", "we would not copy those codes across")
describe the evaluation's recommendation, not current practice; the foreman should
confirm the user is content to say even that before posting.
