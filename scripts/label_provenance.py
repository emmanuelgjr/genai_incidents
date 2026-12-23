#!/usr/bin/env python3
"""Per-label provenance: the `label_method` field (plan Track C1 / WS3, audit REGISTER R41).

A row's labels (severity, attack_vector, the taxonomy codes, ...) are produced by very
different code paths: copied from the upstream record, chosen by a keyword rule, looked up
in a crosswalk table, or filled in because nothing else applied. Before C1 a consumer could
not tell a "Medium" that NVD assigned from a "Medium" that is the pipeline's fallback. This
module records, for every value of every labelled field, which kind of code path assigned
it, and `merge_and_dedupe.py` publishes the result as `label_method`.

THE SIX METHODS (schema/incident.schema.json `$defs.label_method_value`; DATA_DICTIONARY.md):
  source-provided  copied from the row's input record without a pipeline rule, table or
                   default choosing it. Includes a 1:1 rename of the same attribute into our
                   vocabulary (NVD/GHSA qualitative severity, AIRI's 0-3 severity, MITRE's own
                   case-study techniques, ATLAS's incident/exercise type). For the hand-curated
                   input files (HAND_CURATED below) the "source" is that committed file; the
                   method says nothing about how its author chose the value.
  rule             chosen by a deterministic rule over the row's own content: a keyword or
                   regex over text, a name pattern, a condition on other fields, or a
                   per-source constant that is an assessment (every NVD row is a
                   vulnerability-disclosure).
  mapping-table    looked up in a crosswalk from ANOTHER label or upstream category value:
                   OWASP->ATLAS/NIST, attack_vector->OWASP, CWE->attack_vector, ATLAS
                   technique->tactic, AIAAIC ethical issue->OWASP, AIRI subdomain->OWASP, ...
  default          the pipeline cannot show that any source, rule or table chose the value:
                   a fallback branch ("Medium", "other", corpus "security" when no keyword fired) or an
                   unconditional placeholder that fires on every row regardless of content
                   (the CVE ingest's LLM04/ASI04, a per-source constant severity).
  override         set by data/curation_overrides.json (a durable human decision).
  assisted         reserved for model-proposed labels applied through the override path
                   (plan C4). NO code path emits it yet.

GRANULARITY. Scalars (severity, attack_vector, category, corpus, quality_tier) carry one
method. List fields carry one method PER VALUE, as an array index-aligned with the field's
own array (`label_method.owasp_llm[i]` is the method of `owasp_llm[i]`). Per value, because
the rows mix paths inside one list (a CVE row's LLM04 is a default, its LLM10 comes from
the attack_vector table); an aligned array rather than a {code: method} map, because a map
keyed by code values is a struct with one column per distinct code in Arrow/HF/SQL.

ASSIGNMENT SEMANTICS.
  * Within one row's build, the FIRST code path that assigns a value fixes its method; a later
    additive path that re-asserts an existing value does not change it (fill_taxonomy adding
    T0051 that the source already carried leaves it source-provided). An override REPLACES.
  * When two input rows merge (merge_into), a value carried by both keeps the STRONGER method
    (STRENGTH below): the value is supported by that path on at least one member row.
  * Where a committed input cannot tell two paths apart (the deciding text is not committed,
    e.g. OECD/AIAAIC narrative), the WEAKER method is recorded, so it can under-claim.
    One exception: an NVD severity on a row with a CVSS score is source-provided even
    when the ingest derived it from the score's band (NVD gave no baseSeverity). Every
    case is listed in the C1 delta doc section 4.

Pure, deterministic, offline. No network, no model call. The CVE-family and AIAAIC
ethical tables are read live from the ingest modules; the few rules re-stated here (the
AIAAIC headline keywords, the ATLAS vector triggers) are pinned to the ingest code by
tests/test_label_method.py, so a drift fails a test rather than mislabelling.
"""
from __future__ import annotations

METHODS = ("source-provided", "rule", "mapping-table", "default", "override", "assisted")
# Order used to combine (stronger wins on merge) and to resolve ambiguity (weaker recorded).
STRENGTH = {"default": 0, "mapping-table": 1, "rule": 2, "assisted": 3,
            "source-provided": 4, "override": 5}

SCALAR_FIELDS = ("severity", "attack_vector", "category", "corpus", "quality_tier")
LIST_FIELDS = ("owasp_llm", "owasp_asi", "owasp_dsgai", "nist_ai_rmf",
               "mitre_atlas", "mitre_atlas_tactics", "maestro_layers")
