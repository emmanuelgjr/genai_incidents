"""
Merge legacy consolidated entries with all ingest/*.json source feeds, dedupe
by canonical reference URLs / CVE IDs / fuzzy title match, validate against the
incident schema, and emit the consolidated dataset:

  data/incidents.json        (full structured dataset)
  data/incidents.min.json    (slim version: id, title, date, taxonomy mappings)

Run after the per-source aggregators have written into ingest/.
"""

from __future__ import annotations

import functools
import hashlib
import json
import os
import re
import subprocess
import sys
import traceback
from pathlib import Path
from datetime import date, datetime, timezone
from collections import defaultdict

# Reuse the ingest layer's strict AI-package matcher so the inclusion policy
# is enforced in exactly one place (INCLUSION.md §4).
try:
    from ingest_cve_nvd_expanded import map_owasp_and_atlas, package_is_strongly_ai, rule_context
except ImportError:  # pragma: no cover - script path fallback
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parent))
    from ingest_cve_nvd_expanded import map_owasp_and_atlas, package_is_strongly_ai, rule_context

try:
    import input_guard
except ImportError:  # pragma: no cover - script path fallback
    import sys as _sys2
    _sys2.path.insert(0, str(Path(__file__).resolve().parent))
    import input_guard

try:
    import id_contract
except ImportError:  # pragma: no cover - script path fallback
    import sys as _sys3
    _sys3.path.insert(0, str(Path(__file__).resolve().parent))
    import id_contract

# C1: per-label provenance (`label_method`); see scripts/label_provenance.py.
import harm_severity  # noqa: E402
import impact_levels  # noqa: E402
import label_provenance as lp  # noqa: E402  (scripts/ is on sys.path by now)
import mit_risk_domains  # noqa: E402


def _load_committed_json(path, default=None, required: bool = False):
    """Parse a committed curation/mapping/snapshot input, FAIL CLOSED (R08).

    A corrupt or unreadable file raises SystemExit; it never degrades to ``{}``
    (a truncated curation_overrides.json used to regress 229 rows and a truncated
    cwe_capec.json 6,805, both with rc 0). ``required=True`` also refuses a missing
    file; otherwise a missing file returns ``default`` (a test's tmp tree has no
    mappings; in the repo a deleted committed input is a shrink to zero and is
    refused by scripts/input_guard.py with "(file missing)"). A well-formed
    but SHORT file is a different failure, caught by scripts/input_guard.py."""
    path = Path(path)
    # abort_sentence() is defined further down; a call at import time has none to append.
    if not path.exists():
        if required:
            raise SystemExit(f"[FATAL] R08: committed input {path} is missing; refusing to build "
                             "with an empty substitute." + (" " + abort_sentence() if "abort_sentence" in globals() else ""))
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:  # ValueError covers JSONDecodeError + UnicodeDecodeError
        raise SystemExit(f"[FATAL] R08: committed input {path} is unreadable "
                         f"({type(exc).__name__}: {exc}); refusing to build on it." + (" " + abort_sentence() if "abort_sentence" in globals() else "")) from exc


_AFFECTED_SPLIT = re.compile(r"[,\s]+")


def is_out_of_scope_malware(entry: dict) -> bool:
    """An entry is out-of-scope per the inclusion policy when it is a
    malicious-package advisory whose affected package(s) do NOT strongly match
    an AI/ML/agent identifier (INCLUSION.md §3/§4). This is what purges the
    generic-npm-malware noise (chai-mocks, sudo-prompt, …) that a substring
    filter let in — including already-committed entries that retain-on-drop
    would otherwise resurrect."""
    if "malicious-package" not in (entry.get("tags") or []):
        return False
    affected = entry.get("affected") or ""
    pkgs = [p for p in _AFFECTED_SPLIT.split(affected) if p]
    if not pkgs:
        return False  # can't assess → keep (don't drop on missing data)
    return not any(package_is_strongly_ai(p) for p in pkgs)


# --- Issue #88 remediation --------------------------------------------------
# data/issue88_remediation.json records maintainer decisions for the
# high-confidence CVE-bridge over-merges surfaced by scripts/audit_cve_bridge.py.
#   exclude  primary incident is NOT GenAI (scope contamination) -> drop the
#            bucket via an out-of-scope removal. Always active; idempotent.
# The manifest's `split` section records the 19 reviewed GenAI over-merge
# decisions for the v3.0 one-way re-baseline #88 describes; the split is NOT
# executed here (un-grandfathering it live is not byte-stable — it cascades into
# unrelated merges — so it belongs in a dedicated re-baseline, not this build).
# `exclude_suppress_source_ids` is the static, enumerated key list that makes
# the exclusion idempotent. Empty manifest -> no-op -> byte-identical build.
_ISSUE88_PATH = Path(__file__).resolve().parents[1] / "data" / "issue88_remediation.json"


def _load_issue88() -> tuple[set[str], set[str]]:
    m = _load_committed_json(_ISSUE88_PATH, {})
    if not isinstance(m, dict):
        raise SystemExit(f"[FATAL] R08: {_ISSUE88_PATH} is not a JSON object; refusing to build." + (" " + abort_sentence() if "abort_sentence" in globals() else ""))
    return (set(m.get("exclude") or {}),
            set(m.get("exclude_suppress_source_ids") or []))


ISSUE88_EXCLUDE, ISSUE88_SUPPRESS = _load_issue88()


def _is_out_of_scope(entry: dict) -> bool:
    """Malware scope gate OR an issue-#88 exclude bucket (non-GenAI product's
    CVEs bridged into one entry)."""
    return is_out_of_scope_malware(entry) or entry.get("id") in ISSUE88_EXCLUDE


_CWE_CAPEC_PATH = Path(__file__).resolve().parents[1] / "mappings" / "cwe_capec.json"

# GHSA ecosystem token -> Package-URL (purl) type. Only ecosystems with an
# official purl `type` are mapped; anything else (e.g. GitHub Actions) yields
# no purl rather than an invented identifier.
_ECO_TO_PURL = {
    "pip": "pypi", "npm": "npm", "go": "golang", "composer": "composer",
    "maven": "maven", "nuget": "nuget", "rust": "cargo", "rubygems": "gem",
    "swift": "swift", "pub": "pub", "erlang": "hex",
}
# A structured `affected` fragment looks like "<ecosystem>/<package[/subpath]>"
# (the GHSA ecosystem/name form). The package part may itself contain slashes
# (Go module paths) and a trailing version expression we strip.
_PKG_RE = re.compile(r"^([a-z][a-z0-9+.\-]*)/(.+)$")


def _load_cwe_capec() -> dict[str, list[str]]:
    """Authoritative CWE -> [CAPEC, ...] map (mappings/cwe_capec.json, built by
    scripts/build_cwe_capec.py from MITRE's CAPEC corpus). Reading the committed
    map keeps the build deterministic. Returns {} if absent."""
    raw = _load_committed_json(_CWE_CAPEC_PATH, {})
    return raw.get("cwe_to_capec", {}) if isinstance(raw, dict) else {}


def _derive_capec_ids(entry: dict, cwe_capec: dict[str, list[str]]) -> list[str]:
    """Complete CAPEC set implied by the entry's CWEs, via the authoritative
    CWE->CAPEC map. The union is faithful (not capped): a record tagged with a
    broad CWE legitimately relates to many attack patterns. Fully reconstructable
    from `cwe_ids` + mappings/cwe_capec.json — it is a denormalised convenience,
    documented in DATA_DICTIONARY.md."""
    if not cwe_capec:
        return []
    caps: set[str] = set()
    for c in entry.get("cwe_ids") or []:
        caps.update(cwe_capec.get(c, ()))
    return sorted(caps, key=lambda c: int(c.split("-")[1]))


def _affected_to_purl(fragment: str) -> str | None:
    """Convert one GHSA-style "<ecosystem>/<package>" fragment to a purl, or
    None if the ecosystem has no official purl type or the fragment isn't the
    structured form."""
    m = _PKG_RE.match(fragment.strip())
    if not m:
        return None
    ptype = _ECO_TO_PURL.get(m.group(1).lower())
    if not ptype:
        return None
    # Drop any trailing version expression ("foo < 1.2", "foo <= 1.2.1").
    name = re.split(r"\s+[<>=]", m.group(2).strip())[0].strip()
    if not name:
        return None
    if ptype == "maven" and ":" in name:  # group:artifact -> group/artifact
        ns, _, art = name.partition(":")
        name = f"{ns}/{art}"
    if ptype == "npm" and name.startswith("@"):  # scoped pkg: @scope -> %40scope
        scope, _, pkg = name[1:].partition("/")
        if pkg:
            name = f"%40{scope}/{pkg}"
    return f"pkg:{ptype}/{name}"


def _derive_purls(entry: dict) -> list[str]:
    """Package-URLs for an entry whose `affected` carries structured
    "<ecosystem>/<package>" identifiers (the GHSA/OSV form). Comma-separated
    fragments are each resolved; free-text `affected` (a product sentence) yields
    nothing. Deterministic entity-resolution anchor (INCLUSION.md coverage)."""
    aff = (entry.get("affected") or "").strip()
    if not aff:
        return []
    out: set[str] = set()
    for frag in aff.split(","):
        p = _affected_to_purl(frag)
        if p:
            out.add(p)
    return sorted(out)


def _derive_tier(entry: dict) -> str:
    """Two-tier split: the LANDMARK set (the headline-citation set) vs the
    comprehensive FEED. landmark = rows that are hand-curated, catalogued in
    the AI Incident Database (`aiid_id`), AI-harm cases, or attack cases each
    checked against original reporting (`CASE-` source ids, D216); feed = every other
    row, mainly the CVE/GHSA/OSV advisory stream plus OECD-sourced rows. (The `real-world` *category* is deliberately
    NOT used — it also tags exploited CVEs, which belong in the feed.) Headline
    claims should cite the landmark count, not the raw total.

    THIS FUNCTION IS THE DEFINITION OF RECORD. The machine-readable statement
    of the same rule lives in `schema/incident.schema.json` under the `tier`
    property's `x-derivation`, and `tests/test_landmark_distribution.py`
    compares the two over an exhaustive truth table — so the schema and this
    code cannot drift apart in either direction without a test failing.

    The cross-reference to INCLUSION.md §5 that this docstring used to open
    with was removed on 2026-09-18 (WS6-T9): §5 describes the split in terms
    of `quality_tier` (curated/reviewed vs auto), which is a different axis
    and a much larger set than this function returns. Reconciling §5's prose
    is an open maintainer item; until it closes, do not treat §5 as this
    function's specification.

    Update 2026-10-11 (ruling D75): that item is closed. INCLUSION.md §5 was
    corrected in place to describe `tier` by this function's rule and to
    state that `quality_tier` is a separate axis (most feed rows are
    `reviewed`). §5 now points here; this function remains the definition of
    record, and §5 is a description of it, not a specification."""
    if (entry.get("quality_tier") == "curated"
            or entry.get("aiid_id")
            or entry.get("corpus") == "ai-harm"
            or any(str(s).startswith("CASE-") for s in entry.get("source_ids") or [])):
        return "landmark"
    return "feed"


def _derive_confidence(entry: dict) -> str:
    """Transparent, rule-based confidence (documented in DATA_DICTIONARY.md):
      high   = curated/reviewed tier, OR 2+ distinct sources AND a CVE;
      medium = 2+ distinct sources, OR has a CVE / CVSS score;
      low    = a single auto-tier source with no CVE.
    An entry tagged ``ai-evidence:suspected`` is capped at medium (D218): its
    sources were checked, but the AI role they report is not established.
    A rule, not an opinion — disputable via the corrections process."""
    n_src = len(entry.get("source_ids") or [])
    has_cve = bool(entry.get("cve_ids"))
    has_cvss = entry.get("cvss_score") is not None
    tier = entry.get("quality_tier")
    if tier in ("curated", "reviewed") or (n_src >= 2 and has_cve):
        return "medium" if "ai-evidence:suspected" in (entry.get("tags") or []) else "high"
    if n_src >= 2 or has_cve or has_cvss:
        return "medium"
    return "low"


def utc_today() -> date:
    """Calendar date in UTC. CI builds run in UTC; a contributor whose local
    clock lags UTC must stamp the same dates as a same-UTC-day CI build, or
    the deterministic drift check flaps."""
    return datetime.now(timezone.utc).date()

ROOT = Path(__file__).resolve().parents[1]
INGEST = ROOT / "ingest"
DATA = ROOT / "data"
MAPPINGS = ROOT / "mappings"
DATA.mkdir(parents=True, exist_ok=True)


def _load_atlas_technique_tactics() -> dict[str, list[str]]:
    """technique-id -> [tactic-id, ...] from the committed ATLAS reference."""
    m = _load_committed_json(MAPPINGS / "mitre_atlas.json", {})
    return {tid: e["tactics"] for tid, e in (m.get("techniques") or {}).items()
            if isinstance(e, dict) and e.get("tactics")}


_ATLAS_TECHNIQUE_TACTICS = _load_atlas_technique_tactics()


def _load_atlas_translations() -> dict[str, str]:
    """old technique id -> replacement id, for ids absent from the pinned ATLAS
    release (mappings/atlas_id_translations.json). Mechanical translation only:
    the heuristics that EMIT the old ids are unchanged; this keeps their output
    valid against the pin (scripts/lint_atlas_ids.py enforces that)."""
    raw = _load_committed_json(MAPPINGS / "atlas_id_translations.json", {})
    return {k: v["to"] for k, v in (raw.get("translations") or {}).items()
            if isinstance(v, dict) and v.get("to")}


_ATLAS_TRANSLATIONS = _load_atlas_translations()

CANONICAL_HOSTS = {
    "nvd.nist.gov": "advisory",
    "cve.org": "advisory",
    "github.com": "advisory",
    "atlas.mitre.org": "research",
    "incidentdatabase.ai": "report",
    "avidml.org": "report",
    "owasp.org": "research",
    "genai.owasp.org": "research",
}

# Heuristic mapping for completing taxonomy mappings on incoming entries
LLM_TO_ATLAS = {
    "LLM01": ["AML.T0051"], "LLM02": ["AML.T0057"], "LLM03": ["AML.T0053"],
    "LLM04": ["AML.T0010"], "LLM05": ["AML.T0020"], "LLM06": ["AML.T0029"],
    # LLM07 (2026: Misinformation) deliberately emits NO ATLAS id (W6/R32, 2026-12-04).
    # It used to emit AML.T0058 "Publish Poisoned Models" (now AML.T0115.001), a
    # supply-chain technique that was wrong on 30 of 30 judged rows (deepfake,
    # misinformation, hallucination); AML.T0048.002 "Societal Harm" was right on
    # only 7 of 30. docs/audits/repo-audit-2026-12/W6-R32-sample-2026-12-04.md;
    # tests/test_w6_r32_llm07_atlas.py fails if any emitter maps it back.
    "LLM07": [], "LLM08": ["AML.T0056"], "LLM09": ["AML.T0066"],
    "LLM10": ["AML.T0050"],
}
ASI_TO_ATLAS = {
    "ASI01": ["AML.T0051"], "ASI02": ["AML.T0053"], "ASI03": ["AML.T0012"],
    "ASI04": ["AML.T0010"], "ASI05": ["AML.T0050"], "ASI06": ["AML.T0066"],
    "ASI07": ["AML.T0053"], "ASI08": ["AML.T0048"], "ASI09": ["AML.T0048.003"],
    "ASI10": ["AML.T0048"],
}
LLM_TO_NIST = {
    "LLM01": ["MEASURE-2.7"], "LLM02": ["MEASURE-2.10"], "LLM03": ["MAP-3.5"],
    "LLM04": ["GOVERN-6.1"], "LLM05": ["MAP-4.2"], "LLM06": ["MEASURE-2.4"],
    "LLM07": ["MEASURE-2.8"], "LLM08": ["MEASURE-2.7"], "LLM09": ["MEASURE-2.7"],
    "LLM10": ["MEASURE-2.7"],
}
ASI_TO_NIST = {
    "ASI01": ["MEASURE-2.7"], "ASI02": ["MAP-3.5"], "ASI03": ["GOVERN-1.4"],
    "ASI04": ["GOVERN-6.1"], "ASI05": ["MEASURE-2.7"], "ASI06": ["MEASURE-2.7"],
    "ASI07": ["MAP-4.1"], "ASI08": ["MANAGE-4.1"], "ASI09": ["MAP-3.5"],
    "ASI10": ["GOVERN-1.4"],
}

# Seed a framework mapping from the attack_vector for entries that arrive
# with no OWASP/NIST/ATLAS at all. Security exploits (and OWASP's own
# LLM07 "Misinformation" category) map to OWASP LLM codes, which then
# cascade through fill_taxonomy() to ATLAS + NIST. Societal-harm vectors
# (privacy, bias, CSAM, self-harm) have no clean OWASP fit, so they seed
# the appropriate NIST AI RMF control directly.
_VECTOR_TO_OWASP_LLM = {
    "prompt-injection": ["LLM01"], "indirect-prompt-injection": ["LLM01"], "jailbreak": ["LLM01"],
    "data-exfiltration": ["LLM02"], "info-disclosure": ["LLM02"],
    "membership-inference": ["LLM02"], "model-inversion": ["LLM02"],
    "supply-chain": ["LLM04"],
    "model-poisoning": ["LLM05"], "memory-poisoning": ["LLM05"], "backdoor": ["LLM05"],
    # Never applied to CVE-type rows; see seed_frameworks_from_vector().
    "rce": ["LLM10"], "xss": ["LLM10"], "sql-injection": ["LLM10"],
    "command-injection": ["LLM10"], "ssrf": ["LLM10"], "path-traversal": ["LLM10"],
    "deserialization": ["LLM10"],
    "agent-hijack": ["LLM03"], "tool-abuse": ["LLM03"],
    "misinformation": ["LLM07"], "hallucination": ["LLM07"], "deepfake": ["LLM07"],
    "dos": ["LLM06"], "model-extraction": ["LLM06"], "model-theft": ["LLM06"],
}
_VECTOR_TO_NIST_SEED = {
    "privacy-violation": ["MAP-4.1", "MEASURE-2.10"],
    "algorithmic-bias": ["MEASURE-2.11"],
    "csam-generation": ["MEASURE-2.6"],
    "unsafe-advice": ["MEASURE-2.6"],
    "adversarial-input": ["MEASURE-2.7"],
    "evasion": ["MEASURE-2.7"],
}
_VECTOR_TO_ATLAS_SEED = {
    "adversarial-input": ["AML.T0015"],
    "evasion": ["AML.T0015"],
}


# Sources whose OWASP and ATLAS codes come from map_owasp_and_atlas(). The build runs the
# current rule over the committed row instead of trusting the codes stored in it (plan U4).
CVE_RULE_FILES = frozenset({"cve_nvd_expanded.json", "wave12_cvelistv5.json", "wave12_avid.json"})
_CODE_FIELDS = ("owasp_llm", "owasp_asi", "mitre_atlas")


def rederive_cve_codes(raw: dict, source_file: str | None, vector: str) -> dict:
    """`raw` with its taxonomy codes set by the current CVE rule. Unchanged for other sources,
    and for AVID rows that are not CVEs, which that ingest never coded."""
    if source_file not in CVE_RULE_FILES:
        return raw
    if source_file == "wave12_avid.json" and not any(raw.get(f) for f in _CODE_FIELDS):
        return raw
    if vector == "other":
        cwes = raw.get("cwe_ids") or []
        vector = vector_from_cwes([cwes] if isinstance(cwes, str) else cwes, _cwe_vector_map()) or vector
    if vector == "info-disclosure" and raw.get("attack_vector") != vector:
        vector = "other"  # LLM02 needs a leak through the model; do not add it on a derived vector
    context = rule_context(raw.get("title"), raw.get("affected"), raw.get("tags"))
    codes = map_owasp_and_atlas(raw.get("description") or "", vector, context, raw.get("cvss_vector"))
    return {**raw, **dict(zip(_CODE_FIELDS, codes)), lp.CODE_VECTOR_KEY: vector}


@functools.lru_cache(maxsize=1)
def _cwe_vector_map() -> dict:
    return load_cwe_vector_map()


def recode_retained_cve(prior: dict) -> None:
    """A retained prior is carried forward as published. Those older than `label_method` still
    hold the CVE ingest's default codes, so run the current rule over them too."""
    if lp.active(prior) or not any(
            s.startswith(("CVE-", "GHSA-")) for s in prior.get("source_ids") or []):
        return
    context = rule_context(prior.get("title"), prior.get("affected"), prior.get("tags"))
    codes = map_owasp_and_atlas(prior.get("description") or "", prior.get("attack_vector") or "other",
                                context, prior.get("cvss_vector"))
    prior.update(zip(_CODE_FIELDS, codes))
    prior["nist_ai_rmf"] = []
    prior.pop("mitre_atlas_tactics", None)
    fill_taxonomy(prior)


def seed_frameworks_from_vector(entry: dict) -> None:
    """Seed OWASP/NIST/ATLAS from the (finalized) attack_vector, but only for
    entries that have no framework mapping at all. Never overrides an existing
    mapping; the seeded OWASP code then cascades through fill_taxonomy()."""
    if (entry.get("owasp_llm") or entry.get("owasp_asi")
            or entry.get("mitre_atlas") or entry.get("nist_ai_rmf")):
        return
    av = (entry.get("attack_vector") or "").strip()
    # map_owasp_and_atlas() left this row without a code on purpose: a DoS or an XSS in any
    # library is not an LLM risk. Its vector alone is no reason to add one here.
    if lp.cve_coded(entry):
        return
    llm = _VECTOR_TO_OWASP_LLM.get(av)
    if llm:
        entry["owasp_llm"] = list(llm)
        lp.note_values(entry, "owasp_llm", "mapping-table")  # C1: vector -> OWASP table
    nist = _VECTOR_TO_NIST_SEED.get(av)
    if nist:
        entry["nist_ai_rmf"] = sorted(set((entry.get("nist_ai_rmf") or []) + list(nist)))
        lp.note_values(entry, "nist_ai_rmf", "mapping-table")
    atlas = _VECTOR_TO_ATLAS_SEED.get(av)
    if atlas:
        entry["mitre_atlas"] = sorted(set((entry.get("mitre_atlas") or []) + list(atlas)))
        lp.note_values(entry, "mitre_atlas", "mapping-table")


# WS4-T10: params that carry no identifying information — campaign/referrer
# tracking cruft appended by CMSes, email clients and ad platforms. Anything
# NOT in this set is assumed to identify the resource (e.g. CMS query-string
# article IDs like `idxno=`, `id=`, `p=`, `itemName=`, `page=`) and is KEPT
# in the dedup key. Approach (i) from the WS4-T10 brief: keep the query
# string, normalized (sorted, tracking params dropped), rather than an
# allowlist of identifying params (ii, brittle — a param an ingest source
# doesn't yet know about would silently collapse again) or refusing
# ambiguous keys outright (iii, would also refuse true duplicates that
# differ only by a tracking param). The false-merge risk this leaves is the
# SAME kind of query param appearing on both a tracking blocklist miss and
# an identifying role, which WS4-T5's later dedupe-error-rate audit
# measures — not over-engineered here.
#
# WS4-T10 BOUNCE #1 (red-reviewer, 2026-09-15) named 9 real-data blocklist
# misses. Classified against ingest/*.json evidence, each on whether the
# param disambiguates the RESOURCE or is presentational/session noise —
# not by name pattern alone, since a param name that is tracking cruft on
# one host (`category=` on a Shopware advisory-listing page, `research=`
# on an NCC Group search page — both a fixed/generic value, not a per-page
# id) could in principle be an identifying id on another. Kept where a
# clean counter-example wasn't found, per the same "assume identifying
# unless clearly not" default the blocklist itself embodies — dropping a
# borderline param is a false-merge risk (the harm this fix exists to
# close), keeping one is at worst a missed-dedup, which is the safe
# direction:
#   - `iref` (Asahi Shimbun, e.g. `?iref=ogimage_rek`) — BLOCKLIST. Constant
#     literal value across every sampled URL; the article slug in the path
#     already fully identifies the page.
#   - `edtsign`, `edtcode`, `scm` (Sohu CMS, e.g.
#     `?edtsign=...&edtcode=...&scm=10001...`) — BLOCKLIST. CMS
#     analytics/signature cruft; the numeric article id is in the path
#     (`/a/<id>_<n>`), so these add nothing identifying.
#   - `web_view` (e.g. a blog URL with `?&web_view=true`) — BLOCKLIST.
#     Presentational rendering flag. THIS is the WS4-T10 BOUNCE #1 fix:
#     its absence let a bare URL and its `?&web_view=true` twin key apart,
#     producing a false split on INC-08183 (see
#     tests/test_normalize_url_overmerge.py and the committed Phase B
#     delta) even though both reference the identical resource.
#   - Liferay portlet plumbing (e.g.
#     `p_r_p_assetEntryId=...&_com_liferay_asset_publisher_..._redirect=
#     https%3A%2F%2F...`) — the `_com_liferay_*` family is BLOCKLISTED,
#     matched by prefix since the portlet-instance id varies (57 real
#     occurrences in ingest/cve_nvd_expanded.json, e.g.
#     `_com_liferay_asset_publisher_web_portlet_AssetPublisherPortlet_
#     INSTANCE_jekt_redirect`): framework session/navigation state, and the
#     `..._redirect` value is itself a huge percent-encoded return-to URL
#     that would make near-identical page fetches key apart, a
#     missed-dedup risk in the OTHER direction. `p_r_p_assetEntryId` is
#     KEPT (genuinely identifying, a per-CVE numeric id) even though it's
#     redundant with the path's own CVE slug.
#     WS4-T10 ATTEMPT 3 (advisory A2) removed the earlier `p_p_id`/
#     `p_p_lifecycle`/`p_p_state`/`p_p_mode`/`p_r_p_resetcur` entries: **0
#     occurrences anywhere in `ingest/*.json`**, so they were speculative,
#     not evidenced — this blocklist only adds params with a real sample
#     backing the call, per this comment's opening paragraph. Any of them
#     reappearing with the classic Liferay portlet-parameter shape would
#     already be covered by `_com_liferay_.*`'s prefix match if it starts
#     that way; a genuinely new, differently-named Liferay framework param
#     would need its own justified addition, not a speculative one.
#   - `category` (e.g. a Shopware docs URL) and `research` (e.g. an NCC
#     Group search URL) — KEPT. Both sampled uses are coarse/generic
#     values on index-style pages, not per-article ids, so blocklisting
#     wouldn't help disambiguate the sampled cases — but neither name is
#     implausible as a genuine per-article category id on some other CMS,
#     and no counter-example forces the call either way, so the
#     conservative default (keep, i.e. treat as potentially identifying)
#     applies per this comment's opening paragraph.
_URL_TRACKING_PARAMS = re.compile(
    r"^(utm(_[a-z]+)?|fbclid|gclid|msclkid|dclid|mc_[a-z]+|igshid|"
    r"ref_src|referrer|spm|cmpid|icid|yclid|_ga|_gl|s_cid|cmp|"
    r"iref|edtsign|edtcode|scm|web_view|"
    r"_com_liferay_.*)$",
    re.IGNORECASE,
)
# `ref` (bare) is deliberately NOT in the blocklist above (WS4-T10 BOUNCE #1
# advisory A4): on some hosts `ref=` is pure referrer tracking, but on
# others (e.g. a GitHub raw/blob URL's `?ref=<branch>`) it identifies which
# branch/tag the content came from — collapsing it would re-introduce a
# false-merge risk for the sake of deduping an ambiguous tracking param.
# Measured 0 collisions from keeping `ref` today; if that changes, prefer
# host-scoping `ref` (block it only on hosts confirmed tracking-only) over
# a blanket drop.


