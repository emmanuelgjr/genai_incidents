"""C1 (plan Track C / WS3): per-label provenance, `label_method`.

Three kinds of check, each with an input that makes it fail (working agreement 6):

* COVERAGE (fails closed in the build): a labelled value with no method, or a method
  outside the six-value enum, stops `merge_and_dedupe.main()`; `validate.check_label_method`
  and the schema reject the same shapes in a published file. Proven by fixtures and by a
  build with one assignment removed.
* CODE PATHS: a tmp build over hand-written ingest rows asserts the method each path
  records (NVD/GHSA/OSV severity, the CVE codes, the vector table, fill_taxonomy,
  the classifiers, an override, a merge, a retained prior).
* INDEPENDENT DERIVATION: over the committed corpus, expected methods are re-derived from the
  raw inputs (ingest/*.json joined to rows by source id, data/curation_overrides.json) by
  rules that do not call scripts/label_provenance.py, and compared row by row.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import jsonschema
import pytest

import label_provenance as lp
import merge_and_dedupe as m
import validate as v

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schema" / "incident.schema.json").read_text(encoding="utf-8"))
CVE_FAMILY = ("cve_nvd_expanded.json", "wave12_cvelistv5.json", "wave12_avid.json")


# ---------------------------------------------------------------------------
# Schema <-> module agreement
# ---------------------------------------------------------------------------
def test_schema_enum_and_fields_match_the_writer():
    assert tuple(SCHEMA["$defs"]["label_method_value"]["enum"]) == lp.METHODS
    props = SCHEMA["properties"]["label_method"]["properties"]
    assert set(props) == set(lp.LABEL_FIELDS)
    for f in lp.SCALAR_FIELDS:
        assert props[f] == {"$ref": "#/$defs/label_method_value"}
    for f in lp.LIST_FIELDS:
        assert props[f]["type"] == "array" and props[f]["minItems"] == 1


# ---------------------------------------------------------------------------
# Coverage on the committed corpus + valid/invalid fixtures for the validator rule
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def corpus():
    return json.loads((ROOT / "data" / "incidents.json").read_text(encoding="utf-8"))


def test_committed_corpus_has_full_coverage(corpus):
    assert v.check_label_method(corpus) == []
    missing = [e for e in corpus["incidents"] if "label_method" not in e]
    assert all(e.get("source_status") == "retained" for e in missing)
    used = Counter(m_ for e in corpus["incidents"] for x in (e.get("label_method") or {}).values()
                   for m_ in (x if isinstance(x, list) else [x]))
    assert set(used) <= set(lp.METHODS)


def _row(**kw):
    base = {
        "id": "INC-99999", "title": "t", "date": "2026", "year": 2026, "category": "research",
        "description": "d" * 30, "severity": "Medium", "attack_vector": "other",
        "corpus": "security", "quality_tier": "reviewed",
        "owasp_llm": ["LLM01", "LLM10"], "owasp_asi": [], "references": [{"url": "https://x"}],
        "label_method": {"severity": "default", "attack_vector": "default", "category": "rule",
                         "corpus": "default", "quality_tier": "rule",
                         "owasp_llm": ["source-provided", "mapping-table"]},
    }
    base.update(kw)
    return base


def test_validator_accepts_a_valid_row():
    assert v.check_label_method({"incidents": [_row()]}) == []


@pytest.mark.parametrize("mutate, needle", [
    (lambda r: r["label_method"]["owasp_llm"].pop(), "1 method(s) for 2 value(s)"),
    (lambda r: r["label_method"].pop("severity"), "severity missing for a set value"),
    (lambda r: r["label_method"].__setitem__("owasp_asi", ["rule"]), "owasp_asi present for an empty field"),
    (lambda r: r.pop("label_method"), "label_method missing"),
])
def test_validator_rejects_each_invalid_shape(mutate, needle):
    r = _row()
    mutate(r)
    problems = v.check_label_method({"incidents": [r]})
    assert any(needle in p for p in problems), problems


def test_retained_prior_without_label_method_is_the_only_exemption():
    r = _row(source_status="retained")
    r.pop("label_method")
    assert v.check_label_method({"incidents": [r]}) == []


def test_schema_rejects_a_method_outside_the_enum():
    sub = {"$defs": SCHEMA["$defs"], **SCHEMA["properties"]["label_method"]}
    jsonschema.Draft202012Validator(sub).validate(_row()["label_method"])
    bad = _row()["label_method"]
    bad["severity"] = "guessed"
    assert list(jsonschema.Draft202012Validator(sub).iter_errors(bad))


def test_finalize_fails_closed_on_a_value_without_a_method():
    e = {"id": "X", "severity": "Medium", "owasp_llm": ["LLM01"]}
    lp.start(e)
    lp.set_scalar(e, "severity", "default")
    with pytest.raises(lp.LabelProvenanceError, match="owasp_llm value 'LLM01'"):
        lp.finalize(e)
    with pytest.raises(lp.LabelProvenanceError, match="not one of"):
        lp.set_scalar({lp.TRACK: {}}, "severity", "guessed")


def test_finalize_refuses_a_fresh_row_with_no_tracker():
    with pytest.raises(lp.LabelProvenanceError, match="no label provenance tracker"):
        lp.finalize({"id": "X", "severity": "Medium"})


def test_every_committed_ingest_row_file_is_declared():
    """An undeclared ingest file would be read as hand-curated (source-provided); for a
    scripted ingest that over-claims. Every committed row file must be declared."""
    undeclared = []
    for p in sorted((ROOT / "ingest").glob("*.json")):
        if m.load_source(p) and p.name not in lp.INGEST_ATTRIBUTION:
            undeclared.append(p.name)
    assert undeclared == []


def test_aiaaic_headline_rules_match_the_ingest():
    """label_provenance re-states the AIAAIC headline rules; pin them to the ingest code by
    running the ingest's own normalize_row on headlines that fire each rule."""
    import ingest_aiaaic_sheet as a
    keys = ["id", "headline", "occurred", "country", "developer", "deployer", "system",
            "technology", "purpose", "trigger", "ethical", "jurisdiction", "sector",
            "harm_indiv", "harm_societal", "harm_env", "consequence", "response", "summary"]
    col = {k: i for i, k in enumerate(keys)}
    for headline in ("Deepfake chatbot scam", "Chatbot prompt injection attack",
                     "Chatbot data breach exposes users", "Chatbot gives bad advice"):
        cells = {k: "" for k in keys}
        cells.update(id="AIAAIC9999", headline=headline, occurred="2024",
                     technology="Chatbot; Generative AI", ethical="Security")
        row = a.normalize_row([cells[k] for k in keys], col)
        assert row is not None, headline   # the probe must reach the label code
        el, ea = lp.AIAAIC_ETHICAL.get("security", ((), ()))
        hl, ha = lp._aiaaic_headline(headline)
        assert set(row["owasp_llm"]) == set(el) | hl, headline
        assert set(row["owasp_asi"]) == set(ea) | ha, headline


