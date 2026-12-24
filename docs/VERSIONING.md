# Versioning

> **Scope note.** This document is WS6-T1's deliverable, and only one part
> of it exists here today: the **release-cut checklist** below. WS6-T1 also
> covers `__version__` / `data_version` / `data_date` exposure in the
> Python package, `fetch_latest()` with SHA-256 verification and caching,
> and an explicit "what bumps what" policy (what triggers major / minor /
> patch). **None of that is written yet.** Do not treat this file as the
> finished WS6-T1 deliverable — it answers one question only: the exact,
> numbered sequence of steps to cut a release, because the last cut
> (`v2.9.0`) skipped one of them silently and nothing caught it.

## Why this checklist exists

`v2.9.0`'s tag reached `origin`, its Zenodo deposit landed, and its gated
release notes landed — but **no GitHub Release object was ever published.**
The repository's Releases page kept showing `v2.8.0` as "Latest" for an
already-shipped version until someone noticed and published it by hand.
Nothing in the cut process failed loudly; the step that would have created
the Release object was simply never executed, and every other artifact
looked complete without it. **The cut was not under-executed — it was
under-specified: no document enumerated the steps, so there was nothing to
check off and notice a gap in.** This checklist exists so that gap has a
name and a position in a numbered sequence, and so a future cut can be
verified against it rather than against memory.

## Two structural defects of GitHub Release bodies, so nobody rediscovers them mid-cut

1. **Relative links 404 on a rendered release page.** A release body is
   displayed outside the repository's file-tree context, so a link like
   `../../mappings/owasp_llm_2025_to_2026.json` or `docs/foo.md` resolves
   against the wrong base and 404s. Every link in a release body must be an
   absolute URL:
   `https://github.com/emmanuelgjr/genai_incidents/blob/main/<path>`.