LABEL_FIELDS = SCALAR_FIELDS + LIST_FIELDS

TRACK = "_lm"            # internal per-row tracker; stripped before output
LEGACY_KEY = "_label_method"  # what scripts/parse_existing.py writes on legacy rows


class LabelProvenanceError(SystemExit):
    """A labelled value with no recorded method, or a method outside METHODS."""


def _check_method(method: str) -> str:
    if method not in STRENGTH:
        raise LabelProvenanceError(f"[FATAL] label_method: {method!r} is not one of {METHODS}")
    return method


# ---------------------------------------------------------------------------
# Tracker primitives (no-ops on an entry that carries no tracker, so unit tests that
# exercise normalize_entry/fill_taxonomy/merge_into on bare dicts see no new key)
# ---------------------------------------------------------------------------
def active(entry: dict) -> bool:
    return TRACK in entry


def start(entry: dict) -> dict:
    return entry.setdefault(TRACK, {})


def set_scalar(entry: dict, field: str, method: str) -> None:
    if active(entry):
        entry[TRACK][field] = _check_method(method)


def note_values(entry: dict, field: str, method: str) -> None:
    """Additive path: every current value of `field` without a method gets `method`."""
    if not active(entry):
        return
    _check_method(method)
    slot = entry[TRACK].setdefault(field, {})
    for v in entry.get(field) or []:
        slot.setdefault(_key(v), method)


def replace_values(entry: dict, field: str, method: str) -> None:
    """Replacing path (an override): every current value of `field` gets `method`."""
    if not active(entry):
        return
    _check_method(method)
    entry[TRACK][field] = {_key(v): method for v in entry.get(field) or []}


def rename_values(entry: dict, field: str, renames: dict[str, str]) -> None:
    """A pure id translation (pinned ATLAS release) keeps the value's method."""
    if not active(entry) or not renames:
        return
    slot = entry[TRACK].get(field) or {}
    out: dict = {}
    for v, m in slot.items():
        nv = renames.get(v, v)
        if nv in out:
            out[nv] = m if STRENGTH[m] > STRENGTH[out[nv]] else out[nv]
        else:
            out[nv] = m
    entry[TRACK][field] = out


def merge_tracks(target: dict, src: dict, severity_from_src: bool, severity_equal: bool) -> None:
    """merge_into(): list values union with the stronger method; severity follows the value."""
    if not (active(target) and active(src)):
        return
    t, s = target[TRACK], src[TRACK]
    for f in LIST_FIELDS:
        sv = s.get(f) or {}
        tv = t.setdefault(f, {})
        for v, m in sv.items():
            if v not in tv or STRENGTH[m] > STRENGTH[tv[v]]:
                tv[v] = m
    if "severity" in s:
        if severity_from_src or "severity" not in t:
            t["severity"] = s["severity"]
        elif severity_equal and STRENGTH[s["severity"]] > STRENGTH[t["severity"]]:
            t["severity"] = s["severity"]


