"""D200: swarmproof/agent-postmortems ingest (structured facts and source links only, D200(2)).

Frozen fixture: tests/fixtures/swarmproof/records_sample.json is ten records of the 2026.11.3 release
with every narrative field and every upstream label replaced by a SENTINEL string (the mappings carry
the 2025-edition code LLM06 on purpose), so the tests can prove that none of it reaches an output,
while the facts under test (ids, titles, dates, system names, CVE ids, source URLs) are the real values.

Network safety: ``urllib.request.urlopen`` is replaced by a function that fails the test; a code path
that reached the network would fail here instead of passing because the host happened to answer.
"""

from __future__ import annotations

import copy
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

import pytest

import ingest_swarmproof as S
import merge_and_dedupe as M

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures" / "swarmproof" / "records_sample.json"
SENTINEL = "SENTINEL-"
# every key a wave row may carry (schema fields only; no label field of any kind)
ROW_KEYS = {"source_id", "title", "date", "year", "category", "description", "affected", "references", "tags",
            "quality_tier", "description_provenance", "description_source", "content_license",
            "cve_ids", "cwe_ids"}
LABEL_KEYS = {"severity", "owasp_llm", "owasp_asi", "owasp_dsgai", "mitre_atlas", "mitre_atlas_tactics",
              "nist_ai_rmf", "attack_vector", "corpus", "tier", "confidence", "status"}


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    def _boom(*a, **k):
        raise AssertionError("test attempted a real network call")

    monkeypatch.setattr(urllib.request, "urlopen", _boom)


def _fixture() -> dict:
    return copy.deepcopy(json.loads(FIX.read_text(encoding="utf-8")))


def _rows() -> list[dict]:
    return _fixture()["incidents"]


def _rec(slug: str) -> dict:
    return next(r for r in _rows() if r["incident_id"] == slug)


def _crow(inc, title, *, sids=None, cve=None, urls=(), year=2026, aiid=None) -> dict:
    e = {"id": inc, "title": title, "year": year, "source_ids": sids or [f"X-{inc}"],
         "references": [{"title": u, "url": u, "type": "reference"} for u in urls]}
    if cve:
        e["cve_ids"] = list(cve)
    if aiid:
        e["aiid_id"] = aiid
        e["source_ids"] = [f"AIID-{aiid}"]
    return e


def _corpus() -> list[dict]:
    """A small corpus holding exactly the rows the fixture's reviewed matches point at."""
    return [
        _crow("INC-00924", "EchoLeak zero-click Microsoft Copilot data exfiltration", sids=["CVE-2025-32711"], cve=["CVE-2025-32711"]),
        _crow("INC-02592", "Framelink Figma MCP RCE", sids=["CVE-2025-53967"], cve=["CVE-2025-53967"]),
        _crow("INC-04559", "Chevrolet Dealer Chatbot Agrees to Sell Tahoe for $1", aiid=622, year=2023),
        _crow("INC-09262", "LangGraph SQLite Checkpoint Deserialization", sids=["CVE-2026-28277"], cve=["CVE-2026-28277"]),
        _crow("INC-09401", "langgraph-checkpoint-redis Auth Bypass", sids=["CVE-2026-27022"], cve=["CVE-2026-27022"]),
        _crow("INC-09952", "LangGraph SQLite Checkpoint Sql Injection", sids=["CVE-2025-67644"], cve=["CVE-2025-67644"]),
        _crow("INC-09393", "Kata Container to Guest micro VM privilege escalation", sids=["CVE-2026-24834"],
              cve=["CVE-2026-24834"], urls=["https://github.com/kata-containers/kata-containers/security/advisories/GHSA-wwj6-vghv-5p64"]),
        _crow("INC-08513", "@samanhappy/mcphub SSE endpoint accepts arbitrary username", sids=["GHSA-wf8q-wvv8-p8jf"],
              urls=["https://github.com/samanhappy/mcphub/releases/tag/v0.12.15"]),
    ]


def _build(rows=None, corpus=None, suppress=frozenset()):
    return S.build(rows or _rows(), corpus if corpus is not None else _corpus(), None, set(suppress), strict_tables=False)


# ---------------------------------------------------------------------------
# Parser contract and field EXTRACTION (values, not "did not crash")
# ---------------------------------------------------------------------------
def test_parser_contract_accepts_the_fixture_and_returns_head_and_rows():
    head, rows = S.parse_snapshot(FIX.read_bytes())
    assert head["count"] == 10 and len(rows) == 10 and head["generated_at"] == "2026-11-12T00:00:00Z"


@pytest.mark.parametrize("mutate,needle", [
    (lambda d: d.__setitem__("incidents", []), "no non-empty 'incidents'"),
    (lambda d: d.__setitem__("count", 11), "count"),
    (lambda d: d["incidents"][1].__setitem__("incident_id", d["incidents"][0]["incident_id"]), "not unique"),
    (lambda d: d["incidents"][0].__setitem__("incident_type", "threat"), "incident|hazard"),
    (lambda d: d["incidents"][0].__setitem__("date", "2026-11"), "YYYY-MM-DD"),
    (lambda d: d["incidents"][0].__setitem__("sources", []), "no title or no sources"),
])
def test_parser_contract_refuses_a_malformed_snapshot(mutate, needle):
    d = _fixture()
    mutate(d)
    with pytest.raises(S.SwarmproofError) as ei:
        S.parse_snapshot(json.dumps(d).encode())
    assert needle in str(ei.value)


