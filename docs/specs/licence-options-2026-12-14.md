# Licence options: "share with the world but protect what I built" (2026-12-14)

Decision memo for the user, written by the foreman. **Not legal advice.** It sets
out the standard options and their trade-offs; a licence change is the user's ruling,
and counsel should confirm the final text before a release ships under it.

## Where the project stands today [R: repo files on main 8b633520]

| Layer | Licence now | Where |
|---|---|---|
| Code | MIT | `LICENSE`, pyproject `license = "MIT AND CC-BY-4.0"` |
| Data (dataset as a whole) | CC BY 4.0 | `LICENSE-DATA`, CITATION.cff, .zenodo.json |
| Row-level exceptions | CC BY-SA 4.0 (1,522 AIAAIC rows, `content_license` marker); CVE Terms of Use; Apache-2.0 (embedded ATLAS / garak text) | `NOTICE-DATA`, `docs/SOURCE_LICENSES.md`, `.reuse/dep5`, `LICENSES/` |

## What "protect" can mean, and which tool does it

| You want | Licence tool | Notes |
|---|---|---|
| Credit every time it is used | Attribution (CC **BY**), plus CITATION.cff and the DOI | Already in place. |
| Improved copies of the *dataset* must stay open | **Share-alike** (CC BY-SA 4.0, or ODbL for databases) | Analyses, papers and charts built *from* the data are not forced open, only redistributed adaptations of the data itself. |
| Nobody sells it | Non-commercial (NC) | **Not recommended:** NC is not "open" under the Open Definition. Companies, CERTs and many governments cannot use it, "commercial" is ambiguous in court, and it blocks the adoption that makes a dataset a reference. |
| Nobody passes off a fork as *yours* | **Trademark / naming policy**, not a copyright licence | No CC licence or MIT/Apache grants trademark rights. A short naming policy protects the project name. |
| Patent and contribution safety for the code | **Apache-2.0** (explicit patent grant and termination, NOTICE retention, trademark exclusion in §6) | MIT has none of these. |

## The three coherent packages

| Package | Code | Data | Best for | Cost |
|---|---|---|---|---|
| **A. Maximum adoption** | Apache-2.0 | CC BY 4.0 (as today) | Widest uptake: vendors can fold it into proprietary threat-intel products as long as they credit you. | A vendor can enrich it and keep the enriched copy closed. |
| **B. Open and protected (recommended)** | Apache-2.0 | **CC BY-SA 4.0** | Anyone, including companies, may use it, cite it and build products and reports from it. Anyone who *redistributes a modified dataset* must release it under the same terms and credit you. Matches OWASP's own licensing (CC BY-SA 4.0) and the crosswalk upstream. | Some proprietary vendors will not redistribute it. They can still use it internally and publish findings from it. |
| C. Database-specific copyleft | Apache-2.0 | ODbL 1.0 | Same intent as B, designed for databases (OpenStreetMap). | Less known in security; not directly compatible with the existing CC BY-SA rows; adds a licence family. |

## Why B is the recommendation for this project

1. **It does what was asked.** It keeps the data free for the world to use while making sure improved versions come back to the commons, with credit.
2. **It removes an existing tension instead of adding one.** The 1,522 AIAAIC rows are already CC BY-SA 4.0, and so is the upstream crosswalk. Under B the dataset and those rows share one licence, so the row-level exception machinery becomes much simpler and the share-alike coexistence question (RU-10 Q-SA) goes away for the dataset's future releases.
3. **It is recognised.** CC BY-SA 4.0 is the licence of Wikipedia text and of OWASP project content. CC 4.0 also explicitly licenses database (sui generis) rights, which matters for EU users (E13).
4. **Apache-2.0 for code** adds patent and trademark clauses that MIT lacks, at no cost to users.

## What a switch involves (if B is chosen)

- **Past releases stay as released.** Everything already published (v2.14.0 and earlier on GitHub, PyPI, HF, Zenodo) remains CC BY 4.0 / MIT forever for whoever holds those copies, because the licences are irrevocable. The change applies from the next release, which is normal and legitimate.
- **Who can relicense.** The relicensing is valid for content the user holds rights to. Third-party rows keep their own terms (CVE ToU, Apache-2.0 ATLAS text, AIID facts-plus-link, OECD), as they do today. CC BY 4.0 content can be included in a CC BY-SA 4.0 collection. Code contributions from others (if any) need their consent or must stay MIT-licensed files. This needs measuring: `git shortlog` on code paths.
- **Surfaces to change in one PR:**
  - `LICENSE` (Apache-2.0) and `LICENSE-DATA` (CC BY-SA 4.0 text);
  - `NOTICE-DATA` (row exceptions re-described);
  - `.reuse/dep5`;
  - pyproject SPDX (e.g. `Apache-2.0 AND CC-BY-SA-4.0`, plus RU-11 for embedded text);
  - CITATION.cff, .zenodo.json, the HF card, README and DATASHEET licence sections, docs/SOURCE_LICENSES.md;
  - a CHANGELOG/VERSIONING entry (a licence change is a major-version-class notice to consumers);
  - the D172/D174 records superseded per agreement 4.
- **Effect on D190:** under B, the R01/N02 rewrite is no longer needed for licence compatibility of the maintainer's own text. It stays worth doing for quality (primary-source descriptions), but it can be paced. The OWASP ASI tracker rows (21) become compatible as attributed CC BY-SA content.
- **Plus, regardless of package:** a short `TRADEMARK.md`/naming policy and a "How to cite" block (already partly present) are what actually stop others from passing off a fork as the project.

## Decisions needed

1. Package A, B or C (or "keep MIT + CC BY 4.0").
2. Code licence: Apache-2.0 or keep MIT.
3. Canonical rights-holder spelling (RU-09). `LICENSE` currently reads "Emmanuel G. Jr.".
4. Whether to add a trademark/naming policy.