def normalize_url(url: str) -> str:
    """Canonicalize a reference URL into a dedup key.

    Strips scheme/``www.``/fragment/trailing-slash and lowercases the
    scheme+host+path as before, but — unlike the pre-WS4-T10 version —
    keeps the query string (sorted, with tracking params dropped) instead
    of discarding it outright. Dropping the query string entirely
    collapsed distinct CMS articles that share a path and differ only by
    an `?idxno=`/`?id=` query param onto one dedup key (E21 tripwire
    investigation, docs/audits/E21-tripwire-refresh-2026-09-14.md Finding
    8/9) — e.g. INC-00554 accreted ~100 unrelated source rows this way.

    WS4-T10 BOUNCE #1 (advisory A4): query-parameter VALUES are no longer
    lowercased (only the scheme/host/path and the parameter KEYS are) —
    some identifying values are case-significant (e.g. a mixed-case CMS
    slug or token), and folding their case was a latent false-merge risk
    of the same shape this task exists to close, just not yet observed in
    the committed corpus. See tests/test_normalize_url_overmerge.py.
    """
    if not url:
        return ""
    u = url.strip()
    u = re.sub(r"^https?://(www\.)?", "", u, flags=re.IGNORECASE)
    u = u.split("#", 1)[0]
    path, _, query = u.partition("?")
    path = path.lower().rstrip("/")
    if query:
        kept = sorted(
            (k.lower(), v) for k, v in
            (pair.split("=", 1) if "=" in pair else (pair, "")
             for pair in query.split("&") if pair)
            if not _URL_TRACKING_PARAMS.match(k)
        )
        if kept:
            return path + "?" + "&".join(f"{k}={v}" if v else k for k, v in kept)
    return path


def title_key(t: str) -> str:
    t = t.lower()
    t = re.sub(r"[^a-z0-9]+", " ", t).strip()
    t = re.sub(r"\s+", " ", t)
    return t[:80]


def slug_to_id(n: int) -> str:
    return f"INC-{n:05d}"


def cve_disjoint(a: dict, b: dict) -> bool:
    """True when both entries carry CVE ids and the sets share nothing.

    Two advisories about *different* CVEs are different incidents no matter
    how similar their reference URLs or templated titles look — weak-key
    (URL / fuzzy-title) merges must never bridge them (#36). (Aggregate
    round-up URLs are refused separately by ``is_aggregate_url`` because
    their rows carry no CVEs and this predicate is vacuous for them, D117.)
    CVE-key and source_id-key merges are unaffected: a shared identity key
    implies the sets are not disjoint or the rows are the same upstream
    record.
    """
    ca, cb = set(a.get("cve_ids") or []), set(b.get("cve_ids") or [])
    return bool(ca) and bool(cb) and not (ca & cb)


# Aggregate pages (D117 / A2, docs/audits/overmerge-split-proposal-2026-10-13.md).
# A publisher round-up page is cited by many DISTINCT incidents, so sharing it
# is not evidence of identity. Rows that cite one must not be bridged through
# the reference-URL key unless both sides already co-resided in a published
# row (the grandfather clause, ``_same_prior``). The CVE guard cannot do this
# job: round-up rows carry no cve_ids, so ``cve_disjoint`` is vacuous.
#
# To register a new aggregate: add a regex (matched with ``re.search`` against
# the ``normalize_url`` key, i.e. no scheme, no ``www.``, lowercase host+path)
# to AGGREGATE_URL_PATTERNS, or an exact normalized key to AGGREGATE_URL_KEYS,
# and add a case to tests/test_aggregate_url_dedupe.py. Do NOT add a generic
# fan-out threshold: legitimate multi-report incidents share URLs too.
AGGREGATE_URL_PATTERNS: tuple[re.Pattern, ...] = (
    # OWASP GenAI Security Project quarterly/period exploit round-ups.
    re.compile(r"^genai\.owasp\.org/\d{4}/\d{2}/\d{2}/[^?]*round-?up", re.IGNORECASE),
)
AGGREGATE_URL_KEYS: frozenset[str] = frozenset()
# D161: normalized URLs that a source's own committed attach file (ingest/*.attach.json,
# key ``fold_exempt_urls``) declares are cited by 2+ of its DISTINCT incidents (a vendor
# report the source splits per actor). Same refusal as an aggregate page: sharing one is
# not evidence of identity. Loaded once per main() run, before dedupe; empty otherwise.
FOLD_EXEMPT_URLS: frozenset[str] = frozenset()


def is_aggregate_url(normalized_url: str) -> bool:
    """True when a ``normalize_url`` key names a known aggregate page."""
    if not normalized_url:
        return False
    return (normalized_url in AGGREGATE_URL_KEYS
            or normalized_url in FOLD_EXEMPT_URLS
            or any(p.search(normalized_url) for p in AGGREGATE_URL_PATTERNS))


_ATTACK_VECTOR_NORMALIZE: dict[str, str] = {
    "supply": "supply-chain",
    "prompt": "prompt-injection",
    "direct": "prompt-injection",
    "indirect": "indirect-prompt-injection",
    "adversarial": "adversarial-input",
    "poisoning": "model-poisoning",
    "membership": "membership-inference",
    "agent": "agent-hijack",
    "credential": "auth-bypass",
    "authentication": "auth-bypass",
    "oauth": "auth-bypass",
    "hardcoded": "auth-bypass",
    "insecure": "auth-bypass",
    "cross": "xss",
    "code": "rce",
    "fraud": "deepfake",
    "no": "other",
    "not": "other",
    "multi": "other",
    "mass": "other",
    "ai": "other",
    "data": "other",
    "self": "other",
    "real": "other",
    "harmful": "other",
    "json": "other",
    "dual": "other",
    "zero": "other",
    "training": "other",
    "autonomous": "other",
    "persistent": "other",
    "user": "other",
    "infrastructure": "other",
    "multimodal": "other",
    "corpus": "other",
    "gradual": "other",
    "design": "other",
    "documents": "other",
    "maximum": "other",
    "systemic": "other",
    "knowledge": "other",
    "mcp": "other",
    "100–256": "other",
}

# Keyword -> attack_vector classifier. Order matters: first hit wins.
# Used to replace the catch-all "other" on entries that have no explicit
# attack_vector field but whose title/description contains an obvious one.
_ATTACK_VECTOR_RULES: list[tuple[str, str]] = [
    (r"indirect[\s-]*prompt", "indirect-prompt-injection"),
    (r"prompt[\s-]*inject", "prompt-injection"),
    (r"jailbreak|jailbroken", "jailbreak"),
    (r"deepfake|voice clon|face swap|face[\s-]*generat", "deepfake"),
    (r"impersonat|fake (?:ceo|cfo|executive|employee)|vishing", "deepfake"),
    (r"command injection|cmd injection|os command", "command-injection"),
    (r"path traversal|directory traversal|\\.\\./", "path-traversal"),
    (r"\bSSRF\b|server[\s-]*side request forgery", "ssrf"),
    (r"\bSQL\b injection|sqli\b", "sql-injection"),
    (r"\bXSS\b|cross[\s-]*site scripting", "xss"),
    (r"\bRCE\b|remote code execution|sandbox escape", "rce"),
    (r"arbitrary code|code execution|arbitrary command", "rce"),
    (r"deserializ|insecure deserial", "deserialization"),
    (r"auth(?:entication|orization)? bypass|missing auth|improper auth", "auth-bypass"),
    (r"hardcoded (?:key|secret|credential|password|token)", "auth-bypass"),
    (r"data exfil|exfiltrat|data breach|data leak", "data-exfiltration"),
    (r"model theft|model extract", "model-extraction"),
    (r"model invers", "model-inversion"),
    (r"membership inference", "membership-inference"),
    (r"adversarial (?:example|input|patch|attack)|evasion attack", "adversarial-input"),
    (r"data poisoning|backdoor|model poisoning", "model-poisoning"),
    (r"memory poison|context poison|rag[\s-]*poison|corpus[\s-]*poison", "memory-poisoning"),
    (r"agent (?:goal )?hijack|goal hijack", "agent-hijack"),
    (r"tool (?:misuse|abuse)|plugin compromise", "tool-abuse"),
    (r"supply[\s-]*chain|typosquat|malicious package|dependency confusion", "supply-chain"),
    (r"denial[\s-]*of[\s-]*service|\bDoS\b|\bDDoS\b|resource[\s-]*exhaust", "dos"),
    (r"info(?:rmation)?[\s-]*disclos|sensitive data exposure", "info-disclosure"),
    (r"insider threat|insider attack", "insider"),
    (r"hallucina|confabula", "hallucination"),
    (r"misinform|disinform", "misinformation"),
    (r"phishing|spear[\s-]*phish|smishing", "phishing"),
    (r"ransomware|ransom[\s-]*attack", "ransomware"),
    (r"malware|trojan|worm", "malware"),
    (r"(?:privacy|surveillance)[\s-]*(?:violat|breach|invasion)", "privacy-violation"),
    (r"bias(?:ed)?[\s-]*(?:algorithm|model|output|decision)", "algorithmic-bias"),
    # AI-harm vectors. These run after the security rules above, so an entry
    # is only labelled with a harm vector when no security exploit matched —
    # this is what pulls the AIAAIC ai-harm corpus out of the "other" bucket.
    # Patterns are deliberately high-precision (demographic/decision context
    # for bias, generative-AI context for misinformation, etc.) so a fuzzy
    # keyword in a description doesn't mislabel a record.
    (r"\bcsam\b|\bcsae\b|child sexual abuse|child (?:porn|sexual abuse)"
     r"|sexualis\w+ (?:a |the )?(?:child|minor)"
     r"|ai[\s-]generated .{0,20}(?:child|minor).{0,12}(?:sexual|porn|nude|abuse)"
     r"|generat\w+ .{0,24}child (?:porn|sexual)"
     r"|nudif\w+ .{0,20}(?:child|minor|student|girl|teen)"
     r"|(?:sexual|nude|explicit|pornographic) .{0,30}minors?\b"
     r"|minors?\b.{0,20}(?:sexual abuse|sexual image|explicit image|nude image|porn)",
     "csam-generation"),
    (r"\bsuicid\w+|self[\s-]harm|encourag\w+ .{0,20}(?:suicide|self-harm|kill)"
     r"|incit\w+ .{0,20}(?:self-harm|violence|suicide|terror)|bomb[\s-]?making"
     r"|how to (?:make|build|create|synthesize) .{0,20}(?:bomb|weapon|explosive|nerve agent|meth)"
     r"|coach\w* .{0,15}suicide|promot\w+ .{0,10}(?:suicide|self-harm|eating disorder)",
     "unsafe-advice"),
    (r"deepfake|voice clon\w+|face[\s-]?swap\w*|nudif\w+"
     r"|ai[\s-]generated (?:nude|porn|explicit|intimate|sexual)"
     r"|synthetic (?:nude|porn|intimate)"
     r"|non[\s-]consensual (?:intimate|sexual|nude|porn)|fake nude",
     "deepfake"),
    (r"facial recognition|mass surveillance"
     r"|biometric (?:surveillance|tracking|database|data|privacy|information)"
     r"|covert(?:ly)? .{0,12}(?:record|track|monitor|surveil)|location tracking"
     r"|scrap\w+ .{0,24}(?:faces|photos|profiles|personal data|biometric)"
     r"|secretly (?:record|collect|track|monitor)|invasive .{0,10}surveillance",
     "privacy-violation"),
    (r"\b(?:racial|racism|gender|sexis\w+|ethnic|caste|religious|disabilit\w+|\bage\b|demographic) "
     r"(?:bias|discriminat\w+|stereotyp\w+)"
     r"|discriminat\w+ (?:against|based on|toward|by)|biased against"
     r"|\bbias(?:ed)?\b.{0,30}(?:hiring|recruit|loan|credit|sentenc|arrest|police|policing|grading|admission|healthcare|transplant|welfare|mortgage|housing|insurance)"
     r"|perpetuat\w+ .{0,18}(?:racial|gender|sexis|racis|stereotype|inequal)",
     "algorithmic-bias"),
    (r"defam\w+|\blibel\w*|\bslander"
     r"|fabricat\w+ .{0,20}(?:quote|stor|claim|source|case|citation|legal)"
     r"|false (?:legal )?citation|hallucinat\w+ .{0,20}(?:case|citation|source|legal)"
     r"|made[\s-]up .{0,12}(?:case|citation|legal)"
     r"|(?:chatbot|chatgpt|\bai\b|\bllm\b|gemini|copilot|\bbard\b|grok) .{0,40}(?:false (?:claim|information|accusation)|spread\w* (?:false|misinfo))",
     "misinformation"),
]


_VALID_SEVERITIES = ("Critical", "High", "Medium", "Low", "Info")


# Sources we consider "auto-ingested" — present in bulk feeds but not
# individually vetted by a maintainer. Anything else (legacy/, hand-curated
# JSON, researcher-blog ingest) starts as "reviewed".
def _classify_quality_tier(entry: dict) -> str:
    """Heuristic quality tier:

      - ``curated``  — legacy hand-written entries (always source_id LEGACY-*),
        or entries with a populated `mitigations` list and >=2 source_ids.
      - ``reviewed`` — sourced from a maintained research catalogue
        (ATLAS, AIID hand-pick, OWASP, AVID, AIRI, researcher blogs), a
        hand-picked AIAAIC slug entry, or an NVD-analyst-scored CVE.
      - ``auto``     — bulk-ingested from the NVD CVE feed (unscored), the
        AIAAIC numeric sheet, OECD AIM, promptfoo, or garak.
    """
    src_ids = entry.get("source_ids") or []
    if any(s.startswith("LEGACY-") for s in src_ids):
        return "curated"
    if entry.get("mitigations") and len(src_ids) >= 2:
        return "curated"
    has_curated_source = any(
        s.startswith(("ATLAS-", "AIID-", "AVID-", "OWASP-", "RES-", "EXT-", "OECD-",
                      "USENIX-", "NDSS-", "CCS-", "ARXIV-", "INC-", "VTR-"))
        for s in src_ids
    )
    # Hand-picked AIAAIC entries use slug IDs (AIAAIC-<slug>); the bulk sheet
    # uses numeric IDs (AIAAIC<n>). Only the numeric bulk form is "auto".
    has_aiaaic_slug = any(re.match(r"^AIAAIC-[a-z]", s) for s in src_ids)
    if has_curated_source or has_aiaaic_slug:
        return "reviewed"
    # NVD assigns CVSS/CWE to CVEs — that analyst scoring is catalogue review,
    # so a CVSS-scored CVE is "reviewed". Unscored/raw CVE pulls stay "auto".
    if any(s.startswith("CVE-") for s in src_ids) and entry.get("cvss_score") is not None:
        return "reviewed"
    has_bulk = any(
        s.startswith(("OECD-AIM-", "CVE-", "PROMPTFOO-", "GARAK-")) or re.match(r"^AIAAIC\d", s)
        for s in src_ids
    )
    if has_bulk:
        return "auto"
    return "reviewed"


# Tag rules that move an entry to the `ai-harm` corpus instead of the
# default `security` corpus. The split is deliberate: a deepfake fraud is
# `security`; a hiring-algorithm-discriminates story is `ai-harm`.
_AI_HARM_KEYWORDS = (
    "discriminat", "racial bias", "gender bias", "hiring algorithm",
    "wrongful arrest", "wrongful denial", "credit scoring", "welfare benefit",
    "social scoring", "predictive policing", "biased recommendation",
    "biased recidivism", "biased loan", "biased medical", "algorithmic bias",
    "fairness", "demographic parity",
)
_SECURITY_KEYWORDS_FOR_CORPUS = (
    "deepfake", "voice clone", "voice-clone", "prompt inject", "jailbreak",
    "exfil", "data breach", "data leak", "rce", "remote code execution",
    "command injection", "ssrf", "supply chain", "supply-chain", "csam",
    "malware", "ransomware", "phishing", "scam", "fraud", "exploit", "cve-",
    "vulnerability", "auth bypass", "sandbox escape", "poisoning", "backdoor",
)


def _aiaaic_seed_text(entry: dict) -> str | None:
    """Text used for keyword-based label derivation (attack_vector reclassify,
    corpus classification), for AIAAIC-origin entries only.

    WS0-T3 spec Sec 2(a) label-seed decoupling: for `description_source ==
    "aiaaic"` entries, reads TWO structured fields captured at ingest, before
    description composition -- `aiaaic_seed_facts` (system/technology/sector/
    jurisdiction, the same kept categorical cells the reduced description is
    built from) and `aiaaic_ethical_tags` (the normalized ethical-issue
    vocabulary) -- NEVER the published `description` string itself, in either
    its old prose form or its new facts-only form. That is deliberate even
    though the new `description` is safe content: the seed must not depend on
    the *composed* description in any form, so a future formatting change to
    that string can never silently move a label. This coupling is exactly
    what silently relabelled 372 AIAAIC entries when the description was
    first reduced (docs/audits/WS0-T3-cascade-2026-07-18.md): the classifiers
    below used to read the published description, which used to carry
    AIAAIC's Ethical issues/Purpose prose verbatim.

    `aiaaic_seed_facts` was added after an ethical-tags-only first cut of this
    function (2026-07-27) caused a *second*, narrower regression, caught by
    the WS0-T3 Phase-A dry-run delta preview before any batch ran: the old
    merge-time reclassify picked up keyword signal from the System/Technology/
    Sector/Jurisdiction facts sentences embedded in the old (pre-reduction)
    description text -- e.g. "Technology: Deepfake" driving
    attack_vector=deepfake -- which the ethical-tags-only seed dropped
    entirely, silently downgrading attack_vector/OWASP/ATLAS/NIST/corpus for
    103+ entries with no dropped-prose involved at all. See
    docs/audits/WS0-T3-validation-sample-2026-07-27.md for the full
    before/after evidence.

    Returns None for non-AIAAIC entries so callers fall back to their
    existing title+description behavior unchanged."""
    if entry.get("description_source") != "aiaaic":
        return None
    facts = " ".join(entry.get("aiaaic_seed_facts") or [])
    tags = " ".join(entry.get("aiaaic_ethical_tags") or [])
    return (facts + " " + tags).strip()


AIID_MIT_PIN_PATH = INGEST / "pins" / "aiid_mit_domain.json"
_MIT_TAG_PREFIX = "mit-risk-domain:"
_aiid_mit_pin_cache: dict[str, list[str]] | None = None


def _load_aiid_mit_pin(path: Path | None = None) -> dict[str, list[str]]:
    """D189-F1: the frozen AIID source_id -> `mit-risk-domain:*` tags that corpus reads.

    Fails closed. A missing, malformed or truncated pin must stop the build: read as
    "no MIT text", it would silently relabel every row whose corpus the pinned domain
    decides (203 rows when introduced, all ai-harm -> security)."""
    global _aiid_mit_pin_cache
    if path is None and _aiid_mit_pin_cache is not None:
        return _aiid_mit_pin_cache
    p = path or AIID_MIT_PIN_PATH
    problem, domains = None, None
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as ex:
        problem = f"{type(ex).__name__}: {ex}"
    else:
        domains = d.get("domains") if isinstance(d, dict) else None
        if not isinstance(d, dict) or d.get("schema") != 1 or not isinstance(domains, dict):
            problem = "schema must be 1 and domains a dict"
        elif len(domains) != d.get("count"):
            problem = f"len(domains) {len(domains)} != count {d.get('count')!r}"
        else:
            problem = next((f"bad pin entry {sid!r}: {tags!r}" for sid, tags in domains.items()
                            if not str(sid).startswith("AIID-") or not isinstance(tags, list) or not tags
                            or not all(isinstance(t, str) and t.startswith(_MIT_TAG_PREFIX) for t in tags)),
                           None)
    if problem is not None:
        raise SystemExit(
            f"[FATAL] D189-F1: the AIID MIT-domain pin {p} is unusable ({problem}). corpus reads it; "
            "restore it from git (python scripts/build_aiid_mit_domain_pin.py --check). "
            + abort_sentence()
        )
    if path is None:
        _aiid_mit_pin_cache = domains
    return domains


def _corpus_tags(entry: dict, mit_pin: dict[str, list[str]] | None = None) -> list[str]:
    """The tags the corpus classifier reads (D189-F1).

    The live `mit-risk-domain:*` tags are dropped: they are AIID's automated MIT
    classification, which AIID re-runs upstream, so reading them let an upstream
    re-run flip corpus (refresh #141: 57 rows, no other content change). In their
    place come the pinned tags of the row's AIID source ids, frozen at one commit
    (ingest/pins/aiid_mit_domain.json). At that commit the two are identical, so no
    label moved when this was introduced; afterwards a reclassification still
    updates the published `tags`, but not `corpus`. An AIID record ingested after
    the pin has no entry and contributes no MIT text. Every other tag is unchanged."""
    pin = _load_aiid_mit_pin() if mit_pin is None else mit_pin
    tags = [t for t in (entry.get("tags") or []) if not str(t).startswith(_MIT_TAG_PREFIX)]
    pinned = sorted({t for sid in (entry.get("source_ids") or [])
                     for t in pin.get(str(sid), ())})
    return tags + pinned


def _classify_corpus(entry: dict, mit_pin: dict[str, list[str]] | None = None) -> str:
    """`security` or `ai-harm`. Security wins ties — a deepfake scam is
    a security incident even if it also has a fairness angle."""
    return _classify_corpus_with_method(entry, mit_pin)[0]


def _classify_corpus_with_method(entry: dict, mit_pin: dict[str, list[str]] | None = None
                                 ) -> tuple[str, str]:
    """_classify_corpus plus its label_method: "rule" when a branch decided, "default"
    for the final fall-through to `security`. `mit_pin` overrides the committed pin
    (tests only)."""
    if entry.get("cve_ids"):
        return "security", "rule"
    seed_text = _aiaaic_seed_text(entry)
    desc_text = seed_text if seed_text is not None else (entry.get("description") or "")
    text = (
        (entry.get("title") or "")
        + " "
        + desc_text
        + " "
        + " ".join(_corpus_tags(entry, mit_pin))
    ).lower()
    has_security = any(kw in text for kw in _SECURITY_KEYWORDS_FOR_CORPUS)
    if has_security:
        return "security", "rule"
    has_harm = any(kw in text for kw in _AI_HARM_KEYWORDS)
    if has_harm:
        return "ai-harm", "rule"
    return "security", "default"


# C1: GHSA's scale is LOW/MODERATE/HIGH/CRITICAL. "Moderate" used to reach "Medium" only
# through the invalid-value fallback below, which made GHSA's own rating indistinguishable
# from "no severity at all". Renaming it explicitly yields the SAME value ("Medium") and lets
# label_method record it as source-provided.
_SEVERITY_ALIASES = {"Moderate": "Medium"}


def _severity_and_origin(value: object) -> tuple[str, str]:
    """-> (schema-valid severity, "raw" | "default"). "default" = the Medium fallback."""
    if value is None:
        return "Medium", "default"
    s = str(value).strip().capitalize()
    s = _SEVERITY_ALIASES.get(s, s)
    if s in _VALID_SEVERITIES:
        return s, "raw"
    return "Medium", "default"


def _normalise_severity(value: object) -> str:
    """Coerce assorted severity inputs (None, 'None', '', invalid strings)
    into a schema-valid value. Defaults to Medium."""
    return _severity_and_origin(value)[0]


def _vector_seed_text(entry: dict) -> str | None:
    """Text besides the title that may decide `attack_vector`; None means the description. A Swarm
    Proof description lists system facts ("Python code execution", "impersonated projects ..."),
    which say what the system does, not how it was attacked, so its title alone decides (D200)."""
    if entry.get("description_source") == "swarmproof":
        return ""
    return _aiaaic_seed_text(entry)


def classify_attack_vector(text: str) -> str | None:
    """Return the first matching attack vector keyword, or None."""
    if not text:
        return None
    lower = text.lower()
    for pattern, vec in _ATTACK_VECTOR_RULES:
        if re.search(pattern, lower, re.I):
            return vec
    return None


# CVE-style titles like "A flaw has been found in X." get rewritten when we
# can identify the affected product + a vulnerability class. The full
# original sentence stays in the description.
_CVE_TITLE_PREFIXES = (
    "A flaw has been found in ",
    "A vulnerability has been found in ",
    "A vulnerability was detected in ",
    "A security flaw has been discovered in ",
    "A security flaw has been found in ",
    "A weakness has been identified in ",
    "A weakness was discovered in ",
)


def maybe_rewrite_cve_title(entry: dict) -> None:
    """Rewrite generic CVE/product-blurb titles into '<product> — <vector> (CVE-...)'.

    Handles two common shapes coming out of NVD/GHSA:
      1. "A flaw has been found in X up to 3.4."   → boilerplate prefix
      2. "X is an open-source Python package..."    → product description blurb
    A single canonical title makes title-key dedup actually work for the
    same-product/same-year cluster of CVEs.
    """
    title = (entry.get("title") or "").strip()
    cve_ids = entry.get("cve_ids") or []
    cve_suffix = f" ({cve_ids[0]})" if cve_ids else ""
    vec = entry.get("attack_vector") or "other"
    if vec == "other":
        vec = classify_attack_vector(entry.get("description") or title) or "vulnerability"
    pretty_vec = vec.replace("-", " ").title()

    body: str | None = None

    # Shape 1: boilerplate CVE prefix.
    for p in _CVE_TITLE_PREFIXES:
        if title.startswith(p):
            body = title[len(p):]
            break

    # Shape 2: "<Product> is a/an <description>." — extract the product name.
    if body is None:
        m = re.match(
            r"^([A-Za-z0-9@/_+.\-]{2,40}(?:\s+[A-Za-z0-9@/_+.\-]{1,20}){0,3})\s+is\s+(?:a|an|the)\s+",
            title,
        )
        if m and cve_ids:
            # Only rewrite product blurbs when we have a CVE to anchor on —
            # otherwise we'd be inventing a vague title with no provenance.
            body = m.group(1)
            entry["title"] = f"{body.strip()} — {pretty_vec}{cve_suffix}"[:200]
            return

    if body is None:
        return

    product = re.split(
        r"\s+up to\s+|\s+versions? prior to\s+|\s+before\s+|[.,;]", body, maxsplit=1
    )[0].strip()
    if not product or len(product) > 80:
        return
    entry["title"] = f"{product} — {pretty_vec}{cve_suffix}"[:200]


def fill_taxonomy(entry: dict) -> dict:
    """Backfill MITRE ATLAS / NIST mappings if missing but OWASP codes present."""
    atlas = set(entry.get("mitre_atlas") or [])
    nist = set(entry.get("nist_ai_rmf") or [])
    for c in entry.get("owasp_llm", []) or []:
        for t in LLM_TO_ATLAS.get(c, []):
            atlas.add(t)
        for n in LLM_TO_NIST.get(c, []):
            nist.add(n)
    for c in entry.get("owasp_asi", []) or []:
        for t in ASI_TO_ATLAS.get(c, []):
            atlas.add(t)
        for n in ASI_TO_NIST.get(c, []):
            nist.add(n)
    # Pinned-release id translation (see _load_atlas_translations). Applied to
    # the final technique set, before tactics are derived from it.
    atlas = {_ATLAS_TRANSLATIONS.get(t, t) for t in atlas}
    lp.rename_values(entry, "mitre_atlas", _ATLAS_TRANSLATIONS)  # C1: a rename keeps its method
    entry["mitre_atlas"] = sorted(atlas)
    entry["nist_ai_rmf"] = sorted(nist)
    lp.note_values(entry, "mitre_atlas", "mapping-table")  # C1: values the tables added
    lp.note_values(entry, "nist_ai_rmf", "mapping-table")
    # Derive ATLAS tactics from the (final) technique set — subtechniques
    # (AML.Txxxx.yyy) inherit their parent technique's tactics.
    tactics = set(entry.get("mitre_atlas_tactics") or [])
    for t in atlas:
        tac = _ATLAS_TECHNIQUE_TACTICS.get(t)
        if not tac and t.count(".") >= 2:  # subtechnique AML.Txxxx.yyy -> parent
            tac = _ATLAS_TECHNIQUE_TACTICS.get(t.rsplit(".", 1)[0])
        if tac:
            tactics.update(tac)
    if tactics:
        entry["mitre_atlas_tactics"] = sorted(tactics)
        lp.note_values(entry, "mitre_atlas_tactics", "mapping-table")  # C1: pinned technique->tactic
    return entry