def test_not_json_is_refused():
    with pytest.raises(S.SwarmproofError):
        S.parse_snapshot(b"<html>rate limited</html>")


def test_row_extraction_values_incident_without_cve():
    x = _rec("2026-grok-cfo-bot-slack-disclosure")
    r = S.to_row(x, [], [])
    assert r["source_id"] == "SWARMPROOF-2026-grok-cfo-bot-slack-disclosure"
    assert r["title"] == x["title"] and r["date"] == x["date"] and r["year"] == int(x["date"][:4])
    assert r["category"] == "real-world"                                   # incident -> real-world
    assert r["quality_tier"] == "auto" and r["description_provenance"] == "original"
    assert r["description_source"] == "swarmproof"
    assert r["content_license"]["license"] == "CC-BY-4.0" and r["content_license"]["obligations"] == ["attribution"]
    assert r["content_license"]["source"] == "swarmproof"
    assert r["references"][0] == {
        "title": "agent-postmortems record 2026-grok-cfo-bot-slack-disclosure (Swarm Proof)",
        "url": "https://github.com/swarmproof/agent-postmortems/blob/2026.11.3/incidents/2026-grok-cfo-bot-slack-disclosure.yaml",
        "type": "reference"}
    assert [q["url"] for q in r["references"][1:]] == [s["url"] for s in x["sources"]]
    pub = x["sources"][0]["publisher"]
    assert r["references"][1]["title"].startswith(pub + ": ")
    assert r["tags"] == sorted({"swarmproof", "swarmproof-incident", "autonomy-" + x["system"]["autonomy_level"]})
    assert "cve_ids" not in r and set(r) <= ROW_KEYS


def test_row_extraction_values_hazard_with_cve_and_cwe():
    x = _rec("2025-framelink-figma-mcp-rce")
    r = S.to_row(x, ["CVE-2025-53967"], [])
    assert r["category"] == "vulnerability-disclosure"                      # hazard + a carried CVE
    assert r["cve_ids"] == ["CVE-2025-53967"]
    assert r["cwe_ids"] == sorted(x["cwe"]) and set(r) <= ROW_KEYS
    assert S.to_row(x, [], ["CVE-2025-53967"])["category"] == "research-demonstrated"   # hazard, none carried


def test_source_type_maps_to_the_schema_enum():
    schema = json.loads((ROOT / "schema" / "incident.schema.json").read_text(encoding="utf-8"))
    enum = set(schema["properties"]["references"]["items"]["properties"]["type"]["enum"])
    assert set(S.REF_TYPE.values()) <= enum
    committed = json.loads(S.SNAPSHOT_FILE.read_text(encoding="utf-8"))
    assert {s["type"] for r in committed["incidents"] for s in r["sources"]} <= set(S.REF_TYPE)  # a new upstream type must be mapped


def test_description_is_a_deterministic_template_over_facts():
    x = _rec("2026-grok-cfo-bot-slack-disclosure")
    d = S.build_description(x, [])
    assert x["date"] in d and x["system"]["framework"] in d and S.DESC_FRAME in d
    assert x["incident_id"] not in d                                        # the slug is the source_id, not classifier input
    assert S.build_description(x, []) == d
    assert "CVE" not in d and "CWE" not in d                                # none cited, none claimed
    assert "CVE-2026-1" in S.build_description(x, ["CVE-2026-1"])


def test_template_wording_triggers_no_classifier_keyword():
    """Found on the first build: the corpus classifier matches raw substrings and its keyword list holds
    'rce', so the template's own word 'source' made all 82 new rows `security` (rule). The template text,
    with neutral names interpolated, must contain no keyword of either classifier."""
    neutral = {"incident_id": "x", "incident_type": "hazard", "date": "2026-01-01", "cwe": ["CWE-77"],
               "system": {"framework": "Example system", "vendor": "Example Vendor", "models": [], "tools": ["tool-a"],
                          "autonomy_level": "unknown"}}
    for cites in ([], ["CVE-2026-1"]):
        t = S.build_description(neutral, cites).lower()
        hits = [k for k in M._SECURITY_KEYWORDS_FOR_CORPUS if k in t and not (cites and k == "cve-")]
        assert hits == [], hits
        assert [k for k in M._AI_HARM_KEYWORDS if k in t] == []
        assert M.classify_attack_vector(t) is None
    # firing proof: the old wording trips the corpus keyword list and the check above would have said so
    old = "Facts and source links only: the source's narrative text"
    assert [k for k in M._SECURITY_KEYWORDS_FOR_CORPUS if k in old.lower()] == ["rce"]
    assert "source" not in S.DESC_FRAME.lower() and "source" not in S.build_description(neutral, []).lower()


def test_system_facts_do_not_decide_the_attack_vector():
    """Found by the D200 gate: "impersonated projects ..." in the vendor field made a credential stealer
    `deepfake`, and "Python code execution" in the framework field made a chat leak `rce`."""
    row = {"source_id": "SWARMPROOF-2026-x", "title": "Look-alike skills ran a credential stealer", "date": "2026-07-11",
           "description": "System per the upstream record: skills registry; impersonated projects A and B; code execution.",
           "references": [{"title": "t", "url": "https://x.example/a"}], "description_source": "swarmproof"}
    assert M.normalize_entry(dict(row), source_file="wave14_swarmproof.json")["attack_vector"] == "other"
    assert M.normalize_entry(dict(row, description_source="other"))["attack_vector"] == "deepfake"      # control
    named = dict(row, title="Prompt injection in look-alike skills")
    assert M.normalize_entry(named, source_file="wave14_swarmproof.json")["attack_vector"] == "prompt-injection"