def _key(v) -> str:
    # Label list values are strings; a non-string (none today) is keyed by its JSON text.
    if isinstance(v, str):
        return v
    import json
    return json.dumps(v, sort_keys=True, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Publication
# ---------------------------------------------------------------------------
def finalize(entry: dict) -> dict | None:
    """Build the published `label_method` from the tracker, restricted to the row's FINAL
    values, and remove the tracker. Fails closed: a labelled value with no method raises.

    Returns None (and publishes nothing) only for a retained prior that was carried verbatim
    without a published label_method; see DATA_DICTIONARY.md `label_method`."""
    lm = entry.pop(TRACK, None)
    if lm is None:
        if entry.get("source_status") == "retained":
            return entry.get("label_method")
        raise LabelProvenanceError(
            f"[FATAL] label_method: {entry.get('id') or entry.get('source_ids')} reached output "
            "with no label provenance tracker (a code path built a row outside normalize_entry / "
            "the legacy loader)")
    out: dict = {}
    for f in SCALAR_FIELDS:
        val = entry.get(f)
        if val in (None, ""):
            continue
        m = lm.get(f)
        if m is None:
            raise LabelProvenanceError(
                f"[FATAL] label_method: {entry.get('id')} {f}={val!r} has no recorded method")
        out[f] = _check_method(m)
    for f in LIST_FIELDS:
        vals = entry.get(f) or []
        if not vals:
            continue
        slot = lm.get(f) or {}
        methods = []
        for v in vals:
            m = slot.get(_key(v))
            if m is None:
                raise LabelProvenanceError(
                    f"[FATAL] label_method: {entry.get('id')} {f} value {v!r} has no recorded method")
            methods.append(_check_method(m))
        out[f] = methods
    return out


def adopt_published(entry: dict) -> None:
    """A retained prior carried verbatim: turn its published label_method back into a
    tracker, so the ATLAS refresh / delete-override paths keep it aligned. A prior with no
    published label_method gets no tracker (finalize then leaves it without one)."""
    pub = entry.pop("label_method", None)
    if not isinstance(pub, dict):
        return
    lm = start(entry)
    for f in SCALAR_FIELDS:
        if f in pub:
            lm[f] = pub[f]
    for f in LIST_FIELDS:
        vals = entry.get(f) or []
        ms = pub.get(f) or []
        if len(ms) == len(vals):
            lm[f] = {_key(v): m for v, m in zip(vals, ms)}


# ---------------------------------------------------------------------------
# Ingest attribution: which kind of code path, inside the INGEST script that wrote
# ingest/<file>.json, produced each value. The ingest outputs are committed snapshots
# (their scripts need the network), so the method is attributed here from the ingest
# code, per file, never by re-fetching.
# ---------------------------------------------------------------------------
# Input files with no producing script: hand-curated (SOURCE_LICENSES.md 1.7/1.8 and
# the 2026-05-12 initial dataset). Values are taken as written -> source-provided.
HAND_CURATED = frozenset({
    "aiaaic_incidents.json", "aiid_incidents.json", "arxiv_incidents.json",
    "atlas_incidents.json", "avid_owasp_incidents.json", "cve_incidents.json",
    "research_incidents.json", "threat_reports_incidents.json",
})

# The CVE-family and AIAAIC tables are read LIVE from the ingest scripts (merge_and_dedupe.py
# already imports ingest_cve_nvd_expanded), so they cannot drift from the code they describe.
try:
    import ingest_cve_nvd_expanded as _cve
    import ingest_aiaaic_sheet as _aiaaic
except ImportError:  # pragma: no cover - script path fallback
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parent))
    import ingest_cve_nvd_expanded as _cve
    import ingest_aiaaic_sheet as _aiaaic

_CVE_FIELDS = ("owasp_llm", "owasp_asi", "mitre_atlas")
# Text that fires every keyword branch of map_owasp_and_atlas (credential / training data /
# model+poison), measured against a vector that drops the defaults so ASI04's keyword
# branch is visible too.
_CVE_KEYWORD_PROBE = "credential training data model poison"
_CVE_NO_VECTOR = "__no-vector__"


def _cve_split(vec: str) -> dict[str, tuple[set, set, set]]:
    """Per field: (defaults surviving for this vector, vector-cell values, keyword values)."""
    hit = _CVE_SPLIT_CACHE.get(vec)
    if hit is None:
        none_base = dict(zip(_CVE_FIELDS, _cve.map_owasp_and_atlas("", _CVE_NO_VECTOR)))
        base = dict(zip(_CVE_FIELDS, _cve.map_owasp_and_atlas("", vec)))
        pi_base = dict(zip(_CVE_FIELDS, _cve.map_owasp_and_atlas("", "prompt-injection")))
        pi_kw = dict(zip(_CVE_FIELDS, _cve.map_owasp_and_atlas(_CVE_KEYWORD_PROBE, "prompt-injection")))
        hit = {}
        for f in _CVE_FIELDS:
            defaults = set(none_base[f]) & set(base[f])
            hit[f] = (defaults, set(base[f]) - defaults, set(pi_kw[f]) - set(pi_base[f]))
        _CVE_SPLIT_CACHE[vec] = hit
    return hit


_CVE_SPLIT_CACHE: dict = {}


def _aiaaic_ethical_table() -> dict[str, tuple[tuple, tuple]]:
    """ETHICAL_TO_OWASP_* keyed by the normalized tag the row persists
    (`aiaaic_ethical_tags`), via the ingest's own AIAAIC_ETHICAL_TAG_VOCAB."""
    out: dict = {}
    for key in set(_aiaaic.ETHICAL_TO_OWASP_LLM) | set(_aiaaic.ETHICAL_TO_OWASP_ASI):
        tag = _aiaaic.AIAAIC_ETHICAL_TAG_VOCAB.get(key.lower()) or _aiaaic.normalize_ethical_tag(key)
        out[tag] = (tuple(_aiaaic.ETHICAL_TO_OWASP_LLM.get(key, ())),
                    tuple(_aiaaic.ETHICAL_TO_OWASP_ASI.get(key, ())))
    return out