2. **GitHub emits no heading anchors in release bodies.** Unlike a rendered
   Markdown file in the repository (where `## Foo` gets `#foo`), a release
   body's own headings are not anchorable, so an in-body link like
   `[see below](#verification)` is dead on the release page even though the
   identical file renders that anchor correctly everywhere else (README,
   the repo's own file view). Any release-notes document that intends to be
   published verbatim as a Release body must not rely on its own anchors.

`docs/releases/v2.10.0.md` is published as the Release body verbatim (step
7), so it must hold to both constraints — and "must hold to" is a claim
worth checking rather than asserting: `grep -n '](#' docs/releases/v<version>.md`
should return no matches (no in-body anchor links). For relative links, do
not grep a list of prefixes you hope is exhaustive (`](\.\./`, `](docs/`,
`](\./` — an earlier draft of this checklist used exactly that pattern, and
it would not catch `](mappings/x.json)`, a same-repo relative link with no
leading `./`, `../`, or `docs/`). Instead enumerate every link target and
exclude the ones that are already absolute:
```bash
grep -nE '\]\([^)]*\)' docs/releases/v<version>.md | grep -vE '\]\(https?://'
```
Any line this returns is a non-absolute link and must be fixed before
publishing. A prior draft of this checklist asserted compliance here
without running either check, and the release notes at the time contained
exactly one live in-body anchor link in their own opening paragraph —
caught at gate review, not by this file. Run both checks as part of step
1's gate, not just once at drafting time.

## The `+main` label (D132)

Ruling D132 (2026-10-14): no surface pairs a **release** version with
**post-release** counts. Between cuts `data/stats.json` `version`, the build
manifest, the HF card, `INCIDENTS.md`, the site header and the README badge cell
read `<last-release>+main` (e.g. `2.13.0+main` between v2.13.0 and v2.14.0). At a cut the suffix is dropped:
the version becomes the new release and is plain again.

**How the build knows, with no network, no model and no git.**
`data/last_release.json` is a committed marker (written by
`scripts/mark_release.py` at each cut) holding the release version, date, the
released counts and `rows_sha256`, a digest of the release's `incidents` rows.
`scripts/release_label.py` hashes the current rows the same way: equal -> plain
version; different -> `<version>+main`. It is **not** `git describe`, because a
shallow CI clone has no tags and the same commit would then build to different
bytes. The digest covers the rows, not the counts, so a change that keeps every
count equal still flips the label.

**What carries which string.**

| Surface | Carries |
|---|---|
| `data/stats.json` `version`, build manifest `version`, `INCIDENTS.md`, README badge cell, HF card, `version_label` in the slim `incidents.min.json` and in the site's `incidents.core.json` (derived from the slim file; the site header reads the core payload) | the label (`2.13.0+main` between cuts) |
| README "Latest release" paragraph (`stats:release_*` markers) | the **released** version, date and counts (`stats.json` `last_release`), never the live ones |
| `pyproject.toml`, `.zenodo.json`, `CITATION.cff`, `USER_AGENT`, `"version"` in `data/incidents.json` | the plain release version. They name a release line, not a data state; PEP 440 treats `2.13.0+main` as a local version that PyPI rejects and pip ranks above `2.13.0`, so the package version is deliberately **not** suffixed. |

`scripts/check_stats_drift.py` fails if a plain version sits beside counts that
differ from the release's, if `+main` is claimed while the rows equal the
release's, if `last_release.json` does not name the top released CHANGELOG
version (a cut that forgot `mark_release.py`), or if a version-carrying surface
disagrees with `stats.json`.

## The release-cut checklist

1. **Release notes written and gated *before* the cut.** The notes file
   (`docs/releases/v<version>.md`) is drafted, its figures independently
   re-derived against the pre-cut tree (not copied from the board or the
   CHANGELOG), and it passes red-reviewer gate review — all **before** any
   version string in the repository changes. This ordering exists so the
   disclosure is reviewable while the decision to cut is still open, and so
   every number in the notes is checked against the tree a reader will
   actually receive, not against a tree that no longer exists by the time
   anyone reads the notes.

2. **Bump the five version strings this project maintains.** All five must
   agree, and none is derived from another automatically — this is a
   manual, checklist-verified step. **A prior draft of this checklist named
   only four; the fifth (the User-Agent) is easy to miss precisely because
   it lives in code that runs at ingest time, not at build or cut time:**
   - `scripts/merge_and_dedupe.py` — the `"version"` key in the `out` dict
     written to `data/incidents.json`. Find it with
     `grep -n '"version": "2\.' scripts/merge_and_dedupe.py` rather than a
     hardcoded line number — this file's own line count moves as other
     work lands (it is currently mid-migration on an unmerged branch that
     will shift it by roughly 150 lines the day after this cut), and a
     line reference here would silently stop pointing at the right line by
     the next release.
   - `pyproject.toml` — the top-level `version = "..."` field.
   - `src/genai_incidents/_version.py` — `__version__` (what `genai_incidents.__version__`
     and the `VERSION` alias return; R05). `tests/test_version_single_source.py` and the
     clean-venv wheel step in `validate.yml` fail if it differs from `pyproject.toml`.
   - `CITATION.cff` — **three** separate fields, all of which must move
     together: the top-level `version:`, the `preferred-citation.version:`,
     and `date-released:` (set to the actual cut date, not the notes'
     drafting date if they differ).
   - `.zenodo.json` — the top-level `"version"` field.
   - **Licence switch (D191, FD-6): the first cut after the new licence files
     land.** `CITATION.cff` (`license:`) and `.zenodo.json` (`"license"`) describe
     the release, so they keep `CC-BY-4.0` while the version they carry is
     v2.14.0, and they change to `CC-BY-SA-4.0` **in the same edit** that bumps
     their version. Their abstract and description sentences about the licence
     change in that edit too. `pyproject.toml`'s `license` describes the files a
     build ships and is already `Apache-2.0 AND CC-BY-SA-4.0`. A version bump
     without the licence switch, or the reverse, is a defect.
   - `ingest/common.py`'s `USER_AGENT` constant — the literal version
     string every ingest HTTP request sends to every upstream host
     (`genai_incidents/<X.Y.Z> (+https://github.com/emmanuelgjr; ...)`, where `<X.Y.Z>` is the
     version being cut), also
     quoted verbatim in `docs/INGESTION_CONDUCT.md`. The code comment
     directly above it already states the policy — *"If you bump
     `pyproject.toml`'s version, bump this string too"* — because no single
     source of truth for the project version exists yet across these five
     locations. **This is a code change, so it is out of scope for
     whoever executes this checklist under WS6's file restrictions to make
     unilaterally here; route it to whoever owns `ingest/common.py` for
     this cut, and update the matching literal in
     `docs/INGESTION_CONDUCT.md` in the same change.** Do not skip this
     bullet silently — either the string moves with the rest, or this
     checklist records why it didn't for this specific cut.

   **Two release-text edits belong to this step too, because step 4's drift
   check now fails without them** (`scripts/check_stats_drift.py`,
   v2.13.0 item 1): (i) promote `CHANGELOG.md`'s `## [Unreleased]` content
   to a `## [X.Y.Z] — YYYY-MM-DD` heading (keep a fresh empty
   `## [Unreleased]` above it) — the top *released* heading is what the
   check treats as the current version and release date; (ii) update the
   README `## 🚨 Latest release` lead line to
   `**X.Y.Z — released YYYY-MM-DD.**` with the same version and date. Also re-read the sentence
   "The headline counts at the top of this page are for `main` and are labelled with the `+main`
   version suffix; they have grown since this release": it is **false at a cut** (the headline
   counts are then the release's) and must be removed or re-tensed in the same edit (D132).

3. **Build, commit, mark the release, rebuild (D132).** The order matters
   because `scripts/mark_release.py` reads `data/incidents.json` from a
   **committed** revision (`git show <rev>:data/incidents.json`), **not the
   working tree**, and refuses a revision whose header `version` is not the one
   being cut (`tag v2.14.0 data/incidents.json says version '2.13.0'`):
   (a) after the step-2 bumps, run `make build`; (b) commit the result (the
   rows and the bumped header); (c) run
   `python scripts/mark_release.py --tag v<version> --rev HEAD` (before the tag
   exists; afterwards the default `--rev` is the tag); (d) run `make build`
   again so `stats.json` and every labelled surface drop the `+main` suffix;
   (e) commit `data/last_release.json` and the regenerated outputs (rows are
   unchanged, so the digest stays valid). Until (c) the label reads
   `<old release>+main` and the step-4 drift check fails by design. After step 6
   `tests/test_release_label.py` re-derives the marker from the tag itself.
   *Limit:* `check_stats_drift.py` cannot validate the marker's counts or digest
   without the tag (e.g. a hand-edited `incident_count` in the marker passes
   it); only that test catches this, and it skips where tags are not fetched
   (shallow clones). `validate.yml` uses `fetch-depth: 0`, so CI runs it. On the
   release PR the tag does not exist yet, so the test checks the marker against
   the committed rows instead.
   Step (a)'s `make build` is the full pipeline described next, and so is (d):
   **Rebuild with `make build` — never hand-edit `data/stats.json` or
   `data/incidents.json`, and never run only half the pipeline.** The
   `Makefile` target is `build: merge render render-docs-stats validate` —
   `merge` alone (`parse_existing.py` + `merge_and_dedupe.py`) is **not**
   equivalent to `make build` and must not be treated as such: `render`
   (`scripts/render_markdown.py`) is what writes both `data/stats.json` and
   `INCIDENTS.md`'s own `**Version:**`/`**Generated:**` lines, and `validate`
   is the schema/ID gate. Running only `merge` writes the new version into
   `data/incidents.json` but leaves both `data/stats.json` and `INCIDENTS.md`
   at the old version (`render` writes both). Step 4's drift check still
   fails, but not on `INCIDENTS.md`: that file agrees with the stale
   `stats.json`, so its **Version:** check stays silent. It fails because
   the step-2 edits (`pyproject.toml`, `.zenodo.json`, both `CITATION.cff`
   versions, the `USER_AGENT`) disagree with the stale `stats.json`, and
   because `stats.json` disagrees with the top released `CHANGELOG.md`
   heading. Run `make build` in full.

   **Feed withdrawals (cut-time; whoever runs step 3 runs this).** Before the
   step-3 build commit, run `make feed-withdrawals PREV_TAG=<previous release tag>
   VERSION=<X.Y.Z being cut> DATE=<cut date> REASON="..."`. It appends to
   `data/feed_withdrawals.json` every STIX/TAXII object the previous release
   published and this one does not (the next bundle then carries each as
   `revoked: true`); commit the ledger with the cut. It needs tags
   (`git fetch --tags`) and fails loudly without them; an empty append means
   nothing was withdrawn.

   **Verify the rebuild changed no corpus row**, at the field level, not
   just a line count (`git diff --stat` reports lines changed in the
   pretty-printed JSON, which is not the same claim as "only one field
   changed" — a single value edit can move surrounding line boundaries
   depending on formatting, and conversely a large `--stat` count can still
   be confined to one JSON key repeated many times):
   ```bash
   git show HEAD~1:data/incidents.json > /tmp/before.json   # or the pre-rebuild commit
   python - <<'EOF'
   import json
   before = json.load(open("/tmp/before.json", encoding="utf-8"))
   after = json.load(open("data/incidents.json", encoding="utf-8"))
   top_diff = {k for k in set(before) | set(after) if before.get(k) != after.get(k)}
   print("top-level keys changed:", top_diff)   # expect {"version"}, or {"version", "generated"}
   b_ids = {e["id"] for e in before["incidents"]}
   a_ids = {e["id"] for e in after["incidents"]}
   print("ID set changed:", b_ids != a_ids)      # expect False
   # Index once (O(n)); a linear scan per entry over ~13,000 rows is ~85M
   # comparisons and needlessly slow for a step run on every cut.
   before_by_id = {e["id"]: e for e in before["incidents"]}
   changed_entries = [e["id"] for e in after["incidents"]
                      if e != before_by_id.get(e["id"])]
   print("entries with any field changed:", len(changed_entries))  # expect 0
   EOF
   ```
   If `top_diff` contains anything besides `version` (and `generated`, only
   when the build ran on a day some entry's `updated` also legitimately
   changed — see `docs/releases/v2.10.0.md`'s `generated`-semantics
   disclosure), or if the ID set or any entry differs, stop — a
   version-string cut must not be a silent data cut. The same `version`
   string also lands in `data/incidents.min.json`, and `make build`'s
   `render` step (`scripts/render_markdown.py`) copies that file to
   `docs/data/incidents.min.json` and `src/genai_incidents/data/incidents.min.json`
   — no site deploy is involved. Spot-check all three, since they are
   downstream copies of the same field and a rebuild that updates
   `data/incidents.json` but not its derived artifacts is its own kind of
   silent gap. (The Pages deploy and `make docs-data` re-copy the file
   independently, but the committed copies come from `make build`.)

4. **Run the docs-stats renderer and confirm its actual boundary.**
   `make build` (step 3) already ran `render-docs-stats`
   (`python scripts/render_docs_stats.py`), which templates
   `data/stats.json`'s counts into the **five** doc surfaces
   `scripts/stats_docs_lib.py`'s `DOC_SURFACES` names — `README.md`,
   `docs/DATASHEET.md`, `docs/index.html`, `docs/_config.yml`,
   `CITATION.cff` — not "every" surface. `python scripts/check_stats_drift.py`
   must exit 0 against those five. It also now fails if, after step 2, any
   of these disagree with `data/stats.json` `version` / the top released
   `CHANGELOG.md` heading: the README Latest-release lead line (version and
   release date), `pyproject.toml`'s `[project]` version, `.zenodo.json`,
   `CITATION.cff` (both versions and `date-released`), the `ingest/common.py`
   `USER_AGENT` version, `INCIDENTS.md`'s `**Version:**` line, and any
   hardcoded count or version literal in the Hugging Face card template.
   If it fails here, you skipped a step-2 edit; fix that, do not defer to
   step 5.

   **Two surfaces to be clear about:**
   - **`INCIDENTS.md`** is not in `DOC_SURFACES` (no stats markers), but the
     drift checker does read its `**Version:**` line (written by
     `render_markdown.py`, part of `make render`, already run in step 3)
     and fails this step if it disagrees with `data/stats.json`. To eyeball it
     yourself, `grep -n '^- \*\*Version:\*\*' INCIDENTS.md` shows the line;
     that is optional redundancy, not the only guard.
   - **The Hugging Face card**: the *template* (`CARD` in
     `scripts/export_huggingface.py`) is checked by this step for
     placeholders and literals; the *generated* `dist/hf/README.md` is not.
     It is *not* templated by `render_docs_stats.py`
     despite reading like one of "the" doc surfaces — it is generated
     separately, by `scripts/export_huggingface.py`, which reads
     `data/incidents.json`'s own `"version"` field directly (already
     correct after step 2/3, by a different mechanism than invariant 6's
     marker sweep). **Nothing in steps 1–9 of this checklist runs that
     export.** The *shipped* card is correct because `huggingface.yml`
     runs `export_huggingface.py` itself, triggered by `release: published`
     (step 7) — so by the time step 9 checks that workflow's run, the
     published card is already generated fresh from the bumped data file,
     independent of this checklist. What is **not** current is any
     `dist/hf/README.md` already sitting in a local working tree from
     before this cut — that file is stale until something runs the export
     locally, and this checklist deliberately does not do that (it is
     redundant with what the workflow already does on publish). If you
     want to eyeball the card's content before trusting the workflow, run
     `make huggingface` locally and read `dist/hf/README.md`'s
     `Dataset version <x>` line yourself — but treat that as an optional
     spot-check, not a step this checklist requires.