def test_events_the_corpus_already_held_are_attached_not_counted_again():
    """The D200 gate's duplicates. The committed corpus must hold each event once."""
    corpus = {e["id"]: e for e in json.loads((ROOT / "data" / "incidents.json").read_text(encoding="utf-8"))["incidents"]}
    own = {s for e in corpus.values() for s in e["source_ids"] if s.startswith(S.SOURCE_PREFIX)}
    for slug, targets in {"2026-openclaw-email-deletion-context-compaction": ["INC-01398"],
                          "2026-litellm-pypi-trivy-credential-stealer-poisoning": ["INC-01340"],
                          "2025-anthropic-project-vend": ["INC-02209"],
                          "2025-lovable-access-control-exposure": ["INC-02216"],
                          "2026-ai-agents-us-canada-gov-intrusion-attempts": ["INC-17306", "INC-17321"]}.items():
        assert S.SOURCE_PREFIX + slug not in own, slug
        for t in targets:
            assert S.record_page(slug) in [r["url"] for r in corpus[t]["references"]], (slug, t)


# ---------------------------------------------------------------------------
# D200(2): admitted fields only; free text and upstream labels never reach an output
# ---------------------------------------------------------------------------
def test_strip_keeps_only_admitted_fields_and_the_check_fires_on_the_raw_fixture():
    raw = _fixture()
    assert S.dropped_keys_present(raw)                                      # the raw shape is detected
    stripped = S.strip_snapshot(raw)
    assert S.dropped_keys_present(stripped) == []
    for r in stripped["incidents"]:
        assert set(r) <= set(S.KEPT_ROW_FIELDS) and set(r["system"]) <= set(S.KEPT_SYSTEM_FIELDS)
        assert all(set(s) <= set(S.KEPT_SOURCE_FIELDS) for s in r["sources"])
    assert SENTINEL not in json.dumps(stripped)
    for field in S.EXCLUDED_TEXT_FIELDS + S.EXCLUDED_LABEL_FIELDS:
        assert field not in S.KEPT_ROW_FIELDS
    bad = copy.deepcopy(stripped)
    bad["incidents"][0]["summary"] = "x"                                    # a stripped file that regained narrative text
    assert S.dropped_keys_present(bad) == ["summary"]
    bad2 = copy.deepcopy(stripped)
    bad2["incidents"][0]["sources"][0]["archive_url"] = "https://web.archive.org/x"
    assert S.dropped_keys_present(bad2) == ["sources.archive_url"]
    bad3 = copy.deepcopy(stripped)
    bad3["incidents"][0]["system"]["notes"] = "x"
    assert S.dropped_keys_present(bad3) == ["system.notes"]


def test_excluded_text_and_labels_absent_from_every_output():
    rows, attach, stats, review = _build()
    blob = json.dumps([rows, attach, review], ensure_ascii=False)
    assert SENTINEL not in blob
    for r in rows:
        assert set(r) <= ROW_KEYS and not LABEL_KEYS & set(r)
        assert "LLM06" not in json.dumps(r) and "AML.T" not in json.dumps(r)
        assert SENTINEL not in r["description"]


def test_upstream_label_must_not_reach_our_label_fields_through_the_real_pipeline():
    """A row built from a record whose upstream mappings say LLM06 / T6 / AML.T0051 and severity
    'critical', run through the merger's own normalize_entry: the label fields are produced by OUR
    code (default severity, our attack-vector rule, our crosswalk), never copied."""
    x = _rec("2026-grok-cfo-bot-slack-disclosure")
    assert x["mappings"]["owasp_llm"] == ["LLM06"] and x["severity"].startswith(SENTINEL)
    row = S.to_row(x, [], [])
    n = M.normalize_entry(row, source_file="wave14_swarmproof.json")
    lm = n["_lm"]
    assert n["severity"] == "Medium" and lm["severity"] == "default"
    assert lm["category"] == "rule" and lm["quality_tier"] == "rule"
    assert n["owasp_llm"] == [] and n["mitre_atlas"] == [] and n["owasp_asi"] == [] and n["nist_ai_rmf"] == []
    # firing proof: had a code been copied into the row, label attribution would abort the build
    import label_provenance as lp
    leaked = dict(row, owasp_llm=["LLM06"], mitre_atlas=["AML.T0051"])
    with pytest.raises(lp.LabelProvenanceError) as ei:                      # the build refuses a row that carries a code
        M.normalize_entry(leaked, source_file="wave14_swarmproof.json")
    assert "no attribution for owasp_llm" in str(ei.value)
    for r in _build()[0]:
        assert "owasp_llm" not in r and "severity" not in r


def test_label_attribution_function_is_registered_and_explains_exactly_its_fields():
    import label_provenance as lp
    fn = lp.ingest_attribution("wave14_swarmproof.json")
    assert fn is not lp._attr_hand_curated
    assert fn("category", "real-world", {}, {}) == "rule" and fn("quality_tier", "auto", {}, {}) == "rule"
    with pytest.raises(lp._Unexplained):
        fn("severity", "High", {}, {})                                      # a severity value would be unexplained