AIAAIC_ETHICAL = _aiaaic_ethical_table()


def _aiaaic_headline(title: str) -> tuple[set, set]:
    h = (title or "").lower()
    llm: set = set()
    asi: set = set()
    if "deepfake" in h or "voice clone" in h or "imperson" in h:
        llm.add("LLM07")
        asi.add("ASI09")
    if "prompt inject" in h or "jailbreak" in h:
        llm.add("LLM01")
        asi.add("ASI01")
    if "data leak" in h or "data breach" in h or "exfil" in h:
        llm.add("LLM02")
        asi.add("ASI03")
    return llm, asi


# scripts/ingest_external.py::ingest_atlas: technique-driven attack_vector selection.
ATLAS_VECTOR_TRIGGERS = ("AML.T0051", "AML.T0054", "AML.T0010", "AML.T0050", "AML.T0066",
                         "AML.T0018", "AML.T0020", "AML.T0024", "AML.T0043")


class _Unexplained(Exception):
    pass


def _cve_list(field: str, value: str, raw: dict) -> str:
    vec = (raw.get("attack_vector") or "other").strip().lower()
    defaults, cells, keywords = _cve_split(vec)[field]
    if value in defaults:
        return "default"
    if value in cells:
        return "mapping-table"
    if value in keywords:
        return "rule"
    raise _Unexplained(f"{field}={value!r} (attack_vector {vec!r})")


def _attr_cve_family(field: str, value, raw: dict, ctx: dict) -> str:
    """ingest_cve_nvd_expanded.py (NVD / GHSA / OSV paths), ingest_cvelistv5.py, ingest_avid.py."""
    if field in ("owasp_llm", "owasp_asi", "mitre_atlas"):
        return _cve_list(field, value, raw)
    if field == "severity":
        # The ingest keeps the FIRST path's record and only unions later paths' tags and
        # references into it (main(), Phase 2/3), so the creating path decides severity:
        # NVD rows carry the "nvd" tag; OSV-created rows carry `osv_id`; the rest are GHSA.
        tags = set(raw.get("tags") or [])
        if "nvd" in tags:
            if raw.get("cvss_score") is not None:
                return "source-provided"         # NVD/CNA baseSeverity (or its CVSS band)
            return "default"                     # `severity or "Medium"` (nvd_to_record)
        if raw.get("osv_id"):
            return "default"                     # osv_to_record: constant "Medium"
        if raw.get("ghsa_id"):
            # ghsa_to_record: GHSA's own rating, title-cased; "Medium" only as the fallback
            # (GHSA's scale is LOW/MODERATE/HIGH/CRITICAL; MODERATE is renamed in merge).
            return "default" if raw.get("severity") == "Medium" else "source-provided"
        # cvelistv5 / AVID: the record's CVSS baseSeverity when the row has one; a row
        # without it reaches merge with no severity (normalize_entry's default).
        return "source-provided"
    if field in ("category", "attack_vector", "quality_tier"):
        return "rule"                            # per-path constant / infer_attack_vector / D43 auto
    raise _Unexplained(field)


def _attr_oecd(field: str, value, raw: dict, ctx: dict) -> str:
    """ingest_oecd_aim.py: KEYWORD_TO_OWASP (:76), severity lists (:927), classify_corpus_signal."""
    if field in ("owasp_llm", "owasp_asi", "attack_vector", "category"):
        return "rule"
    if field == "severity":
        return "default" if value == "Medium" else "rule"
    if field == "corpus":
        if value == "ai-harm":
            return "rule"
        # "security" is both a keyword hit and the fall-through. The deciding narrative is
        # not committed; a security keyword in the committed title or tags proves the hit.
        text = ((raw.get("title") or "") + " " + " ".join(raw.get("tags") or [])).lower()
        kws = ctx.get("security_keywords") or ()
        return "rule" if any(k in text for k in kws) else "default"
    raise _Unexplained(field)


def _attr_aiid_scrape(field: str, value, raw: dict, ctx: dict) -> str:
    """ingest_aiid_snapshot.py via scrape_aiid.py TAXONOMY_RULES / severity_for."""
    if field in ("owasp_llm", "owasp_asi", "mitre_atlas", "attack_vector", "category"):
        return "rule"
    if field == "severity":
        return "default" if value == "Medium" else "rule"
    raise _Unexplained(field)