def test_atlas_vector_triggers_match_the_committed_case_studies():
    """Rows whose techniques hit no trigger must carry the ingest's base vector."""
    rows = json.loads((ROOT / "ingest" / "atlas_full.json").read_text(encoding="utf-8"))
    for r in rows:
        techs = r.get("mitre_atlas") or []
        hit = any(t == p or t.startswith(p + ".") for t in techs for p in lp.ATLAS_VECTOR_TRIGGERS)
        if not hit:
            assert r["attack_vector"] == "adversarial-input", r["source_id"]


# ---------------------------------------------------------------------------
# Code paths, end to end through main() on a tmp tree
# ---------------------------------------------------------------------------
def _setup(tmp_path, monkeypatch):
    data = tmp_path / "data"
    ingest = tmp_path / "ingest"
    data.mkdir(exist_ok=True)
    ingest.mkdir(exist_ok=True)
    # A fresh tmp build numbers rows from INC-00001; the real issue-88 exclude list names
    # INC-00004, which would purge whichever fixture row lands there.
    monkeypatch.setattr(m, "ISSUE88_EXCLUDE", set())
    monkeypatch.setattr(m, "DATA", data)
    monkeypatch.setattr(m, "INGEST", ingest)
    monkeypatch.setattr(m, "DEPRECATIONS_PATH", data / "id_deprecations.json")
    monkeypatch.setattr(m, "CURATION_OVERRIDES_PATH", data / "curation_overrides.json")
    monkeypatch.setattr(m, "SOURCE_FRESHNESS_PATH", data / "source_freshness.json")
    monkeypatch.setattr(m, "RULED_DEPRECATION_APPENDS_PATHS", (data / "ruled_appends.json",))
    monkeypatch.setenv("MERGE_ALLOW_MISSING_LEGACY", "1")
    monkeypatch.setattr(m, "SPLIT_AUTHORIZATION_PATH", data / "split_authorization.json")
    return data, ingest