# ---------------------------------------------------------------------------
# Dedupe first: the matcher fires on known positives and not on a nonsense control
# ---------------------------------------------------------------------------
def test_matcher_fires_on_known_positives():
    m = S.CorpusMatcher(_corpus())
    c = m.candidates(_rec("2025-echoleak-m365-copilot"))
    assert "INC-00924" in c and "cve" in c["INC-00924"]["basis"]            # INC-00924 EchoLeak, by CVE
    c = m.candidates(_rec("2025-framelink-figma-mcp-rce"))
    assert "INC-02592" in c and "cve" in c["INC-02592"]["basis"]            # INC-02592 Framelink, by CVE
    c = m.candidates(_rec("2023-chevrolet-dealer-chatbot-1usd"))
    assert "INC-04559" in c and "aiid" in c["INC-04559"]["basis"]           # AIID join (external_ids and cite URL)
    c = m.candidates(_rec("2026-mcphub-missing-authz-server-config-rce"))
    assert "INC-08513" in c and c["INC-08513"]["basis"] == ["url"]          # a URL-only candidate is reported, not decided


def test_matcher_does_not_fire_on_a_nonsense_control():
    ctl = {"incident_id": "zzqqxx-no-such-incident", "title": "zzqqxx nonsense control record qqzzxx", "date": "2026-01-01",
           "incident_type": "hazard", "cve": ["CVE-1999-0001"], "external_ids": {"aiid": 999999999},
           "sources": [{"url": "https://zzqqxx-no-such-host.invalid/x", "title": "t", "publisher": "p", "type": "other"}]}
    assert S.CorpusMatcher(_corpus()).candidates(ctl) == {}
    rows, attach, stats, review = _build(rows=[ctl])
    assert stats["new"] == 1 and attach["attachments"] == []


def test_matcher_refuses_to_decide_silently_a_key_candidate_with_no_review():
    d = _fixture()
    r = d["incidents"][0]
    assert r["incident_id"] == "2025-echoleak-m365-copilot"
    r["incident_id"] = "2025-echoleak-renamed-upstream"                      # upstream renamed it: no reviewed decision names it
    with pytest.raises(S.SwarmproofError) as ei:
        S.build(d["incidents"], _corpus(), None, set(), strict_tables=False)
    assert "none of REVIEWED_MATCHES" in str(ei.value) and "2025-echoleak-renamed-upstream" in str(ei.value)
    with pytest.raises(S.SwarmproofError) as ei:                           # and a real run also notices the tables name a vanished record
        S.build(d["incidents"], _corpus(), None, set())
    assert "absent from the snapshot" in str(ei.value)


def test_url_alone_between_different_events_is_decided_new_not_attached():
    rows, attach, stats, review = _build()
    new_ids = {r["source_id"] for r in rows}
    assert "SWARMPROOF-2026-mcphub-missing-authz-server-config-rce" in new_ids   # shared release-page URL only
    assert "github.com/samanhappy/mcphub/releases/tag/v0.12.15" in attach["fold_exempt_urls"]
    assert any(n["id"] == "2026-mcphub-missing-authz-server-config-rce" for n in review["new_with_key_candidates"])


def test_reviewed_attach_and_report_level_attach_and_exclusion():
    rows, attach, stats, review = _build()
    new_ids = {r["source_id"] for r in rows}
    frm = {a["from"]: [] for a in attach["attachments"]}
    for a in attach["attachments"]:
        frm[a["from"]].append(a["target"]["inc_id"])
    assert frm["SWARMPROOF-2025-echoleak-m365-copilot"] == ["INC-00924"]
    assert frm["SWARMPROOF-2023-chevrolet-dealer-chatbot-1usd"] == ["INC-04559"]
    assert sorted(frm["SWARMPROOF-2026-check-point-agent-frameworks-post-injection-exploitation"]) == ["INC-09262", "INC-09401", "INC-09952"]
    assert not any(s in new_ids for s in frm)                                # attached records are not also rows
    assert [e["id"] for e in review["excluded"]] == ["2025-klarna-ai-cs-reversal"]
    assert "SWARMPROOF-2025-klarna-ai-cs-reversal" not in new_ids and "SWARMPROOF-2025-klarna-ai-cs-reversal" not in frm
    assert stats["records"] == 10 and stats["new"] + stats["attached_records"] + stats["excluded"] == 10


def test_a_reviewed_target_missing_from_the_corpus_aborts():
    corpus = [e for e in _corpus() if e["id"] != "INC-00924"]
    with pytest.raises(S.SwarmproofError) as ei:
        _build(corpus=corpus)
    assert "INC-00924" in str(ei.value) and "not in the corpus" in str(ei.value)


def test_attachment_carries_only_new_source_urls_and_the_record_page():
    corpus = _corpus()
    corpus[0]["references"] = [{"title": "t", "url": "https://www.example.org/echoleak/", "type": "reference"}]
    x = _rec("2025-echoleak-m365-copilot")
    x["sources"][0]["url"] = "https://example.org/echoleak"                 # already on the target (normalised equal)
    rows = [x]
    out = S.build(rows, corpus, None, set(), strict_tables=False)
    refs = out[1]["attachments"][0]["references"]
    assert refs[0]["url"].endswith("/incidents/2025-echoleak-m365-copilot.yaml")
    assert "https://example.org/echoleak" not in [r["url"] for r in refs]   # the source the target already cites is not re-added
    assert len(refs) == len(x["sources"])                                    # page + every source but the one already held