def _attr_aiid_oecd_bridge(field: str, value, raw: dict, ctx: dict) -> str:
    """ingest_external.py::ingest_aiid_oecd_bridge placeholders."""
    if field == "severity":
        return "default"
    if field == "category":
        return "rule"
    raise _Unexplained(field)


def _attr_airi(field: str, value, raw: dict, ctx: dict) -> str:
    """ingest_airi_navigator.py: SUBDOMAIN_MAP / SEVERITY_MAP (AIRI's own 0-3 severity)."""
    if field in ("owasp_llm", "owasp_asi", "attack_vector"):
        return "mapping-table"
    if field == "severity":
        # "Medium" is AIRI severity 1 OR the fallback for a missing one; the cell is not
        # committed, so the weaker method is recorded.
        return "default" if value == "Medium" else "source-provided"
    if field == "category":
        return "rule"
    raise _Unexplained(field)


def _attr_aiaaic_sheet(field: str, value, raw: dict, ctx: dict) -> str:
    """ingest_aiaaic_sheet.py: ETHICAL_TO_OWASP_* then headline rules; CONSEQUENCE_TO_SEVERITY."""
    if field in ("owasp_llm", "owasp_asi"):
        idx = 0 if field == "owasp_llm" else 1
        eth: set = set()
        for t in raw.get("aiaaic_ethical_tags") or []:
            eth.update(AIAAIC_ETHICAL.get(t, ((), ()))[idx])
        head = _aiaaic_headline(raw.get("title") or "")[idx]
        if value in head and value not in eth:
            return "rule"
        if value in eth:
            return "mapping-table"   # ethical path runs first; also covers a headline re-assert
        raise _Unexplained(f"{field}={value!r}")
    if field == "severity":
        # Critical/High come only from the consequence table; "Medium" is a table cell OR the
        # fallback, and the consequence cell is not committed -> weaker.
        return "default" if value == "Medium" else "mapping-table"
    if field in ("attack_vector", "category"):
        return "rule"
    raise _Unexplained(field)


def _attr_hackingincidents(field: str, value, raw: dict, ctx: dict) -> str:
    """ingest_hackingincidents.py: ROLE_VECTOR (ledger role -> vector), explicit corpus/tier."""
    if field == "attack_vector":
        return "mapping-table"
    if field in ("corpus", "quality_tier", "category"):
        return "rule"
    raise _Unexplained(field)


def _attr_swarmproof(field: str, value, raw: dict, ctx: dict) -> str:
    """ingest_swarmproof.py: category from the record's incident_type (and whether it carries a CVE),
    explicit quality_tier. No upstream label is carried: severity is the build default, attack_vector
    and corpus come from our own classifiers (normalize_entry / step 5), and no OWASP / ATLAS / NIST
    code is emitted, so there is nothing else to attribute."""
    if field in ("category", "quality_tier"):
        return "rule"
    raise _Unexplained(field)


def _attr_name_rules(field: str, value, raw: dict, ctx: dict) -> str:
    """ingest_external.py garak / promptfoo: codes and vector from the probe/plugin NAME."""
    if field in ("owasp_llm", "owasp_asi", "attack_vector", "category"):
        return "rule"
    if field == "severity":
        return "default"                         # constant "Medium"
    raise _Unexplained(field)


def _attr_atlas_full(field: str, value, raw: dict, ctx: dict) -> str:
    """ingest_external.py::ingest_atlas: MITRE's own procedure techniques/tactics."""
    if field in ("mitre_atlas", "mitre_atlas_tactics", "category"):
        return "source-provided"
    if field in ("owasp_llm", "owasp_asi"):
        return "mapping-table"                   # ATLAS_TECH_TO_LLM / _ASI
    if field == "severity":
        return "default" if value == "High" else "rule"   # constant "High"; keyword -> Critical
    if field == "attack_vector":
        techs = raw.get("mitre_atlas") or []
        hit = any(t == p or t.startswith(p + ".") for t in techs for p in ATLAS_VECTOR_TRIGGERS)
        return "mapping-table" if hit else "default"      # base "adversarial-input"
    raise _Unexplained(field)


def _attr_redteam(field: str, value, raw: dict, ctx: dict) -> str:
    """ingest_redteam_benchmarks.py: a hand-written BENCHMARKS table."""
    if field == "severity":
        return "default"                         # constant "Medium"
    if field == "category":
        return "rule"
    return "source-provided"


def _attr_wave12_arxiv(field: str, value, raw: dict, ctx: dict) -> str:
    """ingest_arxiv_oaipmh.py: constant category, D43 `auto`."""
    if field in ("category", "quality_tier"):
        return "rule"
    raise _Unexplained(field)


