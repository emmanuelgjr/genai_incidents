"""Unit tests for the merge / normalize / dedupe primitives."""

from __future__ import annotations

import datetime
import json as _json

import pytest

import merge_and_dedupe as m


def test_classify_attack_vector_prompt_injection():
    assert m.classify_attack_vector("Indirect prompt injection in chatbot") == "indirect-prompt-injection"
    assert m.classify_attack_vector("Standard prompt injection variant") == "prompt-injection"


def test_classify_attack_vector_misc():
    assert m.classify_attack_vector("Path traversal in MLflow") == "path-traversal"
    assert m.classify_attack_vector("Command injection via shell") == "command-injection"
    assert m.classify_attack_vector("SSRF in Copilot") == "ssrf"
    assert m.classify_attack_vector("Voice clone scam targeted CFO") == "deepfake"
    assert m.classify_attack_vector("Supply-chain malicious package") == "supply-chain"


def test_classify_attack_vector_new_patterns():
    assert m.classify_attack_vector("ChatGPT hallucinated a court case") == "hallucination"
    assert m.classify_attack_vector("AI-generated misinformation campaign") == "misinformation"
    assert m.classify_attack_vector("Phishing email crafted by LLM") == "phishing"
    assert m.classify_attack_vector("Ransomware attack on hospital") == "ransomware"
    assert m.classify_attack_vector("Impersonating CEO via AI voice") == "deepfake"
    assert m.classify_attack_vector("Arbitrary code execution in TensorFlow") == "rce"
    assert m.classify_attack_vector("RAG poisoning via injected documents") == "memory-poisoning"
    assert m.classify_attack_vector("Resource exhaustion via token flooding") == "dos"
    assert m.classify_attack_vector("Dependency confusion in PyTorch package") == "supply-chain"


def test_classify_attack_vector_harm_vectors():
    # New high-precision AI-harm vectors (catch the AIAAIC "other" residue).
    assert m.classify_attack_vector(
        "CivitAI accused of generating synthetic 'child pornography' images"
    ) == "csam-generation"
    assert m.classify_attack_vector(
        "Purportedly AI-generated sexual images of at least 400 minors at a school"
    ) == "csam-generation"
    assert m.classify_attack_vector(
        "Character.AI companion encouraged a teen toward self-harm and suicide"
    ) == "unsafe-advice"
    assert m.classify_attack_vector(
        "Leonardo AI generates celebrity non-consensual porn images"
    ) == "deepfake"
    assert m.classify_attack_vector(
        "Clearview AI facial recognition scraped billions of faces (BIPA)"
    ) == "privacy-violation"
    assert m.classify_attack_vector(
        "Amazon scraps recruiting tool showing gender bias against women"
    ) == "algorithmic-bias"
    assert m.classify_attack_vector(
        "ChatGPT defamed a radio host by inventing an embezzlement case"
    ) == "misinformation"


def test_classify_attack_vector_harm_precision():
    # Regression guards: AIAAIC category-label tokens and non-generative
    # automated-decision errors must NOT be force-fit into a harm vector.
    # "Automation bias" (over-trust in automation) is not algorithmic bias.
    assert m.classify_attack_vector(
        "Amazon AI coding bot causes AWS outage. Ethical issues: Automation bias; "
        "Autonomy/agency. Response: Policy review/update."
    ) is None
    # A flawed RPA debt-recovery system is not generative-AI misinformation.
    assert m.classify_attack_vector(
        "Robodebt system falsely accused Australians of welfare debt via RPA"
    ) is None


def test_seed_frameworks_from_vector_security():
    e = {"attack_vector": "rce"}
    m.seed_frameworks_from_vector(e)
    assert e["owasp_llm"] == ["LLM10"]


def test_seed_frameworks_from_vector_harm_nist():
    e = {"attack_vector": "privacy-violation"}
    m.seed_frameworks_from_vector(e)
    assert e.get("nist_ai_rmf") and not e.get("owasp_llm")
    e2 = {"attack_vector": "algorithmic-bias"}
    m.seed_frameworks_from_vector(e2)
    assert e2["nist_ai_rmf"] == ["MEASURE-2.11"]


def test_seed_frameworks_never_overrides_existing():
    e = {"attack_vector": "rce", "owasp_llm": ["LLM01"]}
    m.seed_frameworks_from_vector(e)
    assert e["owasp_llm"] == ["LLM01"]  # untouched


def test_seed_frameworks_skips_unmappable_vector():
    e = {"attack_vector": "other"}
    m.seed_frameworks_from_vector(e)
    assert not e.get("owasp_llm") and not e.get("nist_ai_rmf")


def test_quality_tier_aiaaic_slug_vs_numeric():
    # Hand-picked AIAAIC slug entries are reviewed; the numeric bulk sheet is auto.
    assert m._classify_quality_tier({"source_ids": ["AIAAIC-arup-25m-cfo"]}) == "reviewed"
    assert m._classify_quality_tier({"source_ids": ["AIAAIC2257"]}) == "auto"


def test_quality_tier_cve_cvss_is_reviewed():
    # NVD-analyst-scored CVEs are reviewed; unscored raw pulls stay auto.
    assert m._classify_quality_tier(
        {"source_ids": ["CVE-2026-1"], "cvss_score": 9.8}
    ) == "reviewed"
    assert m._classify_quality_tier({"source_ids": ["CVE-2026-1"]}) == "auto"


def test_curation_overrides_file_loads_and_is_valid():
    ov = m._load_curation_overrides()
    assert isinstance(ov, dict)
    # Every override must be a dict; quality_tier (if set) must be valid.
    for sid, fields in ov.items():
        assert isinstance(fields, dict), sid
        if "quality_tier" in fields:
            assert fields["quality_tier"] in ("curated", "reviewed", "auto"), sid


def test_fill_taxonomy_populates_atlas_tactics():
    e = {"owasp_llm": [], "owasp_asi": [], "mitre_atlas": ["AML.T0048"], "nist_ai_rmf": []}
    m.fill_taxonomy(e)
    # AML.T0048 (External Harms) maps to the Impact tactic in current ATLAS.
    assert e.get("mitre_atlas_tactics"), "tactics should be populated"
    assert all(t.startswith("AML.TA") for t in e["mitre_atlas_tactics"])


def test_fill_taxonomy_subtechnique_inherits_parent_tactics():
    parent = {"mitre_atlas": ["AML.T0048"]}
    child = {"mitre_atlas": ["AML.T0048.003"]}
    m.fill_taxonomy(parent)
    m.fill_taxonomy(child)
    assert child.get("mitre_atlas_tactics") == parent.get("mitre_atlas_tactics")


def test_classify_attack_vector_no_match():
    assert m.classify_attack_vector("Generic AI failure with no specifics") is None


def test_normalize_url_strips_protocol_and_query():
    assert m.normalize_url("https://www.Example.com/path/?utm=1") == "example.com/path"
    assert m.normalize_url("http://example.com/a#frag") == "example.com/a"
    assert m.normalize_url("") == ""


def test_title_key_collapses_punctuation():
    a = m.title_key("LangChain RCE — CVE-2026-12345!")
    b = m.title_key("LangChain rce CVE 2026 12345")
    assert a == b


def test_normalize_entry_handles_source_id_or_source_ids():
    base = {
        "title": "Test incident",
        "description": "This is a long enough description for the normaliser to accept.",
        "year": 2026,
        "date": "2026-04-01",
        "references": [{"url": "https://example.com/inc/1"}],
    }
    e1 = m.normalize_entry({**base, "source_id": "AIID-99"})
    e2 = m.normalize_entry({**base, "source_ids": ["AIID-99", "OECD-AIM-x"]})
    e3 = m.normalize_entry({**base, "source_id": "AIID-99", "extra_source_ids": ["OECD-AIM-x"]})
    assert e1["source_ids"] == ["AIID-99"]
    assert set(e2["source_ids"]) == {"AIID-99", "OECD-AIM-x"}
    assert set(e3["source_ids"]) == {"AIID-99", "OECD-AIM-x"}


def test_normalize_entry_lifts_aiid_id_from_source_id():
    entry = m.normalize_entry(
        {
            "title": "Deepfake spread on TikTok",
            "description": "A long enough description to pass the minimum length filter.",
            "year": 2026,
            "source_id": "AIID-1234",
            "references": [{"url": "https://incidentdatabase.ai/cite/1234/"}],
        }
    )
    assert entry["aiid_id"] == 1234


def test_normalize_entry_classifies_attack_vector_when_other():
    entry = m.normalize_entry(
        {
            "title": "SSRF in MLflow tracking server",
            "description": "A server-side request forgery flaw was patched in MLflow 3.9.",
            "year": 2026,
            "attack_vector": "other",
            "source_id": "CVE-2026-1",
            "references": [{"url": "https://nvd.nist.gov/vuln/detail/CVE-2026-1"}],
        }
    )
    assert entry["attack_vector"] == "ssrf"


def test_normalize_entry_keeps_explicit_attack_vector():
    entry = m.normalize_entry(
        {
            "title": "Voice clone scam at a bank",
            "description": "An attacker used an AI voice clone to authorise a wire transfer.",
            "year": 2026,
            "attack_vector": "deepfake",
            "source_id": "RES-x",
            "references": [{"url": "https://example.com/r"}],
        }
    )
    assert entry["attack_vector"] == "deepfake"


def test_normalize_entry_widens_cve_pattern():
    entry = m.normalize_entry(
        {
            "title": "A 9-digit CVE issued",
            "description": "Some CVE pipelines now assign 8-9 digit numbers.",
            "year": 2026,
            "source_id": "CVE-2026-100000001",
            "cve_ids": ["CVE-2026-100000001"],
            "references": [{"url": "https://example.com/cve"}],
        }
    )
    assert entry["cve_ids"] == ["CVE-2026-100000001"]


def test_merge_into_takes_more_specific_date():
    target = {"date": "2024", "year": 2024, "severity": "Medium"}
    src = {"date": "2024-03-18", "year": 2024, "severity": "Medium", "references": []}
    m.merge_into(target, src)
    assert target["date"] == "2024-03-18"


def test_merge_into_overrides_future_year():
    target = {"date": "2027", "year": 2027, "severity": "Medium"}
    src = {"date": "2024-03-18", "year": 2024, "severity": "Medium", "references": []}
    m.merge_into(target, src)
    assert target["date"] == "2024-03-18"
    assert target["year"] == 2024


def test_merge_into_merges_cwe_ids():
    target = {"cwe_ids": ["CWE-79"], "severity": "Medium", "references": []}
    src = {"cwe_ids": ["CWE-918", "CWE-79"], "severity": "Medium", "references": []}
    m.merge_into(target, src)
    assert target["cwe_ids"] == ["CWE-79", "CWE-918"]


def test_maybe_rewrite_cve_title():
    entry = {
        "title": "A flaw has been found in MLflow up to 3.8.0.",
        "attack_vector": "ssrf",
        "cve_ids": ["CVE-2026-2393"],
        "description": "SSRF in MLflow",
    }
    m.maybe_rewrite_cve_title(entry)
    assert entry["title"] == "MLflow — Ssrf (CVE-2026-2393)"


def test_classify_quality_tier_curated_legacy():
    assert m._classify_quality_tier({"source_ids": ["LEGACY-INC-00012"]}) == "curated"


def test_classify_quality_tier_curated_with_mitigations():
    entry = {"source_ids": ["RES-x", "AIID-1"], "mitigations": ["patch", "scan"]}
    assert m._classify_quality_tier(entry) == "curated"


def test_classify_quality_tier_reviewed():
    entry = {"source_ids": ["AIID-1"]}
    assert m._classify_quality_tier(entry) == "reviewed"


def test_classify_quality_tier_auto():
    entry = {"source_ids": ["CVE-2026-1234"]}
    assert m._classify_quality_tier(entry) == "auto"


def test_classify_corpus_security_wins_via_cve():
    entry = {"cve_ids": ["CVE-2026-1"], "title": "Discrimination via biased model"}
    assert m._classify_corpus(entry) == "security"


def test_classify_corpus_security_via_keyword():
    entry = {"title": "Deepfake CEO scam at a bank", "description": "..."}
    assert m._classify_corpus(entry) == "security"


def test_classify_corpus_ai_harm():
    entry = {
        "title": "Hiring algorithm discriminates against women",
        "description": "Algorithmic bias in resume screening.",
    }
    assert m._classify_corpus(entry) == "ai-harm"


def test_classify_corpus_default_security():
    entry = {"title": "Some neutral entry", "description": "No keywords."}
    assert m._classify_corpus(entry) == "security"


def test_normalise_severity_handles_garbage_inputs():
    assert m._normalise_severity("None") == "Medium"
    assert m._normalise_severity(None) == "Medium"
    assert m._normalise_severity("") == "Medium"
    assert m._normalise_severity("not a severity") == "Medium"
    assert m._normalise_severity("HIGH") == "High"
    assert m._normalise_severity("critical") == "Critical"


def test_aiid_oecd_source_id_normalised():
    """`AIID-N-OECD` (legacy bridge file) collapses to canonical `AIID-N`."""
    entry = m.normalize_entry(
        {
            "title": "Some Old AIID incident",
            "description": "A long enough description to pass the minimum length filter.",
            "year": 2020,
            "source_ids": ["AIID-74-OECD"],
            "references": [{"url": "https://incidentdatabase.ai/cite/74/"}],
        }
    )
    assert "AIID-74" in entry["source_ids"]
    assert "AIID-74-OECD" not in entry["source_ids"]


def test_maybe_rewrite_cve_title_leaves_curated_titles_alone():
    entry = {
        "title": "Microsoft Copilot Studio indirect prompt injection (CVE-2026-21520)",
        "attack_vector": "indirect-prompt-injection",
        "cve_ids": ["CVE-2026-21520"],
        "description": "Detailed write-up",
    }
    m.maybe_rewrite_cve_title(entry)
    assert entry["title"].startswith("Microsoft Copilot Studio")


def test_maybe_rewrite_cve_title_handles_product_blurb():
    """`<Product> is a/an <description>.` titles from NVD get rewritten when we
    have a CVE to anchor the resulting title."""
    entry = {
        "title": "Gradio is an open-source Python package designed for quick prototyping.",
        "attack_vector": "path-traversal",
        "cve_ids": ["CVE-2024-1234"],
        "description": "Path traversal in Gradio.",
    }
    m.maybe_rewrite_cve_title(entry)
    assert entry["title"] == "Gradio — Path Traversal (CVE-2024-1234)"


def test_maybe_rewrite_cve_title_skips_blurb_without_cve():
    """Don't invent a generic title when there's no CVE to ground it."""
    entry = {
        "title": "Some Tool is a productivity helper for developers.",
        "attack_vector": "other",
        "description": "Some Tool is a productivity helper for developers.",
    }
    m.maybe_rewrite_cve_title(entry)
    assert entry["title"].startswith("Some Tool is a")


def test_load_retained_priors_excludes_deprecated():
    prev = [
        {"id": "INC-00001", "title": "kept"},
        {"id": "INC-00002", "title": "deprecated"},
    ]
    out = m.load_retained_priors(prev, {"INC-00002"})
    assert [e["id"] for e in out] == ["INC-00001"]


def test_load_retained_priors_keeps_all_when_none_deprecated():
    prev = [{"id": "INC-00001"}, {"id": "INC-00002"}]
    out = m.load_retained_priors(prev, set())
    assert len(out) == 2