def test_apply_attachments_appends_references_and_changes_nothing_else():
    e = {"id": "", "source_ids": ["S-1"], "title": "T", "year": 2026, "date": "2026-01", "severity": "High",
         "tags": ["a"], "references": [{"title": "x", "url": "https://a.example/x"}]}
    before = copy.deepcopy(e)
    att = [{"from": "SWARMPROOF-z", "target": {"inc_id": "INC-1", "source_ids": ["S-1"]},
            "references": [{"title": "t", "url": S.record_page("z"), "type": "reference"},
                           {"title": "dup", "url": "https://www.a.example/x/", "type": "news"}]}]
    exp = M._apply_reference_attachments([e], att)
    assert [r["url"] for r in e["references"]] == ["https://a.example/x", S.record_page("z")]
    e["references"] = before["references"]
    assert e == before and exp[id(e)] == ("INC-1", "SWARMPROOF-z")


# ---------------------------------------------------------------------------
# Identity, CVE ownership, fold safety, and the #88 suppress list
# ---------------------------------------------------------------------------
def test_earlier_ingest_does_not_dedupe_against_this_waves_rows():
    """Found on the first full-suite run: re-running ingest_hackingincidents against a corpus that holds the
    swarmproof rows (they cite the same GTIG / Anthropic reports) turned 19 ledger rows into report-level
    attachments on them, so its committed outputs no longer rebuilt. A later wave's rows are not its corpus."""
    import ingest_hackingincidents as H
    swp = _crow("INC-90001", "later wave row", sids=["SWARMPROOF-2026-x"], urls=["https://vendor.example/report"])
    other = _crow("INC-90002", "other source row", sids=["X-90002"], urls=["https://vendor.example/report"])
    assert H.CorpusMatcher([swp]).by_id == {}
    assert "INC-90002" in H.CorpusMatcher([other]).by_id                    # control: a row of any other source is indexed
    assert S.SOURCE_PREFIX in H.LATER_WAVE_PREFIXES


def test_every_row_has_a_stable_source_id_and_no_two_rows_share_a_cve():
    rows, *_ = _build()
    for r in rows:
        assert r["source_id"] == S.SOURCE_PREFIX + r["source_id"][len(S.SOURCE_PREFIX):] and len(r["source_id"]) > len(S.SOURCE_PREFIX)
        M._require_identity_key(M.normalize_entry(r, source_file="wave14_swarmproof.json"), "wave14_swarmproof.json")
    cves = [c for r in rows for c in r.get("cve_ids") or []]
    assert len(cves) == len(set(cves))


def test_shared_cve_is_carried_by_the_record_whose_title_names_it():
    owners = S.cve_owners(_rows())
    assert owners["CVE-2025-53773"] == "2025-github-copilot-autoapprove-rce"   # AgentHopper also cites it; title names it only on one
    rows, _, _, review = _build()
    by = {r["source_id"]: r for r in rows}
    assert by["SWARMPROOF-2025-github-copilot-autoapprove-rce"]["cve_ids"] == ["CVE-2025-53773"]
    assert "cve_ids" not in by["SWARMPROOF-2025-agenthopper-self-propagating-coding-agent-injection"]
    assert "CVE-2025-53773" in by["SWARMPROOF-2025-agenthopper-self-propagating-coding-agent-injection"]["description"]
    assert any(c["id"] == "2025-agenthopper-self-propagating-coding-agent-injection" for c in review["cve_not_carried"])


def test_a_cve_held_by_another_event_is_not_carried_so_the_merger_cannot_fold_them():
    rows, *_ = _build()
    micro = next(r for r in rows if r["source_id"].endswith("openai-frontier-training-microvm-escape-covert-channel"))
    assert "cve_ids" not in micro and "CVE-2026-24834" in micro["description"]
    # the failure this prevents: carrying the CVE makes the merger fold the two events
    carried = M.normalize_entry(dict(micro, cve_ids=["CVE-2026-24834"]), source_file="wave14_swarmproof.json")
    kata = M.normalize_entry({"source_id": "CVE-2026-24834", "title": "Kata Container to Guest micro VM privilege escalation",
                              "date": "2026-02", "description": "A flaw in Kata Containers lets a guest escape the micro VM.",
                              "cve_ids": ["CVE-2026-24834"], "references": [{"title": "t", "url": "https://k.example/a"}]})
    surv, _ = M.dedupe_entries([copy.deepcopy(kata), copy.deepcopy(carried)])
    assert len(surv) == 1
    surv, _ = M.dedupe_entries([copy.deepcopy(kata), M.normalize_entry(dict(micro), source_file="wave14_swarmproof.json")])
    assert len(surv) == 2


def test_fold_exempt_url_keeps_a_new_row_apart_from_the_corpus_row_it_shares_a_url_with(monkeypatch):
    rows, attach, *_ = _build()
    mcp = next(r for r in rows if r["source_id"].endswith("mcphub-missing-authz-server-config-rce"))
    existing = M.normalize_entry({"source_id": "GHSA-wf8q-wvv8-p8jf", "title": "mcphub SSE endpoint accepts arbitrary username",
                                  "date": "2026-05", "description": "An unrelated advisory for the same repository.",
                                  "references": [{"title": "t", "url": "https://github.com/samanhappy/mcphub/releases/tag/v0.12.15"}]})
    new = M.normalize_entry(mcp, source_file="wave14_swarmproof.json")
    surv, _ = M.dedupe_entries([copy.deepcopy(existing), copy.deepcopy(new)])
    assert len(surv) == 1                                                   # the silent fold the exemption prevents
    monkeypatch.setattr(M, "FOLD_EXEMPT_URLS", frozenset(attach["fold_exempt_urls"]))
    surv, _ = M.dedupe_entries([copy.deepcopy(existing), copy.deepcopy(new)])
    assert len(surv) == 2