def refresh_atlas_codes(entry: dict) -> bool:
    """Re-apply the PINNED ATLAS release to an entry's ATLAS codes only: translate
    superseded technique ids, then add the tactics the pin links the (translated)
    techniques to. Touches nothing else -- in particular it does NOT re-run the
    OWASP->ATLAS backfill heuristics. Used for retained priors (step 6c), which
    are carried verbatim and so bypass fill_taxonomy(); without this a re-pin
    would silently leave them on the previous release's ids/links. Tactics are
    only ever added here (union), matching fill_taxonomy(). Returns True if
    anything changed."""
    before = (list(entry.get("mitre_atlas") or []), list(entry.get("mitre_atlas_tactics") or []))
    atlas = {_ATLAS_TRANSLATIONS.get(t, t) for t in before[0]}
    tactics = set(before[1])
    for t in atlas:
        tac = _ATLAS_TECHNIQUE_TACTICS.get(t)
        if not tac and t.count(".") >= 2:
            tac = _ATLAS_TECHNIQUE_TACTICS.get(t.rsplit(".", 1)[0])
        if tac:
            tactics.update(tac)
    if before[0]:
        lp.rename_values(entry, "mitre_atlas", _ATLAS_TRANSLATIONS)  # C1
        entry["mitre_atlas"] = sorted(atlas)
    if tactics:
        entry["mitre_atlas_tactics"] = sorted(tactics)
        lp.note_values(entry, "mitre_atlas_tactics", "mapping-table")  # C1
    return (list(entry.get("mitre_atlas") or []), list(entry.get("mitre_atlas_tactics") or [])) != before


def _require_identity_key(norm: dict, src_name: str) -> None:
    """R20/W1-IDC: a row with no source_id and no CVE id has no stable identity. Step 6 keys an id
    to those, so such a row got a FRESH id on every build (the previous one orphaned with no
    tombstone, the high-water mark rising each time, rc 0). Refuse it at the row, by name."""
    if norm.get("source_ids") or norm.get("cve_ids"):
        return
    raise SystemExit(
        f"[FATAL] R20: ingest/{src_name} has a row with no source_id/source_ids and no CVE id "
        f"(title {norm.get('title')!r}, reference {(norm.get('references') or [{}])[0].get('url')!r}); "
        "an INC-id is keyed to those, so it would be re-minted on every build. Give the row a stable "
        "upstream id in the ingest script (or drop it). " + abort_sentence())


def normalize_entry(raw: dict, source_file: str | None = None) -> dict | None:
    """Coerce a raw ingest entry into the unified schema.

    C1: with `source_file` (main() passes the ingest file name) the entry also gets its
    label-provenance tracker; see scripts/label_provenance.py."""
    if not raw:
        return None

    # references is required
    refs = raw.get("references") or []
    refs = [r for r in refs if r and (r.get("url") or "").startswith("http")]
    if not refs:
        return None

    def _clean(s: str) -> str:
        """Strip stray carriage returns and collapse runs of whitespace.
        Some NVD CVE descriptions carry literal ``\\r\\n`` sequences from
        the source HTML; keeping them produces mixed line endings in the
        rendered markdown and confuses the CI drift check."""
        return re.sub(r"\s+", " ", (s or "").replace("\r", " ")).strip()

    title = _clean(raw.get("title"))
    if len(title) < 5:
        return None

    desc = _clean(raw.get("description"))
    if len(desc) < 20:
        # tolerate short descriptions by padding from title+impact
        desc = _clean(desc + " " + (raw.get("impact") or "") + " " + title)
        if len(desc) < 20:
            return None

    raw_vec = (raw.get("attack_vector") or "").lower().strip()
    raw_vec = _ATTACK_VECTOR_NORMALIZE.get(raw_vec, raw_vec)
    vec_origin = "raw"  # C1
    if not raw_vec or raw_vec == "other":
        # WS0-T3 label-seed decoupling (spec Sec 2(a)): AIAAIC-origin entries
        # classify from the structured `aiaaic_ethical_tags` seed, never the
        # published `description` -- see _aiaaic_seed_text.
        seed_text = _vector_seed_text(raw)
        classify_text = (title or "") + " " + (seed_text if seed_text is not None else (desc or ""))
        classified = classify_attack_vector(classify_text)
        if classified:
            raw_vec = classified
            vec_origin = "rule"
        else:
            raw_vec = "other"
            vec_origin = "default"
    raw = rederive_cve_codes(raw, source_file, raw_vec)

    # Normalize OWASP codes
    llm = [c[:5] for c in (raw.get("owasp_llm") or []) if isinstance(c, str) and c.upper().startswith("LLM")]
    asi = [c[:5] for c in (raw.get("owasp_asi") or []) if isinstance(c, str) and c.upper().startswith("ASI")]
    llm = sorted(set(c.upper() for c in llm if re.match(r"^LLM\d{2}$", c.upper())))
    asi = sorted(set(c.upper() for c in asi if re.match(r"^ASI\d{2}$", c.upper())))

    year = raw.get("year")
    if not year:
        m = re.match(r"(\d{4})", str(raw.get("date") or ""))
        if m:
            year = int(m.group(1))
    if not year:
        return None

    cves = raw.get("cve_ids") or []
    if isinstance(cves, str):
        cves = [cves]
    if "cve_id" in raw and raw["cve_id"]:
        cves = list(cves) + [raw["cve_id"]]
    cves = sorted(set(c for c in cves if isinstance(c, str) and re.match(r"^CVE-\d{4}-\d{4,9}$", c)))

    # source IDs may arrive as a single `source_id` string OR as a
    # `source_ids` array (some ingest scripts emit multiple upstream IDs
    # per row, e.g. OECD AIM rows that cross-reference AIID).
    src_ids: list[str] = []
    if raw.get("source_id"):
        src_ids.append(raw["source_id"])
    if isinstance(raw.get("source_ids"), list):
        src_ids.extend(s for s in raw["source_ids"] if isinstance(s, str))
    if isinstance(raw.get("extra_source_ids"), list):
        src_ids.extend(s for s in raw["extra_source_ids"] if isinstance(s, str))
    # Canonicalise: `AIID-1234-OECD` (from the legacy OECD bridge file) and
    # `AIID-1234` (from scrape_aiid + ingest_oecd_aim) reference the same
    # AIID incident — collapse to a single canonical form so dedup matches.
    src_ids = [
        re.sub(r"^AIID-(\d+)-OECD$", r"AIID-\1", s) for s in src_ids
    ]

    severity, sev_origin = _severity_and_origin(raw.get("severity"))  # C1

    entry = {
        "id": "",  # assigned later
        "source_ids": sorted(set(src_ids)),
        "title": title,
        "date": raw.get("date") or str(year),
        "year": int(year),
        "category": raw.get("category") or "real-world",
        "description": desc,
        "attack_vector": raw_vec,
        "affected": (raw.get("affected") or "").strip(),
        "severity": severity,
        "owasp_llm": llm,
        "owasp_asi": asi,
        "nist_ai_rmf": sorted(set(raw.get("nist_ai_rmf") or [])),
        "mitre_atlas": sorted(set(raw.get("mitre_atlas") or [])),
        "references": refs,
        "tags": list(raw.get("tags") or []),
        # added/updated stamped in main() after dedupe, using the previous
        # output as the source of truth for `added` so CI runs stay stable.
        "added": raw.get("added") or "",
        "updated": raw.get("updated") or "",
    }
    if cves:
        entry["cve_ids"] = cves
    cwes_raw = raw.get("cwe_ids") or raw.get("cwe") or []
    if isinstance(cwes_raw, str):
        cwes_raw = [cwes_raw]
    cwes = sorted(
        {
            c.upper()
            for c in cwes_raw
            if isinstance(c, str) and re.match(r"^CWE-\d{1,4}$", c.upper())
        }
    )
    if cwes:
        entry["cwe_ids"] = cwes
    if raw.get("cvss_score"):
        try:
            entry["cvss_score"] = float(raw["cvss_score"])
        except (TypeError, ValueError):
            pass
    if isinstance(raw.get("cvss_vector"), str) and raw["cvss_vector"].startswith("CVSS:"):
        entry["cvss_vector"] = raw["cvss_vector"]
    # Surface the canonical AIID numeric id as a first-class field when we
    # have one (either explicitly, or parsed from an AIID-<n> source_id).
    aiid_id = raw.get("aiid_id")
    if not aiid_id:
        for sid in src_ids:
            m = re.match(r"^AIID-(\d+)$", sid)
            if m:
                aiid_id = int(m.group(1))
                break
    if aiid_id:
        try:
            entry["aiid_id"] = int(aiid_id)
        except (TypeError, ValueError):
            pass
    if isinstance(raw.get("disclosure_date"), str) and re.match(
        r"^\d{4}(-\d{2}(-\d{2})?)?$", raw["disclosure_date"]
    ):
        entry["disclosure_date"] = raw["disclosure_date"]
    if raw.get("mitigations"):
        entry["mitigations"] = raw["mitigations"]
    if raw.get("impact"):
        entry["impact"] = raw["impact"]
    if raw.get("maestro_layers"):
        entry["maestro_layers"] = raw["maestro_layers"]
    if raw.get("owasp_dsgai"):
        entry["owasp_dsgai"] = raw["owasp_dsgai"]
    if raw.get("mitre_atlas_tactics"):
        entry["mitre_atlas_tactics"] = raw["mitre_atlas_tactics"]
    # WS0-T3 (D9/D11(b)): description provenance/source + the row-level
    # attribution/ShareAlike marker. All three are set at a single ingest
    # code path (ingest_aiaaic_sheet.py) and excluded from merge_into's key
    # lists by omission, so they stay sticky to whichever entry survives as
    # the dedup target — same mechanism as description itself (spec Sec 3).
    if raw.get("description_provenance"):
        entry["description_provenance"] = raw["description_provenance"]
    if raw.get("description_source"):
        entry["description_source"] = raw["description_source"]
    # WS4-T12 (D25(c), D42): every OECD AIM row's description is
    # ingest_oecd_aim.build_description()'s own template. ingest_oecd_aim.py
    # now stamps that on new rows; rows retained by its union-with-existing
    # from earlier crawls predate the stamp, so backfill here from the
    # source_id (the one fact that identifies the ingest path). Neither field
    # is in _CONTENT_FIELDS, so this does not bump `updated`.
    if (
        str(raw.get("source_id") or "").startswith("OECD-AIM-")
        and not raw.get("description_provenance")
        and not raw.get("description_source")
    ):
        entry["description_provenance"] = "original"
        entry["description_source"] = "oecd-aim"
    if raw.get("content_license"):
        entry["content_license"] = raw["content_license"]
    # E21/WS4 OECD-reduction corpus decoupling (2026-07-30): `corpus` IS a
    # real schema field (unlike aiaaic_ethical_tags/aiaaic_seed_facts below),
    # so unlike those two this needs no strip-before-output step -- only this
    # pass-through. Without it, a source-set `corpus` was silently discarded
    # here (the whitelist above has no `corpus` key) and step 5's `if not
    # e.get("corpus")` guard (~:1442) recomputed it from `description` on
    # every build -- exactly the coupling that already relabelled 372 AIAAIC
    # entries once (WS0-T3-cascade-2026-07-18.md) and was live for OECD
    # (ingest_oecd_aim.py::classify_corpus_signal() now sets it from a
    # derived security/ai-harm signal, never the narrative text itself; see
    # docs/audits/E21-oecd-narrative-licence-2026-07-30.md §5.1). Validated
    # against the schema enum here so a malformed value fails loudly at
    # validate() rather than reaching the same guard's else-branch silently.
    if raw.get("corpus") in ("security", "ai-harm"):
        entry["corpus"] = raw["corpus"]
    # A source may declare `auto` for rows it selected by machine only (D43:
    # the wave-2 arXiv rows). Only `auto` is honoured here, so a source cannot
    # self-promote to curated/reviewed; step 5 keeps respecting an explicit value.
    if raw.get("quality_tier") == "auto":
        entry["quality_tier"] = "auto"
    # `aiaaic_ethical_tags` / `aiaaic_seed_facts` are INTERNAL classification-
    # seed fields only — neither has a schema entry and both must never reach
    # data/incidents.json (root schema is additionalProperties:false). They
    # ride the entry through dedupe/merge with the same sticky-by-omission
    # semantics as the fields above, and are stripped in main() right before
    # the output is assembled (see the `deduped = surviving` stripping loop).
    if raw.get("aiaaic_ethical_tags"):
        entry["aiaaic_ethical_tags"] = raw["aiaaic_ethical_tags"]
    if raw.get("aiaaic_seed_facts"):
        entry["aiaaic_seed_facts"] = raw["aiaaic_seed_facts"]

    if source_file is not None:  # C1: record how each label value was assigned so far
        lp.init_from_ingest(
            entry, source_file, raw,
            {"severity": sev_origin, "attack_vector": vec_origin,
             "category": "raw" if raw.get("category") else "default"},
            {"security_keywords": _SECURITY_KEYWORDS_FOR_CORPUS},
        )
        if lp.CODE_VECTOR_KEY in raw:
            lp.mark_cve_coded(entry)
    fill_taxonomy(entry)
    maybe_rewrite_cve_title(entry)
    return entry


class IngestParseError(SystemExit):
    """An ingest/*.json that cannot be read as a list of source rows (D129)."""


# D131: ingest/ files that are dicts BY DESIGN and carry no source rows. Explicit and
# narrow: exact names plus the *.provenance.json pattern. Any other dict must name a
# row key, or the build refuses (a source whose row key drifts, e.g. {"items": [...]},
# would otherwise silently drop to 0 rows).
INGEST_ROW_KEYS = ("incidents", "entries", "data")
# own loaders: CISA_KEV_PATH, CVE_REJECTIONS_PATH, harm_severity.load
INGEST_SIDE_FILES = frozenset({"cisa_kev.json", "cve_rejections.json", "mit_harm_severity.json"})


def _is_ingest_side_file(path: Path) -> bool:
    # D161: *.attach.json is the reference-attachment side file (a dict by design).
    return (path.name in INGEST_SIDE_FILES or path.name.endswith(".provenance.json")
            or path.name.endswith(".attach.json"))


def load_source(path: Path) -> list[dict]:
    """Rows of one ingest/*.json. D129: an unparseable file, or a payload that is
    not a list of rows, ABORTS (a source silently dropping to 0 rows is the
    failure). D131: a dict must carry a row key (incidents/entries/data) holding a
    list, except the allowlisted side files (provenance records, CISA KEV, CVE
    rejections), which carry no rows and return []. A real [] (bare, or under a
    row key) is a legitimately empty source and loads. A row key holding anything
    else -- {}, "", 0, null -- refuses; null too, because a feed emitting null
    instead of a list is a broken source, not an empty one."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as e:  # ValueError covers JSONDecodeError + UnicodeDecodeError
        raise IngestParseError(
            f"[FATAL] cannot parse {path}: {type(e).__name__}: {e}; refusing to build "
            "(the source would silently drop to 0 rows). " + abort_sentence()
        )
    if _is_ingest_side_file(path) and isinstance(data, list):
        # D138 A3b: a side-file NAME with a list payload is a shape change, not rows.
        raise IngestParseError(
            f"[FATAL] {path} is a side file (dict by design) but its payload is a list; "
            "refusing to build rather than load it as source rows (D138). " + abort_sentence()
        )
    if isinstance(data, dict):
        if _is_ingest_side_file(path):
            # D138 A2: a side file must carry no row key holding a non-empty list.
            hit = [k for k in INGEST_ROW_KEYS if isinstance(data.get(k), list) and data[k]]
            if hit:
                raise IngestParseError(
                    f"[FATAL] {path} is a side file but holds non-empty row key(s) {hit}; "
                    "those rows would be silently dropped. Refusing to build (D138). "
                    + abort_sentence()
                )
            return []
        present = [k for k in INGEST_ROW_KEYS if k in data]
        if not present:
            raise IngestParseError(
                f"[FATAL] {path} is a dict with none of the row keys {'/'.join(INGEST_ROW_KEYS)} "
                f"(keys: {sorted(data)[:8]}); it would silently load as 0 rows. Refusing to build "
                "(D131; if this is a new non-row side file, allowlist it in INGEST_SIDE_FILES). "
                + abort_sentence()
            )
        for k in present:
            if not isinstance(data[k], list):
                raise IngestParseError(
                    f"[FATAL] {path}: row key '{k}' is {type(data[k]).__name__}, not a list of rows; "
                    "refusing to build (D131). " + abort_sentence()
                )
        nonempty = [k for k in present if data[k]]
        if len(nonempty) > 1:  # D138 A3a
            raise IngestParseError(
                f"[FATAL] {path}: more than one row key holds rows {nonempty}; loading one would "
                "silently drop the other. Refusing to build (D138). " + abort_sentence()
            )
        if not nonempty:  # D138 A1: 0 rows while a non-row key carries a non-empty list
            other = sorted(k for k, v in data.items() if k not in INGEST_ROW_KEYS and isinstance(v, list) and v)
            if other:
                raise IngestParseError(
                    f"[FATAL] {path}: row key(s) {present} are empty but non-row key(s) {other} hold "
                    "non-empty lists (a drifted row key?); would silently load as 0 rows. "
                    "Refusing to build (D138). " + abort_sentence()
                )
        data = data[nonempty[0]] if nonempty else []
    if not isinstance(data, list):
        raise IngestParseError(
            f"[FATAL] {path} is not a list of rows (top-level is "
            f"{type(data).__name__}); refusing to build. " + abort_sentence()
        )
    return data


DEPRECATIONS_PATH = DATA / "id_deprecations.json"
CURATION_OVERRIDES_PATH = DATA / "curation_overrides.json"
CISA_KEV_PATH = INGEST / "cisa_kev.json"
# WS4-T2 / board note N1: CVE Program lifecycle state per corpus CVE, written by
# scripts/ingest_cve_rejections.py. Read as a committed snapshot, never live.
CVE_REJECTIONS_PATH = INGEST / "cve_rejections.json"
CWE_VECTOR_PATH = MAPPINGS / "cwe_attack_vector.json"
SOURCE_FRESHNESS_PATH = DATA / "source_freshness.json"
# v2.13.0 item 4 / D49 (schema-architect): curated, ruled deprecation
# records to APPEND to id_deprecations.json -- the successor, release-scoped
# and pre-tombstone records for the 17 published IDs that answered with
# silence. A docs/-side input like SPLIT_AUTHORIZATION_PATH: the build reads
# it, never writes it. See `_load_ruled_deprecation_appends` and step 8b.
#
# v2.13.0 / user ruling D69 (2026-10-10): a TUPLE of dated inputs, read in
# order. Each dated input is a record of one ruling and is not rewritten
# once its records have been appended; a later ruling adds a new dated file
# here rather than editing an earlier one.
RULED_DEPRECATION_APPENDS_PATHS: tuple[Path, ...] = (
    ROOT / "docs" / "audits" / "ID-silent-ids-appends-2026-10-09.json",
    ROOT / "docs" / "audits" / "ID-group-ids-appends-2026-10-10.json",
)
# WS4-T19: the pre-authorization guard's input. A committed, docs/-only
# list (never data/, never schema/) of which previously-single published
# ids are authorized to newly resolve to more than one row on the
# transition that lands WS4-T10's normalize_url fix. See
# docs/audits/WS4-T19-split-evidence-2026-09-18.md and
# docs/audits/WS4-T19-authorized-splits-2026-09-18.json (the file this
# constant points at).
SPLIT_AUTHORIZATION_PATH = ROOT / "docs" / "audits" / "WS4-T19-authorized-splits-2026-09-18.json"
# WS4-T21 / board decision D28: the ONLY board decision this guard accepts
# as authorization. A guard that treats the authorized list's mere
# presence-on-main as consent is not a guard -- the list was committed
# BEFORE the ruling and is read by filename, so once both the list and
# the WS4-T10 fix are on main, a filename-only check is already satisfied
# for the very transition it exists to gate (red-reviewer's finding on
# WS4-T19, carried into D28's board record). The list must therefore
# carry an explicit `authorization` marker naming this exact decision id,
# and the entries it approved must hash-match the entries actually
# present -- see `_verify_split_authorization_marker`.
REQUIRED_SPLIT_AUTHORIZATION_DECISION = "D28"
# WS4-T21 BOUNCE #1 advisory A1: pinning the marker's OWN declared
# `entries_sha256` against a freshly-computed hash of its OWN `entries`
# closes 16 of 17 attempted attack shapes, but leaves exactly one open --
# tamper the entries AND recompute+rewrite the marker's declared hash to
# match, which is indistinguishable in the file alone from a legitimate
# re-ruling (see `_verify_split_authorization_marker`'s own docstring,
# unchanged, which says this honestly). Pinning the EXPECTED hash here,
# in code, closes it: a tampered file now has to match something outside
# itself. Re-deriving this constant is exactly the recipe in
# `_entries_sha256`'s own use, run against the currently-committed file:
#   python -c "import json,hashlib; d=json.load(open('docs/audits/WS4-T19-authorized-splits-2026-09-18.json')); print(hashlib.sha256(json.dumps(d['entries'],sort_keys=True,separators=(',',':')).encode()).hexdigest())"
# Changing this constant is itself the kind of code change that needs its
# own dated board decision naming a NEW ruling -- it is not something a
# routine PR should ever need to touch.
REQUIRED_SPLIT_AUTHORIZATION_ENTRIES_SHA256 = (
    "873c29a2b999335f9f1703510bbfec301028ae6ad6cb21a1d2a4e3db99654a4f"
)


def load_cwe_vector_map() -> dict[str, str]:
    """CWE id -> attack_vector for entries stuck at "other".

    Only unambiguous CWE classes are listed (see the mapping's ``_doc``); the
    caller must apply the unanimity rule — reclassify only when every mappable
    CWE on the entry agrees on a single vector.
    """
    data = _load_committed_json(CWE_VECTOR_PATH, {})
    return data.get("cwe_to_vector", {})


def vector_from_cwes(cwe_ids: list[str] | None, cwe_map: dict[str, str]) -> str | None:
    """Return the unanimous vector for the entry's CWEs, else None."""
    if not cwe_ids or not cwe_map:
        return None
    vectors = {cwe_map[c] for c in set(cwe_ids) if c in cwe_map}
    if len(vectors) == 1:
        return next(iter(vectors))
    return None


def _load_cisa_kev() -> dict[str, dict]:
    """Load the committed CISA KEV snapshot as ``{cve_id: {dateAdded,
    knownRansomwareCampaignUse}}``. Reading the committed snapshot (refreshed
    by the data workflows) rather than the live CISA feed keeps the build
    deterministic. Returns ``{}`` if the snapshot is absent."""
    raw = _load_committed_json(CISA_KEV_PATH, {})
    return raw.get("vulnerabilities", {}) if isinstance(raw, dict) else {}


def _load_cve_rejections() -> dict[str, dict]:
    """Load the committed CVE-state snapshot (ingest/cve_rejections.json) and
    return ``{cve_id: record}`` for the REJECTED CVEs only. Reading the
    snapshot rather than the CVE feeds keeps the build offline and
    deterministic. Returns ``{}`` if the snapshot is absent."""
    raw = _load_committed_json(CVE_REJECTIONS_PATH, {})
    states = raw.get("states", {}) if isinstance(raw, dict) else {}
    return {c: r for c, r in states.items() if r.get("state") == "REJECTED"}


SCHEMA_PATH = ROOT / "schema" / "incident.schema.json"


def _disputed_emission_enabled() -> bool:
    """True once schema/incident.schema.json lists ``cve-disputed`` as a
    ``status_reason.code``. The schema is owned by schema-architect; until it
    carries the value, emitting ``status: disputed`` would make every disputed
    entry fail validation, so the merge records disputes in the snapshot but
    does not apply them. The day the schema edit lands, the next build emits
    them with no further code change (gap doc section 5)."""
    try:
        sch = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        return "cve-disputed" in sch["properties"]["status_reason"]["properties"]["code"]["enum"]
    except (OSError, KeyError, json.JSONDecodeError):
        return False


def _load_cve_disputes() -> dict[str, dict]:
    """``{cve_id: record}`` for the PUBLISHED-but-disputed CVEs in the committed
    snapshot (v2.13.0 item 3). DISPUTED is a CNA/ADP ``disputed`` tag or a
    ``** DISPUTED **`` description prefix on a PUBLISHED record, never a
    ``cveMetadata.state``; the sweep records it as ``disputed: true``."""
    raw = _load_committed_json(CVE_REJECTIONS_PATH, {})
    states = raw.get("states", {}) if isinstance(raw, dict) else {}
    return {c: r for c, r in states.items()
            if r.get("state") == "PUBLISHED" and r.get("disputed")}


_CONFIDENCE_DOWN = {"high": "medium", "medium": "low", "low": "low"}


def _rests_only_on_disputed(e: dict, rejected: dict, disputed: dict) -> bool:
    """The ``status: disputed`` condition of ``_apply_cve_rejections``: at
    least one CVE is disputed, every CVE is disputed or rejected, and every
    source_id is one of those CVEs (no other evidence)."""
    cves = set(e.get("cve_ids") or [])
    standing = rejected.keys() | disputed.keys()
    return bool(cves & disputed.keys()) and cves <= standing and set(e.get("source_ids") or []) <= standing


def _lower_confidence_if_disputed(e: dict, rejected: dict | None = None,
                                  disputed: dict | None = None) -> None:
    """A disputed entry drops ONE confidence level (agent-suggested rule; see
    docs/audits/rejected-cve-sweep-gap-2026-10-09.md). Applied after
    ``_derive_confidence``; deterministic and self-reversing.

    D130 advisory E: an entry that would be disputed but is ``unverified``
    (unverified replaces disputed) keeps the lowering -- marking it
    unverified must never RAISE its confidence."""
    lower = e.get("status") == "disputed" or (
        e.get("status") == "unverified"
        and _rests_only_on_disputed(e, rejected or {}, disputed or {}))
    if lower and e.get("confidence") in _CONFIDENCE_DOWN:
        e["confidence"] = _CONFIDENCE_DOWN[e["confidence"]]


def _apply_cve_rejections(e: dict, rejected: dict[str, dict],
                          disputed: dict[str, dict] | None = None) -> bool:
    """WS4-T2: propagate a CVE Program REJECTED state onto an entry, never by
    deletion (invariant 3). Re-derived from scratch every build (the three
    fields are popped first), so an entry sheds the marker if the snapshot no
    longer lists the CVE. Returns True if the entry ends up ``retracted``.

    * ``rejected_cve_ids`` is set on ANY entry carrying a rejected CVE. The
      ids stay in ``cve_ids`` for traceability; the flag is what tells a
      consumer not to trust them.
    * ``status: retracted`` is set only when the entry has NO evidence beyond
      the rejected record(s): every CVE id on it is rejected AND every
      ``source_id`` is one of those CVE ids. An entry corroborated by another
      source (an advisory aggregate, AIID, AVID, a news row) stands, flagged.
    * ``status: disputed`` (only when *disputed* is given): the entry is not
      retracted, at least one CVE id is disputed, every CVE id is disputed or
      rejected, and every ``source_id`` is one of those CVE ids (no evidence
      beyond the CVE record). It stays counted; confidence is lowered by the
      caller via ``_lower_confidence_if_disputed``. A corroborated entry that
      merely carries a disputed CVE is not status-marked.
    """
    disputed = disputed or {}
    for k in ("status", "status_reason", "rejected_cve_ids"):
        e.pop(k, None)
    cves = set(e.get("cve_ids") or [])
    hit = sorted(cves & rejected.keys())
    sources = set(e.get("source_ids") or [])
    if hit:
        e["rejected_cve_ids"] = hit
        if cves <= rejected.keys() and sources <= rejected.keys():
            e["status"] = "retracted"
            e["status_reason"] = {
                "code": "cve-rejected",
                "as_of": min(rejected[c].get("checked", "") for c in hit),
            }
            return True
    dhit = sorted(cves & disputed.keys())
    if _rests_only_on_disputed(e, rejected, disputed):
        e["status"] = "disputed"
        e["status_reason"] = {
            "code": "cve-disputed",
            "as_of": min(disputed[c].get("checked", "") for c in dhit),
        }
    return False


_UNVERIFIED_REASON_CODE = "no-confirmed-source"
_ISO_DAY = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
# Lifecycle keys a curation override may carry. They are NOT written by
# apply_curation_overrides (step 4d): step 4f re-derives `status` from the
# CVE snapshot, so the unverified decision is applied after it (step 4g).
_STATUS_OVERRIDE_KEYS = frozenset({"status", "status_reason"})


def _unverified_override(sid: str, ov: dict) -> dict | None:
    """The ``status_reason`` an override asks for, or ``None`` when the
    override carries no status. User ruling D130(b): the only status a
    curation decision may set is ``unverified`` (retracted/disputed are
    derived from the CVE snapshot). A malformed request fails the build
    closed: an unverified decision that silently does not apply is the
    "record looked filed and was not" failure."""
    if not (_STATUS_OVERRIDE_KEYS & ov.keys()):
        return None
    reason = ov.get("status_reason")
    if (ov.get("status") != "unverified"
            or not isinstance(reason, dict)
            or set(reason) != {"code", "as_of"}
            or reason.get("code") != _UNVERIFIED_REASON_CODE
            or not _ISO_DAY.match(str(reason.get("as_of") or ""))):
        raise SystemExit(
            f"[curation] override {sid!r}: a status override must be exactly "
            f'"status": "unverified" with "status_reason": {{"code": "{_UNVERIFIED_REASON_CODE}", '
            f'"as_of": "YYYY-MM-DD"}}; got status={ov.get("status")!r} status_reason={reason!r}. '
            + abort_sentence())
    return {"code": reason["code"], "as_of": reason["as_of"]}


def _check_status_overrides(curation: dict[str, dict]) -> list[str]:
    """Shape-check EVERY status override up front, whether or not its key
    matches a row (D130-1 advisory B), and return their keys."""
    return [s for s, ov in curation.items()
            if isinstance(ov, dict) and _unverified_override(s, ov) is not None]


def _check_status_overrides_matched(keys: list[str], rows: list[dict]) -> None:
    """D130-1 advisory B: a status override whose key is no row's source_id
    would silently mark nothing. Refuse it. "Matched" is the test, not
    "marked": a matched row that a later CVE rejection retracts stays
    retracted (retracted wins) without failing the build, so a weekly
    refresh cannot be broken by an upstream rejection."""
    present = {s for e in rows for s in (e.get("source_ids") or [])}
    dangling = sorted(k for k in keys if k not in present)
    if dangling:
        raise SystemExit(
            f"[curation] {len(dangling)} status override(s) match no entry's source_ids: "
            f"{', '.join(dangling)}. Re-key each to a live source_id or remove it. " + abort_sentence())


def _apply_unverified_override(e: dict, curation: dict[str, dict]) -> bool:
    """Step 4g (user ruling D130): mark an entry ``status: unverified`` when a
    curation override keyed by ANY of its source_ids asks for it. Returns True
    if the entry ends up unverified.

    Re-derived every build: a stale ``unverified`` is dropped first, so
    removing the override restores the entry. Precedence: ``retracted`` (the
    upstream record was withdrawn) wins and is left alone; ``unverified``
    replaces ``disputed`` (an entry with no confirmed source is not counted,
    which is the stricter reading). Never touches ``quality_tier``: the D130(c)
    demotion is a separate override field, and nothing here promotes."""
    if e.get("status") == "unverified":
        e.pop("status", None)
        e.pop("status_reason", None)
    reason = None
    for s in e.get("source_ids") or []:
        ov = curation.get(s)
        if isinstance(ov, dict):
            reason = reason or _unverified_override(s, ov)
    if reason is None or e.get("status") == "retracted":
        return False
    e["status"] = "unverified"
    e["status_reason"] = reason
    return True


# D139(a)/(b): two override keys that DELETE rather than set. Both are
# instructions, not field values, so apply_curation_overrides never copies
# them onto the row.
#   references_remove: ["<url>", ...]  drop these URLs from the row's assembled
#       references, every build, leaving upstream additions intact (a
#       `references` override would instead freeze the whole list).
#   fields_clear: ["<field>", ...]     remove these fields from the row.
# Clearing is a named list, NOT JSON null: null is a legal value for some
# fields and would make "set to nothing" indistinguishable from a typo.
_REFS_REMOVE_KEY = "references_remove"
_CLEAR_KEY = "fields_clear"
_DELETE_OVERRIDE_KEYS = frozenset({_REFS_REMOVE_KEY, _CLEAR_KEY})
# Optional, non-identity label fields. Required schema fields, `id`, `status`,
# `quality_tier` (demote through the quality_tier override) and `references`
# (use references_remove) are deliberately absent. maestro_layers is absent too:
# it is not in _CONTENT_FIELDS, so clearing it would not bump `updated`.
_CLEARABLE_FIELDS = frozenset({
    "discovery_method", "reversibility_class", "mitre_atlas_tactics",
    # D219: a wrong impact record must be removable from a retained row too.
    "cia", "compliance", "losses",
})


def _check_delete_overrides(curation: dict[str, dict]) -> list[str]:
    """Shape-check EVERY references_remove / fields_clear override up front,
    whether or not its key matches a row, and return the keys that carry one."""
    keys = []
    for sid, ov in curation.items():
        if not isinstance(ov, dict) or not (_DELETE_OVERRIDE_KEYS & ov.keys()):
            continue
        problems = []
        if _REFS_REMOVE_KEY in ov:
            urls = ov[_REFS_REMOVE_KEY]
            if (not isinstance(urls, list) or not urls
                    or not all(isinstance(u, str) and u.strip() and u == u.strip() for u in urls)
                    or len(set(urls)) != len(urls)):
                problems.append(f"{_REFS_REMOVE_KEY} must be a non-empty list of distinct, "
                                f"URL strings with no surrounding whitespace; got {urls!r}")
            if "references" in ov:
                problems.append(f"{_REFS_REMOVE_KEY} and `references` cannot be combined "
                                "(one edits the list, the other replaces it)")
        if _CLEAR_KEY in ov:
            fields = ov[_CLEAR_KEY]
            if (not isinstance(fields, list) or not fields
                    or not all(isinstance(f, str) for f in fields)
                    or len(set(fields)) != len(fields)):
                problems.append(f"{_CLEAR_KEY} must be a non-empty list of distinct field names; got {fields!r}")
            else:
                bad = sorted(set(fields) - _CLEARABLE_FIELDS)
                if bad:
                    problems.append(f"{_CLEAR_KEY} may only name {sorted(_CLEARABLE_FIELDS)}; got {bad}")
                both = sorted(set(fields) & ov.keys())
                if both:
                    problems.append(f"{_CLEAR_KEY} names {both}, which the same override also sets")
        if problems:
            raise SystemExit(f"[curation] override {sid!r}: " + "; ".join(problems) + ". " + abort_sentence())
        keys.append(sid)
    return keys


OVERRIDE_BASELINE_ENV = "GENAI_OVERRIDE_BASELINE"


_BASELINE_CACHE: dict = {}


def _override_root() -> Path:
    return CURATION_OVERRIDES_PATH.parent.parent


def _resolve_override_baseline() -> str | None:
    """The baseline revision for the D140/D141 retained-row check, resolved
    EAGERLY on every build (main() calls this before step 4d), so a bad
    ``$GENAI_OVERRIDE_BASELINE`` fails closed even on a corpus with no retained
    row to check. Returns None only when the variable is unset and there is no
    git metadata (everything is then new: strict); otherwise the rev, HEAD by
    default. A SET variable that is empty, does not resolve to a commit, or has
    no git metadata aborts with ``[FATAL] D140``; it never falls back to HEAD."""
    root = _override_root()
    rev = os.environ.get(OVERRIDE_BASELINE_ENV)
    if rev is None:
        return "HEAD" if (root / ".git").exists() else None
    ok = (root / ".git").exists() and _git(
        root, "rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}").returncode == 0
    if not ok:
        raise SystemExit(
            f"[FATAL] D140: {OVERRIDE_BASELINE_ENV}={rev!r} does not resolve to a commit "
            "(or there is no git metadata), so the override baseline cannot be read. Unset it "
            "to use HEAD, or fix the revision. " + abort_sentence())
    return rev


def _baseline_blob(rel: str) -> bytes | None:
    """``<baseline>:<rel>``, or None when the file is not in the baseline (or
    there is no baseline). A shallow or unreadable repository fails closed as
    D71 does: "not in the baseline" cannot then be told from "unreadable"."""
    rev = _resolve_override_baseline_cached()
    if rev is None:
        return None
    root = _override_root()
    shown = _git(root, "show", f"{rev}:{rel}")
    if shown.returncode == 0:
        return shown.stdout
    shallow = _git(root, "rev-parse", "--is-shallow-repository")
    if shallow.returncode != 0 or shallow.stdout.strip() != b"false":
        raise SystemExit(
            f"[FATAL] D140: git cannot show {rev}:{rel} in a shallow (or unreadable) repository, "
            "so a references_remove override on a retained row cannot be checked against what is "
            "committed. " + abort_sentence())
    return None  # complete history, file not in the baseline


def _resolve_override_baseline_cached_reset() -> None:
    """Eager, once per build: resolve (and so validate) the baseline revision
    whether or not any retained row will need it."""
    _BASELINE_CACHE.clear()
    _BASELINE_CACHE["rev"] = _resolve_override_baseline()


def _resolve_override_baseline_cached() -> str | None:
    if "rev" not in _BASELINE_CACHE:
        _BASELINE_CACHE["rev"] = _resolve_override_baseline()
    return _BASELINE_CACHE["rev"]


def _baseline_json(rel: str):
    key = ("json", rel)
    if key not in _BASELINE_CACHE:
        raw = _baseline_blob(rel)
        doc = None
        if raw is not None:
            try:
                doc = json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError) as exc:
                raise SystemExit(
                    f"[FATAL] D140: {_BASELINE_CACHE.get('rev')}:{rel} is unparseable "
                    f"({type(exc).__name__}); refusing to build. " + abort_sentence()) from exc
        _BASELINE_CACHE[key] = doc
    return _BASELINE_CACHE[key]