5. **Sweep live surfaces for prose the bump just made false.** The
   drift check in step 4 catches stale *numbers* inside markers, plus the version literals it
   is told to read. Exactly: the README Latest-release lead line (version and
   release date), `pyproject.toml` `[project]` version, `.zenodo.json` `version`,
   `CITATION.cff` top-level `version:`, `CITATION.cff` `preferred-citation`
   `version:`, `CITATION.cff` `date-released`, the `ingest/common.py`
   `USER_AGENT` version, the `INCIDENTS.md` **Version:** line, and the HF card
   template (no version or total literal allowed at all); it does
   not read English prose. The `v2.9.0` cut hit exactly this: after the version
   marker updated to read `2.9.0`, an adjacent paragraph still claimed *no
   version had been bumped or tagged yet* — true when it was written, false
   the moment the marker next to it changed, and nothing failed because the
   marker itself was correct. Before tagging, grep the live surfaces
   (README, `docs/DATASHEET.md`, the site, the HF card, `NOTICE-DATA`) for
   version-relative language — "not yet bumped," "still unreleased,"
   "current version" used as a fixed description rather than a marker —
   and fix any sentence the bump itself just made false. This is a human
   read-through, not a script; it is the step most likely to be skipped
   under time pressure, which is exactly why it has its own numbered line
   here rather than being folded into step 4.

   **This step has now caught the same failure class twice.** On the
   `v2.10.0` cut — this checklist's first real use — after the version
   marker auto-updated to `2.10.0`, README's "Latest release" paragraph
   still described `v2.9.0`'s licensing work, still carried `v2.9.0`'s
   date, and still linked to `v2.9.0`'s own release notes: the identical
   shape as the `v2.9.0` failure this step was written to catch (a stale
   English paragraph sitting next to a correctly-bumped marker),
   reproduced verbatim on the very next cut. This is not evidence the
   underlying problem is fixed — it is evidence this class of failure
   recurs on every cut by default, and evidence that a manual, non-marker
   read-through step is needed for the *prose* of the Latest-release
   paragraph. (Updated v2.13.0: the paragraph's lead-line version and
   release date are now caught by the drift check in step 4; the rest of
   the paragraph's English, links and "previous release" text are still
   only caught by this read-through.)

   **Pre-publish check: the site a11y workflow must be green on the release
   commit.** `.github/workflows/a11y.yml` (axe-core, Lighthouse, 380px
   overflow, `docs/data/SHA256SUMS`) only runs on pushes and pull requests
   that touch the paths it lists (`docs/**`, `tests/a11y/**`, ...), and no
   other gate runs it. During the v2.13.0 cut a docs merge that touched the
   site broke a11y and nobody noticed, because nothing in this checklist
   looked. Before tagging, run
   `gh run list --workflow=a11y.yml -b main --limit 3 --json headSha,conclusion,status,createdAt`
   and confirm the newest run for the commit you are about to tag (or, if
   that commit touched no a11y path and so has no run, the most recent run
   on `main`) has `status: "completed"` and `conclusion: "success"`. If the
   cut touched `docs/**` and no run exists, dispatch one:
   `gh workflow run a11y.yml --ref <branch>`, then
   `gh run watch <id> --exit-status`. A red or missing run blocks the tag.