def test_load_retained_priors_skips_entries_without_id():
    prev = [{"title": "no id"}, {"id": "INC-00003", "title": "ok"}]
    out = m.load_retained_priors(prev, set())
    assert [e["id"] for e in out] == ["INC-00003"]


def test_load_retained_priors_all_deprecated_returns_empty():
    prev = [{"id": "INC-00001"}, {"id": "INC-00002"}]
    out = m.load_retained_priors(prev, {"INC-00001", "INC-00002"})
    assert out == []


class _FrozenDate(datetime.date):
    """date subclass whose today() is pinned, for cross-day determinism tests."""
    _pinned = datetime.date(2099, 6, 1)

    @classmethod
    def today(cls):
        return cls._pinned


def _oecd_entry(sid, title):
    return {
        "source_id": sid,
        "title": title,
        "description": "A description long enough to pass the minimum length filter.",
        "year": 2026,
        "date": "2026-04-01",
        "attack_vector": "deepfake",
        "severity": "High",
        "references": [{"url": f"https://oecd.ai/en/incidents/{sid}"}],
        "tags": ["oecd-aim"],
    }


def _setup_tmp_repo(tmp_path, monkeypatch):
    data = tmp_path / "data"
    ingest = tmp_path / "ingest"
    data.mkdir()
    ingest.mkdir()
    monkeypatch.setattr(m, "DATA", data)
    monkeypatch.setattr(m, "INGEST", ingest)
    monkeypatch.setattr(m, "DEPRECATIONS_PATH", data / "id_deprecations.json")
    monkeypatch.setattr(m, "CURATION_OVERRIDES_PATH", data / "curation_overrides.json")
    monkeypatch.setattr(m, "SOURCE_FRESHNESS_PATH", data / "source_freshness.json")
    # v2.13.0 item 4: never read the real ruled-appends input in a tmp build.
    monkeypatch.setattr(m, "RULED_DEPRECATION_APPENDS_PATHS", (data / "ruled_appends.json",))
    # WS4-T10 build guard: this harness deliberately builds from a
    # from-scratch tmp corpus with no legacy_consolidated.json, which is
    # exactly the shape main() otherwise refuses to build from silently
    # (see test_missing_legacy_consolidated_fails_loudly). Opt in via the
    # same env var a real standalone run would need.
    monkeypatch.setenv("MERGE_ALLOW_MISSING_LEGACY", "1")
    # WS4-T19: point the split-authorization guard at a tmp, normally
    # nonexistent file so tests never read the real, committed
    # docs/audits/WS4-T19-authorized-splits-*.json -- a test that WANTS a
    # populated allowlist writes to this path itself.
    monkeypatch.setattr(m, "SPLIT_AUTHORIZATION_PATH", data / "split_authorization.json")

    return data, ingest


def test_retention_keeps_dropped_incident_with_stable_id(tmp_path, monkeypatch):
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)

    # First build: source emits two incidents.
    (ingest / "src.json").write_text(_json.dumps(
        [_oecd_entry("OECD-AIM-A", "Incident A"),
         _oecd_entry("OECD-AIM-B", "Incident B")]
    ), encoding="utf-8")
    m.main()
    first = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    id_by_src = {
        s: e["id"] for e in first["incidents"] for s in e["source_ids"]
    }
    assert {"OECD-AIM-A", "OECD-AIM-B"} <= set(id_by_src)
    assert len(id_by_src) == 2
    b_id = id_by_src["OECD-AIM-B"]

    # Second build: source dropped incident B (aged out / removed upstream).
    (ingest / "src.json").write_text(_json.dumps(
        [_oecd_entry("OECD-AIM-A", "Incident A")]
    ), encoding="utf-8")
    m.main()
    second = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    src_ids_second = {s for e in second["incidents"] for s in e["source_ids"]}

    # B is retained, with the SAME id it had before.
    assert "OECD-AIM-B" in src_ids_second, "dropped incident must be retained"
    b_id_second = next(
        e["id"] for e in second["incidents"] if "OECD-AIM-B" in e["source_ids"]
    )
    assert b_id_second == b_id


def test_deprecated_id_is_not_resurrected(tmp_path, monkeypatch):
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    # Prior output contains INC-09999, which is recorded as deprecated.
    (data / "incidents.json").write_text(_json.dumps({
        "incidents": [{
            **m.normalize_entry(_oecd_entry("OECD-AIM-DEAD", "Dead dup")),
            "id": "INC-09999", "added": "2026-01-01", "updated": "2026-01-01",
        }]
    }), encoding="utf-8")
    (data / "id_deprecations.json").write_text(_json.dumps({
        "deprecations": [{"from": "INC-09999", "into": "INC-00001",
                          "reason": "merged", "date": "2026-01-01"}]
    }), encoding="utf-8")
    # Current ingest has one live incident.
    (ingest / "src.json").write_text(_json.dumps(
        [_oecd_entry("OECD-AIM-LIVE", "Live incident")]
    ), encoding="utf-8")
    m.main()
    out = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    src_ids = {s for e in out["incidents"] for s in e["source_ids"]}
    assert "OECD-AIM-DEAD" not in src_ids, "deprecated entry must not be resurrected"
    assert "OECD-AIM-LIVE" in src_ids, "live incident must still be present"


# --- WS4-T15: deprecation persistence -------------------------------------

def test_second_deprecation_record_survives_rebuild(tmp_path, monkeypatch):
    """A superseding record for a `from` id that ALREADY has one record must
    survive an ordinary rebuild (invariant 9: append-only, never delete).

    Demonstrated bug (WS4-T10 unmerge design, §8.2's superseding note):
    `seen_from = {d.get("from"): d for d in prev_deprec if d.get("from")}`
    is a plain dict comprehension keyed on `from` -- it silently collapses
    two on-disk records for the same `from` down to one on the very next
    `make build`, which is exactly what a deliberately-appended superseding
    ("resplit") record needs NOT to happen. This test locks in the fix:
    both records must still be on disk, in their original order, after a
    rebuild that changes nothing about this `from` id."""
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    (data / "incidents.json").write_text(_json.dumps({
        "incidents": [{
            **m.normalize_entry(_oecd_entry("OECD-AIM-LIVE", "Live incident")),
            "id": "INC-00001", "added": "2026-01-01", "updated": "2026-01-01",
        }]
    }), encoding="utf-8")
    # Two records for the SAME `from`: an original `merged` record, and a
    # later correcting record a remediation script appended -- exactly the
    # shape WS4-T15's `resplit` record type is for. `merge_and_dedupe.py`
    # itself never writes a second record for an already-deprecated `from`
    # (that part of the old behaviour is intentionally preserved); this
    # simulates the record already being on disk when an ORDINARY rebuild
    # runs next, which is the case that broke.
    (data / "id_deprecations.json").write_text(_json.dumps({
        "deprecations": [
            {"from": "INC-09999", "into": "INC-00002", "reason": "merged",
             "date": "2026-01-01"},
            {"from": "INC-09999", "into": "INC-00001", "reason": "resplit",
             "date": "2026-02-01", "supersedes_date": "2026-01-01"},
        ]
    }), encoding="utf-8")
    (ingest / "src.json").write_text(_json.dumps(
        [_oecd_entry("OECD-AIM-LIVE", "Live incident")]
    ), encoding="utf-8")
    m.main()
    deps = _json.loads(
        (data / "id_deprecations.json").read_text(encoding="utf-8")
    )["deprecations"]
    for_from = [d for d in deps if d.get("from") == "INC-09999"]
    assert len(for_from) == 2, (
        "an ordinary rebuild must not collapse a superseding record away "
        f"(invariant 9) -- got {for_from}"
    )
    assert for_from[0]["reason"] == "merged"
    assert for_from[1]["reason"] == "resplit"
    # Precedence: the LAST record in file order is authoritative --
    # `_load_deprecations()` (src/genai_incidents/__init__.py) and
    # `check_integrity` (scripts/validate.py) both resolve this way.
    assert for_from[-1]["into"] == "INC-00001"


def test_deprecations_file_order_is_never_resorted_even_with_date_inversions(
    tmp_path, monkeypatch,
):
    """BOUNCE defect 3: "file order is append order is chronological
    order, by construction" is a claim about CODE, and code can be edited
    -- it needs a test that fails the moment anything re-sorts the
    combined list, not just an argument. `data/id_deprecations.json` has
    57 real date inversions (a later-appended record with an earlier
    date), so precedence CANNOT be "sort by date": a rebuild that
    reintroduced `sorted(deprecations_all, key=(from, date))` would flip
    precedence on exactly this shape while the record COUNT stays
    balanced at 2 -- an aggregate that looks fine while the thing it is
    supposed to protect (which record is authoritative) is wrong
    (working agreement 6, form d)."""
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    (data / "incidents.json").write_text(_json.dumps({
        "incidents": [{
            **m.normalize_entry(_oecd_entry("OECD-AIM-LIVE", "Live incident")),
            "id": "INC-00001", "added": "2026-01-01", "updated": "2026-01-01",
        }]
    }), encoding="utf-8")
    seed = [
        {"from": "INC-09999", "into": "INC-00002", "reason": "merged",
         "date": "2026-02-01"},   # appended FIRST, but dated LATER
        {"from": "INC-09999", "into": "INC-00001", "reason": "resplit",
         "date": "2026-01-01"},   # appended SECOND (authoritative), dated EARLIER
    ]
    (data / "id_deprecations.json").write_text(_json.dumps({"deprecations": seed}), encoding="utf-8")
    (ingest / "src.json").write_text(_json.dumps(
        [_oecd_entry("OECD-AIM-LIVE", "Live incident")]
    ), encoding="utf-8")
    m.main()
    out = _json.loads(
        (data / "id_deprecations.json").read_text(encoding="utf-8")
    )["deprecations"]
    assert out == seed, (
        f"the file must never be re-sorted -- append order alone carries "
        f"precedence, regardless of date: {out}"
    )
    assert out[-1]["reason"] == "resplit", (
        "the LAST record in file order must stay authoritative even "
        f"though its date is earlier than the record before it: {out}"
    )


def _approve_merge(tmp_path, monkeypatch, frm, into):
    """D42: these tests exercise deprecation persistence with OECD-AIM-* fixture
    ids, which the refresh-merge gate (correctly) refuses without a user
    approval. Supply one, through the real approval-file path."""
    entries = [{"kind": "merge", "from": frm, "into": into}]
    p = tmp_path / "approved-refresh-merges.json"
    p.write_text(_json.dumps({
        "entries": entries,
        "authorization": {"decision": "TEST", "ruled_by": "user",
                          "entries_sha256": m._refresh_merge_entries_sha256(entries)},
    }), encoding="utf-8")
    monkeypatch.setattr(m, "REFRESH_MERGE_APPROVAL_PATH", p)



def test_ordinary_rebuild_still_refuses_second_record_for_new_from(tmp_path, monkeypatch):
    """The persistence fix must not turn off the EXISTING guard against an
    ordinary rebuild silently double-writing a record for an id its own
    dedupe logic retires (e.g. re-run with the same inputs, twice). Only a
    deliberately-appended on-disk record (see the previous test) may create
    a second entry for one `from`."""
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    _approve_merge(tmp_path, monkeypatch, "INC-00002", "INC-00001")
    prev_a = {
        **m.normalize_entry(_oecd_entry("OECD-AIM-OLD-A", "Old incident A")),
        "id": "INC-00001", "added": "2026-01-01", "updated": "2026-01-01",
        "cve_ids": ["CVE-2026-0002"], "source_ids": ["OECD-AIM-OLD-A"],
    }
    prev_b = {
        **m.normalize_entry(_oecd_entry("OECD-AIM-OLD-B", "Old incident B")),
        "id": "INC-00002", "added": "2026-01-01", "updated": "2026-01-01",
        "cve_ids": ["CVE-2026-0002"], "source_ids": ["OECD-AIM-OLD-B"],
    }
    (data / "incidents.json").write_text(
        _json.dumps({"incidents": [prev_a, prev_b]}), encoding="utf-8"
    )
    fresh_a = _oecd_entry("OECD-AIM-OLD-A", "Old incident A")
    fresh_a["cve_ids"] = ["CVE-2026-0002"]
    fresh_b = _oecd_entry("OECD-AIM-OLD-B", "Old incident B")
    fresh_b["cve_ids"] = ["CVE-2026-0002"]
    (ingest / "src.json").write_text(_json.dumps([fresh_a, fresh_b]), encoding="utf-8")
    m.main()  # first rebuild: merges A+B, writes one `merged` record for B
    m.main()  # second, identical rebuild against the now-committed output
    deps = _json.loads(
        (data / "id_deprecations.json").read_text(encoding="utf-8")
    ).get("deprecations", [])
    for_b = [d for d in deps if d.get("from") == "INC-00002"]
    assert len(for_b) == 1, (
        f"an ordinary rebuild must not create a duplicate record: {for_b}"
    )


def test_merged_deprecation_persists_retired_source_ids(tmp_path, monkeypatch):
    """WS4-T15 item 3: a `merged` deprecation record must capture the
    retired id's own `source_ids` from the last committed build, so a
    guard can check it later without manual git archaeology."""
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    _approve_merge(tmp_path, monkeypatch, "INC-00002", "INC-00001")
    # Prior build: two entries that are about to merge under a shared CVE.
    prev_a = {
        **m.normalize_entry(_oecd_entry("OECD-AIM-OLD-A", "Old incident A")),
        "id": "INC-00001", "added": "2026-01-01", "updated": "2026-01-01",
        "cve_ids": ["CVE-2026-0001"], "source_ids": ["OECD-AIM-OLD-A", "S-EXTRA-1"],
    }
    prev_b = {
        **m.normalize_entry(_oecd_entry("OECD-AIM-OLD-B", "Old incident B")),
        "id": "INC-00002", "added": "2026-01-01", "updated": "2026-01-01",
        "cve_ids": ["CVE-2026-0001"], "source_ids": ["OECD-AIM-OLD-B"],
    }
    (data / "incidents.json").write_text(
        _json.dumps({"incidents": [prev_a, prev_b]}), encoding="utf-8"
    )
    # Fresh ingest re-surfaces both under the same CVE -- they merge into one
    # row, and the higher (INC-00002) id must be recorded as `merged` into
    # the survivor (INC-00001), carrying INC-00002's OWN prior source_ids.
    fresh_a = _oecd_entry("OECD-AIM-OLD-A", "Old incident A")
    fresh_a["cve_ids"] = ["CVE-2026-0001"]
    fresh_b = _oecd_entry("OECD-AIM-OLD-B", "Old incident B")
    fresh_b["cve_ids"] = ["CVE-2026-0001"]
    (ingest / "src.json").write_text(_json.dumps([fresh_a, fresh_b]), encoding="utf-8")
    m.main()
    deps = _json.loads(
        (data / "id_deprecations.json").read_text(encoding="utf-8")
    )["deprecations"]
    rec = next(d for d in deps if d.get("from") == "INC-00002")
    assert rec["reason"] == "merged"
    assert rec["into"] == "INC-00001"
    assert rec.get("retired_source_ids") == ["OECD-AIM-OLD-B"]


