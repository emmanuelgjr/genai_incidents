"""scripts/taxonomy_versions.py -- the single derivation of ``taxonomy_versions``.

One dict, derived ONLY from the pinned mapping files under ``mappings/`` (never
a literal in an exporter), so a re-pin of any taxonomy (e.g. the v2.13.0 OWASP
ASI 2026 re-pin) flows into stats.json, the STIX bundle, the MISP manifest, the
Hugging Face card and the pip package without touching any of them.

    {"atlas": "2026.11", "owasp_llm": "2026", "owasp_asi": "2026",
     "capec": null, "veris": "1.4.1", "owasp_dsgai": "2026",
     "maestro": "1.0", "nist_ai_rmf": "1.0"}

Sources:

* atlas      -- ``mappings/mitre_atlas.json``            ``version``
* owasp_llm  -- ``mappings/owasp_llm_2025_to_2026.json`` ``to_version`` (the
                crosswalk is the single source of truth for which edition the
                corpus codes belong to; same rule as export_stix, E24/D26(c))
* owasp_asi  -- ``mappings/owasp_asi_top10.json``        ``version``
* capec      -- ``mappings/cwe_capec.json``              ``capec_version`` --
                ``null`` when the file does not record one. The CWE->CAPEC map
                predates version recording (``_source`` names the view, not a
                release), so the honest value today is ``null``, not a guess;
                ``scripts/build_cwe_capec.py`` is the place to start recording it.
* veris      -- ``mappings/veris.json``                  ``version``
* owasp_dsgai -- ``mappings/owasp_dsgai_2026.json``      ``version`` (companion
                code set; added after v2.13.0 under user ruling D133)
* maestro    -- ``mappings/maestro_layers.json``         ``version`` (the
                ``maestro_layers`` field; added under user ruling D146-2)
* nist_ai_rmf -- ``mappings/nist_ai_rmf.json``           ``version`` (the
                ``nist_ai_rmf`` field; added under D146-2). A short machine
                value ("1.0"); the descriptive "AI 100-1, January 2023" is the
                file's ``edition``, kept out of the pin so the MISP machinetag
                and ``x_taxonomy_versions`` carry a plain version string

Offline, stdlib-only: imported by the deterministic build.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAPPINGS = ROOT / "mappings"

# (key, file, field)
SOURCES = (
    ("atlas", "mitre_atlas.json", "version"),
    ("owasp_llm", "owasp_llm_2025_to_2026.json", "to_version"),
    ("owasp_asi", "owasp_asi_top10.json", "version"),
    ("capec", "cwe_capec.json", "capec_version"),
    ("veris", "veris.json", "version"),
    ("owasp_dsgai", "owasp_dsgai_2026.json", "version"),
    ("maestro", "maestro_layers.json", "version"),
    ("nist_ai_rmf", "nist_ai_rmf.json", "version"),
)


def taxonomy_versions(mappings: Path = MAPPINGS) -> dict[str, str | None]:
    out: dict[str, str | None] = {}
    for key, fname, field in SOURCES:
        raw = json.loads((mappings / fname).read_text(encoding="utf-8"))
        v = raw.get(field)
        out[key] = None if v is None else str(v)
    return out


# Registry of every set of pinned versions ever published, oldest first. The
# position (1-based) is the *taxonomy revision*: the STIX ``identity`` object
# (the only STIX object that carries ``x_taxonomy_versions``) and every MISP
# event (each carries the ``genai-incidents:taxonomy-*`` machinetags) add
# ``revision - 1`` to their exporter-version stamp, so a change to
# ``taxonomy_versions`` moves exactly the objects whose content it changes.
# Changing any pin (or adding a taxonomy) without appending a row here makes
# ``tv_revision()`` raise, so the STIX/MISP exports and pytest fail loudly
# (``validate`` and ``make build`` do not) instead of publishing a changed
# object under an unchanged ``modified``/``timestamp``. Append only.
REVISIONS = (
    # 1 -- v2.13.0: five taxonomies
    {"atlas": "2026.09", "owasp_llm": "2026", "owasp_asi": "2026",
     "capec": None, "veris": "1.4.1"},
    # 2 -- D133: owasp_dsgai added
    {"atlas": "2026.09", "owasp_llm": "2026", "owasp_asi": "2026",
     "capec": None, "veris": "1.4.1", "owasp_dsgai": "2026"},
    # 3 -- ATLAS 2026.10 re-pin
    {"atlas": "2026.10", "owasp_llm": "2026", "owasp_asi": "2026",
     "capec": None, "veris": "1.4.1", "owasp_dsgai": "2026"},
    # 4 -- D146-2: maestro and nist_ai_rmf added
    {"atlas": "2026.10", "owasp_llm": "2026", "owasp_asi": "2026",
     "capec": None, "veris": "1.4.1", "owasp_dsgai": "2026",
     "maestro": "1.0", "nist_ai_rmf": "1.0"},
    # 5 -- ATLAS 2026.11 re-pin (RCF-F2)
    {"atlas": "2026.11", "owasp_llm": "2026", "owasp_asi": "2026",
     "capec": None, "veris": "1.4.1", "owasp_dsgai": "2026",
     "maestro": "1.0", "nist_ai_rmf": "1.0"},
)


def tv_revision(tv: dict[str, str | None] | None = None) -> int:
    """1-based index of ``tv`` (default: current) in ``REVISIONS``; raises if absent."""
    tv = tv if tv is not None else taxonomy_versions()
    for n, rev in enumerate(REVISIONS, 1):
        if rev == tv:
            return n
    raise ValueError(
        f"taxonomy_versions {tv} is not in taxonomy_versions.REVISIONS: append it "
        "(append only) so the STIX identity `modified` and the MISP event "
        "timestamps move with it")


def as_text(tv: dict[str, str | None] | None = None) -> str:
    """Human-readable single line, e.g. for the Hugging Face card."""
    tv = tv if tv is not None else taxonomy_versions()
    return ", ".join(f"{k} {v if v is not None else 'unversioned'}" for k, v in tv.items())


if __name__ == "__main__":
    print(json.dumps(taxonomy_versions(), indent=2))
