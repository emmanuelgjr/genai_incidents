# How work runs here

When the user says "work the plan", "next task" or "status", follow this protocol. The plan is
`MASTER_IMPROVEMENT_PLAN.md` and the board is `PROGRESS.md`.

1. Read both. Take the first unblocked task in plan order.
2. Do small tasks yourself. Dispatch a specialist from `.claude/agents/` when the task is large or needs its expertise.
   Give it the task, its "Done when" text, the files, the active invariants and any rulings. One task at a time per
   branch.
3. Review it at the level below. Then merge, record it on the board and push.
4. If counts, public claims, licence text, taxonomy lists or versions changed, run docs-warden once before the next
   release, not after every merge.
5. End with: what changed, what is next, and what is waiting on the user.

## Review levels

Pick the highest level that applies. CI must be green on the branch head at every level.

| Level | Applies to | Review |
|---|---|---|
| **R0** | Docs, audits, board, plan, drafts | CI only. No agent review. |
| **R1** | Code, tests, workflows, the site | One review by red-reviewer (Sonnet). Fix the real defects, re-run CI and merge. No re-gate. |
| **R2** | Published data, IDs, schema, licensing, a new source, a release | One full red-reviewer gate (pass `model: opus`). After fixes, the same reviewer checks only the changed lines. |

- **Wording never bounces a task.** A reviewer lists wording problems as notes, and the author fixes them in passing.
  The exception is text that is itself the deliverable at R2: a licence notice, a public count or a release note.
- A defect must name what breaks for a user, or which active invariant fails.
- A second R2 bounce goes to the user.

## Ask the user first

Anything that drops or summarises data, changes ID width, or changes the project's scope; TAXII server or relabel; an
invariant that conflicts with a task. Agents draft outreach and issue replies, and the user sends them.

# Rules that always hold

The invariants table is in the plan. Enforce the active ones. Also:

- Never hand-edit `data/*.json`. Never delete an entry: set a status and tombstone. IDs and tombstones are append-only.
- Never put a model call or a network call in the build path.
- schema-architect is the only agent that writes `schema/`.

# Working agreements

The incidents behind these are in `docs/process/working-agreements-history.md`.

1. **Commit before showing, and push.** Anything the user should review is committed first, then pushed at the end of
   every run, merged or not. Then check that origin moved: compare `git ls-remote` with the local SHA. "Everything
   up-to-date" after a commit means the push failed. Do board work where `main` is really checked out, and never
   `reset --hard` a branch you are not rewriting.
2. **Publish a field-level delta for every data change:** all affected fields, the entry count and the ID set. A field
   that moved without being declared is a defect.
3. **Idle is not done.** Check the tree for the deliverable's own content, not the agent's summary. If an agent goes idle
   without finishing, prompt it once, then replace it with a fresh one.
4. **Dated records are never rewritten.** Add a dated update that says what changed, and mark the record
   do-not-regenerate. Live surfaces (README, NOTICE-DATA, `.reuse/dep5`, SOURCE_LICENSES, release notices) are corrected
   in place.
5. **Record verdicts on the board:** result, commit, CI run and defects. Do not mark a measurable claim as met on
   someone's word alone; run the command.
6. **A check that cannot fail is not a check.** Name the input that would break it, and see it fail once. Confirm results
   by a different route, and compare entries rather than totals.
7. **While reviewing:** never move a reviewer's tree. State only measured facts in a brief, or label them unverified.
   Check a reviewer's replacement text against the data before using it. Check main's CI after every merge.
