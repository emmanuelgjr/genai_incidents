"""Tests for the STIX 2.1 exporter."""

from __future__ import annotations

import export_stix as s


_INCIDENTS = [
    {
        "id": "INC-00001", "title": "Example RCE", "description": "A flaw.",
        "date": "2026-01-02", "year": 2026, "severity": "High",
        "attack_vector": "rce", "category": "vulnerability-disclosure",
        "quality_tier": "reviewed", "corpus": "security",
        "owasp_llm": ["LLM10"], "owasp_asi": [], "nist_ai_rmf": ["MEASURE-2.7"],
        "mitre_atlas": ["AML.T0050"], "cve_ids": ["CVE-2026-0001"],
        "references": [{"title": "Advisory", "url": "https://example.com/a", "type": "advisory"}],
        "tags": ["x"], "added": "2026-01-03", "updated": "2026-01-04",
    },
    {
        "id": "INC-00002", "title": "Example harm", "description": "Another.",
        "date": "2025", "year": 2025, "severity": "Medium", "attack_vector": "other",
        "mitre_atlas": ["AML.T0050"], "cve_ids": [], "references": [],
        "added": "2025-06-01", "updated": "2025-06-01",
    },
]


def _bundle():
    return s.build_bundle(_INCIDENTS)


def test_bundle_shape_and_counts():
    b = _bundle()
    assert b["type"] == "bundle" and b["id"].startswith("bundle--")
    from collections import Counter
    by = Counter(o["type"] for o in b["objects"])
    assert by["x-genai-incident"] == 2
    assert by["attack-pattern"] == 1          # AML.T0050 shared across both
    assert by["vulnerability"] == 1           # one CVE
    assert by["relationship"] == 3            # 2 'uses' + 1 'exploits'


def test_ids_are_deterministic():
    assert s.build_bundle(_INCIDENTS) == s.build_bundle(_INCIDENTS)


def test_incident_sdo_has_required_stix_and_custom_fields():
    b = _bundle()
    inc = next(o for o in b["objects"] if o["type"] == "x-genai-incident")
    for k in ("spec_version", "id", "created", "modified", "name"):
        assert inc.get(k), k
    assert inc["created"] == "2026-01-03T00:00:00.000Z"   # from `added`
    assert inc["x_incident_id"] == "INC-00001"
    assert inc["x_severity"] == "High"
    # year-only date is normalised to a full RFC3339 timestamp
    inc2 = next(o for o in b["objects"]
                if o["type"] == "x-genai-incident" and o["x_incident_id"] == "INC-00002")
    assert inc2["created"] == "2025-06-01T00:00:00.000Z"


def test_relationship_refs_resolve():
    b = _bundle()
    ids = {o["id"] for o in b["objects"]}
    for rel in (o for o in b["objects"] if o["type"] == "relationship"):
        assert rel["source_ref"] in ids and rel["target_ref"] in ids


# --- x_content_license (D14; interim heuristic retired at D15) -------------


def test_non_obligated_sdo_carries_no_content_license():
    b = _bundle()
    for inc in (o for o in b["objects"] if o["type"] == "x-genai-incident"):
        assert "x_content_license" not in inc


def test_content_license_field_emitted_verbatim():
    """A populated `content_license` field is emitted on `x_content_license`
    verbatim, unmodified in any way."""
    real_marker = {
        "source": "aiaaic",
        "license": "CC-BY-SA-4.0",
        "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "attribution": "AIAAIC Repository",
        "attribution_url": "https://www.aiaaic.org/aiaaic-repository",
        "obligations": ["attribution"],  # a narrowed/waived obligation set
    }
    incidents = _INCIDENTS + [{
        "id": "INC-00005", "title": "Post-rebuild AIAAIC row", "description": "x",
        "date": "2026-02-01", "year": 2026, "severity": "Low",
        "content_license": real_marker,
        "added": "2026-02-01", "updated": "2026-02-01",
    }]
    b = s.build_bundle(incidents)
    inc = next(o for o in b["objects"]
               if o["type"] == "x-genai-incident" and o["x_incident_id"] == "INC-00005")
    assert inc["x_content_license"] == real_marker