DESC = "A long enough description of a vulnerability in an AI serving framework."


def _cve_rows():
    nvd = {"source_id": "CVE-2099-0001", "cve_id": "CVE-2099-0001", "title": "NVD row one",
           "year": 2099, "date": "2099-01", "category": "vulnerability-disclosure",
           "description": DESC, "attack_vector": "rce", "severity": "Critical",
           "cvss_score": 9.8, "owasp_llm": ["LLM04", "LLM10"], "owasp_asi": ["ASI04", "ASI05"],
           "mitre_atlas": ["AML.T0050"], "nist_ai_rmf": [], "tags": ["cve", "nvd"],
           "references": [{"url": "https://nvd.nist.gov/vuln/detail/CVE-2099-0001"}]}
    nvd_nocvss = {**nvd, "source_id": "CVE-2099-0002", "cve_id": "CVE-2099-0002",
                  "title": "NVD row two", "severity": "Medium", "cvss_score": None,
                  "references": [{"url": "https://nvd.nist.gov/vuln/detail/CVE-2099-0002"}]}
    ghsa = {**nvd, "source_id": "CVE-2099-0003", "cve_id": "CVE-2099-0003", "title": "GHSA row",
            "ghsa_id": "GHSA-xxxx-xxxx-xxxx", "severity": "Moderate", "tags": ["cve", "ghsa"],
            "references": [{"url": "https://github.com/advisories/GHSA-xxxx-xxxx-xxxx"}]}
    osv = {**nvd, "source_id": "PYSEC-2099-1", "cve_id": None, "title": "OSV row",
           "osv_id": "PYSEC-2099-1", "severity": "Medium", "cvss_score": None, "tags": ["osv"],
           "references": [{"url": "https://osv.dev/vulnerability/PYSEC-2099-1"}]}
    agent = {**nvd, "source_id": "CVE-2099-0004", "cve_id": "CVE-2099-0004", "title": "Agent row",
             "description": "A flaw in an MCP server lets a remote attacker run commands.",
             "references": [{"url": "https://nvd.nist.gov/vuln/detail/CVE-2099-0004"}]}
    return [nvd, nvd_nocvss, ghsa, osv, agent]


def _hand_rows():
    same_cve = {"source_id": "RES-hand-1", "cve_ids": ["CVE-2099-0002"], "title": "Hand row",
                "year": 2099, "date": "2099-02", "category": "research", "description": DESC,
                "attack_vector": "rce", "severity": "Medium", "owasp_llm": ["LLM10"],
                "references": [{"url": "https://example.org/hand-1"}]}
    plain = {"source_id": "RES-hand-2", "title": "A plain unremarkable event", "year": 2099,
             "date": "2099-03", "description": "Something happened with a system and nobody knew why.",
             "references": [{"url": "https://example.org/hand-2"}]}
    overridden = {"source_id": "RES-hand-3", "title": "Prompt injection in an assistant",
                  "year": 2099, "date": "2099-04", "severity": "Low",
                  "description": "An indirect prompt injection hijacked the assistant's tools.",
                  "references": [{"url": "https://example.org/hand-3"}]}
    return [same_cve, plain, overridden]