6. **Tag, and push the tag.** `git tag -a v<version> -m "v<version>"` on
   the commit that carries the bumped strings, then `git push origin
   v<version>`. Confirm with `git ls-remote --tags origin v<version>` —
   local-only is not done, per this project's standing push discipline.

7. **Publish the GitHub Release object against the existing tag — its own
   numbered step, because this is the exact step `v2.9.0` skipped.** The
   tag existing on `origin` does **not** create a Release object; those are
   two different things GitHub happens to let you conflate, and the gap
   between them is invisible unless someone visits the Releases page.
   `gh release create v<version> --title "v<version>" --notes-file
   docs/releases/v<version>.md` (or `gh release create v<version> --tag
   v<version>` against the already-pushed tag, then `--notes-file`).
   **Byte-verify the published body against the source file** — `gh
   release view v<version> --json body -q .body` compared against
   `docs/releases/v<version>.md` — because a release body is a copy GitHub
   stores independently of the repository file, and the two can drift the
   moment either is edited post-hoc without the other. Remember the two
   structural defects above: the body must already use absolute links and
   no in-body anchors, or it will render broken on the page this step
   creates.

8. **The Zenodo deposit / redeposit step.** Cross-references WS6-T7's
   redeposit workflow in full; not restated here. In brief: a new
   **version-DOI** deposit is minted for this release (concept DOI
   `10.5281/zenodo.20248675` stays fixed across every version and is what
   every citation surface carries — `CITATION.cff`, README, the datasheet,
   the site, the HF card — per the existing concept-vs-version convention
   documented at `README.md#how-to-cite`). `.zenodo.json`'s version field
   (bumped in step 2) is what Zenodo's GitHub integration reads to label
   the new deposit; confirm it matches `CITATION.cff` before the deposit
   fires, since a mismatch here would publish an incorrectly labeled
   archival record that cannot be un-published, only superseded by another
   deposit.

   **8b. Re-sync the published Release body with the new DOI.** Step 7
   published the Release body **before** this step minted the version DOI
   — necessarily, since the DOI does not exist until the deposit fires —
   so if the release notes file promises a version-DOI line that "will be
   updated in place once it exists" (as `docs/releases/v2.10.0.md` does),
   that promise is only kept if this sub-step actually runs. Edit the
   source file first (`docs/releases/v<version>.md`, filling in the real
   version DOI), then push the published Release into agreement with it:
   `gh release edit v<version> --notes-file docs/releases/v<version>.md`.
   **Re-run step 7's byte-verify** (`gh release view v<version> --json
   body -q .body` against the file) after this edit — a Release body is a
   copy GitHub stores independently of the repository file, so editing the
   file alone does not touch the already-published page, and skipping this
   re-verify is exactly how the two would drift.

9. **Post-cut verification.** `gh release view v<version>` must return a
   **published, non-draft** release (check the absence of a `"draft":
   true` marker in `gh release view v<version> --json isDraft`). This is
   the step that would have caught `v2.9.0`'s gap immediately if it had
   existed then: a release that is tagged, deposited, and gate-passed but
   never actually published as a Release object is exactly the state this
   step is designed to detect and refuse to call "done."

   Also confirm `huggingface.yml` and `publish.yml` both fired **for this
   release specifically**, not merely recently — `gh run list --limit 1`
   with no filter returns the newest run of *any* trigger and would pass
   whether or not this cut fired anything, which is not a check. Filter by
   branch/tag and inspect the triggering event:
   ```bash
   gh run list --workflow=huggingface.yml -b v<version> \
     --json headBranch,event,status,conclusion,createdAt --limit 5
   gh run list --workflow=publish.yml -b v<version> \
     --json headBranch,event,status,conclusion,createdAt --limit 5
   ```
   Each must show at least one run with `event: "release"` and
   `conclusion: "success"` against `headBranch: "v<version>"` — anything
   else (no rows, or rows with a different event) means the release
   silently failed to trigger its downstream publications and step 9 is
   not satisfied by a green `gh run list` alone.

   **`release-assets.yml` is a third downstream workflow (v2.13.0 item 8).**
   It attaches `incidents.stix.json`, `incidents.min.json`, `taxii2.zip`,
   `misp-feed.zip`, `build_manifest.json` and `SHA256SUMS` to the Release.
   Before it existed a Release carried no assets at all. Check it the same way
   (`gh run list --workflow=release-assets.yml -b v<version> ...`), then verify
   the result instead of trusting the green tick:
   ```bash
   gh release download v<version> --dir /tmp/v<version>-assets
   (cd /tmp/v<version>-assets && sha256sum -c SHA256SUMS)
   python -c "import json;m=json.load(open('/tmp/v<version>-assets/build_manifest.json'));print(m['commit'],m['built_at'],m['incident_count'])"
   ```
   `build_manifest.json`'s `commit` must be the commit the tag points at
   (`git rev-parse v<version>^{commit}`), and its counts must equal
   `data/stats.json` at that tag.

   **Known failure for v2.13.0 manifests:** the `build_manifest.json` attached to
   the v2.13.0 Release lacks `unverified_count` (added afterwards under D130), so it
   **fails the current `schema/build_manifest.schema.json`** (`unverified_count` is
   required) and `export_integrity.py verify` will report it. It also lacks
   `taxonomy_versions.owasp_dsgai` (added afterwards under D133, also required), a
   second reason it fails, and `taxonomy_versions.maestro` and
   `taxonomy_versions.nist_ai_rmf` (added afterwards under D146-2, both required),
   a third. A consumer validating an old manifest against the current schema
   should expect exactly these four missing-key errors and nothing else. Any
   manifest stamped after D133 but before D146-2 fails on the two D146-2 keys
   alone. That is expected and
   disclosed in CHANGELOG; do not "fix" the old asset. The v2.13.0 manifest's
   `version` is the plain `2.13.0`, which is correct for it. From the next cut on,
   the manifest validates and carries a plain version only if the data is exactly
   that release's.

   **Wait for `status: "completed"` before reading `conclusion` — do not
   run the check above immediately after step 7.** Both workflows are
   still `in_progress` with `conclusion: null` for some time right after
   the release publishes, and `null` is neither success nor failure. An
   operator who runs the assertion the moment step 7 finishes will see
   `null`, reasonably conclude the check itself is broken, and skip it —
   **a correct step that appears broken gets skipped, which is worse than
   the step being absent**, so this needs an explicit wait rather than a
   note to "run it a bit later." Poll status first, then read conclusion
   only once it is completed:
   ```bash
   gh run list --workflow=huggingface.yml -b v<version> \
     --json databaseId,status --limit 1 --jq '.[0].databaseId' \
     | xargs -I{} gh run watch {} --exit-status
   ```
   `gh run watch --exit-status` blocks until the run reaches `completed`
   and itself exits non-zero on failure, so it doubles as the assertion —
   repeat for `publish.yml`'s run. Only after both watches return should
   the `conclusion: "success"` check above be treated as meaningful; a
   `null` conclusion at any point before that is the workflow still
   running, not a defect in this step.

## A known gap this checklist does not close: the window between step 7 and step 9

**The Release object is created (step 7) before its downstream artifacts
are known to have succeeded (step 9) — that ordering exists by
construction, not by oversight, since step 7 is what *triggers*
`huggingface.yml`/`publish.yml` in the first place, and they cannot
succeed or fail before they run.** The consequence: for the real duration
of those workflow runs, **a release can be publicly "cut" — visible on the
Releases page, tagged, gate-passed — while a distribution channel has
silently failed**, and nothing before step 9 would show it.

This is not hypothetical: on the `v2.10.0` cut, **PyPI publication failed**
after the Release was already public —
`InvalidDistribution: '2.5' is not a valid metadata version`, a
twine/setuptools version mismatch, surfaced only when step 9's workflow
check was run. Nobody watching the Releases page during that window would
have known; the GitHub Release itself gave no signal.

**This checklist does not close that window — it cannot, since the trigger
ordering is what GitHub's `release: published` event model requires — but
it should not go unnamed, and step 9 should not be read as "the release
didn't really happen until this step passes."** The release did happen at
step 7; step 9 is where you find out whether everything it was supposed to
trigger actually worked. **When step 9 finds a failure like this one:**
fix the underlying cause first (here: pin or fix the `twine`/`setuptools`
versions the publish workflow uses), then re-trigger the specific failed
workflow manually against the already-published release rather than
re-cutting anything — `gh workflow run publish.yml` — which is how the
`v2.10.0` PyPI failure was actually resolved. Re-run step 9's check
afterward to confirm the re-triggered run completed successfully.


## A licence change is a consumer-facing notice (D191)

D191 (2026-12-14) changes the licences: data CC BY 4.0 to CC BY-SA 4.0, code MIT
to Apache-2.0. The licence files a copy carries decide its terms: copies carrying
the Apache-2.0 `LICENSE` and the CC BY-SA 4.0 `LICENSE-DATA` (the commit that adds
these licence files, and every later commit and release) are under the new
licences; copies carrying the earlier MIT `LICENSE` and CC BY 4.0 `LICENSE-DATA`
(releases up to and including v2.14.0, and main before that commit) stay under
the terms they carry. SemVer here is about schema and ID changes, so a licence
change does not bump a version part by itself; which version number carries it is
chosen when that release is cut. What the cut must do: name the change at the top
of the release notes and the CHANGELOG entry, name the first release under the new
licences, state that releases up to and including v2.14.0 stay under the MIT and
CC BY 4.0 terms they carry, switch the release metadata (`CITATION.cff`,
`.zenodo.json`) together with its version (step 2), and check that the licence
strings agree on every channel that carries one: `LICENSE`, `LICENSE-DATA`,
`pyproject.toml`, `CITATION.cff`, `.zenodo.json`, the Hugging Face card, the MISP
feed README and the site footers. The STIX bundle and TAXII collection carry no
dataset-level licence string, only the per-row `x_content_license`.

## What bumps what in the exports (v2.13.0 item 8)

The STIX bundle, the static TAXII collection and the MISP feed are generated at
export time and never committed. Their change-detection fields are derived, not
stamped:

| Surface | Field | Rule |
|---|---|---|
| STIX incident SDO, its relationships | `modified` | the entry's `updated` date, with `scripts/export_stix.py` `EXPORTER_VERSION` alone (no revision term) in the millisecond field (`2026-01-04T00:00:00.001Z`); never earlier than `created` |
| STIX `attack-pattern` | `modified` | the pinned ATLAS `release_date` (floor 2024-01-01), same version suffix |
| STIX `vulnerability` | `modified` | constant (a CVE object's content is its id), same version suffix |
| STIX `identity` (carries `x_taxonomy_versions`) | `modified` | newest of every incident's `updated` and the taxonomy release dates, with `EXPORTER_VERSION + (revision − 1)` in the millisecond field, where *revision* is the 1-based position of the current `taxonomy_versions` in `scripts/taxonomy_versions.py` `REVISIONS` (`tv_revision()`); the only STIX object that carries the revision term |
| STIX `revoked` tombstone (R02, D184 RU-08) | `modified` | strictly later than the last published version: the withdrawal release date with `EXPORTER_VERSION` in the millisecond field, or the last published `modified` + 1 ms if that is not later. The withdrawn set is `data/feed_withdrawals.json`, append-only, derived by `scripts/feed_withdrawals.py` from two release bundles; an id that is live again is not tombstoned |
| TAXII `manifest.json` | `version` / `date_added` | the object's `modified` / `created` (no separate state) |
| MISP event + manifest | `timestamp` | newest `updated` among the event's incidents (fallback `added`, then Jan 1 of the event's year), in Unix seconds, plus `scripts/export_misp.py` `EXPORTER_VERSION + (revision − 1)` seconds, *revision* as for the STIX `identity` row (every event carries the taxonomy-version machinetags) |

`updated` moves exactly when an entry's content fields change
(`scripts/merge_and_dedupe.py` `_CONTENT_FIELDS`), so an entry with no content
change keeps a byte-identical SDO across builds.

**Bump `EXPORTER_VERSION` (STIX and/or MISP) in the same change as any of:**
a new or removed `x_` property or machinetag (`x_status` and the `genai-incidents:status` tag, EXPORTER_VERSION 2), a changed `source_name`/comment,
a changed mapping from entry to object, or a re-derivation of a field the
exporter reads that is *not* in `_CONTENT_FIELDS` (`source_freshness` only:
re-deriving it does not move `updated`; `tier`, `quality_tier`, `corpus` and
`content_license` are content fields since D81 and do move it). `tests/test_export_modified.py::test_every_exported_entry_field_is_content_or_explicitly_declared`
fails when an exported field is in neither group. The version is one millisecond
(STIX, range 0-999) or one second (MISP) per bump, so a consumer that dedupes on
(`id`, `modified`) re-imports exactly the objects that changed. Known limit: two
content changes to one entry on the same calendar day produce one `modified`.

**A taxonomy pin change always appends a row to `scripts/taxonomy_versions.py`
`REVISIONS` (since D133); it bumps `EXPORTER_VERSION` too only when the pinned
value is also embedded in per-object content.** Any change to
`taxonomy_versions` — a re-pin of any taxonomy, dated or not (OWASP ASI, VERIS
and CAPEC carry no release date), or a newly pinned taxonomy — must append the
new pin set as the next row in the same change. The row moves the STIX
`identity` `modified` by one millisecond and every MISP event `timestamp` by
one second: the identity's `x_taxonomy_versions` and the events'
`genai-incidents:taxonomy-*` machinetags are where the pin set is
carried, and the revision term covers them. It does not move any other STIX
object. One pinned value is embedded elsewhere today: the OWASP LLM edition
(`taxonomy_versions.owasp_llm`, the crosswalk's `to_version`) is part of the
`source_name` (`owasp-llm-top10-<edition>`) in the `external_references` of
every incident SDO that carries an `owasp_llm` code (`scripts/export_stix.py`
`_owasp_llm_source_name`). Incident SDOs carry no revision term, so an OWASP
LLM re-pin is also a changed `source_name` and needs the STIX `EXPORTER_VERSION`
bump listed above. No other pinned version value is embedded in STIX object
content, and none in MISP attribute tags (those carry codes, not editions).
Separately, an ATLAS re-pin that changes technique names changes `attack-pattern`
content; those objects' `modified` follows the pinned ATLAS `release_date`
(table above), not the revision. `REVISIONS` is append-only: a published row is never edited, reordered or
removed (`tests/test_taxonomy_revisions_frozen.py`). An unregistered pin set
makes `tv_revision()` raise, so the STIX and MISP exports and pytest fail
(`validate` and `make build` do not check it). The STIX `identity` stamp
`EXPORTER_VERSION + (revision − 1)` must stay within 0-999.

`build_manifest.json` (schema `schema/build_manifest.schema.json`) and `SHA256SUMS`
are written only by `scripts/export_integrity.py` in export/release steps, never
by `make build`. `built_at` is the committer date of `commit` (or
`SOURCE_DATE_EPOCH`), not the wall clock, so rebuilding a commit is byte-identical.