def test_issue88_fixpoint_ignores_a_superseded_record_and_never_mutates_it(
    tmp_path, monkeypatch,
):
    """BOUNCE defect 1: the issue-88 EXCLUDE-bucket fixpoint must reason
    about the AUTHORITATIVE (latest-per-`from`) record only, and must fix
    a genuinely-dangling redirect by APPENDING a new terminal record, never
    by mutating an existing one in place.

    Demonstrated failure before this fix: a STALE record pointing into an
    EXCLUDE bucket got rewritten to `into: null` even though a LATER,
    authoritative record for the same `from` already pointed at a live id
    -- and the bogus rewrite propagated `from` into `removed_terminal`,
    wrongly nulling a THIRD PARTY's live redirect that cited it
    (`INC-09998 -> INC-09999`, where `INC-09999`'s OWN authoritative
    record pointed at a live id all along)."""
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    bucket = sorted(m.ISSUE88_EXCLUDE)[0]  # a real EXCLUDE-bucket id
    live = {
        **m.normalize_entry(_oecd_entry("OECD-AIM-LIVE", "Live incident")),
        "id": "INC-00001", "added": "2026-01-01", "updated": "2026-01-01",
    }
    (data / "incidents.json").write_text(_json.dumps({"incidents": [live]}), encoding="utf-8")
    seed = [
        # Stale: into the EXCLUDE bucket.
        {"from": "INC-09999", "into": bucket, "reason": "merged", "date": "2026-01-01"},
        # Authoritative (later): superseding, points at a LIVE id.
        {"from": "INC-09999", "into": "INC-00001", "reason": "resplit", "date": "2026-02-01"},
        # A third party citing INC-09999.
        {"from": "INC-09998", "into": "INC-09999", "reason": "merged", "date": "2026-03-01"},
    ]
    (data / "id_deprecations.json").write_text(_json.dumps({"deprecations": seed}), encoding="utf-8")
    (ingest / "src.json").write_text(_json.dumps(
        [_oecd_entry("OECD-AIM-LIVE", "Live incident")]
    ), encoding="utf-8")
    m.main()
    out = _json.loads(
        (data / "id_deprecations.json").read_text(encoding="utf-8")
    )["deprecations"]
    assert out == seed, (
        "no record may be mutated, and no spurious fix appended, when the "
        f"AUTHORITATIVE record for every `from` already resolves live: {out}"
    )


def test_issue88_fixpoint_appends_a_fix_for_a_genuinely_dangling_authoritative_record(
    tmp_path, monkeypatch,
):
    """The complementary, still-must-work case: when the AUTHORITATIVE
    record for a `from` genuinely points into an EXCLUDE bucket, the
    fixpoint must still append a terminal `out-of-scope` record for it
    AND for anything transitively citing it -- without mutating the
    original record, and idempotently across repeated rebuilds."""
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    bucket = sorted(m.ISSUE88_EXCLUDE)[0]
    live = {
        **m.normalize_entry(_oecd_entry("OECD-AIM-LIVE", "Live incident")),
        "id": "INC-00001", "added": "2026-01-01", "updated": "2026-01-01",
    }
    (data / "incidents.json").write_text(_json.dumps({"incidents": [live]}), encoding="utf-8")
    seed = [
        {"from": "INC-09999", "into": bucket, "reason": "merged", "date": "2026-01-01"},
        {"from": "INC-09998", "into": "INC-09999", "reason": "merged", "date": "2026-03-01"},
    ]
    (data / "id_deprecations.json").write_text(_json.dumps({"deprecations": seed}), encoding="utf-8")
    (ingest / "src.json").write_text(_json.dumps(
        [_oecd_entry("OECD-AIM-LIVE", "Live incident")]
    ), encoding="utf-8")
    m.main()
    m.main()  # rebuild again against the now-fixed, committed state
    out = _json.loads(
        (data / "id_deprecations.json").read_text(encoding="utf-8")
    )["deprecations"]
    # The two ORIGINAL records survive verbatim (append-only)...
    assert out[0] == seed[0]
    assert out[1] == seed[1]
    # ...and exactly one terminal fix was appended for each `from` --
    # not two, even across two rebuilds (idempotent).
    fixes = [d for d in out if d.get("reason") == "out-of-scope"]
    assert len(fixes) == 2
    by_from = {d["from"]: d for d in fixes}
    assert by_from.keys() == {"INC-09999", "INC-09998"}
    assert all(d["into"] is None for d in fixes)
    assert len(out) == 4


def test_build_is_deterministic_across_days(tmp_path, monkeypatch):
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    (ingest / "src.json").write_text(_json.dumps(
        [_oecd_entry("OECD-AIM-A", "Incident A"),
         _oecd_entry("OECD-AIM-B", "Incident B")]
    ), encoding="utf-8")

    # Build on "day 1".
    monkeypatch.setattr(m, "date", _FrozenDate)
    monkeypatch.setattr(_FrozenDate, "_pinned", datetime.date(2099, 6, 1))
    m.main()
    day1 = (data / "incidents.json").read_text(encoding="utf-8")

    # Rebuild on a LATER calendar day with identical inputs.
    monkeypatch.setattr(_FrozenDate, "_pinned", datetime.date(2099, 6, 2))
    m.main()
    day2 = (data / "incidents.json").read_text(encoding="utf-8")

    assert day1 == day2, "rebuild on a later UTC day must be byte-identical"


def test_retention_topup_idempotent_after_drop(tmp_path, monkeypatch):
    """Once a dropped incident is carried forward, further rebuilds with the
    same inputs must be byte-stable (the top-up must not oscillate)."""
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    (ingest / "src.json").write_text(_json.dumps(
        [_oecd_entry("OECD-AIM-A", "Incident A"),
         _oecd_entry("OECD-AIM-B", "Incident B")]
    ), encoding="utf-8")
    m.main()

    # B drops out of the source; it must be carried forward, then stay stable.
    (ingest / "src.json").write_text(_json.dumps(
        [_oecd_entry("OECD-AIM-A", "Incident A")]
    ), encoding="utf-8")
    m.main()
    second = (data / "incidents.json").read_text(encoding="utf-8")
    m.main()
    third = (data / "incidents.json").read_text(encoding="utf-8")

    assert second == third, "retention top-up must be idempotent across rebuilds"
    d = _json.loads(third)
    assert d["incident_count"] == 2, "A (fresh) + B (carried forward)"
    srcs = {s for e in d["incidents"] for s in e["source_ids"]}
    assert {"OECD-AIM-A", "OECD-AIM-B"} <= srcs


def test_retention_no_duplicate_when_prior_still_covered(tmp_path, monkeypatch):
    """A prior whose source still emits it must NOT be carried as a duplicate —
    the fresh build already represents it."""
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    (ingest / "src.json").write_text(_json.dumps(
        [_oecd_entry("OECD-AIM-A", "Incident A")]
    ), encoding="utf-8")
    m.main()
    m.main()  # second build: prior has A and ingest still has A
    d = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    assert d["incident_count"] == 1
    assert sum(1 for e in d["incidents"] if "OECD-AIM-A" in e["source_ids"]) == 1


def test_retention_carry_is_deterministic_across_days(tmp_path, monkeypatch):
    """A carried-forward prior must not bump `generated`: rebuilding on a later
    UTC day with the same inputs is byte-identical (CI drift check stays green)."""
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    monkeypatch.setattr(m, "date", _FrozenDate)
    monkeypatch.setattr(_FrozenDate, "_pinned", datetime.date(2099, 6, 1))
    (ingest / "src.json").write_text(_json.dumps(
        [_oecd_entry("OECD-AIM-A", "Incident A"),
         _oecd_entry("OECD-AIM-B", "Incident B")]
    ), encoding="utf-8")
    m.main()  # day 1: both present

    # B drops out; it is carried forward on day 2.
    (ingest / "src.json").write_text(_json.dumps(
        [_oecd_entry("OECD-AIM-A", "Incident A")]
    ), encoding="utf-8")
    monkeypatch.setattr(_FrozenDate, "_pinned", datetime.date(2099, 6, 2))
    m.main()
    day2 = (data / "incidents.json").read_text(encoding="utf-8")

    # Day 3: later calendar day, identical inputs -> must be byte-identical.
    monkeypatch.setattr(_FrozenDate, "_pinned", datetime.date(2099, 6, 3))
    m.main()
    day3 = (data / "incidents.json").read_text(encoding="utf-8")

    assert day2 == day3, "carried-prior rebuild on a later UTC day must be byte-identical"


# ---------------------------------------------------------------------------
# dedupe_entries — tombstone-resolution regressions
# (docs/archive/superpowers/specs/2026-06-03-dedup-tombstone-bug.md)
# ---------------------------------------------------------------------------

def _dedupe_entry(title, year=2024, source_ids=None, cve_ids=None, references=None):
    return {
        "title": title,
        "year": year,
        "date": str(year),
        "severity": "Medium",
        "source_ids": source_ids or [],
        "cve_ids": cve_ids or [],
        "references": references or [],
    }


def test_dedupe_title_hit_on_tombstoned_entry_keeps_content():
    # A and B start as survivors; C shares a source_id with each, so B is
    # transitively absorbed into A and tombstoned — but by_title still points
    # at dead B. D's only match is that stale title key: its CVE must NOT be
    # silently dropped with the tombstone. Since the #36 disjoint-CVE guard,
    # D (a different CVE than the absorber now carries) survives as its own
    # entry instead of being folded in — content is preserved by survival.
    a = _dedupe_entry("Alpha incident", source_ids=["S-A"])
    b = _dedupe_entry("Beta incident", source_ids=["S-B"], cve_ids=["CVE-2024-7001"])
    c = _dedupe_entry("Gamma incident", source_ids=["S-A", "S-B"])
    d = _dedupe_entry("Beta incident", source_ids=["S-D"], cve_ids=["CVE-2024-7002"])

    surviving, tombstoned = m.dedupe_entries([a, b, c, d])

    surviving_cves = {cv for e in surviving for cv in (e.get("cve_ids") or [])}
    assert "CVE-2024-7001" in surviving_cves
    assert "CVE-2024-7002" in surviving_cves  # lost before the _live() fix
    surviving_srcs = {s for e in surviving for s in (e.get("source_ids") or [])}
    assert {"S-A", "S-B", "S-D"} <= surviving_srcs
    assert len(surviving) == 2 and len(tombstoned) == 1
    d_alone = next(e for e in surviving if "CVE-2024-7002" in (e.get("cve_ids") or []))
    assert d_alone.get("source_ids") == ["S-D"]  # not absorbed into A


def test_dedupe_keys_absorbed_mid_reindex_are_reclaimed():
    # When C triggers "B absorbed into A", the CVE that A just inherited from
    # B must be re-pointed at A (the old single-pass reindex iterated a stale
    # key list and left it on tombstoned B). D then matches on that CVE and
    # must merge into live A, keeping its second CVE.
    a = _dedupe_entry("Alpha incident", source_ids=["S-A"])
    b = _dedupe_entry("Beta incident", source_ids=["S-B"], cve_ids=["CVE-2024-7001"])
    c = _dedupe_entry("Gamma incident", source_ids=["S-A", "S-B"])
    d = _dedupe_entry("Delta incident", source_ids=["S-D"],
                      cve_ids=["CVE-2024-7001", "CVE-2024-7003"])

    surviving, _ = m.dedupe_entries([a, b, c, d])

    surviving_cves = {cv for e in surviving for cv in (e.get("cve_ids") or [])}
    assert "CVE-2024-7003" in surviving_cves  # lost before the _live() fix
    assert len(surviving) == 1


def test_dedupe_strips_internal_markers():
    a = _dedupe_entry("Alpha incident", source_ids=["S-A"])
    b = _dedupe_entry("Beta incident", source_ids=["S-B"])
    c = _dedupe_entry("Gamma incident", source_ids=["S-A", "S-B"])

    surviving, tombstoned = m.dedupe_entries([a, b, c])

    for e in surviving + tombstoned:
        assert "_tombstoned" not in e
        assert "_merged_into" not in e


# ---------------------------------------------------------------------------
# CISA KEV enrichment
# ---------------------------------------------------------------------------

def test_load_cisa_kev_missing_returns_empty(tmp_path, monkeypatch):
    monkeypatch.setattr(m, "CISA_KEV_PATH", tmp_path / "nope.json")
    assert m._load_cisa_kev() == {}


def test_load_cisa_kev_reads_snapshot(tmp_path, monkeypatch):
    import json as _j
    p = tmp_path / "cisa_kev.json"
    p.write_text(_j.dumps({"catalogVersion": "x", "count": 1, "vulnerabilities": {
        "CVE-2025-3248": {"dateAdded": "2025-05-12", "knownRansomwareCampaignUse": "Unknown"}
    }}), encoding="utf-8")
    monkeypatch.setattr(m, "CISA_KEV_PATH", p)
    kev = m._load_cisa_kev()
    assert kev["CVE-2025-3248"]["dateAdded"] == "2025-05-12"


def test_kev_fields_are_content_fields():
    # Must be in the content snapshot or KEV flagging would spuriously bump
    # `updated` on the build after the snapshot first lists a CVE.
    assert "exploited_in_wild" in m._CONTENT_FIELDS
    assert "kev_date_added" in m._CONTENT_FIELDS


def test_reversibility_class_is_content_field():
    # Labels land via curation_overrides.json (step 4d, before history
    # stamping) and must bump `updated` exactly once — the KEV precedent.
    assert "reversibility_class" in m._CONTENT_FIELDS


def test_discovery_method_is_content_field():
    # Same landmark-label mechanism as reversibility_class (#74).
    assert "discovery_method" in m._CONTENT_FIELDS


# ---------------------------------------------------------------------------
# Inclusion-policy scope purge (v2.3.1) — drop / don't-retain out-of-scope malware
# ---------------------------------------------------------------------------

def test_is_out_of_scope_malware_generic_npm():
    assert m.is_out_of_scope_malware(
        {"tags": ["malicious-package"], "affected": "npm/chai-mocks"}) is True
    assert m.is_out_of_scope_malware(
        {"tags": ["malicious-package"], "affected": "npm/@doaction/sudo-prompt"}) is True


def test_is_out_of_scope_malware_keeps_real_ai_and_mcp():
    assert m.is_out_of_scope_malware(
        {"tags": ["malicious-package"], "affected": "npm/@langchain/core"}) is False
    assert m.is_out_of_scope_malware(  # MCP-ecosystem supply chain is in scope
        {"tags": ["malicious-package"], "affected": "npm/nextmove-mcp"}) is False


def test_is_out_of_scope_malware_ignores_non_malware():
    # A real CVE in a non-AI-looking package is governed elsewhere, not purged here.
    assert m.is_out_of_scope_malware(
        {"tags": ["cve"], "affected": "npm/chai-mocks"}) is False
    assert m.is_out_of_scope_malware(
        {"tags": ["malicious-package"], "affected": ""}) is False


# ---------------------------------------------------------------------------
# Provenance fields (Pillar 1 trust layer)
# ---------------------------------------------------------------------------

def test_derive_confidence_rule():
    assert m._derive_confidence({"quality_tier": "curated"}) == "high"
    assert m._derive_confidence({"quality_tier": "reviewed"}) == "high"
    assert m._derive_confidence({"quality_tier": "auto", "source_ids": ["A", "B"],
                                 "cve_ids": ["CVE-1"]}) == "high"
    assert m._derive_confidence({"quality_tier": "auto", "source_ids": ["A", "B"]}) == "medium"
    assert m._derive_confidence({"quality_tier": "auto", "source_ids": ["A"],
                                 "cvss_score": 7.5}) == "medium"
    assert m._derive_confidence({"quality_tier": "auto", "source_ids": ["A"]}) == "low"
    # D218: a suspected AI role caps the entry at medium, and never raises it
    sus = {"tags": ["ai-evidence:suspected"]}
    assert m._derive_confidence({"quality_tier": "reviewed", **sus}) == "medium"
    assert m._derive_confidence({"quality_tier": "auto", "source_ids": ["A", "B"], **sus}) == "medium"
    assert m._derive_confidence({"quality_tier": "auto", "source_ids": ["A"], **sus}) == "low"
    assert m._derive_confidence({"quality_tier": "reviewed", "tags": ["ai-evidence:stated-by-source"]}) == "high"