def _build(tmp_path, monkeypatch, cve_rows=None, hand_rows=None, overrides=None):
    data, ingest = _setup(tmp_path, monkeypatch)
    (ingest / "cve_nvd_expanded.json").write_text(json.dumps(cve_rows if cve_rows is not None else _cve_rows()), encoding="utf-8")
    (ingest / "research_incidents.json").write_text(json.dumps(hand_rows if hand_rows is not None else _hand_rows()), encoding="utf-8")
    ov = overrides if overrides is not None else {
        "RES-hand-3": {"_note": "test", "severity": "High", "owasp_llm": ["LLM02"]}}
    (data / "curation_overrides.json").write_text(json.dumps({"overrides": ov}), encoding="utf-8")
    m.main()
    out = json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    return data, {s: e for e in out["incidents"] for s in e["source_ids"]}


def _methods(e, field):
    lm = e["label_method"]
    vals = e.get(field) or []
    return dict(zip(vals, lm[field])) if field in lp.LIST_FIELDS else lm.get(field)


def test_build_records_the_method_of_each_code_path(tmp_path, monkeypatch):
    _, rows = _build(tmp_path, monkeypatch)
    nvd = rows["CVE-2099-0001"]
    assert _methods(nvd, "severity") == "source-provided"            # NVD baseSeverity
    assert nvd["owasp_llm"] == nvd["owasp_asi"] == []                # stored codes are re-derived (U4)
    atlas = _methods(nvd, "mitre_atlas")
    assert atlas["AML.T0050"] == "mapping-table"                     # vector cell
    assert set(atlas.values()) == {"mapping-table"}
    agent = rows["CVE-2099-0004"]
    assert _methods(agent, "owasp_asi") == {"ASI05": "rule"}         # vector + agentic text
    assert set(_methods(agent, "nist_ai_rmf").values()) == {"mapping-table"}
    assert set(_methods(nvd, "mitre_atlas_tactics").values()) == {"mapping-table"}
    assert _methods(nvd, "attack_vector") == "rule"
    assert _methods(nvd, "category") == "rule"
    assert _methods(nvd, "quality_tier") == "rule"
    assert _methods(nvd, "corpus") == "rule"                         # has cve_ids

    ghsa = rows["CVE-2099-0003"]
    assert ghsa["severity"] == "Medium" and _methods(ghsa, "severity") == "source-provided"
    assert _methods(rows["PYSEC-2099-1"], "severity") == "default"   # OSV constant

    merged = rows["CVE-2099-0002"]
    assert merged is rows["RES-hand-1"]                              # one row, two members
    # NVD "Medium" is a default (no CVSS); the hand row's "Medium" is source-provided;
    # equal severities keep the stronger method.
    assert merged["severity"] == "Medium" and _methods(merged, "severity") == "source-provided"
    # T0050 is on both members: a table on the NVD one, and via the hand row's own LLM10.
    assert _methods(merged, "owasp_llm") == {"LLM10": "source-provided"}
    assert _methods(merged, "mitre_atlas")["AML.T0050"] == "mapping-table"

    plain = rows["RES-hand-2"]
    assert plain["severity"] == "Medium" and _methods(plain, "severity") == "default"
    assert plain["attack_vector"] == "other" and _methods(plain, "attack_vector") == "default"
    assert plain["category"] == "real-world" and _methods(plain, "category") == "default"
    assert _methods(plain, "corpus") == "default"                    # classifier fall-through
    assert "owasp_llm" not in plain["label_method"] or plain["owasp_llm"]

    ov = rows["RES-hand-3"]
    assert ov["severity"] == "High" and _methods(ov, "severity") == "override"
    assert _methods(ov, "owasp_llm") == {"LLM02": "override"}
    assert _methods(ov, "attack_vector") == "rule"                   # merge classifier on text