def _baseline_removed_urls(key_sid: str) -> frozenset:
    """(b) The ``references_remove`` URLs the baseline's committed overrides list
    under this same key. Per key and per URL: re-keying makes a URL new again."""
    rel = CURATION_OVERRIDES_PATH.relative_to(_override_root()).as_posix()
    try:
        urls = _baseline_json(rel)["overrides"][key_sid]["references_remove"]
        return frozenset(u for u in urls if isinstance(u, str))
    except (KeyError, TypeError):
        return frozenset()


def _baseline_row_urls(row_id) -> frozenset:
    """(a) The reference URLs this row carries in the baseline's
    data/incidents.json (the published rows), keyed by the row's `id`. Ids are
    stable and a retained prior is carried verbatim under its published id, so
    the id identifies the same row; source_ids can be re-keyed by a merge. The
    large file is read and indexed once per build, and only when a retained row
    has a missing listed URL. A row absent from the baseline gives no URLs."""
    key = ("rows",)
    if key not in _BASELINE_CACHE:
        rel = INCIDENTS_BASELINE_REL
        doc = _baseline_json(rel)
        rows = doc.get("incidents") if isinstance(doc, dict) else None
        _BASELINE_CACHE[key] = {
            r.get("id"): frozenset(x.get("url") for x in (r.get("references") or []) if isinstance(x, dict))
            for r in (rows or []) if isinstance(r, dict)}
    return _BASELINE_CACHE[key].get(row_id, frozenset())


INCIDENTS_BASELINE_REL = "data/incidents.json"


def _apply_delete_overrides(e: dict, key_sid: str, ov: dict, retained: bool = False) -> None:
    """Apply one row's references_remove / fields_clear (shape already checked).

    references_remove: exact string match on `url` (no case, trailing-slash or
    scheme folding: a near-miss URL is a different reference). Every occurrence
    is removed; surviving references keep their order. A row must keep at least
    one reference.

    A listed URL that is not on the row aborts the build, with one exception
    (D141). On a ``retained`` prior (carried verbatim by step 6c from the
    working-tree data/incidents.json, so a removal made by an earlier build is
    already in it) a missing URL is accepted only if (a) the same row (by id)
    carries it in <baseline>:data/incidents.json, i.e. this change removes it, or
    (b) <baseline>:data/curation_overrides.json already lists it under the same
    key, i.e. it was removed earlier. Otherwise (a typo, a URL that was never
    there) it aborts, so such a mistake cannot pass forever.

    fields_clear: removing an already-absent field is a no-op. The goal state
    (field absent) holds, and failing would make the override impossible to
    retire after the value's own source (often an earlier override) goes away."""
    urls = ov.get(_REFS_REMOVE_KEY)
    if urls:
        refs = e.get("references") or []
        have = {r.get("url") for r in refs if isinstance(r, dict)}
        missing = [u for u in urls if u not in have]
        if missing and retained:
            on_row = _baseline_row_urls(e.get("id"))
            earlier = _baseline_removed_urls(key_sid)
            missing = [u for u in missing if u not in on_row and u not in earlier]
        if missing:
            raise SystemExit(
                f"[curation] override {key_sid!r} (row {e.get('id') or e.get('source_ids')}"
                f"{', retained' if retained else ''}): {_REFS_REMOVE_KEY} lists "
                f"{len(missing)} URL(s) not on the row: {missing}. The upstream URL changed, the URL is "
                "mistyped, or (retained row) it is on the row in neither the baseline data nor the baseline overrides; re-check the row and "
                "fix the override. " + abort_sentence())
        kept = [r for r in refs if not (isinstance(r, dict) and r.get("url") in urls)]
        if not kept:
            raise SystemExit(
                f"[curation] override {key_sid!r} (row {e.get('id') or e.get('source_ids')}): "
                f"{_REFS_REMOVE_KEY} would leave the "
                "row with no references; a row must keep at least one. " + abort_sentence())
        e["references"] = kept
    for f in ov.get(_CLEAR_KEY) or []:
        e.pop(f, None)


def _first_curation_hit(e: dict, curation: dict[str, dict]):
    return next(((s, curation[s]) for s in (e.get("source_ids") or []) if s in curation), None)


def _reapply_delete_overrides_retained(prior: dict, curation: dict[str, dict]) -> None:
    """Step 6c: a retained prior bypasses step 4d, so re-apply the deleting keys
    (and ONLY those) after refresh_atlas_codes, which union-adds
    mitre_atlas_tactics and would otherwise undo a tactics clear."""
    hit = _first_curation_hit(prior, curation)
    if hit and _DELETE_OVERRIDE_KEYS & hit[1].keys():
        _apply_delete_overrides(prior, hit[0], hit[1], retained=True)


def _check_delete_overrides_matched(keys: list[str], curation: dict[str, dict], rows: list[dict]) -> None:
    """A references_remove/fields_clear override that lands on no FINAL row
    (retained priors included, so call after step 6c) would silently remove
    nothing. A key shadowed by an earlier-listed key on every row it matches
    counts as unmatched."""
    used = set()
    for e in rows:
        hit = _first_curation_hit(e, curation)
        if hit:
            used.add(hit[0])
    dangling = sorted(k for k in keys if k not in used)
    if dangling:
        raise SystemExit(
            f"[curation] {len(dangling)} references_remove/fields_clear override(s) matched no entry: "
            f"{', '.join(dangling)}. Re-key each to a live source_id or remove it. " + abort_sentence())


def _atlas_tactics_of(techniques) -> set[str]:
    """Tactics the pinned release links these techniques to (subtechniques
    inherit their parent's), the same derivation fill_taxonomy uses."""
    out: set[str] = set()
    for t in techniques:
        tac = _ATLAS_TECHNIQUE_TACTICS.get(t)
        if not tac and t.count(".") >= 2:
            tac = _ATLAS_TECHNIQUE_TACTICS.get(t.rsplit(".", 1)[0])
        out.update(tac or ())
    return out


def apply_curation_overrides(surviving: list[dict], curation: dict[str, dict]) -> int:
    """Step 4d: apply durable curation overrides, keyed by ANY member
    source_id. Returns the number of entries touched.

    The "must land on a row" check for references_remove / fields_clear is
    _check_delete_overrides_matched, run in main() after step 6c."""
    _check_delete_overrides(curation)  # before any row is touched
    applied = 0
    for e in surviving:
        hit = next(((s, curation[s]) for s in (e.get("source_ids") or []) if s in curation), None)
        if hit:
            key_sid, ov = hit
            ov_tactics_rederive = False
            for k, v in ov.items():
                if k.startswith("_") or k in _STATUS_OVERRIDE_KEYS or k in _DELETE_OVERRIDE_KEYS:
                    continue
                # WS4-T12 (D42): a provenance label describes the shipped
                # TEXT, so apply it only while the entry's description is
                # still the text that source authored (the OECD template
                # embeds its own source_id). Otherwise a later merge or
                # snapshot change that moves the anchor (INC-00437, once
                # AIID's snapshot gains aiid_id 1574) would stamp "oecd-aim"
                # onto AIID-authored text.
                if k in ("description_provenance", "description_source") and key_sid not in (e.get("description") or ""):
                    continue
                e[k] = v
                if k in lp.LIST_FIELDS:  # C1: an override replaces the field's provenance
                    lp.replace_values(e, k, "override")
                elif k in lp.SCALAR_FIELDS:
                    lp.set_scalar(e, k, "override")
                if k == "mitre_atlas" and isinstance(v, list):
                    # A curated code list is written against the release current
                    # when it was curated; carry it through the same pinned-release
                    # id translation as every other row (ATLAS 2026.10: the
                    # override on the AIjacking row still named AML.T0057).
                    translated = sorted({_ATLAS_TRANSLATIONS.get(t, t) for t in v})
                    if translated != sorted(set(v)):
                        # D151: the pinned tactics were derived from the pre-
                        # translation techniques, so re-derive them (only here;
                        # an override with no translated id keeps them as pinned).
                        ov_tactics_rederive = True
                    e[k] = translated
                    lp.replace_values(e, k, "override")  # C1: translated override ids
            if ov_tactics_rederive and "mitre_atlas_tactics" in ov:
                e["mitre_atlas_tactics"] = sorted(_atlas_tactics_of(e["mitre_atlas"]))
                lp.replace_values(e, "mitre_atlas_tactics", "mapping-table")  # C1: re-derived
            # After the set-keys, so removal sees the row as every source
            # and any `references` set has assembled it.
            _apply_delete_overrides(e, key_sid, ov)
            applied += 1
    return applied


_RULED_RECORD_KEYS = {"from", "into", "reason", "date", "valid_for_releases"}
# Ruled-record reasons that replace an id's release-independent answer and
# therefore supersede a D28 `resplit_redirect` approval (step 8a skip).
_D28_SUPERSEDING_REASONS = frozenset({"successor-identified"})


def _load_ruled_deprecation_appends(path: Path) -> list[dict]:
    """Records to append to ``id_deprecations.json`` by ruling (step 8b).

    Returns each entry's ``record`` in file order. A missing file means
    "nothing ruled" (``[]``). A PRESENT file that is malformed raises
    ``SystemExit`` -- a ruling that silently fails to apply is the
    "record looked filed and was not" failure, so this fails loudly
    rather than building without it. Shape only; referential checks
    (targets live, scoped sets disjoint, last record unscoped) are
    ``scripts/validate.py``'s job, run on the written file."""
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        raise SystemExit(f"[ruled-appends] {path}: unreadable: {exc} " + abort_sentence()) from exc
    if not isinstance(data, dict) or not isinstance(data.get("entries") or [], list):
        raise SystemExit(
            f"[ruled-appends] {path}: top level is not an object with an `entries` list. " + abort_sentence()
        )
    out: list[dict] = []
    for n, entry in enumerate(data.get("entries") or []):
        rec = entry.get("record") if isinstance(entry, dict) else None
        if (
            not isinstance(rec, dict)
            or not rec.get("from")
            or not rec.get("reason")
            or not rec.get("date")
            or "into" not in rec
            or set(rec) - _RULED_RECORD_KEYS
        ):
            raise SystemExit(
                f"[ruled-appends] {path}: entry {n} is not a valid record: {entry!r} " + abort_sentence()
            )
        out.append(dict(rec))
    return out


def _load_all_ruled_deprecation_appends(paths) -> list[dict]:
    """Every ruled record from every dated input in ``paths``, in order
    (file order, then entry order). D69: one file per ruling."""
    out: list[dict] = []
    for p in paths:
        out.extend(_load_ruled_deprecation_appends(Path(p)))
    return out


def content_into_map(deprecations: list[dict]) -> dict:
    """``{from: into}`` from each `from`'s latest UNSCOPED record whose
    reason is not a naming ruling (`_D28_SUPERSEDING_REASONS`).

    Why (user ruling D69, 2026-10-10): a `successor-identified` record says
    which incident a published ID *named*. It does not say where the
    content that other rows merged INTO that ID went. D28 approved content
    fan-outs, and some approved sets name a since-retired ID as a target
    (INC-00497's names INC-00311). Expanding that target through its newest
    record would read INC-00311's naming ruling (-> INC-14726) as if it
    were INC-00311's content (12 successors), and step 8a would then
    "correct" INC-00497 to an 8-way set on every rebuild. Step 8a expands
    through this map instead. With no naming rulings present it equals the
    plain last-record-wins map over unscoped records."""
    out: dict = {}
    for d in deprecations:
        f = d.get("from")
        if not f or "valid_for_releases" in d:
            continue
        if d.get("reason") in _D28_SUPERSEDING_REASONS:
            continue
        out[f] = d.get("into")
    return out


def _d28_superseded_froms(ruled: list[dict]) -> set[str]:
    """Ids whose ruled record replaces the release-independent answer
    (unscoped, reason in `_D28_SUPERSEDING_REASONS`): step 8a skips D28's
    re-assertion for these and only these."""
    return {
        r["from"] for r in ruled
        if r.get("reason") in _D28_SUPERSEDING_REASONS and "valid_for_releases" not in r
    }


def _append_ruled_records(deprecations_all: list[dict], ruled: list[dict]) -> int:
    """Step 8b: append each ruled record unless an identical record is
    already in the file. Idempotent (a second build appends nothing) and
    append-only (never edits or drops an existing record). Returns the
    number appended. Identity is whole-record equality, so a ruling that
    changes a record appends a NEW record rather than being skipped."""
    present = {json.dumps(d, sort_keys=True) for d in deprecations_all}
    appended = 0
    for rec in ruled:
        key = json.dumps(rec, sort_keys=True)
        if key in present:
            continue
        deprecations_all.append(dict(rec))
        present.add(key)
        appended += 1
    return appended


def _load_curation_overrides() -> dict[str, dict]:
    """Load explicit, durable curation decisions keyed by source_id.

    Format: ``{"overrides": {"<source_id>": {"quality_tier": "reviewed",
    "severity": "High", "_note": "..."}, ...}}``. These are human/assisted
    review decisions that override the heuristic classifiers and survive
    rebuilds. Keys starting with ``_`` (e.g. ``_note``) are metadata and are
    not written onto the entry.
    """
    raw = _load_committed_json(CURATION_OVERRIDES_PATH, {})
    return raw.get("overrides", {}) if isinstance(raw, dict) else {}


def _load_source_freshness_registry() -> dict[str, dict]:
    """Load the published source-freshness registry (data/source_freshness.json),
    keyed by source slug -> its record (``status``, ``last_success``,
    ``row_marker``, ...). Same class of input as ``_load_curation_overrides()``:
    curated, hand-authored, reviewed, read by the build, written by nothing
    (D8; see docs/specs/D8-source-freshness-2026-07-29.md).

    Deliberately never reads ``ingest/_state/source_health.json`` instead:
    on a `main` checkout that counter is stale by design (D5), so deriving
    freshness from it here would republish a deliberately-stale artifact as
    current on every build — the exact failure class this registry exists
    to close. Returns ``{}`` if the registry is absent or malformed, which
    degrades to "mark nothing" rather than failing the build.
    """
    raw = _load_committed_json(SOURCE_FRESHNESS_PATH, {})
    return raw.get("sources", {}) if isinstance(raw, dict) else {}


def _load_prev_incidents() -> list[dict]:
    """Read the previously-published incidents list (empty if none yet)."""
    data = _load_committed_json(DATA / "incidents.json", None)
    if data is None:
        return []
    return data.get("incidents", []) if isinstance(data, dict) else []


def _load_deprecated_ids() -> set[str]:
    """Ids that were explicitly retired via merge/dedupe. These must never be
    resurrected by retention."""
    deprec = _load_committed_json(DEPRECATIONS_PATH, required=False)
    if deprec is None:
        return set()
    if not isinstance(deprec, dict):
        return set()
    return {d.get("from") for d in deprec.get("deprecations", []) if d.get("from")}


def load_retained_priors(
    prev_incidents: list[dict], deprecated_ids: set[str]
) -> list[dict]:
    """Return previously-published incidents eligible for retention: all priors
    that have an id and were NOT explicitly deprecated. This applies only the
    deprecation filter; the caller (the step 6c top-up in main) decides which of
    these the fresh build no longer covers and appends those verbatim."""
    out: list[dict] = []
    for e in prev_incidents:
        eid = e.get("id")
        if not eid or eid in deprecated_ids:
            continue
        out.append(e)
    return out


def _load_prev_state() -> tuple[
    dict[str, tuple[str, str, dict]],
    dict[str, str],
    int,
]:
    """Read the previous output so the build can:

      - Preserve `added` and gate `updated` (timestamps).
      - Reuse stable `id` strings via CVE / source_id keys.
      - Carry the monotonic ID counter forward so freshly-introduced rows
        get IDs above every ID we've ever used.

    Returns ``(timestamps, id_by_key, next_id)``.
    """
    timestamps: dict[str, tuple[str, str, dict]] = {}
    id_by_key: dict[str, str] = {}
    next_id = 1
    # R08: a corrupt prior-state file aborts; only a MISSING one is a first build.
    prev_doc = _load_committed_json(DATA / "incidents.json", None)
    if prev_doc is None:
        # J1/W1-IDC: a MISSING corpus beside an existing high-water mark is not a first build
        # (`make clean` deletes data/incidents.json). Minting from 1 -- or from the mark with every
        # id-by-key link gone -- would re-key the whole corpus; refuse and say how to restore it.
        if id_contract.read_hwm(DATA.parent):
            raise SystemExit(
                f"[FATAL] id contract: {DATA / 'incidents.json'} is missing but {id_contract.HWM_REL} exists, "
                "so this is not a first build: stable INC-ids are recovered only from the previous corpus. "
                "Restore it (git checkout -- data/incidents.json) and rebuild. " + abort_sentence())
        return timestamps, id_by_key, next_id
    prev = prev_doc.get("incidents", []) if isinstance(prev_doc, dict) else []
    seen_ids = set()
    for e in prev:
        added = e.get("added") or ""
        updated = e.get("updated") or added
        snap = _content_snapshot(e)
        eid = e.get("id", "")
        if eid:
            seen_ids.add(eid)
            for c in e.get("cve_ids") or []:
                id_by_key.setdefault(c, eid)
            for s in e.get("source_ids") or []:
                id_by_key.setdefault(s, eid)
        if not added:
            continue
        for c in e.get("cve_ids") or []:
            timestamps.setdefault(c, (added, updated, snap))
        for s in e.get("source_ids") or []:
            timestamps.setdefault(s, (added, updated, snap))
    # Also walk previously-tombstoned IDs so we never accidentally reuse one.
    deprec = _load_committed_json(DEPRECATIONS_PATH, required=False)
    if isinstance(deprec, dict):
        for dep in deprec.get("deprecations", []):
            seen_ids.add(dep.get("from", ""))
    max_n = 0
    for i in seen_ids:
        m = re.match(r"^INC-(\d+)$", i)
        if m:
            max_n = max(max_n, int(m.group(1)))
    # V1-N01: mint above the committed HIGH-WATER MARK too, so the vanished current
    # maximum id (neither live nor tombstoned) can never be re-issued. A corrupt mark
    # aborts (id_contract.read_hwm); a missing one is a first build.
    max_n = max(max_n, id_contract.read_hwm(DATA.parent) or 0)
    next_id = max_n + 1
    return timestamps, id_by_key, next_id