def test_provenance_fields_not_in_content_snapshot():
    # Must stay out of the snapshot so they never spuriously bump `updated`.
    for f in ("source_count", "confidence", "source_status", "first_seen", "last_seen"):
        assert f not in m._CONTENT_FIELDS


# ---------------------------------------------------------------------------
# #36: weak-key merges must never bridge disjoint-CVE incidents
# ---------------------------------------------------------------------------

def _mk(title, year=2026, cves=None, srcs=None, urls=None):
    return {
        "title": title, "year": year, "date": str(year),
        "cve_ids": cves or [], "source_ids": srcs or [],
        "references": [{"url": u, "type": "advisory"} for u in (urls or [])],
        "tags": [],
    }


def test_cve_disjoint_predicate():
    assert m.cve_disjoint(_mk("a", cves=["CVE-1"]), _mk("b", cves=["CVE-2"]))
    assert not m.cve_disjoint(_mk("a", cves=["CVE-1"]), _mk("b", cves=["CVE-1", "CVE-2"]))
    assert not m.cve_disjoint(_mk("a", cves=["CVE-1"]), _mk("b"))
    assert not m.cve_disjoint(_mk("a"), _mk("b"))


def test_shared_url_disjoint_cves_do_not_merge():
    a = _mk("MLflow path traversal", cves=["CVE-2025-1111"], srcs=["GHSA-a"],
            urls=["https://example.com/shared-advisory", "https://nvd.nist.gov/vuln/detail/CVE-2025-1111"])
    b = _mk("MLflow command injection", cves=["CVE-2025-2222"], srcs=["GHSA-b"],
            urls=["https://example.com/shared-advisory", "https://nvd.nist.gov/vuln/detail/CVE-2025-2222"])
    surviving, tombstones = m.dedupe_entries([a, b])
    assert len(surviving) == 2 and not tombstones


def test_transitive_url_bridge_is_blocked():
    # The #36 MLflow shape: a CVE-less row shares URLs with two distinct-CVE
    # entries; it may merge into one, but must not drag the other in.
    a = _mk("MLflow LFI", cves=["CVE-2025-1111"], srcs=["S-a"],
            urls=["https://example.com/adv-1"])
    c = _mk("MLflow SSRF", cves=["CVE-2025-2222"], srcs=["S-c"],
            urls=["https://example.com/adv-2"])
    bridge = _mk("MLflow security roundup", srcs=["S-b"],
                 urls=["https://example.com/adv-1", "https://example.com/adv-2"])
    surviving, tombstones = m.dedupe_entries([a, c, bridge])
    ids = {tuple(sorted(s["cve_ids"])) for s in surviving}
    assert ("CVE-2025-1111",) in ids or ("CVE-2025-1111", "CVE-2025-2222") not in ids
    assert len(surviving) == 2, [s["title"] for s in surviving]
    assert ("CVE-2025-2222",) in ids  # C kept its own identity


def test_shared_cve_still_merges_via_url_and_cve():
    a = _mk("Advisory view", cves=["CVE-2025-1111"], srcs=["S-a"],
            urls=["https://example.com/adv-1"])
    b = _mk("Vendor view", cves=["CVE-2025-1111", "CVE-2025-3333"], srcs=["S-b"],
            urls=["https://example.com/adv-1"])
    surviving, tombstones = m.dedupe_entries([a, b])
    assert len(surviving) == 1
    assert sorted(surviving[0]["cve_ids"]) == ["CVE-2025-1111", "CVE-2025-3333"]


def test_templated_title_disjoint_cves_do_not_merge():
    a = _mk("A command injection vulnerability exists in mlflow", cves=["CVE-2025-1111"], srcs=["S-a"])
    b = _mk("A command injection vulnerability exists in mlflow", cves=["CVE-2025-2222"], srcs=["S-b"])
    surviving, tombstones = m.dedupe_entries([a, b])
    assert len(surviving) == 2 and not tombstones


def test_grandfathered_prior_merge_still_allowed():
    # Disjoint CVEs, but both sides' keys map to the same previously
    # published entry — the historical merge must reproduce (#36 stays
    # backward-compatible with committed data).
    a = _mk("Roundup A", cves=["CVE-2025-1111"], srcs=["S-a"],
            urls=["https://example.com/adv-1"])
    b = _mk("Roundup B", cves=["CVE-2025-2222"], srcs=["S-b"],
            urls=["https://example.com/adv-1"])
    prior = {"S-a": "INC-00042", "S-b": "INC-00042",
             "CVE-2025-1111": "INC-00042", "CVE-2025-2222": "INC-00042"}
    surviving, tombstones = m.dedupe_entries([a, b], prior)
    assert len(surviving) == 1
    assert sorted(surviving[0]["cve_ids"]) == ["CVE-2025-1111", "CVE-2025-2222"]


def test_new_bridge_blocked_even_when_one_side_has_prior():
    a = _mk("Old entry", cves=["CVE-2025-1111"], srcs=["S-a"],
            urls=["https://example.com/adv-1"])
    b = _mk("New feed row", cves=["CVE-2025-2222"], srcs=["S-new"],
            urls=["https://example.com/adv-1"])
    prior = {"S-a": "INC-00042", "CVE-2025-1111": "INC-00042"}
    surviving, tombstones = m.dedupe_entries([a, b], prior)
    assert len(surviving) == 2 and not tombstones


# ---------------------------------------------------------------------------
# CWE -> attack_vector reclassification (unanimity rule)
# ---------------------------------------------------------------------------

def test_vector_from_cwes_unanimous_and_ignores_unmapped():
    cmap = {"CWE-79": "xss", "CWE-89": "sql-injection"}
    assert m.vector_from_cwes(["CWE-79", "CWE-20"], cmap) == "xss"


def test_vector_from_cwes_conflict_stays_unclassified():
    cmap = {"CWE-79": "xss", "CWE-89": "sql-injection"}
    assert m.vector_from_cwes(["CWE-79", "CWE-89"], cmap) is None


def test_vector_from_cwes_empty_inputs():
    cmap = {"CWE-79": "xss"}
    assert m.vector_from_cwes(None, cmap) is None
    assert m.vector_from_cwes([], cmap) is None
    assert m.vector_from_cwes(["CWE-20"], cmap) is None
    assert m.vector_from_cwes(["CWE-79"], {}) is None


def test_cwe_vector_map_targets_known_vectors_only():
    cmap = m.load_cwe_vector_map()
    assert cmap, "mappings/cwe_attack_vector.json missing or empty"
    veris = _json.loads((m.MAPPINGS / "veris.json").read_text(encoding="utf-8"))
    vocab = set(veris["attack_vector_to_veris"])
    assert set(cmap.values()) <= vocab
    for generic in ("CWE-20", "CWE-74", "CWE-352", "CWE-611", "CWE-125", "CWE-787"):
        assert generic not in cmap


# ---------------------------------------------------------------------------
# WS0-T3 — label-seed decoupling from the published description
# (docs/specs/WS0-T3-rescoped-2026-07-18.md Sec 2(a)/(b);
#  docs/audits/WS0-T3-cascade-2026-07-18.md)
# ---------------------------------------------------------------------------

_AIAAIC_MARKER = {
    "source": "aiaaic",
    "license": "CC-BY-SA-4.0",
    "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
    "attribution": "AIAAIC Repository",
    "attribution_url": "https://www.aiaaic.org/aiaaic-repository",
    "obligations": ["attribution", "share-alike"],
}


def test_aiaaic_seed_text_none_for_non_aiaaic_entries():
    assert m._aiaaic_seed_text({"description": "anything"}) is None
    assert m._aiaaic_seed_text({"description_source": "aiid"}) is None


def test_aiaaic_seed_text_reads_ethical_tags_not_description():
    entry = {
        "description_source": "aiaaic",
        "aiaaic_ethical_tags": ["misinformation", "safety"],
        "description": "AIAAIC-tracked incident. System: X.",
    }
    assert m._aiaaic_seed_text(entry) == "misinformation safety"


def test_aiaaic_seed_text_reads_seed_facts_plus_ethical_tags_not_description():
    """aiaaic_seed_facts (system/technology/sector/jurisdiction, captured at
    ingest before description composition) contributes alongside
    aiaaic_ethical_tags; the published `description` string itself is never
    read, even though today it holds the same facts in composed form."""
    entry = {
        "description_source": "aiaaic",
        "aiaaic_seed_facts": ["Secret Desires", "Deepfake"],
        "aiaaic_ethical_tags": ["safety"],
        "description": "AIAAIC-tracked incident. System: DIFFERENT-IF-READ.",
    }
    assert m._aiaaic_seed_text(entry) == "Secret Desires Deepfake safety"


def test_attack_vector_seed_independent_of_published_description():
    """The exact INC-01149 shape from the cascade audit: attack_vector must
    resolve to "misinformation" whether the description carries the OLD
    verbatim AIAAIC ethical-issues prose or the NEW facts-only reduced form —
    driven by aiaaic_ethical_tags either way, never by description text. A
    future edit that re-couples classify_attack_vector to published prose
    must fail this test."""
    base_raw = {
        "title": "Grok generates offensive posts about football disasters",
        "year": 2026,
        "date": "2026",
        "attack_vector": "other",
        "description_source": "aiaaic",
        "description_provenance": "original",
        "aiaaic_ethical_tags": ["mis disinformation", "safety"],
        "content_license": dict(_AIAAIC_MARKER),
        "references": [{"url": "https://www.aiaaic.org/aiaaic-repository/x"}],
    }
    old_prose = dict(base_raw, description=(
        "AIAAIC report: Grok generates offensive posts about football "
        "disasters. System: Grok. Technology: Generative AI. Purpose: "
        "Ridicule football clubs. Ethical issues: Mis/disinformation; Safety."
    ))
    new_facts = dict(base_raw, description=(
        "AIAAIC-tracked incident. System: Grok. Technology: Generative AI. "
        "Sector: Media/entertainment/sports/arts. Jurisdiction: UK."
    ))
    e_old = m.normalize_entry(old_prose)
    e_new = m.normalize_entry(new_facts)
    assert e_old["attack_vector"] == e_new["attack_vector"] == "misinformation"


def test_attack_vector_seed_uses_kept_facts_not_just_ethical_tags():
    """Regression test for a SECOND bug the WS0-T3 Phase-A dry-run delta
    preview caught (docs/audits/WS0-T3-validation-sample-2026-07-27.md),
    distinct from the cascade-audit bug above: the exact INC-01719/INC-03961
    shape, where the OLD merge-time reclassify picked attack_vector="deepfake"
    from the "Technology: Deepfake" facts sentence in the old description --
    NOT from any ethical-issue prose (this row's ethical issues are
    Accountability/Consent/Safety/Transparency; none mention deepfake). An
    ethical-tags-only seed drops this signal entirely and silently downgrades
    attack_vector to "other" even though the fact is still present, kept, and
    safe (system/technology/sector/jurisdiction are never dropped by D9). The
    seed must include aiaaic_seed_facts so this keeps resolving correctly."""
    raw = {
        "title": "Radnor High School hit by fake AI sexualised images of students",
        "year": 2026,
        "date": "2026",
        "attack_vector": "other",
        "description_source": "aiaaic",
        "description_provenance": "original",
        "aiaaic_seed_facts": ["Deepfake", "Generative AI", "Education", "Pennsylvania"],
        "aiaaic_ethical_tags": ["accountability", "consent", "safety", "transparency"],
        "content_license": dict(_AIAAIC_MARKER),
        "description": (
            "AIAAIC-tracked incident. Technology: Deepfake; Generative AI. "
            "Sector: Education. Jurisdiction: Pennsylvania."
        ),
        "references": [{"url": "https://www.aiaaic.org/aiaaic-repository/x"}],
    }
    entry = m.normalize_entry(raw)
    assert entry["attack_vector"] == "deepfake"


def test_corpus_seed_independent_of_published_description():
    """The exact INC-00716 shape from the cascade audit (Path B): corpus must
    resolve to "ai-harm" whether the description carries the OLD verbatim
    ethical-issues prose or the NEW facts-only reduced form."""
    base = {
        "title": "British Museum AI-generated visitors spark fury",
        "description_source": "aiaaic",
        "aiaaic_ethical_tags": [
            "accountability", "bias discrimination", "employment labour",
            "normalisation", "representation", "transparency",
        ],
        "tags": ["aiaaic", "aiaaic-sheet"],
    }
    old_desc = dict(base, description=(
        "AIAAIC report: British Museum AI-generated \"visitors\" spark fury. "
        "Technology: Generative AI. Purpose: Create marketing images. "
        "Ethical issues: Accountability; Bias/discrimination; Employment/labour; "
        "Normalisation; Representation; Transparency. Response: Content takedown."
    ))
    new_desc = dict(base, description=(
        "AIAAIC-tracked incident. Technology: Generative AI. "
        "Sector: Media/entertainment/sports/arts. Jurisdiction: UK."
    ))
    assert m._classify_corpus(old_desc) == m._classify_corpus(new_desc) == "ai-harm"


def test_classify_corpus_aiaaic_entry_ignores_planted_description_keyword():
    """Even if a future edit accidentally left a harm keyword in an AIAAIC
    entry's published description, _classify_corpus must not react to it —
    only aiaaic_ethical_tags drives the AIAAIC-origin path."""
    entry = {
        "title": "Some AIAAIC incident",
        "description_source": "aiaaic",
        "aiaaic_ethical_tags": ["transparency"],
        # A harm keyword planted in the description only -- must be ignored.
        "description": "AIAAIC-tracked incident mentioning algorithmic bias.",
    }
    assert m._classify_corpus(entry) == "security"


def test_normalize_entry_carries_aiaaic_marker_fields():
    raw = {
        "title": "AIAAIC test incident",
        "description": "AIAAIC-tracked incident. System: X. Technology: Y.",
        "year": 2026,
        "source_id": "AIAAIC9999",
        "description_provenance": "original",
        "description_source": "aiaaic",
        "content_license": dict(_AIAAIC_MARKER),
        "aiaaic_ethical_tags": ["safety"],
        "aiaaic_seed_facts": ["X", "Y"],
        "references": [{"url": "https://www.aiaaic.org/aiaaic-repository/x"}],
    }
    entry = m.normalize_entry(raw)
    assert entry["description_provenance"] == "original"
    assert entry["description_source"] == "aiaaic"
    assert entry["content_license"] == _AIAAIC_MARKER
    assert entry["aiaaic_ethical_tags"] == ["safety"]
    assert entry["aiaaic_seed_facts"] == ["X", "Y"]


def test_normalize_entry_omits_marker_fields_for_non_aiaaic():
    raw = {
        "title": "Non-AIAAIC incident",
        "description": "A long enough description for the normaliser to accept.",
        "year": 2026,
        "source_id": "CVE-2026-1",
        "references": [{"url": "https://nvd.nist.gov/vuln/detail/CVE-2026-1"}],
    }
    entry = m.normalize_entry(raw)
    assert "content_license" not in entry
    assert "description_source" not in entry
    assert "description_provenance" not in entry
    assert "aiaaic_ethical_tags" not in entry
    assert "aiaaic_seed_facts" not in entry