def test_removing_one_assignment_stops_the_build(tmp_path, monkeypatch):
    """Fire proof: the classifier still sets quality_tier, but its method is not recorded."""
    real = lp.set_scalar

    def drop_quality_tier(entry, field, method):
        if field != "quality_tier":
            real(entry, field, method)

    monkeypatch.setattr(lp, "set_scalar", drop_quality_tier)
    with pytest.raises(lp.LabelProvenanceError, match="quality_tier"):
        _build(tmp_path, monkeypatch)


def test_label_method_does_not_bump_updated(tmp_path, monkeypatch):
    """Provenance is outside the content snapshot: a rebuild whose only difference is the
    recorded methods (here every method flipped by a different attribution) leaves
    `updated` alone."""
    data, rows = _build(tmp_path, monkeypatch)
    first = {k: (e["updated"], e["last_seen"]) for k, e in rows.items()}
    monkeypatch.setitem(lp.INGEST_ATTRIBUTION, "cve_nvd_expanded.json", lambda f, val, raw, ctx: "rule")
    monkeypatch.setattr(m, "utc_today", lambda: __import__("datetime").date(2099, 12, 31))
    _, rows2 = _build(tmp_path, monkeypatch)
    assert {k: (e["updated"], e["last_seen"]) for k, e in rows2.items()} == first
    assert _methods(rows2["CVE-2099-0001"], "mitre_atlas")["AML.T0050"] == "rule"   # it did change


def test_retained_prior_keeps_its_published_label_method(tmp_path, monkeypatch):
    _, first = _build(tmp_path, monkeypatch)
    before = first["RES-hand-2"]["label_method"]
    hand = [r for r in _hand_rows() if r["source_id"] != "RES-hand-2"]
    _, second = _build(tmp_path, monkeypatch, hand_rows=hand)
    kept = second["RES-hand-2"]
    assert kept["source_status"] == "retained"
    assert kept["label_method"] == before


# ---------------------------------------------------------------------------
# Independent derivation over the committed corpus (does not call label_provenance)
# ---------------------------------------------------------------------------
def _canon(sid: str) -> str:
    import re
    return re.sub(r"^AIID-(\d+)-OECD$", r"AIID-\1", sid)


def _raw_index():
    """source/cve id -> [(file name, raw row)] over every committed ingest row file."""
    idx: dict[str, list] = {}
    for p in sorted((ROOT / "ingest").glob("*.json")):
        for r in m.load_source(p):
            ids = {r.get("source_id"), r.get("cve_id"), *(r.get("cve_ids") or []),
                   *(r.get("source_ids") or []), *(r.get("extra_source_ids") or []),
                   *(r.get("_extra_source_ids") or [])}
            for i in ids:
                if isinstance(i, str) and i:
                    idx.setdefault(_canon(i), []).append((p.name, r))
    return idx


def _members(e, idx):
    seen, out = set(), []
    for k in list(e.get("source_ids") or []) + list(e.get("cve_ids") or []):
        for name, r in idx.get(k, []):
            if id(r) not in seen:
                seen.add(id(r))
                out.append((name, r))
    return out


def _override_for(e, curation):
    return next((curation[s] for s in e.get("source_ids") or [] if s in curation), None)


_VALID_SEV = {"Critical", "High", "Medium", "Low", "Info", "Moderate"}


