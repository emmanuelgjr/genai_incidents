"""Plan U4 (audit R33, R34, R39; rulings RU-02 and RU-03): a CVE-type row gets a taxonomy code
only for a reason in its own text, vector or CVSS. Before this, every one of them carried LLM04,
ASI04 and AML.T0010, and most web flaws carried LLM10, ASI05 and AML.T0050."""
import json
import re
from pathlib import Path

import pytest

import ingest_cve_nvd_expanded as cve
import merge_and_dedupe as m

ROOT = Path(__file__).resolve().parents[1]
NET = "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"
LOCAL = "CVSS:3.1/AV:L/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"
OPENS_FILE = "CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:U/C:H/I:H/A:H"


def codes(text, vector, context="", cvss=NET):
    return cve.map_owasp_and_atlas(text, vector, context, cvss)


@pytest.mark.parametrize("vector", ["other", "dos", "xss", "ssrf", "path-traversal", "rce", "auth-bypass"])
def test_a_plain_library_flaw_gets_no_owasp_code(vector):
    llm, asi, atlas = codes("A flaw in a TOML parser allows an attacker to misuse it.", vector)
    assert (llm, asi) == ([], [])
    assert "AML.T0010" not in atlas


def test_supply_chain_codes_need_a_supply_chain_attack():
    hit = "An attacker published malicious versions of the package in a supply chain attack."
    assert codes(hit, "malware")[0] == ["LLM04"] and "AML.T0010" in codes(hit, "malware")[2]
    assert codes("The model repository is not checked.", "other") == ([], [], [])


@pytest.mark.parametrize("vector", ["xss", "ssrf", "sql-injection", "path-traversal", "auth-bypass"])
def test_code_execution_codes_need_a_code_execution_vector(vector):
    _, asi, atlas = codes("An AI agent platform has a flaw.", vector)
    assert "ASI05" not in asi and "AML.T0050" not in atlas


def test_agentic_codes_need_an_agent():
    assert "ASI05" in codes("Command injection in an MCP server.", "command-injection")[1]
    assert codes("x", "auth-bypass", context="Flowise auth flaw")[1] == ["ASI03"]
    for not_an_agent in ("The User-Agent header is not escaped.", "Jenkins agents can read secrets.",
                         "The function call overflows.", "The database cursor is not closed."):
        assert codes(not_an_agent, "rce")[1] == [], not_an_agent


def test_llm10_needs_model_output_as_the_source():
    assert "LLM10" in codes("LLM-generated code is passed to eval().", "rce")[0]
    assert "LLM10" not in codes("The upload endpoint passes a parameter to eval().", "rce")[0]
    assert "LLM10" not in codes("Any user can read agent responses.", "auth-bypass")[0]


@pytest.mark.parametrize("vector,cvss,expected", [
    ("rce", NET, True), ("rce", LOCAL, False), ("rce", OPENS_FILE, False), ("rce", None, False),
    ("rce", "AV:N/AC:M/Au:N/C:C/I:C/A:C", False),  # CVSS v2 cannot say that no user action is needed
    ("ssrf", None, True), ("ssrf", LOCAL, False), ("xss", OPENS_FILE, True),
    ("sandbox-escape", NET, False), ("other", NET, False)])
def test_public_facing_application_needs_a_reachable_one(vector, cvss, expected):
    assert ("AML.T0049" in cve.exploit_atlas(vector, cvss)) is expected


def test_codes_stored_by_the_old_rule_are_not_published():
    raw = {"title": "TOML parser", "description": "A flaw.", "attack_vector": "xss",
           "owasp_llm": ["LLM04", "LLM10"], "owasp_asi": ["ASI04", "ASI05"], "mitre_atlas": ["AML.T0050"]}
    out = m.rederive_cve_codes(raw, "cve_nvd_expanded.json", "xss")
    assert (out["owasp_llm"], out["owasp_asi"], out["mitre_atlas"]) == ([], [], ["AML.T0049"])
    assert m.rederive_cve_codes(raw, "research_incidents.json", "xss") is raw


def test_malware_tag_is_a_supply_chain_signal():
    """Found by the U4 gate: GitHub's malware advisories describe themselves only in a tag."""
    raw = {"title": "Malware in @mastra/voice-openai", "affected": "npm/@mastra/voice-openai", "attack_vector": "malware",
           "description": "Any computer that has this package installed should be considered fully compromised.",
           "tags": ["ghsa", "malicious-package", "supply-chain"]}
    out = m.rederive_cve_codes(raw, "cve_nvd_expanded.json", "malware")
    assert out["owasp_llm"] == ["LLM04"] and out["owasp_asi"] == [] and out["mitre_atlas"] == ["AML.T0010"]
    untagged = m.rederive_cve_codes(dict(raw, tags=["ghsa"]), "cve_nvd_expanded.json", "malware")
    assert untagged["owasp_llm"] == []
    on_mcp = m.rederive_cve_codes(dict(raw, title="Malware in some-mcp"), "cve_nvd_expanded.json", "malware")
    assert "ASI04" in on_mcp["owasp_asi"]


@pytest.fixture(scope="module")
def rows():
    d = json.loads((ROOT / "data" / "incidents.json").read_text(encoding="utf-8"))
    return d["incidents"]


def test_no_published_owasp_code_is_a_default(rows):
    bad = [r["id"] for r in rows for f in ("owasp_llm", "owasp_asi")
           if "default" in ((r.get("label_method") or {}).get(f) or [])]
    assert bad == []


def test_no_retained_cve_row_keeps_the_old_codes(rows):
    kept = [r for r in rows if r.get("source_status") == "retained" and not r.get("label_method")
            and any(s.startswith(("CVE-", "GHSA-")) for s in r["source_ids"])]
    assert kept, "no retained CVE row left: this test checks nothing"
    for r in kept:
        want = codes(r["description"], r["attack_vector"], f"{r['title']} {r.get('affected') or ''}",
                     r.get("cvss_vector"))
        assert (r["owasp_llm"], r["owasp_asi"]) == want[:2], r["id"]


def test_every_published_malware_advisory_has_the_supply_chain_codes(rows):
    tagged = [r for r in rows if "malicious-package" in (r.get("tags") or [])]
    assert len(tagged) >= 70
    assert [r["id"] for r in tagged if "LLM04" not in r["owasp_llm"] or "AML.T0010" not in r["mitre_atlas"]] == []


def test_supply_chain_codes_are_rare_on_machine_coded_cve_rows(rows):
    """Independent of the rule's own regex: a plain word test over the published text. The word
    test covers single-record rows only: a merged row publishes one member's text, and the
    supply-chain wording can be in another member's."""
    words = re.compile(r"suppl|malicious|compromis|poison|typo-?squat|confusion|trojan|backdoor|malware", re.I)
    n = checked = 0
    for r in rows:
        lm = (r.get("label_method") or {}).get("owasp_llm") or []
        for code, method in zip(r.get("owasp_llm") or [], lm):
            if code == "LLM04" and method == "rule" and r["source_ids"][0].startswith(("CVE-", "GHSA-")):
                n += 1
                if len(r["source_ids"]) > 1:
                    continue
                checked += 1
                assert words.search(f"{r['title']} {r['description']}"), r["id"]
    assert 0 < checked <= n < 200