# ---------------------------------------------------------------------------
# WS0-T3 / D11(b) — content_license stickiness, _CONTENT_FIELDS, min.json carry
# ---------------------------------------------------------------------------

def test_content_license_not_in_merge_into_key_lists():
    """Stickiness is by omission (schema-architect memo Sec 4 item 2):
    merge_into is an allow-list, so the requirement is purely negative."""
    import inspect
    src = inspect.getsource(m.merge_into)
    assert '"content_license"' not in src
    assert "'content_license'" not in src
    assert '"aiaaic_seed_facts"' not in src
    assert "'aiaaic_seed_facts'" not in src


def test_merge_into_leaves_target_content_license_untouched():
    target = {
        "content_license": dict(_AIAAIC_MARKER),
        "description_source": "aiaaic",
        "description": "AIAAIC-tracked incident. System: X.",
        "severity": "Medium",
        "references": [],
    }
    src = {
        "content_license": {"source": "other", "license": "MIT",
                             "attribution": "Someone", "obligations": ["attribution"]},
        "description_source": "other",
        "description": "A different description entirely.",
        "severity": "Medium",
        "references": [],
    }
    m.merge_into(target, src)
    # target's own marker (and description) survive untouched -- merge_into
    # never names content_license/description/description_source in any of
    # its three key lists.
    assert target["content_license"] == _AIAAIC_MARKER
    assert target["description_source"] == "aiaaic"
    assert target["description"] == "AIAAIC-tracked incident. System: X."


def test_content_license_in_content_fields_aiaaic_scratch_fields_are_not():
    # D73 (2026-10-11) reverses the WS0-T3 link-1 ruling (i) for content_license
    # only: it is exported (min.json, STIX, HF), so a licensing correction must
    # bump `updated` or a consumer keyed on `updated`/STIX `modified` misses it.
    # The AIAAIC scratch fields are build-internal and stay out.
    assert "content_license" in m._CONTENT_FIELDS
    assert "aiaaic_ethical_tags" not in m._CONTENT_FIELDS
    assert "aiaaic_seed_facts" not in m._CONTENT_FIELDS


def test_min_json_carries_content_license_only_when_present(tmp_path, monkeypatch):
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    aiaaic_row = {
        "source_id": "AIAAIC1234",
        "title": "AIAAIC test incident for min.json carry",
        "description": "AIAAIC-tracked incident. System: X. Technology: Y.",
        "year": 2026,
        "date": "2026",
        "attack_vector": "other",
        "description_provenance": "original",
        "description_source": "aiaaic",
        "content_license": dict(_AIAAIC_MARKER),
        "aiaaic_ethical_tags": ["safety"],
        "references": [{"url": "https://www.aiaaic.org/aiaaic-repository/x"}],
        "tags": ["aiaaic", "aiaaic-sheet"],
    }
    other_row = _oecd_entry("OECD-AIM-Z", "A non-AIAAIC incident")
    (ingest / "src.json").write_text(_json.dumps([aiaaic_row, other_row]), encoding="utf-8")
    m.main()

    slim = _json.loads((data / "incidents.min.json").read_text(encoding="utf-8"))
    by_title = {e["title"]: e for e in slim["incidents"]}

    marked = by_title["AIAAIC test incident for min.json carry"]
    assert marked["content_license"] == _AIAAIC_MARKER

    unmarked = by_title["A non-AIAAIC incident"]
    assert "content_license" not in unmarked  # never emitted as null


# ---------------------------------------------------------------------------
# D8 -- source_freshness marker, derived by reference from
# data/source_freshness.json onto rows carrying a stale source's row_marker
# tag (docs/specs/D8-source-freshness-2026-07-29.md).
# ---------------------------------------------------------------------------

def _write_freshness_registry(data_dir, sources):
    (data_dir / "source_freshness.json").write_text(
        _json.dumps({"sources": sources}), encoding="utf-8"
    )


_STALE_AIRI_REGISTRY = {
    "airi_navigator": {
        "status": "stale",
        "last_success": "2026-05-31",
        "row_marker": {"kind": "tag", "value": "airi-navigator"},
    },
}


def test_source_freshness_marks_only_tagged_rows(tmp_path, monkeypatch):
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    _write_freshness_registry(data, _STALE_AIRI_REGISTRY)
    airi_row = _oecd_entry("AIRI-1", "AIRI-derived incident")
    airi_row["tags"] = ["airi-navigator"]
    other_row = _oecd_entry("OECD-1", "Non-AIRI incident")  # tags: ["oecd-aim"]
    (ingest / "src.json").write_text(_json.dumps([airi_row, other_row]), encoding="utf-8")
    m.main()

    out = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    by_title = {e["title"]: e for e in out["incidents"]}
    marked = by_title["AIRI-derived incident"]
    assert marked["source_freshness"] == {
        "status": "stale", "as_of": "2026-05-31", "sources": ["airi_navigator"],
    }
    assert "source_freshness" not in by_title["Non-AIRI incident"]


def test_source_freshness_stale_source_with_null_row_marker_never_propagates(tmp_path, monkeypatch):
    # The CISA KEV shape: a stale, enrichment-only source with row_marker:
    # null must never mark a row, however the row is tagged.
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    _write_freshness_registry(data, {
        "cisa_kev": {"status": "stale", "last_success": "2026-05-01", "row_marker": None},
    })
    row = _oecd_entry("OECD-2", "Row untouched by any propagating source")
    (ingest / "src.json").write_text(_json.dumps([row]), encoding="utf-8")
    m.main()
    out = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    assert "source_freshness" not in out["incidents"][0]


def test_source_freshness_only_earliest_of_multiple_stale_sources(tmp_path, monkeypatch):
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    _write_freshness_registry(data, {
        "airi_navigator": {"status": "stale", "last_success": "2026-05-31",
                            "row_marker": {"kind": "tag", "value": "airi-navigator"}},
        "aiaaic_sheet": {"status": "stale", "last_success": "2026-04-15",
                          "row_marker": {"kind": "tag", "value": "aiaaic-sheet"}},
    })
    row = _oecd_entry("MULTI-1", "Row touched by two stale sources")
    row["tags"] = ["airi-navigator", "aiaaic-sheet"]
    (ingest / "src.json").write_text(_json.dumps([row]), encoding="utf-8")
    m.main()
    out = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    marker = out["incidents"][0]["source_freshness"]
    assert marker["as_of"] == "2026-04-15"  # earliest of the two last_success dates
    assert marker["sources"] == ["aiaaic_sheet", "airi_navigator"]  # sorted


def test_source_freshness_recovers_when_source_no_longer_stale(tmp_path, monkeypatch):
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    _write_freshness_registry(data, _STALE_AIRI_REGISTRY)
    row = _oecd_entry("AIRI-2", "AIRI incident that later recovers")
    row["tags"] = ["airi-navigator"]
    (ingest / "src.json").write_text(_json.dumps([row]), encoding="utf-8")
    m.main()
    first = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    assert first["incidents"][0].get("source_freshness")

    # Source recovers: registry flips to `ok`. Rebuild with the identical row.
    _write_freshness_registry(data, {
        "airi_navigator": {"status": "ok", "last_success": "2026-07-20",
                            "row_marker": {"kind": "tag", "value": "airi-navigator"}},
    })
    m.main()
    second = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    assert "source_freshness" not in second["incidents"][0]


def test_source_freshness_dropped_on_retained_row_when_source_recovers(tmp_path, monkeypatch):
    # The carry-forward hazard source_status already has on retained rows
    # (D8 spec §3): a retained prior is carried VERBATIM from the previous
    # data/incidents.json and bypasses dedupe, so it can arrive at step 6g
    # already holding a marker from an earlier build. Re-deriving (pop, not
    # setdefault) must still clear it once the source recovers, even though
    # this row no longer appears in any fresh ingest input.
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    _write_freshness_registry(data, _STALE_AIRI_REGISTRY)
    row = _oecd_entry("AIRI-3", "AIRI incident later retained")
    row["tags"] = ["airi-navigator"]
    (ingest / "src.json").write_text(_json.dumps([row]), encoding="utf-8")
    m.main()
    first = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    assert first["incidents"][0].get("source_freshness")

    # Build 2: the row disappears from every ingest input (retained) AND the
    # registry recovers in the same build.
    (ingest / "src.json").write_text(_json.dumps([]), encoding="utf-8")
    _write_freshness_registry(data, {
        "airi_navigator": {"status": "ok", "last_success": "2026-07-20",
                            "row_marker": {"kind": "tag", "value": "airi-navigator"}},
    })
    m.main()
    second = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    retained = second["incidents"][0]
    assert retained["source_status"] == "retained"
    assert "source_freshness" not in retained


def test_source_freshness_missing_registry_marks_nothing(tmp_path, monkeypatch):
    # No data/source_freshness.json at all -- must degrade to "mark nothing",
    # never crash the build.
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    row = _oecd_entry("OECD-3", "Incident with no registry present")
    row["tags"] = ["airi-navigator"]  # would match if a registry existed
    (ingest / "src.json").write_text(_json.dumps([row]), encoding="utf-8")
    m.main()
    out = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    assert "source_freshness" not in out["incidents"][0]


def test_source_freshness_excluded_from_content_fields():
    # Must stay out of the content snapshot: a source going stale/recovering
    # describes content that hasn't changed, so it must never bump `updated`
    # (mirrors the content_license precedent — D8 spec §3).
    assert "source_freshness" not in m._CONTENT_FIELDS


def test_min_json_carries_source_freshness_only_when_present(tmp_path, monkeypatch):
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    _write_freshness_registry(data, _STALE_AIRI_REGISTRY)
    airi_row = _oecd_entry("AIRI-4", "AIRI incident for min.json carry")
    airi_row["tags"] = ["airi-navigator"]
    other_row = _oecd_entry("OECD-4", "Non-AIRI incident for min.json carry")
    (ingest / "src.json").write_text(_json.dumps([airi_row, other_row]), encoding="utf-8")
    m.main()

    slim = _json.loads((data / "incidents.min.json").read_text(encoding="utf-8"))
    by_title = {e["title"]: e for e in slim["incidents"]}

    marked = by_title["AIRI incident for min.json carry"]
    assert marked["source_freshness"] == {
        "status": "stale", "as_of": "2026-05-31", "sources": ["airi_navigator"],
    }
    unmarked = by_title["Non-AIRI incident for min.json carry"]
    assert "source_freshness" not in unmarked  # never emitted as null


def test_aiaaic_ethical_tags_never_reaches_published_output(tmp_path, monkeypatch):
    """`aiaaic_ethical_tags` / `aiaaic_seed_facts` are internal classification-
    seed fields with no schema entry (root schema is additionalProperties:
    false) — neither must ever reach data/incidents.json or
    incidents.min.json."""
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    aiaaic_row = {
        "source_id": "AIAAIC5678",
        "title": "Another AIAAIC test incident",
        "description": "AIAAIC-tracked incident. System: X.",
        "year": 2026,
        "date": "2026",
        "description_provenance": "original",
        "description_source": "aiaaic",
        "content_license": dict(_AIAAIC_MARKER),
        "aiaaic_ethical_tags": ["bias discrimination"],
        "aiaaic_seed_facts": ["X"],
        "references": [{"url": "https://www.aiaaic.org/aiaaic-repository/y"}],
        "tags": ["aiaaic", "aiaaic-sheet"],
    }
    (ingest / "src.json").write_text(_json.dumps([aiaaic_row]), encoding="utf-8")
    m.main()

    full = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    slim = _json.loads((data / "incidents.min.json").read_text(encoding="utf-8"))
    for e in full["incidents"]:
        assert "aiaaic_ethical_tags" not in e
        assert "aiaaic_seed_facts" not in e
    for e in slim["incidents"]:
        assert "aiaaic_ethical_tags" not in e
        assert "aiaaic_seed_facts" not in e


def test_normalize_entry_carries_explicit_corpus():
    """E21/WS4 OECD-reduction decoupling: unlike quality_tier (whose guard at
    step 5 exists only for the curation-overrides file), an explicit
    source-set `corpus` must survive normalize_entry()'s whitelist -- this is
    exactly the pass-through that was missing (E21 Sec 5's bounced §5.1
    claimed "no merge_and_dedupe.py code change needed at all"; false, this
    test pins the fix)."""
    raw = {
        "source_id": "OECD-AIM-2026-01-01-aaaa",
        "title": "OECD test incident",
        "description": "Tracked by the OECD AI Incidents and Hazards Monitor (AIM).",
        "year": 2026,
        "date": "2026-01-01",
        "corpus": "ai-harm",
        "references": [{"url": "https://oecd.ai/en/incidents/2026-01-01-aaaa"}],
        "tags": ["oecd-aim"],
    }
    entry = m.normalize_entry(raw)
    assert entry["corpus"] == "ai-harm"


def test_normalize_entry_rejects_invalid_corpus_value():
    """A malformed `corpus` (not "security"/"ai-harm") must NOT survive the
    pass-through -- step 5's `if not e.get("corpus")` guard should still see
    an absent value and fall back to _classify_corpus(), rather than
    smuggling an invalid enum value into data/incidents.json (schema is
    enum: ["security", "ai-harm"])."""
    raw = {
        "source_id": "OECD-AIM-2026-01-02-bbbb",
        "title": "OECD test incident with bad corpus",
        "description": "Tracked by the OECD AI Incidents and Hazards Monitor (AIM).",
        "year": 2026,
        "date": "2026-01-02",
        "corpus": "not-a-real-value",
        "references": [{"url": "https://oecd.ai/en/incidents/2026-01-02-bbbb"}],
        "tags": ["oecd-aim"],
    }
    entry = m.normalize_entry(raw)
    assert "corpus" not in entry


def test_corpus_pass_through_survives_full_build(tmp_path, monkeypatch):
    """End-to-end: a source-set `corpus` reaches data/incidents.json without
    being overwritten by step 5's _classify_corpus() guard, even when the
    row's title/description alone would classify differently (a bare
    structural OECD description carries no _AI_HARM_KEYWORDS/
    _SECURITY_KEYWORDS_FOR_CORPUS hit either way, so this also proves the
    guard is not silently re-deriving the value from scratch)."""
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    row = dict(
        _oecd_entry("OECD-AIM-2026-02-02-cccc", "OECD corpus pass-through test"),
        corpus="ai-harm",
    )
    (ingest / "src.json").write_text(_json.dumps([row]), encoding="utf-8")
    m.main()

    full = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    entry = next(
        e for e in full["incidents"] if "OECD-AIM-2026-02-02-cccc" in (e.get("source_ids") or [])
    )
    assert entry["corpus"] == "ai-harm"


# ---------------------------------------------------------------------------
# E21 §5.3 -- OECD AIM attribution
# (docs/audits/E21-oecd-narrative-licence-2026-07-30.md §5.3;
#  docs/audits/E21-5.3-oecd-attribution-2026-07-30.md)
# ---------------------------------------------------------------------------

def test_oecd_citation_title_uses_slug_date_over_entry_year():
    # A merged entry's own `year` can differ from an individual OECD page's
    # own date (67 real multi-source-merge rows do exactly this) -- the
    # per-URL slug date must win.
    title = m._oecd_citation_title(
        "https://oecd.ai/en/incidents/2020-06-30-b9fe", 2022, "2026-05-16",
    )
    assert title == (
        "OECD (2020), AI Incidents and Hazards Monitor, "
        "https://oecd.ai/en/incidents/2020-06-30-b9fe (accessed on 2026-05-16)"
    )