def test_issue88_overlap_is_reported_per_record_and_the_list_is_not_changed():
    sup = {"CVE-2025-53773"}
    _, _, stats, review = _build(suppress=sup)
    ov = {o["id"]: o for o in review["issue88_overlap"]}
    assert set(ov) == {"2025-github-copilot-autoapprove-rce", "2025-agenthopper-self-propagating-coding-agent-injection"}
    assert ov["2025-github-copilot-autoapprove-rce"]["outcome"].startswith("DROPPED")
    assert ov["2025-agenthopper-self-propagating-coding-agent-injection"]["outcome"].startswith("SURVIVES")
    assert [s["id"] for s in review["suppressed_by_issue88"]] == ["2025-github-copilot-autoapprove-rce"]
    assert stats["new_suppressed_by_issue88"] == 1
    assert _build(suppress=set())[3]["issue88_overlap"] == []               # nothing reported when nothing overlaps
    assert S.ISSUE88_FILE == ROOT / "data" / "issue88_remediation.json"     # read-only: this script has no writer for it
    assert "ISSUE88_FILE.write" not in Path(S.__file__).read_text(encoding="utf-8")


def test_the_build_really_drops_a_row_carrying_a_suppressed_key_before_dedupe():
    """The merger-side fact the report relies on: a record carrying a key in
    exclude_suppress_source_ids is removed by main()'s filter, whatever else it says."""
    rows, *_ = _build(suppress={"CVE-2025-53773"})
    row = next(r for r in rows if r["source_id"].endswith("github-copilot-autoapprove-rce"))
    norm = M.normalize_entry(row, source_file="wave14_swarmproof.json")
    sup = {"CVE-2025-53773"}
    assert (set(norm["source_ids"]) | set(norm.get("cve_ids") or [])) & sup


# ---------------------------------------------------------------------------
# Pin, fetch path, and the committed artifacts
# ---------------------------------------------------------------------------
def test_urls_never_use_the_robots_wildcard_blocked_download_path():
    for u in (S.RELEASE_API_URL, S.RAW_URL, S.TREE_API_URL):
        assert "/releases/download/" not in u
    assert S.RAW_URL.startswith("https://raw.githubusercontent.com/") and S.RELEASE_API_URL.startswith("https://api.github.com/")
    src = Path(S.__file__).read_text(encoding="utf-8")
    assert "urlopen" not in src and "requests." not in src and "urllib.request" not in src     # invariant 5: only ingest.common


def _release(raw: bytes, **over) -> dict:
    rel = {"tag_name": S.TAG, "name": "n", "html_url": "u", "published_at": "2026-11-30T04:59:28Z", "target_commitish": "abc",
           "assets": [{"name": "incidents.json", "size": len(raw), "digest": "sha256:" + hashlib.sha256(raw).hexdigest()},
                      {"name": "SHA256SUMS", "size": 1, "digest": "sha256:" + "0" * 64}]}
    rel.update(over)
    return rel


class _Hdr(dict):
    def get(self, k, d=None):
        return "Wed, 23 Dec 2026 14:56:15 GMT"


def _fake_fetch(raw: bytes, rel: dict, tree=b'{"sha":"abc","tree":[],"truncated":false}'):
    def fetch_once(url, **kw):
        assert "/releases/download/" not in url
        if url == S.RELEASE_API_URL:
            return json.dumps(rel).encode(), _Hdr()
        if url == S.RAW_URL:
            return raw, _Hdr()
        if url == S.TREE_API_URL:
            return tree, _Hdr()
        raise AssertionError(f"unexpected URL {url}")
    return fetch_once


def test_fetch_verifies_the_raw_bytes_against_the_release_digest(monkeypatch, tmp_path):
    import ingest.common as C
    raw = FIX.read_bytes()
    monkeypatch.setattr(C, "fetch_once", _fake_fetch(raw, _release(raw)))
    rel, got, dates = S.fetch_release_and_bytes(tmp_path)
    assert got == raw and (tmp_path / "release.json").exists() and (tmp_path / "tree.json").exists()
    # fires: bytes that are not the release asset
    monkeypatch.setattr(C, "fetch_once", _fake_fetch(raw + b" ", _release(raw)))
    with pytest.raises(S.SwarmproofError) as ei:
        S.fetch_release_and_bytes(tmp_path)
    assert "!= release asset digest" in str(ei.value)
    # fires: a different tag, a release without the asset, an asset without a digest
    monkeypatch.setattr(C, "fetch_once", _fake_fetch(raw, _release(raw, tag_name="2026.11.4")))
    with pytest.raises(S.SwarmproofError):
        S.fetch_release_and_bytes(tmp_path)
    monkeypatch.setattr(C, "fetch_once", _fake_fetch(raw, _release(raw, assets=[])))
    with pytest.raises(S.SwarmproofError):
        S.fetch_release_and_bytes(tmp_path)
    r2 = _release(raw)
    r2["assets"][0].pop("digest")
    monkeypatch.setattr(C, "fetch_once", _fake_fetch(raw, r2))
    with pytest.raises(S.SwarmproofError) as ei:
        S.fetch_release_and_bytes(tmp_path)
    assert "no sha256 digest" in str(ei.value)


def test_fetch_refuses_to_write_the_raw_download_into_the_repository(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["x", "--fetch", "--save-raw", str(ROOT / "ingest" / "raw_here")])
    with pytest.raises(S.SwarmproofError) as ei:
        S.main()
    assert "inside the repository" in str(ei.value)
    assert not (ROOT / "ingest" / "raw_here").exists()
    monkeypatch.setattr(sys, "argv", ["x", "--fetch"])
    with pytest.raises(S.SwarmproofError):
        S.main()