def test_source_ids_or_tags_alone_no_longer_trigger_marker():
    """D15: the interim `source_ids`/`tags` AIAAIC-origin heuristic is
    retired. A row that matches those old signals but has no `content_license`
    field must carry no `x_content_license` at all -- proving the field is
    now the sole and authoritative source, with no silent heuristic
    fallback re-adding a marker behind it."""
    incidents = _INCIDENTS + [{
        "id": "INC-00006", "title": "Old heuristic signals, no field", "description": "x",
        "date": "2026-02-01", "year": 2026, "severity": "Low",
        "source_ids": ["AIAAIC-1234"], "tags": ["aiaaic"],
        "added": "2026-02-01", "updated": "2026-02-01",
    }]
    b = s.build_bundle(incidents)
    inc = next(o for o in b["objects"]
               if o["type"] == "x-genai-incident" and o["x_incident_id"] == "INC-00006")
    assert "x_content_license" not in inc


def test_owasp_llm_source_name_matches_corpus_edition():
    """Every owasp_llm code in the corpus is the edition named by the crosswalk's
    to_version (E24 / D26(c)); the STIX source_name must say so. Expected value
    is derived from mappings/owasp_llm_2025_to_2026.json, not hardcoded."""
    import json
    xwalk = json.loads((s.MAPPINGS / "owasp_llm_2025_to_2026.json").read_text(encoding="utf-8"))
    expected = f"owasp-llm-top10-{xwalk['to_version']}"
    assert expected != f"owasp-llm-top10-{xwalk['from_version']}"
    sdo = next(o for o in _bundle()["objects"] if o.get("x_incident_id") == "INC-00001")
    names = [r["source_name"] for r in sdo["external_references"] if r.get("external_id") == "LLM10"]
    assert names == [expected]
    assert not any(r["source_name"] == f"owasp-llm-top10-{xwalk['from_version']}"
                   for o in _bundle()["objects"] for r in o.get("external_references", []))


# ---------------------------------------------------------------------------
# W4 export wave (2026-12 audit R03, R04, V2-N01, V2-N02, R44, R02)
# ---------------------------------------------------------------------------

import json

import pytest

_CYR = "".join(chr(c) for c in (0x41F, 0x440, 0x438, 0x432, 0x435, 0x442))  # no non-ASCII source bytes
_CYR_ENC = "%D0%9F%D1%80%D0%B8%D0%B2%D0%B5%D1%82"


def _walk(node):
    if isinstance(node, dict):
        for v in node.values():
            yield from _walk(v)
            yield v
    elif isinstance(node, list):
        for v in node:
            yield from _walk(v)
            yield v


def test_attack_pattern_urls_are_per_technique():
    """R03: the URL carries the technique id; it used to be .../techniques/AML
    for every attack-pattern (t.split(".")[0])."""
    rows = [dict(_INCIDENTS[0], id=f"INC-1000{n}", mitre_atlas=[t], cve_ids=[])
            for n, t in enumerate(["AML.T0050", "AML.T0051", "AML.T0051.000"])]
    aps = [o for o in s.build_bundle(rows)["objects"] if o["type"] == "attack-pattern"]
    urls = {o["external_references"][0]["external_id"]: o["external_references"][0]["url"]
            for o in aps}
    assert urls == {t: "https://atlas.mitre.org/techniques/" + t
                    for t in ("AML.T0050", "AML.T0051", "AML.T0051.000")}
    assert len(set(urls.values())) == len(urls)


def test_bundle_has_no_empty_lists_or_nulls():
    """R04: STIX 2.1 forbids empty lists and null. INC-00002 has no CVEs, OWASP
    codes, references or tags; the identity pins capec as None."""
    objs = s.build_bundle(_INCIDENTS)["objects"]
    bad = [v for o in objs for v in _walk(o)
           if v is None or (isinstance(v, (list, dict)) and not v)]
    bad += [o[k] for o in objs for k in o
            if o[k] is None or (isinstance(o[k], (list, dict)) and not o[k])]
    assert bad == []


def test_reference_urls_are_percent_encoded_uris_and_bad_ones_dropped():
    """V2-N01: raw IRIs and whitespace are encoded; non-URLs are dropped."""
    assert s._uri(f"https://example.org/{_CYR} x") == f"https://example.org/{_CYR_ENC}%20x"
    assert s._uri("https://example.org/a%20b?q=1#f") == "https://example.org/a%20b?q=1#f"
    assert s._uri("not a uri") is None
    assert s._uri("ftp://example.org/x") is None
    row = dict(_INCIDENTS[0], references=[
        {"title": "i", "url": f"https://example.org/{_CYR}", "type": "news"},
        {"title": "junk", "url": "not a uri", "type": "news"}])
    inc = next(o for o in s.build_bundle([row])["objects"] if o["type"] == "x-genai-incident")
    urls = [r["url"] for r in inc["external_references"] if "url" in r]
    assert urls == [f"https://example.org/{_CYR_ENC}"]