def test_oecd_citation_title_falls_back_to_entry_year_without_dated_slug():
    # A URL that doesn't carry a YYYY-MM-DD-prefixed slug (a future OECD
    # format change, or any non-standard oecd.ai page URL) must still
    # produce a citation, using the entry's own `year` rather than being
    # skipped -- see _OECD_PAGE_URL_RE vs _OECD_PAGE_URL_DATE_RE split.
    title = m._oecd_citation_title(
        "https://oecd.ai/en/incidents/some-non-standard-slug", 2019, "2026-05-16",
    )
    assert title.startswith("OECD (2019), AI Incidents and Hazards Monitor, ")


def test_apply_oecd_attribution_retitles_in_place_without_adding_a_reference():
    entry = {
        "year": 2020,
        "added": "2026-05-16",
        "references": [
            {"title": "Original incident title", "url": "https://oecd.ai/en/incidents/2020-01-01-39b5", "type": "report"},
            {"title": "A news article", "url": "https://example.com/news", "type": "news"},
        ],
    }
    m._apply_oecd_attribution(entry)
    assert len(entry["references"]) == 2, "must retitle, never append a duplicate-URL reference"
    oecd_ref = entry["references"][0]
    assert oecd_ref["url"] == "https://oecd.ai/en/incidents/2020-01-01-39b5"  # unmoved
    assert oecd_ref["title"] == (
        "OECD (2020), AI Incidents and Hazards Monitor, "
        "https://oecd.ai/en/incidents/2020-01-01-39b5 (accessed on 2026-05-16)"
    )
    assert oecd_ref["type"] == "reference"  # schema enum value, not the audit's unschema'd "citation"
    assert entry["references"][1]["title"] == "A news article"  # untouched


def test_apply_oecd_attribution_preserves_position_when_not_first():
    # E23's AIID-attribution measurement reads references[0] -- an OECD page
    # reference sitting later in the list must stay exactly where it is,
    # never get moved to the front.
    entry = {
        "year": 2021,
        "added": "2026-05-16",
        "references": [
            {"title": "AIID #37", "url": "https://incidentdatabase.ai/cite/37/", "type": "report"},
            {"title": "Old title", "url": "https://oecd.ai/en/incidents/2021-02-09-12d2", "type": "report"},
        ],
    }
    m._apply_oecd_attribution(entry)
    assert entry["references"][0]["url"] == "https://incidentdatabase.ai/cite/37/"
    assert entry["references"][0]["title"] == "AIID #37"  # AIID's own citation, untouched
    assert entry["references"][1]["title"].startswith("OECD (2021), ")


def test_apply_oecd_attribution_retitles_every_oecd_url_with_its_own_date():
    # The INC-07482 shape: three OECD-AIM source rows absorbed into one
    # entry, three oecd.ai page references, each keeping its own slug date.
    entry = {
        "year": 2020,
        "added": "2026-05-16",
        "references": [
            {"title": "A", "url": "https://oecd.ai/en/incidents/2020-06-30-b9fe", "type": "report"},
            {"title": "B", "url": "https://oecd.ai/en/incidents/2020-08-26-0da4", "type": "report"},
            {"title": "C", "url": "https://oecd.ai/en/incidents/2020-08-26-758a", "type": "report"},
        ],
    }
    m._apply_oecd_attribution(entry)
    assert [r["title"].split(",")[0] for r in entry["references"]] == ["OECD (2020)"] * 3
    assert len(entry["references"]) == 3


def test_apply_oecd_attribution_ignores_non_oecd_references():
    entry = {
        "year": 2026,
        "added": "2026-05-16",
        "references": [{"title": "Vendor writeup", "url": "https://example.com/x", "type": "vendor"}],
    }
    m._apply_oecd_attribution(entry)
    assert entry["references"][0]["title"] == "Vendor writeup"
    assert entry["references"][0]["type"] == "vendor"


def test_apply_oecd_attribution_no_op_without_added():
    # `added` is the one committed, deterministic fact this pipeline holds
    # for "when we accessed the page" -- if it's missing, do nothing rather
    # than invent a date (the brief's own constraint: never "today" as a
    # per-run recomputation, never fabricated).
    entry = {
        "year": 2026,
        "references": [{"title": "Original", "url": "https://oecd.ai/en/incidents/2026-01-01-aaaa", "type": "report"}],
    }
    m._apply_oecd_attribution(entry)
    assert entry["references"][0]["title"] == "Original"


def test_apply_oecd_attribution_fires_on_bridge_derived_reference_without_oecd_source_id():
    # ingest_external.py::ingest_aiid_oecd_bridge() places an oecd.ai page
    # URL onto AIID entries via a source_id that canonicalises to plain
    # `AIID-<id>` (never `OECD-AIM-...`). Gating on the URL alone (not
    # source_ids) must still catch these.
    entry = {
        "year": 2022,
        "added": "2026-05-16",
        "source_ids": ["AIID-42"],
        "references": [
            {"title": "AIID #42", "url": "https://incidentdatabase.ai/cite/42/", "type": "report"},
            {"title": "OECD AI Incidents Monitor entry", "url": "https://oecd.ai/en/incidents/2022-03-04-cafe", "type": "report"},
        ],
    }
    m._apply_oecd_attribution(entry)
    assert entry["references"][1]["title"].startswith("OECD (2022), ")


def test_oecd_attribution_type_is_a_valid_schema_enum_value():
    # The E21 §5.3 example itself specifies `"type": "citation"` -- not a
    # member of schema/incident.schema.json's references[].type enum. This
    # pins the deliberate divergence: reusing "reference" (the schema's own
    # generic-link value, and export_stix.py's existing default fallback for
    # an untyped reference) rather than requiring a schema change.
    schema = _json.loads(
        (m.ROOT / "schema" / "incident.schema.json").read_text(encoding="utf-8")
    )
    allowed_types = set(
        schema["properties"]["references"]["items"]["properties"]["type"]["enum"]
    )
    assert "reference" in allowed_types
    assert "citation" not in allowed_types  # confirms the divergence is real, not stale


def _freeze_utc_today(monkeypatch, d: datetime.date) -> None:
    """`_FrozenDate`/`m.date` (used by the pre-existing
    test_build_is_deterministic_across_days et al.) patches the unused
    `date` import -- `utc_today()` actually calls
    `datetime.now(timezone.utc).date()`, so that pattern only happens to
    pass because those tests compare two builds to EACH OTHER, never to a
    literal date string. These tests assert a literal accessed-on date, so
    they patch `utc_today` itself directly instead."""
    monkeypatch.setattr(m, "utc_today", lambda: d)


def test_oecd_attribution_lands_via_full_build_new_row(tmp_path, monkeypatch):
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    _freeze_utc_today(monkeypatch, datetime.date(2099, 6, 1))
    row = _oecd_entry("OECD-AIM-2098-01-01-feed", "Fresh OECD incident")
    row["references"] = [{"url": "https://oecd.ai/en/incidents/2098-01-01-feed"}]
    (ingest / "src.json").write_text(_json.dumps([row]), encoding="utf-8")
    m.main()

    out = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    entry = out["incidents"][0]
    assert entry["added"] == "2099-06-01"  # brand-new row: added == the build's own "today"
    ref = entry["references"][0]
    assert ref["title"] == (
        "OECD (2098), AI Incidents and Hazards Monitor, "
        "https://oecd.ai/en/incidents/2098-01-01-feed (accessed on 2099-06-01)"
    )
    assert ref["type"] == "reference"


def test_oecd_attribution_bumps_updated_once_then_is_stable(tmp_path, monkeypatch):
    """Retroactive path: an already-committed row from BEFORE this fix (plain
    "report"-titled reference, no citation) must get exactly one `updated`
    bump the first time this code runs, then stay byte-stable on every
    rebuild after -- proving the if-and-only-if correspondence between
    reference-content-change and `updated`/`last_seen` the E21-reduction
    gate required stays intact for this change too."""
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)

    fresh_row = _oecd_entry("OECD-AIM-2020-03-03-old1", "Pre-fix incident")
    # Realistic production shape: the page URL carries only the date-hash
    # slug, never the `OECD-AIM-` source_id prefix (_oecd_entry's own
    # shorthand URL doesn't matter for this test, so pin it explicitly).
    fresh_row["references"] = [
        {"url": "https://oecd.ai/en/incidents/2020-03-03-old1", "type": "report"}
    ]
    pre_fix_row = m.normalize_entry(fresh_row)
    pre_fix_row["references"] = [
        {"title": "Pre-fix incident", "url": "https://oecd.ai/en/incidents/2020-03-03-old1", "type": "report"}
    ]
    pre_fix_row.update(id="INC-00001", added="2026-01-01", updated="2026-01-01")
    (data / "incidents.json").write_text(
        _json.dumps({"incidents": [pre_fix_row]}), encoding="utf-8"
    )
    (ingest / "src.json").write_text(_json.dumps([fresh_row]), encoding="utf-8")

    _freeze_utc_today(monkeypatch, datetime.date(2099, 6, 1))
    m.main()
    first = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    e1 = first["incidents"][0]
    assert e1["added"] == "2026-01-01"  # immutable -- invariant 4
    assert e1["updated"] == "2099-06-01"  # bumped: the citation retitle IS a content change
    assert e1["references"][0]["title"].startswith("OECD (2020), ")

    # Rebuild again, later UTC day, identical inputs -> byte-identical, no
    # second bump (the retitled reference regenerates the same title every
    # time, since `added` -- what it's keyed on -- never changes).
    _freeze_utc_today(monkeypatch, datetime.date(2099, 6, 2))
    m.main()
    second = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    e2 = second["incidents"][0]
    assert e2["updated"] == "2099-06-01"  # NOT re-bumped to day 2
    assert first == second, "pure rebuild with no new data must be byte-identical"


def test_oecd_attribution_removed_would_fail_the_stability_test(tmp_path, monkeypatch):
    """Mutation-guard: confirms the previous test is non-vacuous by directly
    checking the helper is actually wired into _apply_history -- if
    `_apply_oecd_attribution` were ever removed from that call site, this
    fails loudly instead of the suite just going quiet on the citation
    requirement."""
    import inspect
    assert "_apply_oecd_attribution" in inspect.getsource(m._apply_history)


# ---------------------------------------------------------------------------
# WS4-T10 build guard: merge_and_dedupe.py must fail loudly, not silently
# skip the legacy corpus, when data/legacy_consolidated.json is missing.
# This is exactly the failure mode that produced the E21 tripwire audit's
# first (wrong) rebuild delta -- run standalone without parse_existing.py
# first, the corpus came out 5,675 rows short with fabricated severity
# regressions (docs/audits/E21-tripwire-refresh-2026-09-14.md Finding 3).
# ---------------------------------------------------------------------------

def test_missing_legacy_consolidated_fails_loudly(tmp_path, monkeypatch):
    data = tmp_path / "data"
    ingest = tmp_path / "ingest"
    data.mkdir()
    ingest.mkdir()
    monkeypatch.setattr(m, "DATA", data)
    monkeypatch.setattr(m, "INGEST", ingest)
    monkeypatch.setattr(m, "DEPRECATIONS_PATH", data / "id_deprecations.json")
    monkeypatch.setattr(m, "CURATION_OVERRIDES_PATH", data / "curation_overrides.json")
    monkeypatch.setattr(m, "SOURCE_FRESHNESS_PATH", data / "source_freshness.json")
    # v2.13.0 item 4: never read the real ruled-appends input in a tmp build.
    monkeypatch.setattr(m, "RULED_DEPRECATION_APPENDS_PATHS", (data / "ruled_appends.json",))
    monkeypatch.delenv("MERGE_ALLOW_MISSING_LEGACY", raising=False)
    # No legacy_consolidated.json written into `data` -- the real-world
    # mistake of running merge_and_dedupe.py standalone (skipping
    # `python scripts/parse_existing.py`, which regenerates that gitignored
    # file -- see `make merge` / Makefile:11-13).
    (ingest / "src.json").write_text(_json.dumps([]), encoding="utf-8")
    try:
        m.main()
    except SystemExit as exc:
        assert "legacy_consolidated.json" in str(exc)
        assert "parse_existing.py" in str(exc)
    else:
        raise AssertionError(
            "main() must refuse to build silently when "
            "data/legacy_consolidated.json is missing"
        )
    assert not (data / "incidents.json").exists(), \
        "no output should be written on the guard's fatal path"


def test_missing_legacy_consolidated_opt_out_still_builds(tmp_path, monkeypatch):
    """The explicit opt-out (MERGE_ALLOW_MISSING_LEGACY=1) is what every
    other test in this file relies on via _setup_tmp_repo -- confirm it
    actually lets a legacy-free build proceed, rather than merely silencing
    the guard's exception without exercising the accepted path."""
    data = tmp_path / "data"
    ingest = tmp_path / "ingest"
    data.mkdir()
    ingest.mkdir()
    monkeypatch.setattr(m, "DATA", data)
    monkeypatch.setattr(m, "INGEST", ingest)
    monkeypatch.setattr(m, "DEPRECATIONS_PATH", data / "id_deprecations.json")
    monkeypatch.setattr(m, "CURATION_OVERRIDES_PATH", data / "curation_overrides.json")
    monkeypatch.setattr(m, "SOURCE_FRESHNESS_PATH", data / "source_freshness.json")
    # v2.13.0 item 4: never read the real ruled-appends input in a tmp build.
    monkeypatch.setattr(m, "RULED_DEPRECATION_APPENDS_PATHS", (data / "ruled_appends.json",))
    monkeypatch.setenv("MERGE_ALLOW_MISSING_LEGACY", "1")
    (ingest / "src.json").write_text(_json.dumps([]), encoding="utf-8")
    m.main()
    assert (data / "incidents.json").exists()


# --- WS4-T19: split pre-authorization guard --------------------------------

def _entry_with_url(sid, title, url):
    e = _oecd_entry(sid, title)
    e["references"] = [{"url": url}]
    return e


def _seed_prior_merged_row(data, old_id, source_ids, title="Distinct Incident"):
    """Hand-write data/incidents.json with ONE previously-published row
    whose `source_ids` covers everything in `source_ids` -- i.e. the state
    a buggy over-merge would have committed. Using a high, hand-picked
    `old_id` (not one m.main() would allocate) keeps this independent of
    the real, committed data/issue88_remediation.json exclude list, whose
    low numeric ids (e.g. INC-00004) a freshly-counted id could otherwise
    collide with."""
    row = m.normalize_entry(_entry_with_url(
        source_ids[0], title, "https://example.com/prior-merged"
    ))
    row["source_ids"] = list(source_ids)
    row["id"] = old_id
    row["added"] = row["updated"] = "2026-01-01"
    data.mkdir(parents=True, exist_ok=True)
    (data / "incidents.json").write_text(_json.dumps(
        {"incidents": [row], "incident_count": 1}
    ), encoding="utf-8")


def _induce_a_split(tmp_path, monkeypatch):
    """Seed a corpus where two source_ids already co-reside under ONE
    published id (simulating a committed over-merge), then run a build
    where those same two source_ids' reference URLs no longer bridge --
    the exact shape of WS4-T10's fix: a previously-single id whose member
    keys now resolve to >1 row. Returns (data_dir, old_id) with the ingest
    already staged for the splitting build (not yet run)."""
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    old_id = "INC-90001"
    _seed_prior_merged_row(data, old_id, ["OECD-AIM-X", "OECD-AIM-Y"])

    # The splitting build: same two source_ids, but now their reference
    # URLs are DISTINCT and don't bridge -- the dedupe key that used to
    # unite them is gone, so they split into two rows this time.
    (ingest / "src.json").write_text(_json.dumps([
        _entry_with_url("OECD-AIM-X", "Distinct Incident X", "https://example.com/x-story"),
        _entry_with_url("OECD-AIM-Y", "Distinct Incident Y", "https://example.com/y-story"),
    ]), encoding="utf-8")
    return data, old_id


