# D198 reply DRAFT for issue #148 (NOT POSTED; the user posts)

**Date:** 2026-12-20 · DRAFT, do-not-regenerate record. The audit
(`docs/audits/D198-swarmproof-source-eval-2026-12-20.md`) leaves the decision to
ingest, and the choice of option, to the user. This draft therefore commits to
nothing. It carries no personal details beyond the public repository owner handle;
the user adds their own sign-off, if any. Pick ONE of the two bodies below after
ruling.

---

## Body 1 (undecided / asking questions; fits any ruling except "decline now")

Thanks, @MarouaBoud, for the detailed proposal and for the offer of an adapter.

We have read `swarmproof/agent-postmortems` and want to be careful about how any
upstream source is treated here, so a few notes on what we found, and three
questions.

What we found:

- The data licence is stated consistently as CC-BY-4.0 (README, `LICENSE-DATA`,
  ADR-0009), and the code as Apache-2.0. Our own data grant is CC BY-SA 4.0 for
  current copies, and we keep each upstream's attribution attached to what we reuse.
- A meaningful share of the records are already represented in this dataset (for
  example the records you cross-reference to the AI Incident Database, and the
  CVE-backed ones), so the practical value to us would be primary-source links and
  new events, rather than bulk new rows.
- Any ingest here fetches through our own fetch module, from a pinned, checksummed
  snapshot, and keeps only structured facts and links. We do not carry upstream
  free-text prose or upstream framework labels. (Your mappings use the 2025 edition
  of the OWASP LLM Top 10; ours use the 2026 edition, so we would not import them in
  any case.)

Questions, so that we honour your terms exactly if we proceed:

1. `LICENSE-DATA` is the unmodified CC BY 4.0 text and names no licensor. What
   attribution string would you like us to use for the data, for example
   "agent-postmortems, Swarm Proof (github.com/swarmproof/agent-postmortems),
   CC BY 4.0"?
2. The free-text fields (`summary`, `trigger`, `root_cause`, `detection`,
   `prevention` and similar): are they written in your own words, or can they
   include text drafted by the optional auto-draft layer, or passages taken from the
   cited pages? We would keep those fields out until we know.
3. For a stable pin we would use a tagged release asset (with `SHA256SUMS`) rather
   than `main`. Is that the copy you recommend, and have any `incident_id` slugs
   ever been renamed or removed between releases?

On the adapter: we are not ready to commit to ingesting, and if we do we would write
and review the adapter ourselves, so that fetching, licence notes and our
deterministic build stay in one place. Thank you again for the offer. We will update
this issue when we have decided.

---

## Body 2 (use only if the user rules "decline")

Thanks, @MarouaBoud, for the proposal and for the offer of an adapter. We have
looked at `swarmproof/agent-postmortems` and, after review, have decided not to add
it as an upstream source for now. The main reasons are overlap with records we
already hold and our rule of keeping upstream free text and upstream labels out of
the dataset. This is not a judgement on the quality of your project. We are happy to
reopen the question if circumstances change.