# Backwards-compatibility shim — earlier code paths read just the timestamps.
def _load_prev_timestamps() -> dict[str, tuple[str, str, dict]]:
    return _load_prev_state()[0]


# Fields that count as "content" for the purposes of bumping `updated`.
# `references` is intentionally included so that gaining a new news link
# bumps the timestamp, but `added`/`updated` themselves obviously do not.
_CONTENT_FIELDS = (
    "title", "date", "year", "category", "description", "attack_vector",
    "affected", "impact", "reversibility_class", "discovery_method", "severity",
    "owasp_llm", "owasp_asi", "owasp_dsgai",
    "nist_ai_rmf", "mitre_atlas", "mitre_atlas_tactics", "cve_ids", "cwe_ids",
    "cvss_score", "cvss_vector", "aiid_id", "disclosure_date",
    "exploited_in_wild", "kev_date_added",
    # status_reason is deliberately NOT here: its as_of moves on every re-check
    # of an unchanged verdict and must not churn `updated`.
    "status", "rejected_cve_ids",
    "mitigations", "references", "tags",
    # D73 (2026-10-11): these four are exported (STIX x_ properties, MISP tags,
    # HF/min.json) and a change to one must be visible to a consumer keyed on
    # `updated`/STIX `modified`. `source_freshness` stays OUT: it describes
    # content that has not changed (see the pop/re-derive in main()).
    "tier", "quality_tier", "corpus", "content_license",
    # D215: what a source reports about impact. For `cia`, only `observed` (see _content_snapshot).
    "cia", "compliance", "losses",
)


def _content_snapshot(entry: dict) -> dict:
    """Return a hashable-equivalent snapshot of the entry's content fields."""
    snap = {}
    for k in _CONTENT_FIELDS:
        v = entry.get(k)
        if k == "cia" and isinstance(v, dict):
            v = v.get("observed")  # `potential` only restates cvss_vector, which is already here
        if isinstance(v, list):
            # Sort lists so cosmetic reordering doesn't bump updated.
            try:
                snap[k] = sorted(
                    v,
                    key=lambda x: json.dumps(x, sort_keys=True, ensure_ascii=False),
                )
            except TypeError:
                snap[k] = v
        else:
            snap[k] = v
    return snap


# OECD AIM (oecd.ai/en/incidents/<slug>) attribution -- E21 §5.3
# (docs/audits/E21-oecd-narrative-licence-2026-07-30.md, "owed regardless of
# how the narrative question resolves"). OECD's own general Data-reuse
# clause conditions reuse of its structural facts on a citation in the
# format `OECD (year), (dataset name), (data source) DOI or URL (accessed
# on (date))` -- see docs/SOURCE_LICENSES.md §1.5. Two separate regexes,
# deliberately: `_OECD_PAGE_URL_RE` alone decides whether a reference IS an
# OECD AIM page (broad -- any oecd.ai/en/incidents/ URL, robust to a future
# slug-format change on OECD's end); `_OECD_PAGE_URL_DATE_RE` only refines
# the citation's `year` when today's YYYY-MM-DD-prefixed slug is present,
# falling back to the entry's own `year` field otherwise -- a row is never
# silently skipped just because its slug doesn't parse. The per-slug date is
# preferred over the entry's own `year` when available because a single
# surviving entry can carry more than one oecd.ai page reference (67
# measured in the committed corpus, e.g. INC-07482 absorbing three distinct
# OECD-AIM source rows via a shared AIID cross-reference) and each page's
# own date is the more accurate one to cite for THAT link, not whichever
# date the merge picked for the entry as a whole.
_OECD_PAGE_URL_RE = re.compile(r"^https://oecd\.ai/en/incidents/")
_OECD_PAGE_URL_DATE_RE = re.compile(r"^https://oecd\.ai/en/incidents/(\d{4})-\d{2}-\d{2}-")


def _oecd_citation_title(url: str, fallback_year, accessed_on: str) -> str:
    m = _OECD_PAGE_URL_DATE_RE.match(url)
    year = int(m.group(1)) if m else fallback_year
    return f"OECD ({year}), AI Incidents and Hazards Monitor, {url} (accessed on {accessed_on})"


def _apply_oecd_attribution(entry: dict) -> None:
    """Retitle every oecd.ai AIM page reference already on this entry, in
    place, to OECD's specified citation string -- never append a NEW
    reference pointing at the same URL. Two reasons, not one:

    1. `merge_into()`'s own reference union (below) dedupes by URL (a dict
       keyed on `normalize_url`, last write wins) -- a second reference
       entry citing the identical oecd.ai URL is not guaranteed to survive
       a future cross-entry merge, silently collapsing back to whichever of
       the two titles happened to iterate last. Retitling the ONE reference
       that already carries that URL sidesteps the collision structurally,
       not by observation of today's merge order.
    2. `render_markdown.py`'s "Cite this incident" line reads
       `references[0]` -- but the OECD page reference is NOT always at
       index 0 (measured: 3,667/3,829 OECD-AIM-sourced entries; the other
       162 were merged into an AIID entry whose own citation link claimed
       slot 0 first -- see the E23 AIID-attribution measurement this must
       not perturb). Matching by URL, not position, finds the right
       reference either way and never reorders the list.

    Deliberately gated on URL pattern alone, not on `OECD-AIM-` appearing in
    `source_ids`: `ingest_external.py::ingest_aiid_oecd_bridge()` also
    places an oecd.ai page URL directly onto AIID entries it cross-links
    (source_id `AIID-<id>-OECD`, canonicalised to `AIID-<id>` and merged
    into the AIID entry proper) without ever adding an `OECD-AIM-` source
    id -- gating on `source_ids` would silently miss those. `entry["added"]`
    (this project's own first-ingest date, already committed for every
    existing row and stamped once, immutably, for a brand-new one -- never
    "today" as a per-run recomputation) is the `(accessed on (date))` value:
    the one committed, deterministic fact this pipeline holds for when it
    actually pulled the page, satisfying the "must come from committed
    data, never invented at build/migrate time" constraint. Called from
    `_apply_history()`, immediately after `entry["added"]` is set and before
    `_content_snapshot()` is taken, so the retitled reference is exactly
    what gets compared against the previous build's snapshot -- one
    deliberate `updated` bump per row the first time this runs, then stable
    forever after (the same `added` value regenerates the same title on
    every subsequent rebuild)."""
    accessed_on = entry.get("added")
    if not accessed_on:
        return
    for r in entry.get("references") or []:
        if isinstance(r, dict) and _OECD_PAGE_URL_RE.match(r.get("url") or ""):
            r["title"] = _oecd_citation_title(r["url"], entry.get("year"), accessed_on)
            r["type"] = "reference"


def _apply_history(entry: dict, prev_ts: dict[str, tuple[str, str, dict]]) -> None:
    """Look up the entry's previous timestamps by any matching CVE/source ID
    and apply them. Bump `updated` only when content actually changed."""
    today = str(utc_today())
    keys = list(entry.get("cve_ids") or []) + list(entry.get("source_ids") or [])
    prev = next((prev_ts[k] for k in keys if k in prev_ts), None)
    if prev is None:
        # Brand-new row — stamp it with today's date.
        entry["added"] = entry.get("added") or today
        entry["updated"] = today
        _apply_oecd_attribution(entry)
        return
    prev_added, prev_updated, prev_snap = prev
    entry["added"] = prev_added
    _apply_oecd_attribution(entry)
    if _content_snapshot(entry) == prev_snap:
        entry["updated"] = prev_updated
    else:
        entry["updated"] = today


def dedupe_entries(
    all_entries: list[dict],
    prior_id_by_key: dict[str, str] | None = None,
) -> tuple[list[dict], list[dict]]:
    """Dedupe normalized entries (first hit wins: CVE > source_id > URL >
    fuzzy title ±1 year). Returns ``(surviving, tombstoned)`` — tombstoned
    entries were transitively absorbed into a survivor during reindexing.

    Every index hit and every transitive claim is resolved through
    ``_live`` so a merge can never target a tombstoned entry: content
    merged into a dead entry would be silently dropped with it (see
    docs/archive/superpowers/specs/2026-06-03-dedup-tombstone-bug.md).

    Weak keys (URL / fuzzy title) refuse to merge two entries whose CVE
    sets are disjoint (#36) — UNLESS both sides already co-resided in the
    same previously-published entry (``prior_id_by_key``: cve/source_id →
    previous INC id). The grandfather clause keeps rebuilds of committed
    data byte-stable; only *new* URL/title bridges are blocked.

    The reference-URL key carries a second refusal (D117): an AGGREGATE URL
    (``is_aggregate_url``: a publisher round-up page matching
    ``AGGREGATE_URL_PATTERNS`` / ``AGGREGATE_URL_KEYS``) is cited by many
    distinct incidents, so sharing one is never a dedupe key, whether or not
    the CVE sets are disjoint (round-up rows carry no cve_ids, so
    ``cve_disjoint`` is vacuous for them) -- again unless ``_same_prior``
    holds. Both the first-hit URL dedupe and the transitive ``_claim`` in
    ``_reindex`` apply it; CVE and source_id keys and the title key are
    unaffected by it."""
    prior_id_by_key = prior_id_by_key or {}

    def _same_prior(a: dict, b: dict) -> bool:
        ka = list(a.get("cve_ids") or []) + list(a.get("source_ids") or [])
        kb = list(b.get("cve_ids") or []) + list(b.get("source_ids") or [])
        ia = {prior_id_by_key[k] for k in ka if k in prior_id_by_key}
        if not ia:
            return False
        ib = {prior_id_by_key[k] for k in kb if k in prior_id_by_key}
        return bool(ia & ib)
    by_cve: dict[str, dict] = {}
    by_url: dict[str, dict] = {}
    by_title: dict[str, dict] = {}
    by_src: dict[str, dict] = {}
    deduped: list[dict] = []

    def _live(entry: dict) -> dict:
        """Follow ``_merged_into`` links from a tombstoned entry to the live
        entry that absorbed it (cycle-guarded)."""
        seen: set[int] = set()
        while entry.get("_tombstoned") and id(entry) not in seen:
            seen.add(id(entry))
            absorber = entry.get("_merged_into")
            if absorber is None:
                break
            entry = absorber
        return entry

    def _reindex(target: dict) -> None:
        """Refresh every dedup index for ``target`` after a merge. If a key
        (CVE / source_id / reference URL) already maps to a *different*
        previously-deduped entry, that other entry is transitively absorbed
        into ``target`` and tombstoned so we don't end up with two records
        for what is really one incident. A reference-URL key is a weak key:
        it does NOT bridge when the CVE sets are disjoint or the URL is an
        aggregate round-up page (``is_aggregate_url``, D117) unless
        ``_same_prior`` holds (see ``_claim``).

        Claims loop until ``target``'s key set stops changing: merge_into
        reassigns the key lists, so keys absorbed from a claimed entry
        mid-pass would otherwise never be re-pointed at ``target`` and
        would keep referencing the tombstoned entry."""

        def _claim(idx: dict, key: str, weak: bool = False) -> None:
            other = idx.get(key)
            if other is None:
                idx[key] = target
                return
            other = _live(other)
            if other is target or other.get("_tombstoned"):
                idx[key] = target
                return
            if (weak and (cve_disjoint(target, other) or is_aggregate_url(key))
                    and not _same_prior(target, other)):
                # Shared weak key (reference URL) between entries with
                # disjoint CVE sets (#36), OR the key is an aggregate
                # round-up URL (D117: is_aggregate_url, AGGREGATE_URL_PATTERNS)
                # that many distinct incidents cite -- different incidents.
                # Leave the key with its first owner instead of bridging
                # them, unless _same_prior (grandfathered published co-residents).
                return
            # Transitive merge: pull other's content into target and retire it.
            merge_into(target, other)
            other["_tombstoned"] = True
            other["_merged_into"] = target
            idx[key] = target

        while True:
            cves = list(target.get("cve_ids") or [])
            srcs = list(target.get("source_ids") or [])
            urls = [normalize_url(r.get("url", ""))
                    for r in target.get("references", []) or []]
            for c in cves:
                _claim(by_cve, c)
            for s in srcs:
                _claim(by_src, s)
            for u in urls:
                if u:
                    _claim(by_url, u, weak=True)
            unchanged = (
                list(target.get("cve_ids") or []) == cves
                and list(target.get("source_ids") or []) == srcs
                and [normalize_url(r.get("url", ""))
                     for r in target.get("references", []) or []] == urls
            )
            if unchanged:
                break

    for e in all_entries:
        # CVE-key dedupe (strongest signal)
        cve_keys = e.get("cve_ids") or []
        cve_hit = next((by_cve[c] for c in cve_keys if c in by_cve), None)
        if cve_hit:
            cve_hit = _live(cve_hit)
            merge_into(cve_hit, e)
            _reindex(cve_hit)
            continue
        # Source-ID dedupe (e.g. AIID-1234 referenced from both AIID scrape
        # and OECD AIM's aiid_ids cross-reference).
        src_keys = e.get("source_ids") or []
        src_hit = next((by_src[s] for s in src_keys if s in by_src), None)
        if src_hit:
            src_hit = _live(src_hit)
            merge_into(src_hit, e)
            _reindex(src_hit)
            continue
        # URL-key dedupe. A URL hit is refused when the CVE sets are
        # disjoint (#36) or the URL is an aggregate round-up page (D117:
        # is_aggregate_url) and the pair isn't grandfathered (_same_prior)
        # — keep scanning, another reference may point at the right entry.
        url_hit = None
        for r in e.get("references", []):
            u = normalize_url(r.get("url", ""))
            if u and u in by_url:
                candidate = _live(by_url[u])
                if ((not cve_disjoint(candidate, e) and not is_aggregate_url(u))
                        or _same_prior(candidate, e)):
                    url_hit = candidate
                    break
        if url_hit:
            merge_into(url_hit, e)
            _reindex(url_hit)
            continue
        # Title-key dedupe. _reindex never updates by_title, so resolve the
        # hit (and refresh the pointer) before the year check — the stale
        # pointer was the original trigger for the tombstone-merge bug.
        tk = title_key(e["title"])
        if tk in by_title:
            title_hit = _live(by_title[tk])
            by_title[tk] = title_hit
            if abs(title_hit["year"] - e["year"]) <= 1 and (
                    not cve_disjoint(title_hit, e) or _same_prior(title_hit, e)):
                merge_into(title_hit, e)
                _reindex(title_hit)
                continue

        # New entry
        deduped.append(e)
        _reindex(e)
        by_title.setdefault(tk, e)

    # Split out entries that got transitively absorbed during reindex.
    # _merged_into holds object references (cyclic) — strip before the
    # entries are serialized.
    surviving: list[dict] = []
    tombstones: list[dict] = []
    for e in deduped:
        e.pop("_merged_into", None)
        if e.pop("_tombstoned", False):
            tombstones.append(e)
        else:
            surviving.append(e)
    return surviving, tombstones


def _load_reference_attachments() -> tuple[list[dict], frozenset[str]]:
    """D161: every ``ingest/*.attach.json`` -> (attachments, fold-exempt URL keys).
    An attachment adds REFERENCES to an EXISTING row and changes nothing else on it.
    A malformed file aborts (never a silent drop to zero attachments)."""
    atts: list[dict] = []
    exempt: set[str] = set()
    for p in sorted(INGEST.glob("*.attach.json")) if INGEST.exists() else []:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (ValueError, OSError) as exc:
            raise IngestParseError(f"[FATAL] cannot parse {p}: {exc}; refusing to build. " + abort_sentence())
        if not isinstance(data, dict) or not isinstance(data.get("attachments"), list):
            raise IngestParseError(f"[FATAL] {p}: expected an object with an 'attachments' list. " + abort_sentence())
        for a in data["attachments"]:
            t = a.get("target") or {}
            refs = a.get("references")
            if not (t.get("inc_id") and t.get("source_ids") and isinstance(refs, list) and refs
                    and all(isinstance(r, dict) and str(r.get("url", "")).startswith("http") for r in refs)):
                raise IngestParseError(f"[FATAL] {p}: malformed attachment {str(a)[:120]}. " + abort_sentence())
            atts.append(a)
        exempt.update(u for u in data.get("fold_exempt_urls") or [] if isinstance(u, str) and u)
        print(f"[{p.name:40s}] {len(data['attachments']):4d} attachments, {len(data.get('fold_exempt_urls') or [])} fold-exempt URLs")
    return atts, frozenset(exempt)


def _apply_reference_attachments(surviving: list[dict], attachments: list[dict]) -> dict[int, tuple[str, str]]:
    """Append each attachment's references to the SURVIVING entry that holds one of the
    target's source_ids. Only ``references`` is touched (a URL already on the row, by
    ``normalize_url``, is skipped). Every attachment must land on exactly one entry or the
    build aborts: a dangling attachment means the row it was written for is gone or was
    re-clustered, and silently dropping it would be the accretion/loss this must not be.
    Returns {id(entry): (expected INC id, attachment 'from')} for the post-id check."""
    by_key: dict[str, list[dict]] = {}
    for e in surviving:
        for k in e.get("source_ids") or []:
            by_key.setdefault(k, []).append(e)
    expected: dict[int, tuple[str, str]] = {}
    for a in attachments:
        t = a["target"]
        hits = {id(e): e for k in t["source_ids"] for e in by_key.get(k, [])}
        if len(hits) != 1:
            raise SystemExit(
                f"[FATAL] reference attachment {a.get('from')} -> {t['inc_id']} resolves to "
                f"{len(hits)} surviving entries via source_ids {t['source_ids']}; expected exactly 1. "
                "The target row changed or was re-clustered: re-run the owning ingest. " + abort_sentence())
        e = next(iter(hits.values()))
        seen = {normalize_url(r.get("url", "")) for r in e.get("references") or []}
        for r in a["references"]:
            u = normalize_url(r["url"])
            if u and u not in seen:
                seen.add(u)
                e.setdefault("references", []).append(
                    {k: r[k] for k in ("title", "url", "type") if r.get(k)})
        expected[id(e)] = (t["inc_id"], a.get("from", "?"))
    return expected


def _check_attachment_ids(surviving: list[dict], expected: dict[int, tuple[str, str]]) -> None:
    """After INC ids are assigned: every attachment target must still be the INC id it
    was written for (ids are append-only, so a mismatch is a wrong-row attach)."""
    bad = [(w, exp, e.get("id")) for e in surviving
           for exp, w in [expected.get(id(e), (None, None))] if exp and e.get("id") != exp]
    if bad:
        raise SystemExit(
            f"[FATAL] {len(bad)} reference attachment(s) landed on a different INC id than recorded "
            f"(first: {bad[0]}). Refusing to build. " + abort_sentence())


class SplitAuthorizationError(SystemExit):
    """Raised by :func:`_check_split_authorization` to abort the build
    BEFORE any output file is written. Subclasses SystemExit so a plain
    ``make build`` run stops with a nonzero exit and the message below,
    without a Python traceback obscuring it."""