def test_split_guard_fires_with_empty_authorization_list(tmp_path, monkeypatch):
    """Name the input that makes it fail (working agreement 6): a build
    whose own dedupe would split a previously-single published id's member
    keys across >1 new row, with NOTHING on the authorization list. Proves
    the guard fires against a real (if small, fabricated) split -- not
    merely that it exists."""
    data, old_id = _induce_a_split(tmp_path, monkeypatch)
    before = (data / "incidents.json").read_text(encoding="utf-8")

    with pytest.raises(m.SplitAuthorizationError) as excinfo:
        m.main()
    assert old_id in str(excinfo.value)

    # No output written: the file is byte-identical to build 1's output.
    after = (data / "incidents.json").read_text(encoding="utf-8")
    assert before == after, "guard must abort BEFORE any output write"


def _write_authorized_split_file(path, entries, decision="D28", monkeypatch=None):
    """Write a split_authorization.json with a VALID marker (WS4-T21/D28)
    for the given entries, using the module's own hash function so tests
    stay correct if the canonicalization ever changes. `decision` is a
    parameter so tests can also write a deliberately WRONG marker.

    WS4-T21 BOUNCE #1 (advisory A1): the guard also pins
    `REQUIRED_SPLIT_AUTHORIZATION_ENTRIES_SHA256` in code against the
    REAL, committed 55-entry D28 list -- a synthetic test fixture's hash
    never matches that constant. When `monkeypatch` is passed, this also
    patches the pinned constant to match THIS fixture's own entries, so a
    test can still exercise "marker is otherwise fully valid" without
    depending on the real committed list's content. Tests that want the
    pin itself to be the failure point simply omit `monkeypatch`."""
    data = {"entries": entries}
    data["authorization"] = {
        "decision": decision,
        "decided": "2026-09-18",
        "decided_by": "test",
        "entries_sha256": m._entries_sha256(entries),
    }
    path.write_text(_json.dumps(data), encoding="utf-8")
    if monkeypatch is not None:
        monkeypatch.setattr(
            m, "REQUIRED_SPLIT_AUTHORIZATION_ENTRIES_SHA256", m._entries_sha256(entries)
        )


def test_split_guard_fires_when_authorization_list_is_missing_this_pair(tmp_path, monkeypatch):
    """A partially-correct authorization list (authorizing some OTHER id,
    not the one that actually split) must still abort -- proves the guard
    checks per-id, not just 'is the list non-empty'."""
    data, old_id = _induce_a_split(tmp_path, monkeypatch)
    _write_authorized_split_file(
        data / "split_authorization.json",
        [{"from": "INC-99999", "reason": "unrelated"}],
        monkeypatch=monkeypatch,
    )

    with pytest.raises(m.SplitAuthorizationError):
        m.main()


def test_split_guard_passes_once_the_pair_is_authorized(tmp_path, monkeypatch):
    """The other half of 'name the input that makes it fail': add the
    correct (from, reason) pair AND a valid D28 marker, and the SAME
    transition proceeds and writes output."""
    data, old_id = _induce_a_split(tmp_path, monkeypatch)
    entries = [{"from": old_id, "reason": "test-authorized-split"}]
    _write_authorized_split_file(data / "split_authorization.json", entries, monkeypatch=monkeypatch)

    m.main()  # must NOT raise
    second = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    assert second["incident_count"] == 2, "the authorized split must actually land"
    srcs = {s for e in second["incidents"] for s in e["source_ids"]}
    assert {"OECD-AIM-X", "OECD-AIM-Y"} <= srcs


# --- WS4-T21 / D28: the authorization marker itself must be required,
# not just the entries -- a guard satisfied by file-presence alone is not
# a guard. Each test below names one input that must make the guard fail
# even though the (from, reason) entry is entirely correct.

def test_split_guard_fires_on_unmarked_list_even_with_correct_entry(tmp_path, monkeypatch):
    """An authorization list with the right `from` entry but NO
    `authorization` marker at all must still abort -- file presence is
    not consent."""
    data, old_id = _induce_a_split(tmp_path, monkeypatch)
    (data / "split_authorization.json").write_text(_json.dumps({
        "entries": [{"from": old_id, "reason": "test-authorized-split"}]
        # deliberately no "authorization" key
    }), encoding="utf-8")

    with pytest.raises(m.SplitAuthorizationError):
        m.main()


def test_split_guard_fires_on_marker_naming_wrong_decision(tmp_path, monkeypatch):
    """A marker naming a DIFFERENT board decision (not D28) must abort,
    even with the right entry and a correct hash."""
    data, old_id = _induce_a_split(tmp_path, monkeypatch)
    _write_authorized_split_file(
        data / "split_authorization.json",
        [{"from": old_id, "reason": "test-authorized-split"}],
        decision="D25",
    )

    with pytest.raises(m.SplitAuthorizationError):
        m.main()


def test_split_guard_fires_when_entries_diverge_from_the_marked_hash(tmp_path, monkeypatch):
    """Entries edited (here: an extra entry appended) after the marker's
    entries_sha256 was computed must abort -- the marker only vouches for
    the exact entries it hashed."""
    data, old_id = _induce_a_split(tmp_path, monkeypatch)
    hashed_entries = [{"from": old_id, "reason": "test-authorized-split"}]
    tampered_entries = hashed_entries + [{"from": "INC-99999", "reason": "snuck-in"}]
    authorization = {
        "decision": "D28",
        "decided": "2026-09-18",
        "decided_by": "test",
        "entries_sha256": m._entries_sha256(hashed_entries),  # stale
    }
    (data / "split_authorization.json").write_text(_json.dumps({
        "entries": tampered_entries,
        "authorization": authorization,
    }), encoding="utf-8")

    with pytest.raises(m.SplitAuthorizationError):
        m.main()


def test_split_guard_fires_on_tamper_plus_recompute_the_hash(tmp_path, monkeypatch):
    """WS4-T21 BOUNCE #1 advisory A1: the ONE attack shape the
    self-consistency check alone (entries_sha256 vs its own entries)
    could not catch -- tamper the entries AND rewrite entries_sha256 to
    match the tampered entries. The marker is then internally
    self-consistent (indistinguishable, from the file alone, from a
    legitimate re-ruling), so this must abort via the PINNED code
    constant, not the self-consistency check. Deliberately does NOT pass
    `monkeypatch` to `_write_authorized_split_file` -- patching the pin
    to match would defeat the very thing this test proves closed."""
    data, old_id = _induce_a_split(tmp_path, monkeypatch)
    entries = [{"from": old_id, "reason": "test-authorized-split"}]
    # A fully self-consistent marker: entries_sha256 correctly hashes
    # THESE entries. Still must fail, because it doesn't match the
    # REQUIRED_SPLIT_AUTHORIZATION_ENTRIES_SHA256 pinned in code.
    _write_authorized_split_file(data / "split_authorization.json", entries)
    assert m._entries_sha256(entries) != m.REQUIRED_SPLIT_AUTHORIZATION_ENTRIES_SHA256, \
        "test fixture collided with the real pinned hash -- pick different entries"

    with pytest.raises(m.SplitAuthorizationError):
        m.main()


def test_split_guard_ignores_ordinary_merges_and_retention(tmp_path, monkeypatch):
    """The guard must not fire on the ordinary, already-tested shapes
    (a ordinary merge of two NEW entries, or a retained prior) -- only on a
    previously-single id's own member keys landing on >1 row."""
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    (ingest / "src.json").write_text(_json.dumps([
        _oecd_entry("OECD-AIM-A", "Incident A"),
        _oecd_entry("OECD-AIM-B", "Incident B"),
    ]), encoding="utf-8")
    m.main()  # must not raise
    (ingest / "src.json").write_text(_json.dumps([
        _oecd_entry("OECD-AIM-A", "Incident A"),
    ]), encoding="utf-8")
    m.main()  # B retained, must not raise
    out = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    assert out["incident_count"] == 2


def test_split_guard_reports_every_unauthorized_id_not_just_the_first(tmp_path, monkeypatch):
    """A guard that stops at the first unauthorized id could be satisfied
    by authorizing only one of several real splits and silently missing
    the rest. THREE independent splits, only one authorized: must still
    abort, and must name BOTH remaining unauthorized ids in the message.

    Regression-proven, not merely asserted (BOUNCE #1 defect 1): with only
    two splits (one authorized, one not), the message necessarily contains
    exactly one unauthorized id, so a mutant that truncates the report to
    `unauthorized[:1]` (the exact defect this test is named for) still
    passes -- there is nothing for `[:1]` to drop. With three splits and
    only one authorized, TWO must be named; `[:1]` reporting only one of
    them makes this test fail. Confirmed by hand: patching
    `_check_split_authorization` to `for old_id in sorted(unauthorized)[:1]:`
    fails this test (only one of old_id_2/old_id_3 present) while leaving
    the OTHER four split-guard tests green."""
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    # THREE independent previously-merged rows (hand-seeded, high ids --
    # see _seed_prior_merged_row for why real ids are avoided).
    old_id_1, old_id_2, old_id_3 = "INC-90001", "INC-95001", "INC-97001"
    row1 = m.normalize_entry(_entry_with_url(
        "OECD-AIM-X", "Incident X", "https://example.com/prior-merged-1"
    ))
    row1["source_ids"] = ["OECD-AIM-X", "OECD-AIM-Y"]
    row1["id"] = old_id_1
    row1["added"] = row1["updated"] = "2026-01-01"
    row2 = m.normalize_entry(_entry_with_url(
        "OECD-AIM-P", "Incident P", "https://example.com/prior-merged-2"
    ))
    row2["source_ids"] = ["OECD-AIM-P", "OECD-AIM-Q"]
    row2["id"] = old_id_2
    row2["added"] = row2["updated"] = "2026-01-01"
    row3 = m.normalize_entry(_entry_with_url(
        "OECD-AIM-M", "Incident M", "https://example.com/prior-merged-3"
    ))
    row3["source_ids"] = ["OECD-AIM-M", "OECD-AIM-N"]
    row3["id"] = old_id_3
    row3["added"] = row3["updated"] = "2026-01-01"
    data.mkdir(parents=True, exist_ok=True)
    (data / "incidents.json").write_text(_json.dumps(
        {"incidents": [row1, row2, row3], "incident_count": 3}
    ), encoding="utf-8")

    (ingest / "src.json").write_text(_json.dumps([
        _entry_with_url("OECD-AIM-X", "Incident X", "https://example.com/x-story"),
        _entry_with_url("OECD-AIM-Y", "Incident Y", "https://example.com/y-story"),
        _entry_with_url("OECD-AIM-P", "Incident P", "https://example.com/p-story"),
        _entry_with_url("OECD-AIM-Q", "Incident Q", "https://example.com/q-story"),
        _entry_with_url("OECD-AIM-M", "Incident M", "https://example.com/m-story"),
        _entry_with_url("OECD-AIM-N", "Incident N", "https://example.com/n-story"),
    ]), encoding="utf-8")
    # Only authorize the FIRST split, not the second or third. Uses a
    # VALID D28 marker (pin patched to match, so marker verification
    # itself succeeds) so the abort below is attributable to the missing
    # entries, not to marker verification failing first.
    _write_authorized_split_file(
        data / "split_authorization.json",
        [{"from": old_id_1, "reason": "test-authorized-split"}],
        monkeypatch=monkeypatch,
    )

    with pytest.raises(m.SplitAuthorizationError) as excinfo:
        m.main()
    msg = str(excinfo.value)
    detail = msg.split("Unauthorized split(s) detected", 1)[1]
    assert old_id_2 in detail, "the unauthorized second split must be named"
    assert old_id_3 in detail, "the unauthorized third split must be named"
    assert old_id_1 not in detail, "the authorized first split must NOT be listed as unauthorized"


# --- WS4-T21 / D28: retirement execution (decision: "retire") --------------
# docs/specs/WS4-T10-unmerge-design-2026-09-15.md #7.2: "no survivor keeps
# the old id" for an authorized retirement -- the ordinary id-continuity
# tie-break (smallest previous id wins) must be overridden, the old id
# minted a fresh replacement, and a NEW `reason: "split"` deprecation
# record written with an array-valued `into` naming every successor.

def test_retirement_reassigns_the_old_id_and_writes_a_split_record(tmp_path, monkeypatch):
    """Name the input that makes it fail (agreement 6): an authorized
    "retire" decision whose old id the ordinary tie-break would otherwise
    keep. Must end with the old id NOT live, a fresh id holding what the
    tie-break originally gave the old id, and a `reason: "split"` record
    naming both successors."""
    data, old_id = _induce_a_split(tmp_path, monkeypatch)
    _write_authorized_split_file(
        data / "split_authorization.json",
        [{"from": old_id, "reason": "test-retire", "decision": "retire"}],
        monkeypatch=monkeypatch,
    )

    m.main()  # must NOT raise -- retirement is authorized, not unauthorized

    out = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    live_ids = {e["id"] for e in out["incidents"]}
    assert old_id not in live_ids, "no survivor may keep a retired id"
    assert out["incident_count"] == 2, "both successors still land, just under fresh ids"

    deps = _json.loads((data / "id_deprecations.json").read_text(encoding="utf-8"))["deprecations"]
    rec = next(d for d in deps if d["from"] == old_id)
    assert rec["reason"] == "split"
    assert isinstance(rec["into"], list) and len(rec["into"]) == 2
    assert old_id not in rec["into"], "the retired id must not name itself as its own successor"
    assert set(rec["into"]) <= live_ids, "every named successor must actually be live"


def test_resplit_redirect_correction_fires_when_existing_record_is_wrong(tmp_path, monkeypatch):
    """WS4-T21 BOUNCE #1 defect 1: name the input that makes it fail
    (agreement 6) -- a pre-existing inbound redirect that already
    resolves to a LIVE id, but not the one D28 actually approved for it.
    Real shape: three of the eight inbound redirects chained into a
    keep_id survivor holding only PART of what the inbound id used to
    represent, and one fanned out through a retired id's FULL successor
    set when D28 approved a single specific one. Two-phase: build once to
    learn which fresh id the ordinary split mints for the second
    successor (deterministic in this tiny fixture, but not assumed --
    read back from the actual output), then authorize a resplit_redirect
    entry naming THAT id as the correct target for a pre-existing inbound
    redirect currently pointing at the OTHER (keep_id) successor, and
    rebuild."""
    data, old_id = _induce_a_split(tmp_path, monkeypatch)
    _write_authorized_split_file(
        data / "split_authorization.json",
        [{"from": old_id, "reason": "test-keep", "decision": "keep_id"}],
        monkeypatch=monkeypatch,
    )
    inbound_id = "INC-80001"
    (data / "id_deprecations.json").write_text(_json.dumps({
        "deprecations": [
            {"from": inbound_id, "into": old_id, "reason": "merged", "date": "2020-01-01"}
        ]
    }), encoding="utf-8")

    m.main()  # phase 1: ordinary split, old_id keeps X (keep_id)

    out = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    fresh_id = next(e["id"] for e in out["incidents"] if e["source_ids"] == ["OECD-AIM-Y"])
    assert fresh_id != old_id, "the second successor must have gotten a different id"

    _write_authorized_split_file(
        data / "split_authorization.json",
        [
            {"from": old_id, "reason": "test-keep", "decision": "keep_id"},
            {"from": inbound_id, "reason": "test-resplit", "decision": "resplit_redirect",
             "new_targets": [fresh_id]},
        ],
        monkeypatch=monkeypatch,
    )

    m.main()  # phase 2: must correct the inbound redirect

    deps = _json.loads((data / "id_deprecations.json").read_text(encoding="utf-8"))["deprecations"]
    latest = {d["from"]: d for d in deps}
    rec = latest[inbound_id]
    assert rec["into"] == [fresh_id], f"expected corrected redirect to [{fresh_id}], got {rec}"
    assert rec["reason"] == "resplit"
    # The stale original record must still be present too (invariant 9 --
    # append-only, never edited in place).
    assert any(
        d["from"] == inbound_id and d.get("into") == old_id and d.get("reason") == "merged"
        for d in deps
    ), "the original (now-superseded) record must remain, untouched"