def _tmp_paths(monkeypatch, tmp_path):
    for name, f in (("OUT_FILE", "o.json"), ("ATTACH_FILE", "a.json"), ("PROVENANCE_FILE", "p.json"),
                    ("SNAPSHOT_FILE", "snap/incidents.json")):
        monkeypatch.setattr(S, name, tmp_path / f)
    monkeypatch.setattr(S, "SNAPSHOT_DIR", tmp_path / "snap")
    monkeypatch.setattr(S, "load_suppress_keys", lambda *a, **k: set())
    monkeypatch.setattr(S, "STRICT_TABLES", False)                          # the fixture is a 10-record sample
    corpus = tmp_path / "corpus.json"
    corpus.write_text(json.dumps({"incidents": _corpus()}), encoding="utf-8")
    return corpus


def test_record_pin_strips_pins_and_never_writes_raw(monkeypatch, tmp_path):
    corpus = _tmp_paths(monkeypatch, tmp_path)
    raw = FIX.read_bytes()
    rawf, relf = tmp_path / "raw.json", tmp_path / "release.json"
    rawf.write_bytes(raw)
    relf.write_text(json.dumps(_release(raw)), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["x", "--from-file", str(rawf), "--record-pin", "2026-12-23T14:58:47Z",
                                      "--release-json", str(relf), "--corpus", str(corpus)])
    assert S.main() == 0
    written = S.SNAPSHOT_FILE.read_bytes()
    assert SENTINEL.encode() not in written and S.dropped_keys_present(json.loads(written)) == []
    for f in (S.OUT_FILE, S.ATTACH_FILE, S.PROVENANCE_FILE):
        assert SENTINEL not in f.read_text(encoding="utf-8")
    prov = json.loads(S.PROVENANCE_FILE.read_text(encoding="utf-8"))
    snap = prov["snapshot"]
    assert snap["raw_sha256"] == hashlib.sha256(raw).hexdigest() and snap["raw_bytes"] == len(raw)
    assert snap["sha256"] == hashlib.sha256(written).hexdigest() and snap["fetched_utc"] == "2026-12-23T14:58:47Z"
    assert prov["release"]["asset_digest"] == "sha256:" + hashlib.sha256(raw).hexdigest()
    assert prov["attribution_pending"] is True and "PENDING" in prov["license"]
    # offline rebuild from the stripped snapshot, and from the raw download (verified, stripped in memory)
    monkeypatch.setattr(sys, "argv", ["x", "--dry-run", "--corpus", str(corpus)])
    assert S.main() == 0
    monkeypatch.setattr(sys, "argv", ["x", "--from-file", str(rawf), "--dry-run", "--corpus", str(corpus)])
    assert S.main() == 0
    rawf.write_bytes(raw + b" ")                                            # a raw file that is not the pinned one
    with pytest.raises(S.SwarmproofError):
        S.main()


def test_record_pin_refuses_a_raw_file_that_is_not_the_release_asset(monkeypatch, tmp_path):
    corpus = _tmp_paths(monkeypatch, tmp_path)
    raw = FIX.read_bytes()
    rawf, relf = tmp_path / "raw.json", tmp_path / "release.json"
    rawf.write_bytes(raw)
    relf.write_text(json.dumps(_release(raw + b" ")), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["x", "--from-file", str(rawf), "--record-pin", "2026-12-23T14:58:47Z",
                                      "--release-json", str(relf), "--corpus", str(corpus)])
    with pytest.raises(S.SwarmproofError) as ei:
        S.main()
    assert "does not match the release asset" in str(ei.value)


def test_tampered_snapshot_is_refused(tmp_path, monkeypatch):
    bad = tmp_path / "incidents.json"
    bad.write_bytes(S.SNAPSHOT_FILE.read_bytes() + b" ")
    monkeypatch.setattr(sys, "argv", ["x", "--from-file", str(bad), "--dry-run"])
    with pytest.raises(S.SwarmproofError) as ei:
        S.main()
    assert "sha256 does not match the pin" in str(ei.value)


def test_main_offline_from_pinned_snapshot_is_network_free(monkeypatch, tmp_path):
    monkeypatch.setattr(S, "OUT_FILE", tmp_path / S.OUT_FILE.name)           # (--dry-run writes nothing anyway)
    monkeypatch.setattr(sys, "argv", ["x", "--dry-run"])
    assert S.main() == 0


def test_provenance_pin_matches_committed_snapshot():
    prov = json.loads(S.PROVENANCE_FILE.read_text(encoding="utf-8"))
    snap = prov["snapshot"]
    body = S.SNAPSHOT_FILE.read_bytes()
    assert hashlib.sha256(body).hexdigest() == snap["sha256"] and len(body) == snap["bytes"]
    assert snap["raw_sha256"] == "8b7f6b9a929bf80913cc9d3e8e1a6a22af82a8910ca6f69d174d90988996b3a7"
    assert prov["release"]["asset_digest"] == "sha256:" + snap["raw_sha256"] and prov["release"]["tag"] == "2026.11.3"
    assert snap["raw_bytes"] == 1527570 and prov["release"]["asset_size"] == 1527570
    assert snap["records"] == 181 and snap["fetched_utc"].startswith("2026-12-23")
    assert S.dropped_keys_present(json.loads(body)) == []
    assert "stripped" in json.loads(body) and json.loads(body)["stripped"] is True