def test_cve_typed_reference_carries_external_id_parsed_from_url():
    """V2-N02: cve is a reserved STIX source_name that requires external_id."""
    row = dict(_INCIDENTS[0], references=[
        {"title": "CVE-2024-10274", "type": "cve",
         "url": "https://nvd.nist.gov/vuln/detail/cve-2024-10274"},
        {"title": "no id here", "type": "cve", "url": "https://example.org/x"}])
    ext = next(o for o in s.build_bundle([row])["objects"]
               if o["type"] == "x-genai-incident")["external_references"]
    cve = [r for r in ext if r["source_name"] == "cve"]
    assert cve == [{"source_name": "cve", "external_id": "CVE-2024-10274",
                    "description": "CVE-2024-10274",
                    "url": "https://nvd.nist.gov/vuln/detail/cve-2024-10274"}]
    assert any(r["source_name"] == "cve-reference" for r in ext)


def test_disputed_row_carries_x_status_and_standing_rows_do_not():
    """R44."""
    rows = [dict(_INCIDENTS[0], status="disputed"), _INCIDENTS[1]]
    by = {o["x_incident_id"]: o for o in s.build_bundle(rows)["objects"]
          if o["type"] == "x-genai-incident"}
    assert by["INC-00001"]["x_status"] == "disputed"
    assert "x_status" not in by["INC-00002"]


_LEDGER = {"schema": 1, "withdrawals": [{
    "version": "9.9.9", "date": "2026-11-30", "reason": "test",
    "objects": [
        {"id": "x-genai-incident--00000000-0000-5000-8000-000000000001",
         "type": "x-genai-incident", "created": "2025-01-01T00:00:00.000Z",
         "modified": "2026-11-30T00:00:00.002Z", "name": "gone",
         "x_incident_id": "INC-99999"},
        {"id": "attack-pattern--00000000-0000-5000-8000-000000000002",
         "type": "attack-pattern", "created": "2024-01-01T00:00:00.000Z",
         "modified": "2024-01-01T00:00:00.001Z", "name": "old technique",
         "external_references": [{"source_name": "mitre-atlas",
                                  "external_id": "AML.T0024.001",
                                  "url": "https://atlas.mitre.org/techniques/AML"}]},
    ]}]}


def test_withdrawn_objects_are_emitted_as_revoked_tombstones():
    """R02 / D184 RU-08: same id, created kept, modified strictly later,
    revoked true; the stale R03 URL in the ledger is not re-published."""
    b = s.build_bundle(_INCIDENTS, _LEDGER)["objects"]
    rev = {o["id"]: o for o in b if o.get("revoked")}
    assert len(rev) == 2
    for e in _LEDGER["withdrawals"][0]["objects"]:
        o = rev[e["id"]]
        assert o["revoked"] is True and o["created"] == e["created"]
        assert o["modified"] > e["modified"]          # strictly later (STIX versioning)
        assert o["x_withdrawn_in"] == "9.9.9" and o["spec_version"] == "2.1"
    ap = rev["attack-pattern--00000000-0000-5000-8000-000000000002"]
    assert ap["external_references"][0]["url"].endswith("/AML.T0024.001")
    # without a ledger nothing is revoked (build_bundle's default)
    assert not any(o.get("revoked") for o in s.build_bundle(_INCIDENTS)["objects"])


def test_tombstone_is_skipped_when_the_id_is_live_again():
    live = s.build_bundle(_INCIDENTS)["objects"]
    ledger = json.loads(json.dumps(_LEDGER))
    ledger["withdrawals"][0]["objects"][1]["id"] = next(
        o["id"] for o in live if o["type"] == "attack-pattern")
    b = s.build_bundle(_INCIDENTS, ledger)["objects"]
    assert len([o for o in b if o.get("revoked")]) == 1
    assert len({o["id"] for o in b}) == len(b)