def _attr_cve_ai_curated(field: str, value, raw: dict, ctx: dict) -> str:
    """ingest_external.py CVE-AI path (0 rows committed): score-substring severity rule."""
    return "rule"


def _attr_hand_curated(field: str, value, raw: dict, ctx: dict) -> str:
    return "source-provided"


INGEST_ATTRIBUTION = {
    "cve_nvd_expanded.json": _attr_cve_family,
    "wave12_cvelistv5.json": _attr_cve_family,
    "wave12_avid.json": _attr_cve_family,
    "oecd_aim_full_incidents.json": _attr_oecd,
    "aiid_full.json": _attr_aiid_scrape,
    "aiid_oecd_relationships.json": _attr_aiid_oecd_bridge,
    "airi_navigator_incidents.json": _attr_airi,
    "aiaaic_sheet_incidents.json": _attr_aiaaic_sheet,
    "wave13_hackingincidents.json": _attr_hackingincidents,
    "wave14_swarmproof.json": _attr_swarmproof,
    "garak_probes.json": _attr_name_rules,
    "promptfoo_plugins.json": _attr_name_rules,
    "atlas_full.json": _attr_atlas_full,
    "redteam_benchmarks.json": _attr_redteam,
    "wave12_arxiv.json": _attr_wave12_arxiv,
    "cve_ai_curated.json": _attr_cve_ai_curated,
    **{name: _attr_hand_curated for name in HAND_CURATED},
}


def ingest_attribution(source_file: str):
    """The attribution function for an ingest file. An undeclared file is read as a
    hand-curated input (source-provided); tests/test_label_method.py fails if any
    committed ingest/*.json row file is undeclared, so this fallback is for fixtures."""
    return INGEST_ATTRIBUTION.get(source_file, _attr_hand_curated)


def init_from_ingest(entry: dict, source_file: str, raw: dict, origins: dict, ctx: dict) -> None:
    """Called by normalize_entry() once the entry is built, before fill_taxonomy().

    `origins` says how normalize_entry itself set three fields: "raw" (copied from the
    ingest row, attributed below), "default" (its own fallback) or, for attack_vector,
    "rule" (merge's classifier ran because the row had none)."""
    attr = ingest_attribution(source_file)
    lm = start(entry)

    def one(field: str, value) -> str:
        try:
            return _check_method(attr(field, value, raw, ctx))
        except _Unexplained as exc:
            raise LabelProvenanceError(
                f"[FATAL] label_method: ingest/{source_file} row {raw.get('source_id')!r}: no "
                f"attribution for {exc} -- the ingest script's label code changed; update "
                "scripts/label_provenance.py") from None

    for f in ("severity", "category", "attack_vector"):
        o = origins.get(f, "raw")
        if o == "raw":
            lm[f] = one(f, entry[f])
        else:
            lm[f] = _check_method(o)
    for f in ("corpus", "quality_tier"):
        if entry.get(f) not in (None, ""):
            lm[f] = one(f, entry[f])
    for f in LIST_FIELDS:
        slot = lm.setdefault(f, {})
        for v in entry.get(f) or []:
            slot.setdefault(_key(v), one(f, v))


def init_from_legacy(entry: dict) -> None:
    """Legacy rows: scripts/parse_existing.py records the method at each assigning line
    (LEGACY_KEY): a method string per scalar, and per list field either {value: method} or
    one method string for the whole field. Strict when present: a labelled value it does not
    cover fails the build. A legacy row WITHOUT it (a test fixture built by hand) is read as
    hand-curated input: source-provided."""
    given = entry.pop(LEGACY_KEY, None)
    lm = start(entry)
    strict = given is not None
    given = given or {}

    def pick(field, value, g):
        m = g if isinstance(g, str) else (g or {}).get(_key(value)) if isinstance(g, dict) else None
        if m is None:
            if strict:
                raise LabelProvenanceError(
                    f"[FATAL] label_method: legacy row {entry.get('id')!r} {field}={value!r} has no "
                    "method from scripts/parse_existing.py")
            m = "source-provided"
        return _check_method(m)

    for f in SCALAR_FIELDS:
        if entry.get(f) not in (None, ""):
            lm[f] = pick(f, entry[f], given.get(f))
    for f in LIST_FIELDS:
        lm[f] = {_key(v): pick(f, v, given.get(f)) for v in entry.get(f) or []}