def _entries_sha256(entries: list[dict]) -> str:
    """Canonical (sort_keys, no whitespace) sha256 of an `entries` array,
    so the hash is stable regardless of formatting and detects ANY change
    to the approved content -- added, removed, or edited entries alike."""
    canonical = json.dumps(entries, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _verify_split_authorization_marker(data: dict, path: Path) -> bool:
    """WS4-T21 / D28: a guard that authorizes on file-presence alone is
    not a guard (see REQUIRED_SPLIT_AUTHORIZATION_DECISION's comment).
    Requires an `authorization` object naming EXACTLY the board decision
    that ruled on this list, plus a content hash proving the `entries`
    array is byte-for-byte what that decision approved. Fails closed
    (returns False, never raises) on every deviation:
      - no `authorization` key at all (an unmarked list),
      - `authorization.decision` missing or naming a different decision,
      - `authorization.entries_sha256` missing or not matching a fresh
        hash of this file's own `entries` array (entries edited, added,
        or removed after the marker was written),
      - that fresh hash not matching REQUIRED_SPLIT_AUTHORIZATION_ENTRIES_SHA256,
        the value pinned in CODE at the time D28 was ruled on (WS4-T21
        BOUNCE #1, advisory A1). The previous check alone left exactly
        one attack shape open: tamper the entries AND rewrite the
        marker's OWN declared `entries_sha256` to match the tampered
        entries -- indistinguishable, from the file alone, from a
        legitimate re-ruling. Pinning the expected value outside the
        file closes it: a tampered file now has to match something it
        cannot itself rewrite.
    Prints a specific reason to stderr in every failure case so a bad
    marker is diagnosable, not just silently empty."""
    auth = data.get("authorization")
    if not isinstance(auth, dict):
        print(
            f"[split-guard] {path.name} carries no `authorization` marker "
            "-- file presence alone does not authorize any split.",
        )
        return False
    decision = auth.get("decision")
    if decision != REQUIRED_SPLIT_AUTHORIZATION_DECISION:
        print(
            f"[split-guard] {path.name}'s authorization marker names "
            f"decision {decision!r}, not the required "
            f"{REQUIRED_SPLIT_AUTHORIZATION_DECISION!r} -- refusing to "
            "authorize any split.",
        )
        return False
    expected_hash = auth.get("entries_sha256")
    actual_hash = _entries_sha256(data.get("entries", []))
    if not expected_hash or expected_hash != actual_hash:
        print(
            f"[split-guard] {path.name}'s authorization marker's "
            f"entries_sha256 ({expected_hash!r}) does not match a fresh "
            f"hash of its own `entries` array ({actual_hash!r}) -- the "
            "approved entries and the entries on disk have diverged; "
            "refusing to authorize any split.",
        )
        return False
    if actual_hash != REQUIRED_SPLIT_AUTHORIZATION_ENTRIES_SHA256:
        print(
            f"[split-guard] {path.name}'s entries hash ({actual_hash!r}) "
            f"does not match the value pinned in code at D28's ruling "
            f"({REQUIRED_SPLIT_AUTHORIZATION_ENTRIES_SHA256!r}) -- even "
            "though the marker's own declared entries_sha256 matches its "
            "own entries, refusing to authorize any split. A legitimate "
            "re-ruling updates this constant with its own dated board "
            "decision; a self-consistent-but-unpinned file does not.",
        )
        return False
    return True


def _load_verified_split_authorization_data(path: Path) -> dict | None:
    """Parse `path` and verify its D28 marker (`_verify_split_authorization_marker`).
    Returns the parsed dict only if the file exists, parses, AND the
    marker verifies; returns None on every other outcome (fail closed).
    Both `_load_split_authorization` (the guard's input) and
    `_load_split_retirements` (the WS4-T21/D28 retirement-execution
    step's input) share this single verification path, so a marker
    failure blocks BOTH consumers identically -- there is no route to
    "guard passes but retirement executes anyway" or vice versa."""
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    if not _verify_split_authorization_marker(data, path):
        return None
    return data


def _load_split_authorization(path: Path) -> set[str]:
    """Read the WS4-T19 pre-authorization list's `from` ids, gated on the
    D28 authorization marker. Missing file, unparseable JSON, or a marker
    that fails verification all mean "nothing is authorized" (the safe
    default: a guard that treats a missing/corrupt/unmarked allowlist as
    authorizing everything is not a guard) -- returns an empty set, not
    an exception, so a build with zero detected splits (today's normal
    case, pre-WS4-T10-merge) never even looks at this file's presence."""
    data = _load_verified_split_authorization_data(path)
    if data is None:
        return set()
    return {
        e.get("from") for e in data.get("entries", []) if e.get("from")
    }


def _load_split_retirements(path: Path) -> set[str]:
    """`from` ids whose D28-authorized decision is "retire" -- WS4-T21:
    docs/specs/WS4-T10-unmerge-design-2026-09-15.md #7.2 requires that
    "no survivor keeps the old id" for these; see the retirement-
    execution step in `main()`. Same fail-closed verification as
    `_load_split_authorization` (returns empty set on any marker
    failure) -- a retirement never executes on an unverified list any
    more than a split is ever authorized on one."""
    data = _load_verified_split_authorization_data(path)
    if data is None:
        return set()
    return {
        e.get("from") for e in data.get("entries", [])
        if e.get("from") and e.get("decision") == "retire"
    }


# WS4-T12/T14 follow-on, board decision D42 (2026-10-03): D25(a) STAYS in
# force for OECD/AIID refresh merges. The 2026-10-03 diagnosis
# (docs/audits/refresh-tripwire-2026-10-03.md section 5) found a refresh
# would write 7 new `merged` deprecations and retitle 4 published stable
# IDs through ONE mechanism that WS4-T10's URL fix does not cover: an OECD
# row's AIID cross-reference acting as a dedup key across already-published
# entries. Deprecations are append-only (invariant 9), so a wrong merge is
# permanent; the user reviews each one first. This guard is the build-time,
# fail-closed form of that rule: it aborts BEFORE any output write when a
# build would (a) retire a previously-published ID into another through a
# `merged`/`transitive-merge` record that touches an OECD-AIM-*/AIID-*
# source id, or (b) retitle a published ID by absorbing OECD-AIM-*/AIID-*
# source ids it did not hold before, unless the user-approved list below
# names that exact change. Merges among rows that were never published
# (new IDs) produce no deprecation and are not gated.
REFRESH_MERGE_APPROVAL_PATH = ROOT / "docs" / "audits" / "D42-approved-refresh-merges.json"
_REFRESH_GATED_PREFIXES = ("OECD-AIM-", "AIID-")


# D121 (user ruling 2026-10-13), widened by D126, made job-aware by D127 and
# write-aware by D128: fail-closed stays, as a LOUD abort. Every stop of this
# script says so, in wording that is TRUE for the job running it AND for how far
# the build got. The wording is chosen by (job mode x whether any output file was
# written before the stop):
#   * nothing written, weekly refresh (auto-refresh.yml sets GENAI_REFRESH_RUN=1
#     on its merge step ONLY): REFRESH_DID_NOT_SHIP;
#   * nothing written, any other job (PR CI, cve-enrich, atlas-refresh, local
#     `make build`): NON_REFRESH_REFUSED ("nothing was written");
#   * something written, refresh: the whole refresh did not ship and NOTHING WAS
#     PUBLISHED (the PR step never runs), but it lists the files already
#     written and the `git checkout --` restore hint -- it does NOT say nothing
#     was written;
#   * something written, other job: "partially written", the files, the hint.
# Every output file is written through _write_output(), which records the path in
# _WRITTEN BEFORE the write is attempted (a failed write can leave a truncated
# file). abort_sentence() reads _WRITTEN and the env at raise time. Two layers
# carry it: (1) every explicit abort appends abort_sentence() itself; (2)
# _run_main(), the `__main__` wrapper, is the catch-all: an unexpected exception
# (traceback kept visible) or a SystemExit with a str / non-zero code that lacks
# the sentence exits non-zero with it.
# Guarantees, and where each is checked (counts are NOT kept here -- they go stale):
#   - every explicit abort carries abort_sentence(): tests/test_d121_loud_abort.py
#     ::test_every_abort_in_the_file_carries_the_sentence (AST scan);
#   - every explicit abort reachable from main() is ordered before main()'s first
#     output write: tests/test_d127_job_aware_abort.py (a hard rule today, so the
#     "nothing was written" wording is what an explicit refusal normally says);
#   - an UNEXPECTED stop after a write (OSError, KeyboardInterrupt, a KeyError in
#     _slim_entry) is covered by the tracking, not by ordering: main() performs
#     no raw write, only _write_output, and that records before it writes.
REFRESH_RUN_ENV = "GENAI_REFRESH_RUN"
REFRESH_DID_NOT_SHIP = (
    "THE WHOLE REFRESH DID NOT SHIP: this build was refused, so nothing from this run was written "
    "or published -- not AIAAIC, not CISA KEV, not the CVE rejection sweep or its retractions, and not "
    "the AIID snapshot. The cause is the refusal listed here."
)
NON_REFRESH_REFUSED = "Build refused; nothing was written. The cause is the refusal listed here."
_WRITTEN: list[str] = []  # output paths written (or begun) in this process, in order


def _rel(path: Path) -> str:
    try:
        return Path(path).resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return str(path)


def _write_output(path: Path, text: str) -> None:
    """The ONLY way main() writes an output file: record, then write."""
    if _rel(path) not in _WRITTEN:
        _WRITTEN.append(_rel(path))
    Path(path).write_text(text, encoding="utf-8", newline="\n")


def _nothing_written() -> str:
    """The legacy suffix, only while it is true (D128)."""
    return "" if _WRITTEN else " Nothing was written."


def abort_sentence() -> str:
    """The job-aware, write-aware abort sentence, evaluated at raise time."""
    refresh = os.environ.get(REFRESH_RUN_ENV) == "1"
    if not _WRITTEN:
        return REFRESH_DID_NOT_SHIP if refresh else NON_REFRESH_REFUSED
    files = ", ".join(_WRITTEN)
    hint = f"Restore the working tree with: git checkout -- {' '.join(_WRITTEN)}."
    if refresh:
        return (
            "THE WHOLE REFRESH DID NOT SHIP: this build stopped after writing some outputs, so nothing "
            "from this run was published -- the PR step never runs: not AIAAIC, not CISA KEV, not the CVE "
            "rejection sweep or its retractions, and not the AIID snapshot. Files already written in the "
            f"working tree: {files}. {hint} The cause is the stop listed here."
        )
    return (
        f"Build stopped partway; outputs were PARTIALLY written: {files}. {hint} "
        "The cause is the stop listed here."
    )


class RefreshMergeApprovalError(SystemExit):
    """Raised (as a SystemExit, like SplitAuthorizationError) when a build
    would write an OECD/AIID-driven merge or retitle the user has not
    approved."""


# D114/(e): the entries hash of the COMMITTED per-item approval file, pinned in
# code exactly as REQUIRED_SPLIT_AUTHORIZATION_ENTRIES_SHA256 pins D28's. None =
# "no per-item approvals have been recorded": the default approval path then must
# be absent or empty, and a file there with entries is refused even when it is
# signed and its own hash matches (a tamper-plus-recompute cannot pass). The
# commit that records a per-item ruling sets this to the file's hash in the same
# change. D115's per-item rulings are NOT recorded here: they live in a separate,
# unread dated record file under docs/audits (named in PROGRESS.md) and
# stay inert until suppression exists.
REQUIRED_REFRESH_APPROVAL_ENTRIES_SHA256: str | None = None


def _refresh_merge_entries_sha256(entries: list) -> str:
    return hashlib.sha256(
        json.dumps(entries, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _load_refresh_merge_approvals(path: Path) -> set[tuple]:
    """Return the approved changes as a set of ("merge", from, into) /
    ("retitle", id) tuples. A missing file approves NOTHING (that is the
    state until the user rules). A present file approves nothing unless it
    carries an `authorization` marker naming a decision id and an
    `entries_sha256` that matches its own entries (tamper-evident; a
    deliberate tamper-plus-recompute is the one shape this cannot see,
    exactly as WS4-T21 documented for the D28 list, and is closed the same
    way: pin the hash in code in the commit that records the ruling)."""
    if not path.exists():
        return set()
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        raise RefreshMergeApprovalError(
            f"[FATAL] {path} exists but is unreadable ({exc}); refusing to build. " + abort_sentence()
        )
    entries = doc.get("entries") if isinstance(doc, dict) else None
    auth = doc.get("authorization") if isinstance(doc, dict) else None
    if not entries:
        return set()
    if not (isinstance(auth, dict) and str(auth.get("decision") or "").strip()
            and auth.get("ruled_by") == "user"):
        raise RefreshMergeApprovalError(
            f"[FATAL] {path} lists {len(entries)} approved change(s) but has no "
            "`authorization` marker with a decision id and ruled_by == 'user'. "
            "File presence authorizes nothing. " + abort_sentence()
        )
    if auth.get("entries_sha256") != _refresh_merge_entries_sha256(entries):
        raise RefreshMergeApprovalError(
            f"[FATAL] {path}: authorization.entries_sha256 does not match its "
            "entries -- the list was edited after it was ruled on. " + abort_sentence()
        )
    if Path(path).resolve() == REFRESH_MERGE_APPROVAL_PATH.resolve() and (
        REQUIRED_REFRESH_APPROVAL_ENTRIES_SHA256 is None
        or auth.get("entries_sha256") != REQUIRED_REFRESH_APPROVAL_ENTRIES_SHA256
    ):
        raise RefreshMergeApprovalError(
            f"[FATAL] {path}: the entries hash is not the one pinned in code "
            "(REQUIRED_REFRESH_APPROVAL_ENTRIES_SHA256). A ruling is recorded by "
            "pinning its hash in the same commit; recomputing the file's own "
            "hash after an edit is exactly what the pin exists to refuse. " + abort_sentence()
        )
    # D126: a signed-but-malformed entry is a refusal, never a raw KeyError /
    # TypeError. Unknown `kind`s are still ignored (unchanged behaviour).
    def _malformed(why: str) -> RefreshMergeApprovalError:
        return RefreshMergeApprovalError(
            f"[FATAL] {path}: a signed approval entry is malformed ({why}); refusing to build. "
            + abort_sentence()
        )

    if not isinstance(entries, list):
        raise _malformed(f"`entries` is {type(entries).__name__}, not a list")
    _fields = {"merge": ("from", "into"), "retitle": ("id",), "add": ("source_id",), "content": ("id",)}
    out: set[tuple] = set()
    for n, e in enumerate(entries):
        if not isinstance(e, dict):
            raise _malformed(f"entry {n} is {type(e).__name__}, not an object")
        kind = e.get("kind")
        if not isinstance(kind, str) or kind not in _fields:
            continue
        vals = []
        for k in _fields[kind]:
            v = e.get(k)
            if not isinstance(v, str) or not v:
                raise _malformed(f"entry {n} (kind {kind!r}) has missing or non-string `{k}`")
            vals.append(v)
        out.add((kind, *vals))
    return out


def _is_gated_source(s: str) -> bool:
    return str(s).startswith(_REFRESH_GATED_PREFIXES)


# D71/A3: the gate's baseline is what is PUBLISHED (the committed
# data/incidents.json at git HEAD), not whatever the working tree holds. The
# working-tree file can be dirty, hand-edited or already overwritten by an
# earlier step, and `_load_prev_incidents()` (used elsewhere) quietly returns []
# when it is missing or unparseable, which would make every check below pass
# vacuously. Fail CLOSED instead. "Genuinely first-ever build" = a git repo in
# which data/incidents.json has no history at all, or (no git metadata, e.g. a
# source archive) an explicit MERGE_ALLOW_FIRST_BUILD=1, the same opt-in shape as
# MERGE_ALLOW_MISSING_LEGACY.
class RefreshBaselineError(RefreshMergeApprovalError):
    """The published baseline could not be read; the gate cannot run."""


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, capture_output=True)


def _load_gate_baseline(root: Path | None = None) -> tuple[list[dict], bool]:
    """Return ``(published_incidents, first_build)``; raise RefreshBaselineError
    when the baseline is missing or unparseable and this is not a first build."""
    root = root or ROOT
    rel = "data/incidents.json"

    def parse(raw: bytes, where: str) -> list[dict]:
        try:
            doc = json.loads(raw.decode("utf-8"))
            inc = doc["incidents"]
            assert isinstance(inc, list) and inc
        except Exception as exc:  # noqa: BLE001 - any failure is the same fail-closed outcome
            raise RefreshBaselineError(
                f"[FATAL] D42/D25(a)+D71: the published baseline ({where}) is missing, empty or "
                f"unparseable ({type(exc).__name__}); the refresh gate cannot run. " + abort_sentence() + _nothing_written()
            )
        return inc

    if (root / ".git").exists():
        shown = _git(root, "show", f"HEAD:{rel}")
        if shown.returncode == 0:
            return parse(shown.stdout, f"git HEAD:{rel}"), False
        # A shallow clone has truncated history, so "no history" proves nothing:
        # a file deleted at a depth-1 HEAD would read as a first build.
        shallow = _git(root, "rev-parse", "--is-shallow-repository")
        if shallow.returncode != 0 or shallow.stdout.strip() != b"false":
            raise RefreshBaselineError(
                f"[FATAL] D42/D25(a)+D71: git cannot show HEAD:{rel} in a shallow (or unreadable) "
                "repository, so a first build cannot be told from a deleted file; the refresh gate "
                "cannot run. " + abort_sentence() + _nothing_written()
            )
        hist = _git(root, "log", "--oneline", "-1", "--all", "--", rel)
        if hist.returncode == 0 and not hist.stdout.strip():
            return [], True  # git repo, file never committed: first-ever build
        raise RefreshBaselineError(
            f"[FATAL] D42/D25(a)+D71: git cannot show HEAD:{rel} although it has history "
            f"(rc={shown.returncode}); the refresh gate cannot run. " + abort_sentence() + _nothing_written()
        )
    path = root / rel
    if path.exists():
        return parse(path.read_bytes(), str(path)), False
    if os.environ.get("MERGE_ALLOW_FIRST_BUILD") == "1":
        return [], True
    raise RefreshBaselineError(
        f"[FATAL] D42/D25(a)+D71: {path} is missing and there is no git history to say whether this "
        "is a first build. Set MERGE_ALLOW_FIRST_BUILD=1 only for a genuine first-ever build. " + abort_sentence() + _nothing_written()
    )


# D114 (2026-10-13): the AIID side of the stage-1 freeze is LIFTED; the OECD
# side stays held. Two disjoint sets:
#   _AIID_LIFTED_FILES    the sanctioned AIID snapshot and its provenance sidecar.
#                         The weekly refresh no longer restores them to HEAD; the
#                         gate's AIID standing class (below) covers what they drive.
#   _PAIR_INPUT_FILES     everything still HELD. Name kept (hold_pair_inputs.py and
#                         the stage-1 tests import it); it now means "the held
#                         pair", i.e. OECD + AIRI + the two AIID-derived side files
#                         that nothing in the weekly refresh regenerates.
# When none of the held files differs from the committed version, no OECD input
# can have driven a change (D71/A2).
_AIID_LIFTED_FILES = ("aiid_full.json", "aiid_full.provenance.json")
_PAIR_INPUT_FILES = (
    "aiid_incidents.json", "aiid_oecd_relationships.json",
    "oecd_aim_full_incidents.json",
    # AIRI Navigator rows are keyed by AIID-<n> ids (1,457 of them, all on
    # published rows). Reading of D71, recorded on the board: AIID-keyed AIRI
    # rows count as the frozen pair (E23 treats them as uncleared; AIRI is
    # frozen under D57 as well).
    "airi_navigator_incidents.json",
)


# D214 (user ruling 2026-12-23, RU-06): ONE label-only change to the frozen OECD
# file, made by scripts/relabel_oecd_rce.py (audit R37). It is not an OECD lift: no
# row, id, title, date or reference may move, so it cannot drive the merges that the
# D114 suppression precondition guards against. Valid only for these exact bytes on
# both sides, so it expires by itself once committed.
#
# Plan U9 (user approval 2026-12-25): the same, for the frozen AIRI file, by
# scripts/rescale_airi_severity.py. Only the severity label and AIRI's score may differ.
APPROVED_HELD_LABEL_CHANGES = (
    {
        "file": "oecd_aim_full_incidents.json",
        "base_sha256": "835600e07ee38b659f263993fa0e5b47962148512353a928368938c7ae8fc715",
        "result_sha256": "cd37381aa22d33624ea42f31a1de2b3b95b63e94550a8e67bc904ac66e358f54",
        "fields": {"attack_vector", "severity", "owasp_llm", "owasp_asi", "description"},
    },
    {
        "file": "airi_navigator_incidents.json",
        "base_sha256": "0fe3cffe71c217ed54a63f30100227b24653f132be128bdffe9e5e3785176f1e",
        "result_sha256": "af226a17161429f139a104e2c82ddb05e14fc419442cba4eb6b93689e26b0ea0",
        "fields": {"severity", "airi_severity"},
    },
)


def _is_approved_label_change(name: str, committed: bytes, working: bytes) -> bool:
    """True only for an approved change: pinned bytes AND nothing but its label fields differ."""
    key = (name, hashlib.sha256(committed).hexdigest(), hashlib.sha256(working).hexdigest())
    ok = next((c for c in APPROVED_HELD_LABEL_CHANGES if key == (c["file"], c["base_sha256"], c["result_sha256"])), None)
    if ok is None:
        return False
    a, b = json.loads(committed), json.loads(working)

    def fixed(rows: list[dict]) -> list[dict]:
        return [{k: v for k, v in r.items() if k not in ok["fields"]} for r in rows]

    return fixed(a) == fixed(b)


def _pair_inputs_changed(root: Path | None = None) -> bool:
    """True if any OECD/AIID ingest file differs from its git HEAD version, or
    if that cannot be determined (no git, unreadable): conservative = True."""
    root = root or ROOT
    if not (root / ".git").exists():
        return True
    for name in _PAIR_INPUT_FILES:
        rel = f"ingest/{name}"
        shown = _git(root, "show", f"HEAD:{rel}")
        path = root / rel
        if shown.returncode != 0:
            if path.exists():
                return True  # new file, or HEAD unreadable
            continue
        if not path.exists():
            return True
        working = path.read_bytes()
        if working != shown.stdout and not _is_approved_label_change(name, shown.stdout, working):
            return True
    return False


# Counters for the D114 standing AIID class, reset on every gate call and printed
# by _run_refresh_gate so the class is visible in the build log, never silent.
_LAST_AIID_CLASS_USE: dict = {"add": 0, "title_edit": 0}


def _gate_snapshot(e: dict) -> dict:
    snap = _content_snapshot(e)
    snap["description_provenance"] = e.get("description_provenance")
    snap["description_source"] = e.get("description_source")
    return snap


def _check_refresh_merge_authorization(
    prev_incidents: list[dict],
    deduped: list[dict],
    fresh_deprecations: list[dict],
    approval_path: Path | None = None,
    curation: dict | None = None,
    pair_inputs_changed: bool = True,
    first_build: bool = False,
    aiid_class: bool = False,
    aiid_titles: dict | None = None,
) -> None:
    """D42 guard + D67/D71 holds: nothing driven by the frozen OECD/AIID pair
    reaches a build until the user rules. Held (each needs a signed approval):
      merge     a published ID retired into another through an OECD-AIM-/AIID- id
      retitle   a published ID retitled after absorbing such ids
      title edit / content change   a published OECD/AIID row whose title (D67) or
                any other content field (D71/A2) differs, while an OECD/AIID
                ingest input differs from its committed version
      add       an OECD-AIM- or AIID- source id no published entry carried (D67/D71),
                whether it becomes a new row or is absorbed into a published one

    D114 standing AIID class (``aiid_class=True``; only ever passed while every
    held pair input is byte-identical to HEAD): two of the holds above are
    waived for changes that cannot alter identity and are AIID-authored:
      add         a new row whose every OECD/AIID source id is AIID-prefixed
      title edit  a published row's title becomes exactly the snapshot title of
                  one of its own AIID source ids (``aiid_titles``), no id absorbed
    Merges, retitles that absorb ids, and AIID ids absorbed into a published
    row stay per-item. Each waiver is counted in ``_LAST_AIID_CLASS_USE``.
    Call after id assignment and BEFORE any output write."""
    _LAST_AIID_CLASS_USE.update(add=0, title_edit=0)
    if first_build:
        return
    aiid_titles = aiid_titles or {}
    approval_path = approval_path or REFRESH_MERGE_APPROVAL_PATH
    approved = _load_refresh_merge_approvals(approval_path)
    prev_by_id = {p["id"]: p for p in prev_incidents if p.get("id")}
    cur_by_id = {e["id"]: e for e in deduped if e.get("id")}
    problems: list[str] = []

    for d in fresh_deprecations:
        if d.get("reason") not in ("merged", "transitive-merge"):
            continue
        frm, into = d.get("from"), d.get("into")
        prev_from = prev_by_id.get(frm)
        if prev_from is None:
            continue  # never published: nothing a citation could break
        touched = set(d.get("retired_source_ids") or []) | set(
            (cur_by_id.get(into) or {}).get("source_ids") or []
        )
        if not any(_is_gated_source(s) for s in touched):
            continue
        if ("merge", frm, into) not in approved:
            problems.append(
                f"merge {frm} -> {into} ({prev_from.get('title', '')[:70]!r}); "
                f"retired source_ids {d.get('retired_source_ids')}"
            )

    curation = curation or {}
    for iid, cur in cur_by_id.items():
        prev = prev_by_id.get(iid)
        if prev is None:
            continue
        sids_cur = set(cur.get("source_ids") or [])
        gated_row = any(_is_gated_source(s) for s in sids_cur | set(prev.get("source_ids") or []))
        title_changed = prev.get("title") != cur.get("title")
        if title_changed and ("retitle", iid) not in approved:
            gained = sids_cur - set(prev.get("source_ids") or [])
            # D67(b)/A1: exempt only when an override keyed to one of THIS
            # row's own source_ids sets exactly this title.
            curated = any(
                isinstance(curation.get(s), dict) and curation[s].get("title") == cur.get("title")
                for s in sids_cur
            )
            if any(_is_gated_source(s) for s in gained):
                problems.append(
                    f"retitle {iid}: {prev.get('title', '')[:60]!r} -> "
                    f"{cur.get('title', '')[:60]!r} after absorbing "
                    f"{sorted(s for s in gained if _is_gated_source(s))[:4]}"
                )
            elif gated_row and not curated:
                if aiid_class and any(
                    str(s).startswith("AIID-") and aiid_titles.get(s) == cur.get("title")
                    for s in sids_cur
                ):
                    _LAST_AIID_CLASS_USE["title_edit"] += 1
                else:
                    problems.append(
                        f"title edit {iid} (D67): {prev.get('title', '')[:60]!r} -> "
                        f"{cur.get('title', '')[:60]!r}; no source id absorbed"
                    )
        # D71/A2: any other content change on a published OECD/AIID row, when an
        # OECD/AIID ingest input differs from its committed version.
        if gated_row and pair_inputs_changed and ("content", iid) not in approved:
            a, b = _gate_snapshot(prev), _gate_snapshot(cur)
            fields = sorted(k for k in set(a) | set(b) if k != "title" and a.get(k) != b.get(k))
            if fields:
                problems.append(
                    f"content change {iid} (D71): {len(fields)} field(s) {fields[:8]}"
                    f"{'...' if len(fields) > 8 else ''} on {cur.get('title', '')[:50]!r}"
                )

    # D67/D71: hold OECD and AIID source-row ADDITIONS. The unit is the source
    # row, not the entry ID: any OECD-AIM-/AIID- source id in this build that no
    # published entry carried. Covers a new ID, a mixed new row, and a new source
    # row absorbed into a published ID.
    prev_sids = {s for p in prev_by_id.values() for s in (p.get("source_ids") or [])}
    for iid, cur in cur_by_id.items():
        new_src = sorted(
            s for s in (cur.get("source_ids") or [])
            if _is_gated_source(s) and s not in prev_sids and ("add", s) not in approved
        )
        if new_src and aiid_class and iid not in prev_by_id and all(
            str(x).startswith("AIID-") for x in cur.get("source_ids") or [] if _is_gated_source(x)
        ):
            _LAST_AIID_CLASS_USE["add"] += len(new_src)
            continue
        if new_src:
            kind = "new row" if iid not in prev_by_id else "absorbed into published row"
            problems.append(
                f"add OECD/AIID source(s) {new_src[:3]}{'...' if len(new_src) > 3 else ''} ({kind}) "
                f"as {iid}: {cur.get('title', '')[:60]!r}"
            )

    if problems:
        nl = chr(10) + "  - "
        raise RefreshMergeApprovalError(
            "[FATAL] D42/D25(a)+D67+D71: this build would write OECD/AIID-driven change(s) "
            "(merges/retitles/title edits/content changes of published IDs, or added OECD/AIID rows) "
            "that the user has not approved "
            f"({len(problems)}):{nl}" + nl.join(problems[:25])
            + (f"{nl}..." if len(problems) > 25 else "")
            + chr(10) + abort_sentence() + _nothing_written() + " This freeze is deliberate (D58/D67/D71, stage 1): a weekly "
            "refresh that reaches this gate fails closed until the user rules. Review the evidence list, then record the "
            f"user's ruling in {approval_path.relative_to(ROOT) if approval_path.is_relative_to(ROOT) else approval_path} "
            "(see docs/audits/D42-refresh-merge-review-2026-10-03.md)."
        )


# D114 BINDING PRECONDITION (user ruling 2026-10-13): suppression (A3) must be
# built and gated before ANY later OECD lift. Without it the forward path gives
# 29 permanent merges instead of 7 (docs/audits/stage2-ruling-package-2026-10-13.md,
# A2 "Forward risk"). Enforced here, in the gate every build passes through:
# if ANY held pair input (OECD, AIRI, the AIID side files) differs from HEAD, the
# build refuses unless the marker below exists AND its canonical-JSON sha256 equals
# the value pinned in code. The pin is None today, so no file can satisfy it; the
# commit that lands and gates suppression must change this constant and add the
# marker together, which a diff reviewer cannot miss. File presence authorizes
# nothing, the same shape as the D28 and D42 files.
SUPPRESSION_GATE_MARKER_PATH = ROOT / "docs" / "audits" / "D114-suppression-gated.json"
REQUIRED_SUPPRESSION_MARKER_SHA256: str | None = None


class OecdLiftPreconditionError(RefreshMergeApprovalError):
    """A held (OECD-side) input differs from HEAD and no gated suppression exists."""


def _check_oecd_lift_precondition(
    held_inputs_changed: bool,
    marker_path: Path | None = None,
    required_sha256: str | None = None,
) -> None:
    if not held_inputs_changed:
        return
    marker_path = marker_path or SUPPRESSION_GATE_MARKER_PATH
    required = required_sha256 if required_sha256 is not None else REQUIRED_SUPPRESSION_MARKER_SHA256
    why = None
    if required is None:
        why = "no suppression mechanism is registered in code (REQUIRED_SUPPRESSION_MARKER_SHA256 is None)"
    elif not marker_path.exists():
        why = f"the marker {marker_path} does not exist"
    else:
        try:
            doc = json.loads(marker_path.read_text(encoding="utf-8"))
        except (ValueError, OSError) as exc:
            why = f"the marker is unreadable ({exc})"
        else:
            auth = doc.get("authorization") if isinstance(doc, dict) else None
            got = hashlib.sha256(
                json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest()
            if not (isinstance(auth, dict) and auth.get("ruled_by") == "user"
                    and auth.get("decision") == "D114"):
                why = "the marker has no authorization with decision D114 and ruled_by == 'user'"
            elif got != required:
                why = "the marker's hash is not the one pinned in code"
    if why:
        raise OecdLiftPreconditionError(
            "[FATAL] D114 binding precondition: a held OECD-side input differs from HEAD, "
            "but suppression (A3) has not been built and gated: " + why + ". Lifting OECD "
            "without suppression turns the 12 AIID hub rows into permanent merges (29 "
            "instead of 7). " + abort_sentence() + _nothing_written() + " The OECD inputs stay held until a gated "
            "suppression mechanism lands (see docs/audits/stage2-ruling-package-2026-10-13.md "
            "section 2(a), A2 Forward risk, and PROGRESS.md D114)."
        )


def _aiid_snapshot_titles(root: Path | None = None) -> dict[str, str]:
    path = (root or ROOT) / "ingest" / "aiid_full.json"
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return {}
    return {r["source_id"]: r.get("title") for r in rows
            if isinstance(r, dict) and str(r.get("source_id", "")).startswith("AIID-")}


def _run_refresh_gate(deduped: list[dict], fresh: list[dict], curation: dict) -> None:
    """main()'s single entry point to the gate (stubbed by fixture-based tests).

    D114: the AIID snapshot is lifted, OECD is held. The standing AIID class
    (see _check_refresh_merge_authorization) is valid ONLY while every held input
    is byte-identical to HEAD; when one differs the D114 precondition runs first
    and, if it passes, the class is OFF and every AIID/OECD change is per-item."""
    prev, first_build = _load_gate_baseline()
    held_changed = _pair_inputs_changed()
    _check_oecd_lift_precondition(held_changed)
    _check_refresh_merge_authorization(
        prev, deduped, fresh, curation=curation,
        pair_inputs_changed=held_changed, first_build=first_build,
        aiid_class=not held_changed, aiid_titles=_aiid_snapshot_titles(),
    )
    if not first_build and not held_changed:
        print(f"[gate] D114 standing AIID class: {_LAST_AIID_CLASS_USE['add']} AIID source row(s) added as "
              f"new rows, {_LAST_AIID_CLASS_USE['title_edit']} AIID title edit(s); merges and absorbing "
              "retitles remain per-item; OECD inputs held at HEAD")


def _check_split_authorization(
    prev_id_by_key: dict[str, str],
    deduped: list[dict],
    authorized_path: Path = SPLIT_AUTHORIZATION_PATH,
) -> None:
    """WS4-T19 build-time pre-authorization guard.

    Aborts LOUDLY, before any output file is written (call this before
    step 8's `id_deprecations.json` write and step 9's `incidents.json`
    write), if this build's own dedupe logic would cause a previously
    single PUBLISHED id's member keys (the union of `source_ids` +
    `cve_ids` it held in the last committed build) to newly resolve onto
    MORE THAN ONE row of `deduped` -- i.e. would silently produce a
    `split`/`resplit`-shaped change -- unless that id is present in the
    authorized list at `authorized_path` (the `from` field of a
    docs/-committed, human-reviewed, PROPOSED list; see
    docs/audits/WS4-T19-split-evidence-2026-09-18.md and D25(b): the user
    rules on the list, not this function).

    This is the mechanical form of D25(a) condition (2) and the
    "deliberate guard" named in board entry `8d1b241f` / WS4-T15 spec §7(b)
    -- until now the project had three ACCIDENTAL barriers (a mis-keyed
    curation override that made `validate.py` fail closed, CI running
    `make build` before `validate.py`, and nothing else) and no
    DELIBERATE one. Name the input that makes this fail: any build whose
    dedupe output would split a previously-single published id's own
    historical member keys across >1 new row, where that id is NOT on the
    authorized list -- including the empty-list case (nothing is
    authorized) and the case where exactly one of several detected splits
    is missing from an otherwise-complete list (this function reports
    every unauthorized id, not just the first, so a partially-correct list
    cannot hide behind an early return).
    """
    new_key_to_id: dict[str, str] = {}
    for e in deduped:
        eid = e.get("id")
        if not eid:
            continue
        for k in list(e.get("source_ids") or []) + list(e.get("cve_ids") or []):
            new_key_to_id[k] = eid

    split_map: dict[str, set[str]] = {}
    for key, old_id in prev_id_by_key.items():
        new_id = new_key_to_id.get(key)
        if new_id is None:
            continue
        split_map.setdefault(old_id, set()).add(new_id)
    detected_splits = {
        old_id: ids for old_id, ids in split_map.items() if len(ids) > 1
    }
    if not detected_splits:
        return

    authorized = _load_split_authorization(authorized_path)
    unauthorized = {
        old_id: ids for old_id, ids in detected_splits.items()
        if old_id not in authorized
    }
    if not unauthorized:
        print(
            f"[split-guard] {len(detected_splits)} previously-single "
            f"published id(s) resolve to >1 row this build; all are on "
            f"the authorized list ({authorized_path.name}) -- proceeding."
        )
        return

    lines = [
        "[split-guard] ABORT: this build would silently split "
        f"{len(unauthorized)} previously-single PUBLISHED id(s) into "
        "more than one row, and no authorization for them was found at "
        f"{authorized_path}.",
        "No output file was written.",
        "",
        "Unauthorized split(s) detected (old id -> new row ids):",
    ]
    for old_id in sorted(unauthorized):
        new_ids = sorted(unauthorized[old_id])
        shown = new_ids[:8]
        suffix = f" ... (+{len(new_ids) - 8} more)" if len(new_ids) > 8 else ""
        lines.append(f"  - {old_id} -> {shown}{suffix}  ({len(new_ids)} rows)")
    lines.append("")
    lines.append(
        "This is the WS4-T19 pre-authorization guard (D25(b): the user "
        "rules on which splits are authorized for a one-time transition; "
        "the build never decides this for itself). Authorizing a split "
        "requires BOTH an entry ({\"from\": \"<old-id>\", \"reason\": "
        "\"<...>\"} in " + str(authorized_path) + ") AND a valid "
        f"`authorization` marker naming decision "
        f"{REQUIRED_SPLIT_AUTHORIZATION_DECISION!r} whose entries_sha256 "
        "matches the file's own entries -- file presence alone does not "
        "authorize anything (see _verify_split_authorization_marker). "
        "See docs/audits/WS4-T19-split-evidence-2026-09-18.md and D28 "
        "in PROGRESS.md."
    )
    raise SplitAuthorizationError("\n".join([*lines, "", abort_sentence()]))


def resolve_live_targets(
    node, into_map: dict, live_ids: set[str], _seen: set | None = None,
) -> set[str]:
    """Every LIVE id `node` (a `from` or an `into` value) transitively
    resolves to, walking `into_map` and fanning out through list-valued
    `into` hops (WS4-T15 `split`/`resplit` records, WS4-T21 step 8a's own
    `resplit` corrections). Cycle-safe: a node revisited on the current
    path contributes nothing further. Returns an empty set if `node`
    dangles or terminates in a removal (`into: null`) without ever
    reaching a live id.

    WS4-T21 BOUNCE #3: this is the ONE canonical implementation of the
    `from`/`into` chain walk, used by BOTH `scripts/validate.py` (which
    imports it as `_resolve_live_targets`, e.g. `check_deprecation_coverage`
    and `_resolves_to_live`) and step 8a below (the resplit-redirect
    correction). Before this, the two files carried two SEPARATE, hand-kept-
    in-sync copies of the same algorithm -- exactly the "two implementations
    that currently agree, with nothing testing for divergence" shape the
    WS4-T15 gate warned about for `_latest_by_from`, and precisely how the
    `TypeError: unhashable type: 'list'` this algorithm already fixed once
    (see the WS4-T15 spec) needed fixing in two places, not one.

    Why the canonical copy lives HERE and not in validate.py: import
    direction is fixed, not a style choice -- `validate.py` already does
    `from merge_and_dedupe import is_out_of_scope_malware` (line ~26), so
    `merge_and_dedupe.py` importing FROM `validate.py` would be circular.
    The invariant both call sites must jointly preserve: **identical chain
    resolution for identical `(node, into_map, live_ids)` inputs** --
    validate.py's every-build integrity/coverage check and this build's
    own resplit-redirect correction must never disagree about what a
    deprecation chain currently resolves to. Regression-tested directly:
    tests/test_shared_resolve_live_targets.py builds a real multi-hop,
    list-fan-out chain and asserts `merge_and_dedupe.resolve_live_targets`
    and `validate._resolve_live_targets` (the SAME object post-share, but
    asserted independently so a future de-share is still caught) agree."""
    seen = set(_seen or ())
    if isinstance(node, list):
        out: set[str] = set()
        for t in node:
            out |= resolve_live_targets(t, into_map, live_ids, seen)
        return out
    if node in live_ids:
        return {node}
    if node in seen or node not in into_map:
        return set()
    return resolve_live_targets(into_map[node], into_map, live_ids, seen | {node})


def main():
    _WRITTEN.clear()  # D128: a run starts with nothing written (in-process callers reuse the module)
    # W1-4.1: refuse a well-formed SHORT merge input vs its previous committed
    # version (baseline: $GENAI_OVERRIDE_BASELINE, else HEAD) before anything is
    # read or written. See scripts/input_guard.py for the per-context baselines.
    # The baseline is the D140/D141 one, resolved (and failed closed) by the same code.
    input_guard.enforce(_override_root(), _resolve_override_baseline(), use_env=False,
                        suffix=abort_sentence())
    # 0) Load the previous output: timestamps, the id-by-key map (so stable
    #    INC-* IDs survive a rebuild), and the monotonic ID counter.
    prev_ts, prev_id_by_key, next_id = _load_prev_state()

    all_entries: list[dict] = []

    # 1) Legacy consolidated first (highest priority — already curated)
    legacy_path = DATA / "legacy_consolidated.json"
    if not legacy_path.exists() and os.environ.get("MERGE_ALLOW_MISSING_LEGACY") != "1":
        # WS4-T10 build guard. This used to silently proceed without the
        # legacy corpus, which is exactly how the E21 tripwire audit's first
        # rebuild delta went wrong: run standalone (skipping
        # parse_existing.py, which regenerates this gitignored file — see
        # `make merge`), it produced a corpus 5,675 rows short with
        # fabricated severity regressions that were reported as real
        # (docs/audits/E21-tripwire-refresh-2026-09-14.md Finding 3). Fail
        # loudly instead of yielding a materially wrong corpus with no
        # indication anything is missing.
        raise SystemExit(
            f"[FATAL] {legacy_path} not found.\n"
            "merge_and_dedupe.py must run after `python scripts/parse_existing.py`\n"
            "(which regenerates this gitignored file), not standalone — see\n"
            "`make merge` / Makefile:11-13. Running it alone silently drops the\n"
            "legacy corpus and yields a materially wrong build.\n"
            "If this is deliberate (e.g. a test harness building its own tmp\n"
            "corpus from ingest/ alone), set MERGE_ALLOW_MISSING_LEGACY=1.\n"
            + abort_sentence()
        )
    if legacy_path.exists():
        legacy = json.loads(legacy_path.read_text(encoding="utf-8")).get("incidents", [])
        # Legacy already in unified shape — backfill taxonomy and stamp a
        # synthetic source_id on entries that never had one (table-parsed
        # rows from the original markdown trackers).
        for e in legacy:
            lp.init_from_legacy(e)  # C1: parse_existing.py's per-line methods
            fill_taxonomy(e)
            if not e.get("source_ids"):
                slug = e.get("id") or e.get("title", "legacy")
                e["source_ids"] = [f"LEGACY-{slug}"]
            maybe_rewrite_cve_title(e)
        all_entries.extend(legacy)
        print(f"[legacy] loaded {len(legacy)} entries")

    # 2) Each ingest/*.json (from subagents)
    if INGEST.exists():
        for src in sorted(INGEST.glob("*.json")):
            raw = load_source(src)
            kept = []
            for r in raw:
                norm = normalize_entry(r, source_file=src.name)
                if norm is not None:
                    _require_identity_key(norm, src.name)
                    kept.append(norm)
            all_entries.extend(kept)
            print(f"[{src.name:40s}] {len(raw):4d} raw -> {len(kept):4d} normalized")

    # 3+4) Dedupe; entries transitively absorbed during reindexing come back
    #      as tombstones so their old IDs can be recorded for citation
    #      resolution below.
    #      Issue #88 exclude: drop out-of-scope source records (non-GenAI
    #      buckets' enumerated keys) BEFORE dedupe, so those buckets never form
    #      and cannot resurrect on rebuild once their merged entry is gone. The
    #      key list is static (captured in the manifest), so this is idempotent.
    if ISSUE88_SUPPRESS:
        _before = len(all_entries)
        all_entries = [e for e in all_entries
                       if not ((set(e.get("source_ids") or []) | set(e.get("cve_ids") or []))
                               & ISSUE88_SUPPRESS)]
        print(f"[issue88-exclude] suppressed {_before - len(all_entries)} "
              f"out-of-scope source record(s) across {len(ISSUE88_EXCLUDE)} bucket(s)")

    global FOLD_EXEMPT_URLS
    attachments, FOLD_EXEMPT_URLS = _load_reference_attachments()
    surviving, tombstones = dedupe_entries(all_entries, prev_id_by_key)
    today_str = str(utc_today())

    # 4b) Finalize attack_vector (normalize fragments + reclassify "other")
    #     BEFORE stamping history. attack_vector is part of the content
    #     snapshot, so finalizing it afterwards would make _apply_history
    #     compare a stale value against the previous output and spuriously
    #     bump `updated` (and therefore `generated`) on every rebuild —
    #     breaking the drift check whenever CI runs on a later calendar day.
    cwe_vector_map = load_cwe_vector_map()
    cwe_reclassified = 0
    for e in surviving:
        vec = (e.get("attack_vector") or "other").lower().strip()
        vec = _ATTACK_VECTOR_NORMALIZE.get(vec, vec)
        if not vec or vec == "other":
            # WS0-T3 label-seed decoupling (spec Sec 2(a)) — see _aiaaic_seed_text.
            seed_text = _vector_seed_text(e)
            classify_text = (e.get("title") or "") + " " + (
                seed_text if seed_text is not None else (e.get("description") or "")
            )
            classified = classify_attack_vector(classify_text)
            vec = classified or "other"
            lp.set_scalar(e, "attack_vector", "rule" if classified else "default")  # C1
        if vec == "other":
            # Text gave nothing — fall back to unanimous CWE evidence
            # (mappings/cwe_attack_vector.json; mixed signals stay "other").
            from_cwe = vector_from_cwes(e.get("cwe_ids"), cwe_vector_map)
            if from_cwe:
                vec = from_cwe
                cwe_reclassified += 1
                lp.set_scalar(e, "attack_vector", "mapping-table")  # C1: CWE -> vector table
        e["attack_vector"] = vec
    if cwe_reclassified:
        print(f"[cwe-vector] reclassified {cwe_reclassified} 'other' entries "
              "from unanimous CWE evidence")

    # 4c) Backfill framework mappings for entries that arrived with no
    #     OWASP/NIST/ATLAS at all, seeding from the now-final attack_vector
    #     (then cascading OWASP -> ATLAS/NIST via fill_taxonomy). Runs before
    #     history stamping so the seeded mappings are part of the snapshot.
    for e in surviving:
        seed_frameworks_from_vector(e)
        fill_taxonomy(e)

    # 4d) Apply curation overrides (durable human/assisted review decisions)
    #     before history stamping, so overridden content fields are part of
    #     the snapshot and an override-set quality_tier is respected in step 5.
    curation = _load_curation_overrides()
    _resolve_override_baseline_cached_reset()
    status_override_keys = _check_status_overrides(curation)
    delete_override_keys = _check_delete_overrides(curation)
    if curation:
        applied = apply_curation_overrides(surviving, curation)
        print(f"[curation] applied {applied} override(s) from {CURATION_OVERRIDES_PATH.name}")

    # 4d-bis) D161: reference attachments (ingest/*.attach.json) land AFTER curation
    #     overrides: a `references` override freezes the whole list (two attachment
    #     targets carry one), and attaching before it would have been silently
    #     overwritten. Still before history stamping, so the added references count as a
    #     content change. Aborts if an attachment cannot land on exactly one row.
    attach_expected = _apply_reference_attachments(surviving, attachments)
    if attachments:
        print(f"[attach] {len(attachments)} reference attachment(s) applied to "
              f"{len(attach_expected)} existing entr(ies)")

    # 4e) Flag CISA KEV (known-exploited) CVEs from the committed snapshot.
    #     Content fields, so set before history stamping. Deterministic:
    #     reads the snapshot, never the live CISA feed.
    kev = _load_cisa_kev()
    if kev:
        flagged = 0
        for e in surviving:
            matches = [kev[c] for c in (e.get("cve_ids") or []) if c in kev]
            if matches:
                e["exploited_in_wild"] = True
                # Earliest KEV listing date among the entry's CVEs.
                dates = sorted(m.get("dateAdded", "") for m in matches if m.get("dateAdded"))
                if dates:
                    e["kev_date_added"] = dates[0]
                flagged += 1
        print(f"[cisa-kev] flagged {flagged} incident(s) as exploited-in-the-wild")

    # 4f) WS4-T2: propagate REJECTED CVEs (status + flag, never deletion).
    #     Content fields, so set before history stamping: a retraction bumps
    #     `updated`. Deterministic: reads the committed snapshot only.
    cve_rejected = _load_cve_rejections()
    cve_disputed = _load_cve_disputes()
    if cve_disputed and not _disputed_emission_enabled():
        print(f"[cve-rejections] {len(cve_disputed)} disputed CVE(s) recorded in the snapshot but "
              "NOT applied: schema/incident.schema.json has no status_reason code 'cve-disputed' yet")
        cve_disputed = {}
    if cve_rejected or cve_disputed:
        n_ret = n_flag = n_disp = 0
        for e in surviving:
            if _apply_cve_rejections(e, cve_rejected, cve_disputed):
                n_ret += 1
            elif e.get("status") == "disputed":
                n_disp += 1
            elif e.get("rejected_cve_ids"):
                n_flag += 1
        print(f"[cve-rejections] {n_ret} retracted, {n_flag} flagged-only, {n_disp} disputed")

    # 4g) D130: `status: unverified` from reviewed curation decisions. After
    #     4f (which re-derives `status` from scratch) and before history
    #     stamping, so setting or clearing it bumps `updated` like a retraction.
    n_unv = sum(1 for e in surviving if _apply_unverified_override(e, curation or {}))
    if n_unv:
        print(f"[curation] {n_unv} entr{'y' if n_unv == 1 else 'ies'} marked unverified (D130)")

    # 5) Apply stable timestamps + classifiers (quality_tier, corpus).
    for e in surviving:
        # D73: tier/quality_tier/corpus are content fields, so they must be FINAL
        # before _apply_history snapshots the entry. Derived after it (as before),
        # the entry lacks them while the previous build carries them, and every
        # row bumps `updated`. Respect any explicit value the source carried.
        if not e.get("quality_tier"):
            e["quality_tier"] = _classify_quality_tier(e)
            lp.set_scalar(e, "quality_tier", "rule")  # C1
        if not e.get("corpus"):
            e["corpus"], corpus_method = _classify_corpus_with_method(e)
            lp.set_scalar(e, "corpus", corpus_method)  # C1
        e["tier"] = _derive_tier(e)
        _apply_history(e, prev_ts)

    # 6) Assign stable INC-* IDs. Reuse the previous ID for any entry whose
    #    CVE / source_id appeared before; otherwise allocate from the
    #    monotonic counter that survives across builds.
    # WS4-T15 item 3: capture retired IDs' own `source_ids`/`cve_ids` as of
    # the LAST committed build, so a `merged`/`transitive-merge` deprecation
    # can carry what the retired id actually held at retirement time. Without
    # this, verifying a redirect later requires manual git archaeology (the
    # WS4-T10 unmerge design's own audit had to do exactly that for 8 ids;
    # 280 further `merged` records have no other way to recover it at all).
    # Read once, from the same previously-published `incidents.json` that
    # `_load_prev_state`/`prev_id_by_key` above are already derived from.
    prev_by_id: dict[str, dict] = {
        p["id"]: p for p in _load_prev_incidents() if p.get("id")
    }

    def _retired_fields(old_id: str) -> dict:
        """Best-effort snapshot of `old_id`'s own source_ids/cve_ids from the
        last committed build, for a deprecation record's `retired_source_ids`
        / `retired_cve_ids`. Empty dict (no fields added) if `old_id` wasn't
        in the previous build at all -- this must never invent data."""
        prev = prev_by_id.get(old_id)
        if prev is None:
            return {}
        out: dict = {}
        src = sorted(set(prev.get("source_ids") or []))
        cve = sorted(set(prev.get("cve_ids") or []))
        if src:
            out["retired_source_ids"] = src
        if cve:
            out["retired_cve_ids"] = cve
        return out

    deprecations_new: list[dict] = []
    used_ids: set[str] = set()
    for e in surviving:
        keys = list(e.get("cve_ids") or []) + list(e.get("source_ids") or [])
        old_id = next((prev_id_by_key[k] for k in keys if k in prev_id_by_key), None)
        # If multiple previous IDs collide into one new row, keep the
        # smallest and record the rest as deprecations pointing at the
        # survivor — this protects citations of merged-away IDs.
        ids_seen = sorted({prev_id_by_key[k] for k in keys if k in prev_id_by_key})
        chosen = ids_seen[0] if ids_seen else None
        if chosen and chosen not in used_ids:
            e["id"] = chosen
            used_ids.add(chosen)
        else:
            e["id"] = slug_to_id(next_id)
            used_ids.add(e["id"])
            next_id += 1
        for extra in ids_seen[1:]:
            if extra != e["id"]:
                deprecations_new.append(
                    {"from": extra, "into": e["id"], "reason": "merged", "date": today_str,
                     **_retired_fields(extra)}
                )

    _check_attachment_ids(surviving, attach_expected)

    # 6b) Record entries that lost a fight to a transitive merge.
    for ts_entry in tombstones:
        # Find which surviving entry absorbed it via shared CVE/source_id.
        keys = list(ts_entry.get("cve_ids") or []) + list(ts_entry.get("source_ids") or [])
        target_id = next(
            (s["id"] for s in surviving if (set(s.get("cve_ids") or []) | set(s.get("source_ids") or [])) & set(keys)),
            None,
        )
        if not target_id:
            continue
        old_id = next((prev_id_by_key[k] for k in keys if k in prev_id_by_key), None)
        if old_id and old_id != target_id:
            deprecations_new.append(
                {"from": old_id, "into": target_id, "reason": "transitive-merge", "date": today_str,
                 **_retired_fields(old_id)}
            )

    # 6c) Retention top-up: restore previously-published incidents that the
    #     fresh build no longer covers (their upstream source dropped them), so
    #     the dataset is archival and never silently loses an incident. A prior
    #     is restored only if it was not explicitly deprecated AND none of its
    #     source_ids / cve_ids are already represented in the fresh build. It is
    #     carried VERBATIM — keeping its id / added / updated and bypassing
    #     dedupe — because re-feeding already-built records through the
    #     raw-ingest dedupe is non-idempotent (it re-canonicalises and can
    #     oscillate). See docs/archive/superpowers/specs/2026-06-01-retain-on-drop-design.md
    # 6a) Scope purge: drop out-of-scope malicious-package entries (failed the
    #     inclusion policy) from freshly-built survivors. Dropped SILENTLY here —
    #     these carry ephemeral, build-local IDs, so recording deprecations from
    #     them is non-deterministic. Stable removal deprecations are derived
    #     below (step 6f) purely from previously-published data vs the final
    #     output. Also bars retention (below) from resurrecting committed noise.
    purged_scope = 0
    kept_surviving = [e for e in surviving if not _is_out_of_scope(e)]
    purged_scope += len(surviving) - len(kept_surviving)
    surviving = kept_surviving

    covered_keys: set[str] = set()
    for e in surviving:
        covered_keys.update(e.get("cve_ids") or [])
        covered_keys.update(e.get("source_ids") or [])
    eligible = load_retained_priors(_load_prev_incidents(), _load_deprecated_ids())
    carried = 0
    no_keys = 0
    for prior in eligible:
        pid = prior.get("id")
        # Never retain an entry the inclusion policy now excludes.
        if _is_out_of_scope(prior):
            purged_scope += 1
            continue
        keys = set(prior.get("cve_ids") or []) | set(prior.get("source_ids") or [])
        if not keys:
            # No source_id/cve_id anchor → can't test coverage. This should
            # never happen for committed output (normalize_entry rejects keyless
            # rows), so surface it loudly rather than dropping it silently.
            no_keys += 1
            continue
        if (keys & covered_keys) or pid in used_ids:
            continue
        prior["source_status"] = "retained"  # carried after all sources dropped it
        lp.adopt_published(prior)  # C1: keep its published label_method aligned below
        # Carried verbatim, so it would bypass the pinned-ATLAS translation and
        # tactic links applied to fresh rows; apply that (and only that) here.
        before = json.dumps(prior, sort_keys=True)
        recode_retained_cve(prior)
        refresh_atlas_codes(prior)
        # D139: AFTER refresh_atlas_codes, which would re-add a cleared tactic.
        # `updated` moves on the NET change, so an add-then-clear that nets to
        # nothing does not bump it on every build.
        _reapply_delete_overrides_retained(prior, curation or {})
        if json.dumps(prior, sort_keys=True) != before:
            prior["updated"] = today_str
        surviving.append(prior)
        covered_keys.update(keys)
        used_ids.add(pid)
        carried += 1

    # 6e-bis) WS4-T21 / D28: execute the authorized RETIREMENT decisions.
    #     docs/specs/WS4-T10-unmerge-design-2026-09-15.md #7.2 ("Where
    #     continuity breaks") is explicit: for these ids the ordinary
    #     smallest-previous-id tie-break in step 6 above picks CONFIRMED
    #     WRONG content (measured, not hypothetical -- see the same doc's
    #     #2.1/#2.2). "No survivor keeps the old id for these four": mint a
    #     fresh id for whichever row the tie-break gave the old number to,
    #     and write a NEW `reason: "split"` deprecation record for the old
    #     id with an ARRAY-valued `into` naming every one of its actual
    #     successors (including the reassigned row) -- the shape
    #     `scripts/validate.py`'s chain-resolving guard (WS4-T15) already
    #     supports. Does NOT touch the 8 pre-existing inbound
    #     `resplit_redirect` corrections the same authorized list flags:
    #     this step's own successor list is fresh from THIS build (not the
    #     authorized list's precomputed `new_targets`, which were computed
    #     before any retirement executed and so, for 3 of the 8, still
    #     name the retiring id itself as a target -- stale the moment this
    #     step runs).
    #
    #     [WS4-T21 BOUNCE #1, dated correction] This comment used to claim
    #     those 8 existing records "chain-resolve automatically ... via
    #     the same generic multi-hop resolver -- verified, not assumed."
    #     That was FALSE for four of the eight, and the verification that
    #     produced the claim is exactly how it got through: it generalised
    #     from `INC-08139`, one of the four that already worked, to all
    #     eight, rather than checking each. What was actually true: the 8
    #     records were left untouched here, THREE of them (`INC-07771`,
    #     `INC-08109`, `INC-08133`) chained into a `keep_id` survivor that
    #     kept its number but only PART of its old content, and a FOURTH
    #     (`INC-08146`) chained through this step's own new records into a
    #     retired id's FULL successor set when D28 approved it exactly one
    #     specific successor -- all four resolved to a live id, just the
    #     WRONG one, so `validate.py` and the full test suite both stayed
    #     green while they were wrong (agreement 6). Step 8a, ~200 lines
    #     below, was added in the same bounce specifically to correct
    #     those four; the other four needed nothing. See
    #     docs/audits/WS4-T21-delivered-delta-2026-09-18.md and
    #     tests/test_validate.py::test_real_resplit_redirects_match_d28_approved_targets
    #     (a committed test against the REAL corpus, not a fixture) for
    #     what is actually verified now.
    retire_ids = _load_split_retirements(SPLIT_AUTHORIZATION_PATH)
    if retire_ids:
        retired = 0
        for old_id in sorted(retire_ids):
            holder = next((e for e in surviving if e.get("id") == old_id), None)
            if holder is None:
                # Nothing in this build mechanically inherited the old id
                # -- nothing to retire.
                continue
            # Every row in `surviving` whose id-continuity key set (its
            # OWN historical member keys, via prev_id_by_key) traces back
            # to old_id, recomputed fresh -- not read from the authorized
            # list's precomputed (and, post-retirement, stale) figures.
            successors: set[str] = set()
            for e in surviving:
                eid = e.get("id")
                if not eid:
                    continue
                keys = list(e.get("source_ids") or []) + list(e.get("cve_ids") or [])
                if any(prev_id_by_key.get(k) == old_id for k in keys):
                    successors.add(eid)
            new_id = slug_to_id(next_id)
            used_ids.add(new_id)
            next_id += 1
            holder["id"] = new_id
            successors.discard(old_id)
            successors.add(new_id)
            deprecations_new.append({
                "from": old_id, "into": sorted(successors), "reason": "split",
                "date": today_str, **_retired_fields(old_id),
            })
            retired += 1
        if retired:
            print(f"[retire] executed {retired} WS4-T19/D28-authorized "
                  f"retirement(s): old id(s) fully deprecated, no survivor "
                  f"keeps them (docs/specs/WS4-T10-unmerge-design-2026-09-15.md #7.2)")

    # 6f) Stable out-of-scope removal deprecations. Derived only from the
    #     PREVIOUSLY-PUBLISHED data and the final live id set — no dependence on
    #     ephemeral build IDs — so the deprecation list is deterministic and
    #     idempotent. A previously-published, out-of-scope entry that is no
    #     longer live gets a `reason: out-of-scope`, `into: null` removal.
    live_ids_final = {e["id"] for e in surviving}
    for prev in _load_prev_incidents():
        if (prev.get("id") not in live_ids_final
                and _is_out_of_scope(prev)):
            deprecations_new.append({
                "from": prev["id"], "into": None, "reason": "out-of-scope",
                "date": str(utc_today()),
            })
    if purged_scope:
        print(f"[scope-purge] dropped {purged_scope} out-of-scope malicious-package entr(ies)")
    print(f"[retention] carried {carried}/{len(eligible)} eligible prior(s) no longer in any source")
    if no_keys:
        print(f"[retention] WARNING: {no_keys} eligible prior(s) had no source_id/cve_id and could not be retained")

    deduped = surviving
    # `aiaaic_ethical_tags` / `aiaaic_seed_facts` are classification-seed
    # fields only (no schema entry; the root schema is
    # additionalProperties:false) — strip them here, after every classifier
    # that needs them (_classify_corpus, the attack_vector finalize block
    # above) has already run, and before assembly into data/incidents.json /
    # incidents.min.json below.
    for e in deduped:
        e.pop("aiaaic_ethical_tags", None)
        e.pop("aiaaic_seed_facts", None)
        # C1: publish label_method from the tracker (every labelled field is final here;
        # nothing below writes one). Not a _CONTENT_FIELDS member: adding or re-deriving
        # provenance never bumps `updated`/`last_seen`. Fails closed on a value with no method.
        methods = lp.finalize(e)
        e.pop("label_method", None)
        if methods is not None:
            e["label_method"] = methods

    # 6g) Provenance fields (INCLUSION.md trust layer). Pure, deterministic
    #     derivations of already-finalised fields — set AFTER history stamping
    #     and (except `tier`) kept OUT of the content snapshot, so they never
    #     perturb the `updated`/drift logic. `tier` IS a content field (D81)
    #     and is already set at step 5 before the `updated` comparison; the
    #     re-derivation below matters only for the retained priors, which
    #     bypass step 5 (9 rows at D81). See DATA_DICTIONARY.md for the
    #     confidence rule.
    cwe_capec = _load_cwe_capec()
    freshness_sources = _load_source_freshness_registry()
    n_capec = n_purl = n_freshness = 0
    for e in deduped:
        e["tier"] = _derive_tier(e)
        e["source_count"] = len(e.get("source_ids") or [])
        e["confidence"] = _derive_confidence(e)
        e.setdefault("source_status", "active")
        if e["source_status"] == "retained" and (cve_rejected or cve_disputed):
            # Retained priors bypass step 4f (carried verbatim from the last
            # build); re-derive so a late rejection still reaches them.
            _apply_cve_rejections(e, cve_rejected, cve_disputed)
        if e["source_status"] == "retained":
            # Same bypass for the D130 unverified decision (step 4g).
            _apply_unverified_override(e, curation or {})
        _lower_confidence_if_disputed(e, cve_rejected, cve_disputed)
        if e.get("added"):
            e["first_seen"] = e["added"]
        if e.get("updated"):
            e["last_seen"] = e["updated"]
        # Linkage graph (INCLUSION.md coverage layer). Derived denormalisations
        # of cwe_ids/affected; like the other provenance fields they are set
        # here, AFTER history stamping, and kept OUT of the content snapshot so
        # they never perturb the `updated`/drift logic.
        capec = _derive_capec_ids(e, cwe_capec)
        if capec:
            e["capec_ids"] = capec
            n_capec += 1
        purl = _derive_purls(e)
        if purl:
            e["purl"] = purl
            n_purl += 1
        # D8: source-freshness marker, inherited by reference from the
        # published registry (data/source_freshness.json), never authored
        # per row. `pop` first, then re-derive from scratch: retained priors
        # (step 6e) are carried VERBATIM from the previous data/incidents.json
        # and bypass dedupe, so a retained row can arrive already carrying a
        # marker from an earlier build. Re-deriving (not `setdefault`) is what
        # lets a recovered source shed its rows' markers on the next build,
        # exactly as a newly-stale source picks up markers on ITS next build
        # with no schema change. Kept OUT of _CONTENT_FIELDS (see that
        # allowlist above) so this never bumps `updated`/`last_seen` — no
        # content changed; this describes content that hasn't changed since
        # the source's last success.
        e.pop("source_freshness", None)
        entry_tags = set(e.get("tags") or [])
        stale = sorted(
            key for key, src in freshness_sources.items()
            if src.get("status") == "stale"
            and src.get("row_marker") is not None
            and src["row_marker"].get("value") in entry_tags
        )
        if stale:
            e["source_freshness"] = {
                "status": "stale",
                "as_of": min(freshness_sources[k]["last_success"] for k in stale),
                "sources": stale,
            }
            # v2.13.0 (D57): the review date rides along, inherited by
            # reference like `as_of` -- the EARLIEST registry `hold.until`
            # among the listed stale sources. Declarative: never compared with
            # the wall clock here (deterministic build path).
            holds = [freshness_sources[k]["hold"]["until"] for k in stale
                     if (freshness_sources[k].get("hold") or {}).get("until")]
            if holds:
                e["source_freshness"]["review_by"] = min(holds)
            n_freshness += 1
    print(f"[linkage] capec_ids on {n_capec} entr(ies); purl on {n_purl} entr(ies)")
    print(f"[freshness] source_freshness marker on {n_freshness} entr(ies)")
    # U6 (D210): last on purpose, so no other step can read the ratings.
    n_harm = harm_severity.attach(deduped, harm_severity.load(INGEST / harm_severity.SNAPSHOT.name))
    print(f"[harm-severity] MIT ratings on {n_harm} entr(ies)")
    # U13 (D222): last for the same reason.
    n_domain = mit_risk_domains.attach(deduped, mit_risk_domains.load(INGEST / mit_risk_domains.SNAPSHOT.name))
    print(f"[mit-domains] MIT risk domains on {n_domain} entr(ies)")
    # U12 (D219): after harm_severity, which it reads; last for the same reason.
    n_levels = impact_levels.attach(deduped)
    print("[impact-levels] " + ", ".join(f"{level} {n}" for level, n in n_levels.items()))

    print(f"\n[total]  {len(all_entries)} input -> {len(deduped)} unique")
    # D130-1 advisory B: after the retained-prior pass, so a decision keyed to
    # a carried-forward row counts as matched. Before any output is written.
    _check_status_overrides_matched(status_override_keys, deduped)
    _check_delete_overrides_matched(delete_override_keys, curation or {}, deduped)

    # 7) Compute `generated`: today only if anything actually changed since
    #    the previous output; otherwise preserve the previous timestamp so
    #    CI drift checks don't flap on every daily re-run.
    today = str(utc_today())
    any_change = any((e.get("updated") or "") == today for e in deduped)
    prev_generated = ""
    try:
        prev_generated = (
            json.loads((DATA / "incidents.json").read_text(encoding="utf-8"))
            .get("generated", "")
        )
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        prev_generated = ""
    generated = today if any_change or not prev_generated else prev_generated

    # 7b) WS4-T19 pre-authorization guard. Must run AFTER id assignment
    #     (deduped rows already carry their final `id`) and BEFORE any
    #     output write below -- both the id_deprecations.json write in
    #     step 8 and the incidents.json write in step 9. Raises
    #     SplitAuthorizationError (a SystemExit subclass) and writes
    #     nothing if an unauthorized split is detected.
    _check_split_authorization(prev_id_by_key, deduped, SPLIT_AUTHORIZATION_PATH)

    # 8) Merge deprecations with the on-disk history and persist.
    prev_deprec: list[dict] = []
    _prev_deprec_doc = _load_committed_json(DEPRECATIONS_PATH, required=False)
    if isinstance(_prev_deprec_doc, dict):
        prev_deprec = _prev_deprec_doc.get("deprecations", [])
    # WS4-T15: `prev_deprec` IS the append-only history on disk. It is
    # carried through VERBATIM and IN ORDER -- never re-derived, never
    # collapsed, never re-sorted. This build only APPENDS a fresh record
    # for a `from` id this build's own dedupe logic newly retires (matching
    # the *old* code's `setdefault` refusal to double-write an id that
    # already has some record); it never touches an id that already has a
    # record on disk **in THIS block**.
    # [CORRECTION, dated 2026-09-18] "It never touches an id that already
    # has a record on disk" was FALSE as a claim about the build overall —
    # the issue-88 fixpoint immediately below used to iterate every record
    # in `deprecations_all` (not just the authoritative one per `from`)
    # and MUTATE whichever it visited in place, so a stale, superseded
    # record could be rewritten and its `from` wrongly propagated into
    # `removed_terminal`, breaking a third party's live redirect. Fixed
    # there (not here) to operate on the authoritative view only and to
    # APPEND rather than mutate. See
    # docs/specs/WS4-T15-redirect-persistence-2026-09-18.md §"Defect 1".
    # This block's own claim -- appends only, for genuinely new `from`
    # ids -- stands unchanged. That distinction matters: a plain
    # `{d.get("from"): d for d in prev_deprec}` dict comprehension here
    # previously collapsed EVERY prior record down to (whichever happened to
    # be LAST when iterating `prev_deprec`) on every single rebuild, despite
    # the removed comment above this claiming "keep the earliest" -- neither
    # was true, and it silently deleted a deliberately-appended superseding
    # record on the very next `make build` (invariant-9 violation,
    # demonstrated: appending a `resplit` record for INC-07771 and
    # rebuilding took 1,051 records to 1,050). See
    # docs/specs/WS4-T15-redirect-persistence-2026-09-18.md.
    #
    # Precedence when a `from` has more than one record: LAST-IN-FILE wins,
    # matching `_load_deprecations()` in `src/genai_incidents/__init__.py`
    # (an unconditional `out[f] = t` walking the file in order) and
    # `validate.py`'s `check_integrity` (same pattern). Because this build
    # never reorders `prev_deprec` and only ever appends, file order IS
    # append order IS chronological order, by construction -- nothing
    # upstream of this point may sort or otherwise reorder the list, or that
    # equivalence (and therefore precedence) breaks silently.
    already_deprecated = {d.get("from") for d in prev_deprec if d.get("from")}
    fresh: list[dict] = []
    seen_fresh_from: set[str] = set()
    for d in deprecations_new:
        f = d.get("from")
        if f and f not in already_deprecated and f not in seen_fresh_from:
            seen_fresh_from.add(f)
            fresh.append(d)
    deprecations_all = list(prev_deprec) + fresh

    # 8-pre) D42/D25(a) guard: no write has happened yet (the first one is
    #        the id_deprecations.json write below).
    _run_refresh_gate(deduped, fresh, curation)

    # 8a) WS4-T21 BOUNCE #1 defect 1: correct the pre-existing inbound
    #     `resplit_redirect` entries the D28-authorized list flags,
    #     whenever their EXISTING on-disk record no longer chain-resolves
    #     to what D28 approved. Four of the eight regressed or were
    #     already wrong: three chain into a `keep_id` survivor that only
    #     holds PART of what it used to (the old inbound id's own content
    #     moved to a DIFFERENT successor when its group split -- the
    #     survivor keeping its number does not mean it kept everything);
    #     the fourth already fanned out through a retired id's FULL
    #     successor set when D28 approved a single, specific one. These
    #     ids already carry a prior record on disk, so a plain append to
    #     `deprecations_new` above would be silently dropped by the
    #     `already_deprecated` guard (by design -- see the comment on
    #     that guard, which names this exact id, INC-07771, as the
    #     original motivating case for allowing a deliberate supersede).
    #     This mirrors the ISSUE88_EXCLUDE fixpoint immediately below:
    #     append a NEW record directly to `deprecations_all`, never edit
    #     the old one (invariant 9).
    #
    #     Mechanical, not a new judgement call: for each `resplit_redirect`
    #     entry, compare what its CURRENT recorded chain resolves to
    #     against what its D28-approved `new_targets` resolves to (expanding
    #     any of new_targets' own elements that are themselves a NOW-RETIRED
    #     id through ITS chain too, exactly like the current-chain side) --
    #     write a corrective record only where the two sets actually differ.
    #     The four entries whose sets already agree get nothing appended.
    #
    #     Uses `resolve_live_targets` (module-level, above `main()`) -- the
    #     SAME chain-walker `scripts/validate.py` imports as
    #     `_resolve_live_targets` for its own every-build integrity/coverage
    #     checks. One implementation, not two hand-kept-in-sync copies; see
    #     that function's docstring for why the canonical copy lives in
    #     this module (import direction) and what invariant the two call
    #     sites must jointly preserve.
    _ruled_appends = _load_all_ruled_deprecation_appends(RULED_DEPRECATION_APPENDS_PATHS)
    # Only ruled records that REPLACE the release-independent answer (an
    # unscoped `successor-identified` record) supersede D28's fan-out. The
    # release-scoped records and their unscoped `release-dependent`
    # restatements leave the authoritative answer as it was, so D28's
    # re-assertion must keep running for those ids (INC-00497, INC-08139).
    _ruled_froms = _d28_superseded_froms(_ruled_appends)
    _resplit_auth = _load_verified_split_authorization_data(SPLIT_AUTHORIZATION_PATH)
    if _resplit_auth:
        _live_ids_now = {e["id"] for e in deduped if e.get("id")}
        _latest_deprec_map: dict[str, dict] = {}
        for _d in deprecations_all:
            _f = _d.get("from")
            if _f:
                _latest_deprec_map[_f] = _d
        # D69: expand through the CONTENT view (naming rulings excluded),
        # not the plain latest-record map; see `content_into_map`.
        _into_map = content_into_map(deprecations_all)

        _resplit_corrected = 0
        for entry in _resplit_auth.get("entries", []):
            if entry.get("decision") != "resplit_redirect":
                continue
            frm = entry.get("from")
            # v2.13.0 item 4: an unscoped `successor-identified` ruling
            # (step 8b's input) supersedes D28's fan-out for this id. Today
            # that is exactly INC-03128 and INC-08185. Without this skip,
            # every rebuild would see the narrowed record "disagree" with
            # D28's approved set and append a corrective record undoing the
            # ruling -- a new record on every build, flip-flopping. Ids with
            # only release-scoped rulings (INC-00497, INC-08139) are NOT
            # skipped: D28's re-assertion still guards their answer.
            if frm in _ruled_froms:
                continue
            approved = entry.get("new_targets") or []
            if not frm or not approved:
                continue
            approved_resolved = resolve_live_targets(approved, _into_map, _live_ids_now)
            current_rec = _latest_deprec_map.get(frm)
            current_resolved = (
                resolve_live_targets(current_rec.get("into"), _into_map, _live_ids_now)
                if current_rec else set()
            )
            if current_resolved == approved_resolved:
                continue  # already correct -- nothing to append
            new_rec = {
                "from": frm,
                "into": sorted(approved_resolved),
                "reason": entry.get("eventual_deprecation_reason") or "resplit",
                "date": today_str,
            }
            deprecations_all.append(new_rec)
            _latest_deprec_map[frm] = new_rec
            _into_map[frm] = new_rec["into"]
            _resplit_corrected += 1
        if _resplit_corrected:
            print(f"[resplit-redirect] corrected {_resplit_corrected} pre-existing "
                  f"inbound redirect(s) to match D28's approved new_targets "
                  f"(docs/audits/WS4-T19-authorized-splits-2026-09-18.json)")

    # 8b) v2.13.0 item 4 / D49: append the ruled records (successors for
    #     INC-03128/INC-08185, release-scoped records for INC-00497/
    #     INC-08139 each followed by an unscoped restatement, and the nine
    #     pre-tombstone records) unless already present. Append-only and
    #     idempotent; see `_append_ruled_records`. D69 (2026-10-10) adds a
    #     second dated input: successors for INC-00311/INC-01897, release-
    #     scoped records + restatement for INC-00554, and a restatement
    #     pinning INC-00497's fan-out (it chained through INC-00311).
    _ruled_n = _append_ruled_records(deprecations_all, _ruled_appends)
    if _ruled_n:
        print(f"[ruled-appends] appended {_ruled_n} ruled deprecation record(s) "
              f"from {', '.join(Path(p).name for p in RULED_DEPRECATION_APPENDS_PATHS)}")

    # Issue #88: an EXCLUDE bucket leaves the dataset, so any historical
    # deprecation whose CURRENTLY AUTHORITATIVE `into` was that bucket (or
    # transitively resolves to it) now dangles. Redirect it to a terminal
    # out-of-scope removal so every citation still resolves (`into: null`).
    # Fixpoint for A->B-><removed>. `into` can now be list-valued (WS4-T15
    # `split`/`resplit` records) -- skip those here rather than crash; a
    # multi-successor record dangling into an EXCLUDE bucket is not fixed
    # up automatically by this loop.
    #
    # WS4-T15 fix (BOUNCE defect 1): this loop used to iterate EVERY
    # record in `deprecations_all` and MUTATE whichever it visited in
    # place. Once a `from` could carry more than one record (the whole
    # point of §2.1's persistence fix), that meant a STALE, superseded
    # record could be rewritten even though a LATER, authoritative record
    # for the same `from` already pointed somewhere live -- and the bogus
    # rewrite then propagated that `from` into `removed_terminal`,
    # wrongly nulling any THIRD PARTY's redirect that cited the
    # now-superseded id. Demonstrated: seed `INC-09999 -> INC-00004`
    # (stale, into a real EXCLUDE bucket) + `INC-09999 -> INC-00001`
    # (later, authoritative, live) + `INC-09998 -> INC-09999` (a citer of
    # the retired id); the old loop nulled BOTH the harmless stale
    # INC-09999 record AND INC-09998's live redirect. Fixed to (a) operate
    # only on the AUTHORITATIVE (latest-per-`from`) view, mirroring the
    # same last-in-file-wins rule as `_latest_by_from` in
    # `scripts/validate.py` and `_load_deprecations()` in
    # `src/genai_incidents/__init__.py` (a separate, small implementation
    # here -- importing validate.py would be circular, since it already
    # imports from this module -- but it MUST stay behaviourally
    # identical to both); and (b) APPEND a new terminal record instead of
    # mutating an existing one in place, since editing a committed
    # record's `into`/`reason` to change its meaning is itself the kind
    # of history-rewrite `docs/ID_POLICY.md` rule 2 forbids.
    if ISSUE88_EXCLUDE:
        authoritative: dict[str, dict] = {}
        for d in deprecations_all:
            f = d.get("from")
            if f:
                authoritative[f] = d
        removed_terminal = set(ISSUE88_EXCLUDE)
        fixed_from: set[str] = set()
        changed = True
        while changed:
            changed = False
            for f, d in list(authoritative.items()):
                if f in fixed_from:
                    continue
                into = d.get("into")
                if isinstance(into, list):
                    continue
                if into in removed_terminal:
                    fix = {
                        "from": f, "into": None, "reason": "out-of-scope",
                        "date": today_str,
                    }
                    deprecations_all.append(fix)
                    authoritative[f] = fix
                    fixed_from.add(f)
                    if f not in removed_terminal:
                        removed_terminal.add(f)
                        changed = True
    # 8c) ID-contract guard (audit R06/R20/V1-N01/R17). Before ANY write: every id ever
    #     published in a release tag is live or tombstoned; no duplicate ids; a newly minted
    #     id is above the high-water mark; a newly merged PUBLISHED id is acknowledged in
    #     data/id_merge_acks.json. Baseline = the D140/D141 one. A tree with no git
    #     metadata (a test's tmp tree) skips the git-dependent parts with a warning.
    _idc_root = DATA.parent
    _idc_rev = _resolve_override_baseline() if (_idc_root / ".git").exists() else None
    _idc = id_contract.enforce(
        _idc_root, _idc_rev, [e.get("id") for e in deduped], deprecations_all,
        id_contract.AUTO,
        suffix=abort_sentence(), live_keys=id_contract.live_keys_from_rows(deduped))

    if deprecations_all:
        _write_output(
            DEPRECATIONS_PATH,
            json.dumps(
                {"deprecations": deprecations_all},
                indent=2,
                ensure_ascii=False,
            ),
        )
        print(f"[output] wrote {DEPRECATIONS_PATH.name} ({len(deprecations_all)} entries)")

    # 9) Write outputs
    n_retracted = sum(1 for e in deduped if e.get("status") == "retracted")
    n_unverified = sum(1 for e in deduped if e.get("status") == "unverified")
    out = {
        "version": "2.15.0",
        "generated": generated,
        "description": (
            "A consolidated, machine-readable index of GenAI and agentic AI security "
            "incidents. Every applicable entry is mapped to four core taxonomies: "
            "OWASP LLM Top 10 (2026), OWASP Top 10 for Agentic Applications, NIST AI RMF (AI 100-1), "
            "and MITRE ATLAS. A companion MAESTRO architectural-layer mapping is carried "
            "where the source provides it, and an experimental VERIS 1.4.1 crosswalk is "
            "computed at export time (see docs/TAXONOMIES.md)."
        ),
        "schema": "schema/incident.schema.json",
        # incident_count counts incidents that stand; retracted (WS4-T2) and
        # unverified (D130) entries stay in `incidents` so their IDs keep
        # resolving, but are not counted.
        # incident_count + retracted_count + unverified_count == len(incidents).
        "incident_count": len(deduped) - n_retracted - n_unverified,
        "retracted_count": n_retracted,
        # D130/D135: always emitted, 0 included.
        "unverified_count": n_unverified,
        "incidents": deduped,
    }
    _write_output(DATA / "incidents.json", json.dumps(out, indent=2, ensure_ascii=False))
    # The mark is written AFTER the corpus and tombstones it describes (W1-IDC advisory): a stop
    # between 8c and here leaves the old mark with the old corpus, never a raised mark over a corpus
    # that did not ship. Raising it is idempotent, so a re-run converges.
    _write_output(DATA / "id_high_water.json", id_contract.hwm_text(_idc["mark"]))
    print(f"[output] wrote data/incidents.json")

    # Slim variant — used by the static site for filtering and inline
    # row expansion. Description is truncated so the JSON stays under
    # ~5 MB, the soft limit for snappy first-paint over typical home
    # broadband, while still showing enough context to triage an entry.
    def _short(text: str, limit: int = 280) -> str:
        text = (text or "").strip()
        if len(text) <= limit:
            return text
        cut = text[: limit - 1]
        # Don't break a word mid-token.
        sp = cut.rfind(" ")
        if sp > limit * 0.6:
            cut = cut[:sp]
        return cut.rstrip() + "…"

    def _slim_entry(e: dict) -> dict:
        item = {
            "id": e["id"],
            "title": e["title"],
            "date": e.get("date"),
            "year": e.get("year"),
            "severity": e.get("severity"),
            "attack_vector": e.get("attack_vector"),
            "owasp_llm": e.get("owasp_llm", []),
            "owasp_asi": e.get("owasp_asi", []),
            "nist_ai_rmf": e.get("nist_ai_rmf", []),
            "mitre_atlas": e.get("mitre_atlas", []),
            "cve_ids": e.get("cve_ids", []),
            "primary_reference": e["references"][0]["url"] if e.get("references") else None,
            "description": _short(e.get("description")),
            "affected": _short(e.get("affected"), limit=120),
            "tags": (e.get("tags") or [])[:8],
            "quality_tier": e.get("quality_tier"),
            "tier": e.get("tier"),
            "corpus": e.get("corpus"),
        }
        # WS6-T9: `tier` is carried unconditionally (unlike content_license /
        # source_freshness below, which are conditional because absence is
        # meaningful for them). Every row has a tier -- it is re-derived for
        # all of them in step 6g -- and it is the ONLY way a consumer can
        # select the landmark subset that README tells them to cite. It was
        # omitted here from #68 (the commit that introduced the field) until
        # 2026-09-18: that commit shipped the schema entry, the dictionary
        # row, stats.landmark_count, the site's Tier <select> and app.js's
        # `e.tier` filter, and did not touch this function -- so the site
        # filter matched zero rows from the day it shipped. The omission was
        # never a decision; nothing downstream depends on the field's
        # absence. `tier` is a one-word derived enum computed by this script
        # from our own fields, so it carries no upstream text and invariant 7
        # (raw upstream text stays in the full JSON) does not reach it.
        # D12(a): min.json carries the D11(b) marker on affected rows ONLY —
        # added conditionally (never as a null) so the slim shape stays slim
        # on every unmarked row (schema-architect memo Sec 4 item 3).
        if e.get("content_license"):
            item["content_license"] = e["content_license"]
        # D8: same conditional-carry treatment for source_freshness. The slim
        # shape truncates `tags` to 8 (above), so a min.json consumer may not
        # see the row's `airi-navigator` tag at all — the marker is the only
        # freshness signal that reliably reaches them (D8 application spec §4).
        if e.get("source_freshness"):
            item["source_freshness"] = e["source_freshness"]
        # WS4-T2: a retraction (or D130 unverified) must reach slim-shape consumers too; the flag
        # and status are conditional (absence = the entry stands).
        if e.get("status"):
            item["status"] = e["status"]
        if e.get("rejected_cve_ids"):
            item["rejected_cve_ids"] = e["rejected_cve_ids"]
        return item

    from release_label import version_label  # D132
    slim = {
        "version": out["version"],
        # D132: "<release>+main" while rows differ from the last release's;
        # the site shows this beside the counts. `version` stays the base.
        "version_label": version_label(json.loads(json.dumps(out["incidents"]))),
        "generated": out["generated"],
        "incident_count": out["incident_count"],
        "retracted_count": n_retracted,
        "unverified_count": n_unverified,
        "incidents": [_slim_entry(e) for e in deduped],
    }
    _write_output(DATA / "incidents.min.json", json.dumps(slim, indent=2, ensure_ascii=False))
    print(f"[output] wrote data/incidents.min.json")

    # 6) Print taxonomy coverage summary
    counts = defaultdict(int)
    for e in deduped:
        for c in e.get("owasp_llm", []):
            counts[f"OWASP {c}"] += 1
        for c in e.get("owasp_asi", []):
            counts[c] += 1
    print("\n[coverage]")
    for k in sorted(counts):
        print(f"  {k:12s} {counts[k]}")


def merge_into(target: dict, src: dict):
    """Merge taxonomies, references, tags from src into target."""
    for key in ("owasp_llm", "owasp_asi", "owasp_dsgai", "nist_ai_rmf",
                "mitre_atlas", "mitre_atlas_tactics", "tags", "source_ids",
                "cve_ids", "cwe_ids", "mitigations"):
        merged = sorted(set((target.get(key) or []) + (src.get(key) or [])))
        if merged:
            target[key] = merged
    # Single-value fields: take src's value when target doesn't have one.
    for key in ("cvss_vector", "aiid_id", "disclosure_date", "impact"):
        if not target.get(key) and src.get(key):
            target[key] = src[key]
    # References — dedupe by url. WS4-T10: deliberately reuses the SAME
    # normalize_url as the dedup-key indexes above, not a stricter variant —
    # a reference is a genuine duplicate under exactly the same identity
    # rule that says two rows are the same incident, so splitting the
    # definitions would only let two references for the very row being
    # merged disagree with each other about whether they're duplicates.
    seen = {normalize_url(r["url"]): r for r in target.get("references", [])}
    for r in src.get("references", []):
        u = normalize_url(r.get("url", ""))
        if u and u not in seen:
            seen[u] = r
    target["references"] = list(seen.values())
    # Pick higher severity. On AIRI-rated entries a placeholder never beats a stated value (plan U9):
    # the AIID import gives every unrated incident Medium, which hid AIRI's Low. Elsewhere it still can.
    order = ["Info", "Low", "Medium", "High", "Critical"]
    src_sev = src.get("severity") or "Medium"
    tgt_sev = target.get("severity") or "Medium"
    if src_sev not in order:
        src_sev = "Medium"
    if tgt_sev not in order:
        tgt_sev = "Medium"
    src_default, tgt_default = lp.is_default(src, "severity"), lp.is_default(target, "severity")
    airi = any("airi-navigator" in (e.get("tags") or []) for e in (src, target))
    if airi and lp.active(src) and lp.active(target) and src_default != tgt_default:
        sev_from_src = tgt_default
    else:
        sev_from_src = order.index(src_sev) > order.index(tgt_sev)
    if sev_from_src:
        target["severity"] = src_sev
    # C1: list values union with the stronger method; severity's method follows its value.
    lp.merge_tracks(target, src, sev_from_src, src_sev == tgt_sev)
    # Prefer the more specific / more plausible date.
    # Specificity: YYYY-MM-DD > YYYY-MM > YYYY. A future-year date should be
    # overridden by a same-or-earlier date from any other source.
    current_year = utc_today().year
    src_date = (src.get("date") or "").strip()
    tgt_date = (target.get("date") or "").strip()

    def _date_score(d: str) -> tuple[int, int]:
        if re.match(r"^\d{4}-\d{2}-\d{2}", d):
            return (3, int(d[:4]))
        if re.match(r"^\d{4}-\d{2}", d):
            return (2, int(d[:4]))
        if re.match(r"^\d{4}", d):
            return (1, int(d[:4]))
        return (0, 0)

    src_score, src_year = _date_score(src_date)
    tgt_score, tgt_year = _date_score(tgt_date)
    tgt_future = tgt_year > current_year
    src_future = src_year > current_year
    if src_score and (
        (tgt_future and not src_future)
        or (not tgt_future and src_score > tgt_score and not src_future)
    ):
        target["date"] = src_date
        target["year"] = src_year or target.get("year")
    fill_taxonomy(target)


def _run_main() -> None:
    """D127 catch-all around main(): every stop exits with a message carrying
    abort_sentence() while keeping the original diagnostic visible. A clean run
    (no exception, or SystemExit(0/None)) is unchanged."""
    try:
        main()
    except SystemExit as exc:
        code = exc.code
        if code is None or code == 0:
            return
        if isinstance(code, str):
            # already carries it -> unchanged text, never twice
            raise SystemExit(code if abort_sentence() in code else code + " " + abort_sentence()) from exc
        raise SystemExit(f"[FATAL] exit code {code!r}. " + abort_sentence()) from exc
    except BaseException as exc:  # unexpected: json.JSONDecodeError, KeyError, KeyboardInterrupt ...
        traceback.print_exc()
        raise SystemExit(
            f"[FATAL] unexpected {type(exc).__name__}: {exc} " + abort_sentence()
        ) from exc


if __name__ == "__main__":
    _run_main()