def test_resplit_redirect_correction_is_a_noop_when_already_correct(tmp_path, monkeypatch):
    """Control: a pre-existing inbound redirect whose approved
    new_targets ALREADY matches what it resolves to today must get NO new
    record -- the mechanism only corrects real mismatches (four of the
    eight real inbound redirects needed nothing; this proves the
    mechanism doesn't append redundant records for those)."""
    data, old_id = _induce_a_split(tmp_path, monkeypatch)
    inbound_id = "INC-80002"
    (data / "id_deprecations.json").write_text(_json.dumps({
        "deprecations": [
            {"from": inbound_id, "into": old_id, "reason": "merged", "date": "2020-01-01"}
        ]
    }), encoding="utf-8")
    _write_authorized_split_file(
        data / "split_authorization.json",
        [
            {"from": old_id, "reason": "test-keep", "decision": "keep_id"},
            {"from": inbound_id, "reason": "test-resplit", "decision": "resplit_redirect",
             "new_targets": [old_id]},  # already correct today
        ],
        monkeypatch=monkeypatch,
    )

    m.main()

    deps = _json.loads((data / "id_deprecations.json").read_text(encoding="utf-8"))["deprecations"]
    assert sum(1 for d in deps if d["from"] == inbound_id) == 1, \
        "an already-correct resplit_redirect entry must not append a redundant record"


def test_keep_id_decision_does_not_trigger_retirement(tmp_path, monkeypatch):
    """Control: the SAME induced split, authorized as "keep_id" (the
    default/ordinary decision), must NOT retire the old id -- the old id
    stays live under the ordinary tie-break, exactly as the five
    pre-existing split-guard tests already assume."""
    data, old_id = _induce_a_split(tmp_path, monkeypatch)
    _write_authorized_split_file(
        data / "split_authorization.json",
        [{"from": old_id, "reason": "test-keep", "decision": "keep_id"}],
        monkeypatch=monkeypatch,
    )

    m.main()  # must NOT raise

    out = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    live_ids = {e["id"] for e in out["incidents"]}
    assert old_id in live_ids, "a keep_id decision must leave the old id live"

    dep_path = data / "id_deprecations.json"
    deps = (
        _json.loads(dep_path.read_text(encoding="utf-8"))["deprecations"]
        if dep_path.exists() else []
    )
    assert not any(d["from"] == old_id and d["reason"] == "split" for d in deps), \
        "a keep_id decision must not write a retirement 'split' record"


# --- v2.13.0 item 4 / D49: ruled deprecation appends (step 8b) -----------

def _write_ruled(path, records):
    path.write_text(_json.dumps({"entries": [{"record": r} for r in records]}),
                    encoding="utf-8")


def test_ruled_appends_land_once_and_never_edit(tmp_path, monkeypatch):
    """Append-only and idempotent. Fails if 8b re-appends on a second build
    (records grow every refresh), or touches the pre-existing record."""
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    prior = {"from": "INC-09999", "into": None, "reason": "out-of-scope", "date": "2026-01-01"}
    (data / "id_deprecations.json").write_text(
        _json.dumps({"deprecations": [prior]}), encoding="utf-8")
    ruled = [
        {"from": "INC-09999", "into": None, "reason": "unrecorded-drop-v2.1.0", "date": "2026-10-09"},
        {"from": "INC-09998", "into": None, "reason": "unrecorded-drop-v2.1.0", "date": "2026-10-09"},
    ]
    _write_ruled(data / "ruled_appends.json", ruled)
    (ingest / "src.json").write_text(_json.dumps([_oecd_entry("OECD-AIM-A", "A")]), encoding="utf-8")
    m.main()
    m.main()
    deps = _json.loads((data / "id_deprecations.json").read_text(encoding="utf-8"))["deprecations"]
    assert deps == [prior] + ruled


def test_malformed_ruled_appends_fail_loudly(tmp_path, monkeypatch):
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    _write_ruled(data / "ruled_appends.json", [{"from": "INC-09999", "reason": "merged"}])
    (ingest / "src.json").write_text(_json.dumps([]), encoding="utf-8")
    with pytest.raises(SystemExit, match="ruled-appends"):
        m.main()


def test_ruled_successor_is_not_reverted_by_d28_resplit_correction(tmp_path, monkeypatch):
    """The real interaction: INC-03128/INC-08185 carry a D28
    `resplit_redirect` entry whose approved set is the fan-out. Step 8a
    appends a corrective record whenever the current chain disagrees with
    that set -- so without 8a's skip for ruled `from`s, the narrowed record
    would be "corrected" back on the very next build (verified live on the
    real data: 2 corrective records appended). Fails if the skip is removed."""
    data, old_id = _induce_a_split(tmp_path, monkeypatch)
    _write_authorized_split_file(
        data / "split_authorization.json",
        [{"from": old_id, "reason": "test-keep", "decision": "keep_id"}],
        monkeypatch=monkeypatch,
    )
    inbound_id = "INC-80003"
    (data / "id_deprecations.json").write_text(_json.dumps({
        "deprecations": [
            {"from": inbound_id, "into": old_id, "reason": "merged", "date": "2020-01-01"}
        ]
    }), encoding="utf-8")
    m.main()  # phase 1: the ordinary split; old_id keeps X
    out = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    fresh_id = next(e["id"] for e in out["incidents"] if e["source_ids"] == ["OECD-AIM-Y"])
    _write_authorized_split_file(
        data / "split_authorization.json",
        [
            {"from": old_id, "reason": "test-keep", "decision": "keep_id"},
            {"from": inbound_id, "reason": "test-resplit", "decision": "resplit_redirect",
             "new_targets": [old_id]},  # D28-style approval: the old answer
        ],
        monkeypatch=monkeypatch,
    )
    ruled = {"from": inbound_id, "into": fresh_id, "reason": "successor-identified",
             "date": "2026-10-09"}
    _write_ruled(data / "ruled_appends.json", [ruled])
    m.main()
    m.main()
    deps = _json.loads((data / "id_deprecations.json").read_text(encoding="utf-8"))["deprecations"]
    mine = [d for d in deps if d["from"] == inbound_id]
    assert mine[-1] == ruled, mine
    assert len(mine) == 2, mine


def test_d28_reassertion_still_runs_for_release_scoped_only_rulings(tmp_path, monkeypatch):
    """Gate advisory A2 (item 4): step 8a's skip covers only ids whose ruling
    REPLACES the release-independent answer (unscoped `successor-identified`).
    An id with only release-scoped records plus a `release-dependent`
    restatement (the INC-00497 / INC-08139 shape) must still get D28's
    re-assertion. Input: the restatement disagrees with D28's approved set;
    8a must append its corrective record. Fails if the skip is widened back
    to every ruled `from`."""
    data, old_id = _induce_a_split(tmp_path, monkeypatch)
    _write_authorized_split_file(
        data / "split_authorization.json",
        [{"from": old_id, "reason": "test-keep", "decision": "keep_id"}],
        monkeypatch=monkeypatch,
    )
    inbound_id = "INC-80004"
    (data / "id_deprecations.json").write_text(_json.dumps({
        "deprecations": [
            {"from": inbound_id, "into": old_id, "reason": "merged", "date": "2020-01-01"}
        ]
    }), encoding="utf-8")
    m.main()  # phase 1: the ordinary split
    out = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    fresh_id = next(e["id"] for e in out["incidents"] if e["source_ids"] == ["OECD-AIM-Y"])
    scoped = {"from": inbound_id, "into": old_id, "reason": "release-scoped",
              "date": "2026-10-09", "valid_for_releases": ["v2.0.0"]}
    restate = {"from": inbound_id, "into": old_id, "reason": "release-dependent",
               "date": "2026-10-09"}
    deps = _json.loads((data / "id_deprecations.json").read_text(encoding="utf-8"))
    deps["deprecations"] += [scoped, restate]
    (data / "id_deprecations.json").write_text(_json.dumps(deps), encoding="utf-8")
    _write_ruled(data / "ruled_appends.json", [scoped, restate])
    _write_authorized_split_file(
        data / "split_authorization.json",
        [
            {"from": old_id, "reason": "test-keep", "decision": "keep_id"},
            {"from": inbound_id, "reason": "test-resplit", "decision": "resplit_redirect",
             "new_targets": [fresh_id]},
        ],
        monkeypatch=monkeypatch,
    )
    m.main()
    deps = _json.loads((data / "id_deprecations.json").read_text(encoding="utf-8"))["deprecations"]
    mine = [d for d in deps if d["from"] == inbound_id]
    assert mine[-1]["reason"] == "resplit" and mine[-1]["into"] == [fresh_id], mine
    assert mine.count(scoped) == 1 and mine.count(restate) == 1, mine  # 8b did not re-append


def test_real_d28_skip_set_is_exactly_the_successor_rulings():
    """The real inputs: INC-03128 and INC-08185 (item 4) plus INC-00311 and
    INC-01897 (D69, 2026-10-10) are the unscoped `successor-identified`
    rulings. Only the first two have D28 resplit_redirect entries, so only
    they are actually skipped by step 8a; INC-00311/INC-01897 are D28
    `retire` entries. INC-00497 and INC-08139 have D28 resplit_redirect
    entries too and must stay guarded (not in the skip set)."""
    ruled = m._load_all_ruled_deprecation_appends(m.RULED_DEPRECATION_APPENDS_PATHS)
    skip = m._d28_superseded_froms(ruled)
    assert skip == {"INC-03128", "INC-08185", "INC-00311", "INC-01897"}
    assert {"INC-00497", "INC-08139", "INC-00554"} <= {r["from"] for r in ruled}
    assert not ({"INC-00497", "INC-08139", "INC-00554"} & skip)
    auth = _json.loads(m.SPLIT_AUTHORIZATION_PATH.read_text(encoding="utf-8"))
    resplit = {e["from"] for e in auth["entries"] if e.get("decision") == "resplit_redirect"}
    assert skip & resplit == {"INC-03128", "INC-08185"}


def test_ruled_inputs_are_two_dated_files_in_order():
    # D69: one dated input per ruling, read in date order. Fails if the
    # 2026-10-10 input is dropped from the tuple (its records would then
    # never be appended) or the order is reversed.
    names = [p.name for p in m.RULED_DEPRECATION_APPENDS_PATHS]
    assert names == ["ID-silent-ids-appends-2026-10-09.json",
                     "ID-group-ids-appends-2026-10-10.json"]
    assert all(p.exists() for p in m.RULED_DEPRECATION_APPENDS_PATHS)


def test_content_into_map_ignores_naming_rulings():
    # D69: step 8a expands D28-approved targets through the CONTENT view.
    # Fails if a `successor-identified` record (or a scoped record) leaks
    # into that view: INC-00497's D28 set names INC-00311, whose content is
    # its 12-way split, not the single incident its title named.
    recs = [
        {"from": "INC-00311", "into": ["INC-14726", "INC-14907"], "reason": "split", "date": "2026-09-18"},
        {"from": "INC-00311", "into": "INC-14726", "reason": "successor-identified", "date": "2026-10-10"},
        {"from": "INC-00497", "into": "INC-00311", "reason": "merged", "date": "2026-05-16"},
        {"from": "INC-00497", "into": "INC-14907", "reason": "release-scoped", "date": "2026-10-09",
         "valid_for_releases": ["v2.2.0"]},
        {"from": "INC-00497", "into": "INC-00311", "reason": "release-dependent", "date": "2026-10-09"},
    ]
    cmap = m.content_into_map(recs)
    assert cmap == {"INC-00311": ["INC-14726", "INC-14907"], "INC-00497": "INC-00311"}
    live = {"INC-14726", "INC-14907"}
    assert m.resolve_live_targets("INC-00497", cmap, live) == live


# ---------------------------------------------------------------------------
# D73 (2026-10-11) -- tier / quality_tier / corpus / content_license are content
# ---------------------------------------------------------------------------

_D73_BASE = {
    "title": "T", "description": "d", "tier": "feed", "quality_tier": "auto",
    "corpus": "security", "content_license": "CC-BY-SA-4.0",
    "cve_ids": ["CVE-2099-0001"], "source_ids": ["S-1"],
}
_D73_CHANGED = {"tier": "landmark", "quality_tier": "reviewed",
                "corpus": "ai-harm", "content_license": "AIAAIC-obligations"}


def _d73_apply(entry_overrides):
    prev = {**_D73_BASE}
    prev_ts = {"CVE-2099-0001": ("2026-01-01", "2026-02-02", m._content_snapshot(prev))}
    e = {**_D73_BASE, **entry_overrides}
    m._apply_history(e, prev_ts)
    return e


def test_d73_each_of_four_fields_bumps_updated():
    unchanged = _d73_apply({})
    # Fails if _apply_history stopped comparing, or the snapshot ignores everything:
    assert unchanged["updated"] == "2026-02-02" and unchanged["added"] == "2026-01-01"
    for f, v in _D73_CHANGED.items():
        e = _d73_apply({f: v})
        # Fails (stays 2026-02-02) when `f` is dropped from _CONTENT_FIELDS.
        assert e["updated"] == str(m.utc_today()), f
        assert e["added"] == "2026-01-01", f


def test_d73_source_freshness_does_not_bump_updated():
    e = _d73_apply({"source_freshness": {"status": "stale", "as_of": "2026-09-01",
                                         "sources": ["airi"]}})
    # Fails (bumps to today) if source_freshness is ever added to _CONTENT_FIELDS.
    assert e["updated"] == "2026-02-02"


def test_d73_rebuild_on_later_day_does_not_bump(tmp_path, monkeypatch):
    """Ordering guard: tier/quality_tier/corpus are in the snapshot, so they must
    be final BEFORE _apply_history compares. Fails (second build bumps to day 2)
    if they are derived after it -- the 15,657-row spurious bump the first D73
    rebuild showed."""
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    (ingest / "src.json").write_text(
        _json.dumps([_oecd_entry("OECD-AIM-2020-03-03-d73a", "D73 steady state")]),
        encoding="utf-8")
    _freeze_utc_today(monkeypatch, datetime.date(2099, 6, 1))
    m.main()
    first = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    e1 = first["incidents"][0]
    assert e1["tier"] and e1["quality_tier"] and e1["corpus"]
    _freeze_utc_today(monkeypatch, datetime.date(2099, 6, 2))
    m.main()
    second = _json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    assert second["incidents"][0]["updated"] == "2099-06-01"
    assert first == second