def derive_mismatches(rows, idx, curation):
    """Expected methods re-derived from raw inputs. Returns (mismatches, coverage counts)."""
    bad, cov = [], Counter()
    for e in rows:
        lm = e.get("label_method")
        if lm is None:
            continue
        ov = _override_for(e, curation) or {}
        legacy = any(s.startswith(("LEGACY-", "INC-")) for s in e.get("source_ids") or [])
        members = _members(e, idx)

        # (a) every labelled field an override sets reads "override" (tactics excepted when
        #     the override's techniques were re-translated), and only those fields do.
        for f in lp.LABEL_FIELDS:
            if f not in e or e.get(f) in (None, "", []):
                continue
            got = lm.get(f)
            got_set = set(got) if isinstance(got, list) else {got}
            if f in ov and not (f == "mitre_atlas_tactics" and "mitre_atlas" in ov):
                cov["override"] += 1
                if got_set != {"override"}:
                    bad.append((e["id"], f, "override", got))
            elif "override" in got_set:
                bad.append((e["id"], f, "no override recorded", got))

        # (b) attack_vector "other" is never an affirmative label.
        if e["attack_vector"] == "other" and "attack_vector" not in ov:
            cov["vector-other"] += 1
            if lm["attack_vector"] != "default":
                bad.append((e["id"], "attack_vector", "default", lm["attack_vector"]))

        if legacy or not members or "severity" in ov:
            pass
        else:
            raw_sev = [r.get("severity") for _, r in members]
            # (c1) no member input carries a usable severity -> the value is the fallback.
            if not any(isinstance(s, str) and s.strip().capitalize() in _VALID_SEV for s in raw_sev):
                cov["severity-absent"] += 1
                if lm["severity"] != "default":
                    bad.append((e["id"], "severity", "default", lm["severity"]))
            # (c2) every member is an NVD record with a CVSS score -> NVD's own rating.
            elif all(n == "cve_nvd_expanded.json" and "nvd" in (r.get("tags") or [])
                     and r.get("cvss_score") is not None for n, r in members):
                cov["severity-nvd"] += 1
                if lm["severity"] != "source-provided":
                    bad.append((e["id"], "severity", "source-provided", lm["severity"]))

        if not legacy and members:
            # (d) no member input carries NIST codes -> every NIST code came from a table.
            if (e.get("nist_ai_rmf") and "nist_ai_rmf" not in ov
                    and not any(r.get("nist_ai_rmf") for _, r in members)):
                cov["nist-tables"] += 1
                if set(lm["nist_ai_rmf"]) != {"mapping-table"}:
                    bad.append((e["id"], "nist_ai_rmf", "mapping-table", lm["nist_ai_rmf"]))
            # (e) no member input carries tactics -> every tactic came from the pinned table.
            if (e.get("mitre_atlas_tactics") and not ({"mitre_atlas_tactics", "mitre_atlas"} & set(ov))
                    and not any(r.get("mitre_atlas_tactics") for _, r in members)):
                cov["tactics-table"] += 1
                if set(lm["mitre_atlas_tactics"]) != {"mapping-table"}:
                    bad.append((e["id"], "mitre_atlas_tactics", "mapping-table", lm["mitre_atlas_tactics"]))
            # (f) the only member is a CVE-family ingest row and it is not labelled supply-chain:
            #     LLM04 can only come from a rule over the text (plan U4). A merged row can
            #     carry LLM04 from a member whose own vector is supply-chain.
            if ("LLM04" in (e.get("owasp_llm") or []) and "owasp_llm" not in ov
                    and e.get("attack_vector") != "supply-chain"
                    and len(e["source_ids"]) == 1
                    and all(n in CVE_FAMILY for n, r in members)):
                cov["cve-llm04"] += 1
                got = dict(zip(e["owasp_llm"], lm["owasp_llm"]))["LLM04"]
                if got != "rule":
                    bad.append((e["id"], "owasp_llm:LLM04", "rule", got))
    return bad, cov


def test_independent_derivation_agrees_row_by_row(corpus):
    curation = m._load_curation_overrides()
    bad, cov = derive_mismatches(corpus["incidents"], _raw_index(), curation)
    assert bad == [], bad[:20]
    # Each check must have had rows to look at, or it proves nothing.
    for k in ("override", "vector-other", "severity-absent", "severity-nvd",
              "nist-tables", "tactics-table", "cve-llm04"):
        assert cov[k] > 0, (k, cov)