def test_feed_withdrawals_derive_is_append_only_and_idempotent():
    import feed_withdrawals as fw
    prev = {"objects": [
        {"id": "relationship--a", "type": "relationship", "created": "c",
         "modified": "m", "relationship_type": "uses", "source_ref": "x", "target_ref": "y"},
        {"id": "identity--i", "type": "identity", "created": "c", "modified": "m"},
        {"id": "attack-pattern--k", "type": "attack-pattern", "created": "c",
         "modified": "m", "name": "n", "external_references": []}]}
    cur = {"objects": [{"id": "attack-pattern--k", "type": "attack-pattern"}]}
    led = fw.derive(prev, cur, "1.0.0", "2026-01-01", "why", {"schema": 1, "withdrawals": []})
    assert [o["id"] for o in led["withdrawals"][0]["objects"]] == ["relationship--a"]
    n = json.dumps(led, sort_keys=True)
    assert json.dumps(fw.derive(prev, cur, "1.0.1", "2026-01-02", "again", led),
                      sort_keys=True) == n


def test_committed_ledger_matches_the_v2140_disclosure():
    """R02 premise, re-derived: 12 incident SDOs, 1,967 relationships and 4
    attack-patterns left the feeds in v2.14.0."""
    import collections
    led = s.load_withdrawals()
    w, = [w for w in led["withdrawals"] if w["version"] == "2.14.0"]
    assert collections.Counter(o["type"] for o in w["objects"]) == {
        "relationship": 1967, "x-genai-incident": 12, "attack-pattern": 4}


def test_generated_bundle_is_valid_stix_by_the_reference_validator():
    """R04: the reference validator on a bundle that exercises every fixed
    class (empty lists, IRIs, whitespace URL, cve refs, disputed, tombstones).
    The FULL real bundle is validated by validate.yml via
    scripts/validate_stix_bundle.py."""
    pytest.importorskip("stix2validator")
    import validate_stix_bundle as v
    row = dict(_INCIDENTS[0], status="disputed", references=[
        {"title": "iri", "url": f"https://example.org/{_CYR}", "type": "news"},
        {"title": "space", "url": "https://example.org/a b", "type": "news"},
        {"title": "CVE-2026-0001", "type": "cve",
         "url": "https://nvd.nist.gov/vuln/detail/CVE-2026-0001"}])
    objs = s.build_bundle([row, _INCIDENTS[1]], _LEDGER)["objects"]
    assert v.validate_objects(objs) == []


def test_committed_ledger_is_append_only_against_the_baseline_commit():
    """Invariant 9 spirit: blocks already on origin/main are never rewritten or
    removed. Skips when origin/main has no ledger yet or git is unavailable."""
    import os
    import subprocess
    import feed_withdrawals as fw
    base = (os.environ.get("GENAI_LEDGER_BASELINE") or os.environ.get("GENAI_OVERRIDE_BASELINE")
            or "origin/main")  # validate.yml sets GENAI_LEDGER_BASELINE per event
    r = subprocess.run(["git", "show", f"{base}:data/feed_withdrawals.json"],
                       cwd=fw.ROOT, capture_output=True)
    if r.returncode:
        pytest.skip(f"{base} has no feed_withdrawals.json (first introduction) or no git history")
    assert fw.check_append_only(json.loads(r.stdout.decode("utf-8")), fw.load()) == []


def test_append_only_check_fires_when_an_entry_is_removed_or_changed():
    import copy
    import feed_withdrawals as fw
    led = fw.load()
    assert fw.check_append_only(led, led) == []
    gone = copy.deepcopy(led)
    gone["withdrawals"][0]["objects"].pop()
    assert fw.check_append_only(led, gone)
    edited = copy.deepcopy(led)
    edited["withdrawals"][0]["objects"][0]["modified"] = "2099-01-01T00:00:00.000Z"
    assert fw.check_append_only(led, edited)
    grown = copy.deepcopy(led)
    grown["withdrawals"].append({"version": "9", "date": "2027-01-01", "reason": "x", "objects": []})
    assert fw.check_append_only(led, grown) == []


def test_withdrawals_tool_fails_loudly_on_a_missing_tag():
    import feed_withdrawals as fw
    with pytest.raises(SystemExit) as e:
        fw.bundle_from_tag("v0.0.0-does-not-exist")
    assert "not found" in str(e.value)