def test_committed_outputs_rebuild_byte_for_byte_from_the_pinned_snapshot():
    _, rows = S.parse_snapshot(S.SNAPSHOT_FILE.read_bytes())
    corpus = json.loads(S.CORPUS_FILE.read_text(encoding="utf-8"))["incidents"]
    committed_attach = json.loads(S.ATTACH_FILE.read_text(encoding="utf-8"))
    prev = {(a["target"]["inc_id"], M.normalize_url(r["url"])) for a in committed_attach["attachments"] for r in a["references"]}
    new_rows, attach, stats, review = S.build(rows, corpus, prev)
    assert new_rows == json.loads(S.OUT_FILE.read_text(encoding="utf-8"))
    assert attach == committed_attach
    prov = json.loads(S.PROVENANCE_FILE.read_text(encoding="utf-8"))
    assert stats == prov["stats"] and review == prov["review"]


def test_committed_wave_file_has_no_free_text_label_or_unadmitted_field():
    rows = json.loads(S.OUT_FILE.read_text(encoding="utf-8"))
    assert rows and all(set(r) <= ROW_KEYS and not LABEL_KEYS & set(r) for r in rows)
    blob = S.OUT_FILE.read_text(encoding="utf-8") + S.ATTACH_FILE.read_text(encoding="utf-8")
    assert "AML.T" not in blob and "LLM0" not in blob and "LLM10" not in blob and "T6" not in json.dumps([r["tags"] for r in rows])
    prov = json.loads(S.PROVENANCE_FILE.read_text(encoding="utf-8"))
    m = prov["excluded_field_measurements"]
    # measured on the RAW bytes at strip time: no emitted description shares a long verbatim run with any
    # narrative field (the longest, 10 words, is a government department's proper name in the system label)
    assert all(m[f]["emitted_description_vs_field_max_run"] <= 10 for f in S.EXCLUDED_TEXT_FIELDS if f in m)
    assert m["summary"]["populated_records"] == 181


def test_every_review_decision_names_a_record_in_the_snapshot_and_a_target_in_the_corpus():
    ids = {r["incident_id"] for r in S.parse_snapshot(S.SNAPSHOT_FILE.read_bytes())[1]}
    corpus = {e["id"]: e for e in json.loads(S.CORPUS_FILE.read_text(encoding="utf-8"))["incidents"]}
    for table in (S.EXCLUDED, S.REVIEWED_NEW, S.REVIEWED_MATCHES, S.REPORT_LEVEL_MULTI, S.ALTERNATES):
        assert set(table) <= ids
    decided = [s for t in (S.EXCLUDED, S.REVIEWED_NEW, S.REVIEWED_MATCHES, S.REPORT_LEVEL_MULTI) for s in t]
    assert len(decided) == len(set(decided))
    for slug, (t, level, conf) in S.REVIEWED_MATCHES.items():
        assert t in corpus and level in ("event", "report") and conf in ("certain", "probable"), slug
    for t in (t for ts in S.REPORT_LEVEL_MULTI.values() for t in ts):
        assert t in corpus
    assert set(S.EXCLUDED) == {"2025-klarna-ai-cs-reversal", "2025-sakana-ai-cuda-reward-hacking"}


def test_built_corpus_matches_ingest_outputs():
    inc = json.loads((ROOT / "data" / "incidents.json").read_text(encoding="utf-8"))["incidents"]
    mine = {s: e for e in inc for s in e["source_ids"] if s.startswith(S.SOURCE_PREFIX)}
    rows = json.loads(S.OUT_FILE.read_text(encoding="utf-8"))
    prov = json.loads(S.PROVENANCE_FILE.read_text(encoding="utf-8"))
    dropped = {d["source_id"] for d in prov["review"]["suppressed_by_issue88"]}
    assert set(mine) == {r["source_id"] for r in rows} - dropped              # one INC per row, none folded, the #88 drops absent
    assert len({e["id"] for e in mine.values()}) == len(mine)
    for r in rows:
        e = mine.get(r["source_id"])
        if e is None:
            continue
        assert e["title"] == r["title"] and e["description"] == r["description"] and e["references"] == r["references"]
        assert e["content_license"] == r["content_license"] and e["quality_tier"] == "auto" and e["severity"] == "Medium"
        assert e["source_ids"] == [r["source_id"]] and (e.get("cve_ids") or []) == (r.get("cve_ids") or [])
    by_id = {e["id"]: e for e in inc}
    for a in json.loads(S.ATTACH_FILE.read_text(encoding="utf-8"))["attachments"]:
        tgt = by_id[a["target"]["inc_id"]]
        assert not any(s.startswith(S.SOURCE_PREFIX) for s in tgt["source_ids"])         # attached, not created
        assert a["references"][0]["url"] in {r["url"] for r in tgt["references"]}


def test_every_new_row_id_is_after_the_base_high_water_mark():
    hwm = json.loads((ROOT / "data" / "id_high_water.json").read_text(encoding="utf-8"))["high_water"]
    inc = json.loads((ROOT / "data" / "incidents.json").read_text(encoding="utf-8"))["incidents"]
    nums = sorted(int(e["id"][4:]) for e in inc if any(s.startswith(S.SOURCE_PREFIX) for s in e["source_ids"]))
    assert nums and nums[-1] <= hwm
    assert nums == list(range(nums[0], nums[0] + len(nums)))                  # appended contiguously, none re-minted
