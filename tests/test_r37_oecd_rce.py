"""Audit R37 / ruling D214: `rce` must not match inside ordinary words."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

import ingest_oecd_aim as oecd
import merge_and_dedupe as m
import relabel_oecd_rce as relabel

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / "docs" / "audits" / "R37-oecd-rce-relabel-2026-12-23.json"


def row(title="Police use face app", articles=(), **kw):
    base = {
        "source_id": "OECD-AIM-2026-01-02-abcd", "title": title, "date": "2026-01-02", "year": 2026,
        "attack_vector": "rce", "affected": "", "severity": "High", "description": "old",
        "owasp_llm": ["LLM10"], "owasp_asi": ["ASI05"],
        "references": [{"title": title, "url": "https://oecd.ai/en/incidents/2026-01-02-abcd"}]
        + [{"title": a, "url": f"https://x.test/{i}"} for i, a in enumerate(articles)],
    }
    return {**base, **kw}


@pytest.mark.parametrize("word", ["source", "force", "enforcement", "commerce", "resources"])
def test_rce_inside_a_word_sets_no_label(word):
    assert oecd.map_taxonomy(f"a story about {word} and ai") == ([], [], "other")
    assert oecd.severity_for(f"a story about {word} and ai") == "Medium"


@pytest.mark.parametrize("text", ["an rce flaw", "remote code execution in x", "rce: patch now", "runs arbitrary code"])
def test_real_code_execution_still_labels(text):
    assert oecd.map_taxonomy(text) == (["LLM10"], ["ASI05"], "rce")
    assert oecd.severity_for(text) == "High"


def labels(r):
    return r["attack_vector"], r["severity"], r["owasp_llm"], r["owasp_asi"]


def test_unsupported_row_loses_every_rce_label():
    out = relabel.relabel_row(row(), "Officials named their sources.")
    assert labels(out) == ("other", "Medium", [], [])
    assert "Classified attack vector" not in out["description"]


@pytest.mark.parametrize("kw, summary, expected", [
    ({"title": "Remote code execution in agent"}, "", ("rce", "High", ["LLM10"], ["ASI05"])),
    ({}, "The flaw allowed remote code execution.", ("rce", "High", ["LLM10"], ["ASI05"])),
    ({"articles": ["Gang uses AI ransomware"]}, "", ("rce", "High", [], ["ASI05"])),
    ({"title": "Chatbot linked to suicide"}, "", ("unsafe-advice", "Medium", ["LLM10"], [])),
    ({}, "He was wrongly arrested.", ("other", "High", [], [])),
    ({"severity": "Critical"}, "", ("other", "Critical", [], [])),
    ({"owasp_llm": ["LLM04", "LLM10"], "owasp_asi": ["ASI04", "ASI05"]}, "", ("supply-chain", "Medium", ["LLM04"], ["ASI04"])),
    ({"owasp_llm": ["LLM02", "LLM10"], "owasp_asi": ["ASI03", "ASI05"], "attack_vector": "data-exfiltration"}, "",
     ("data-exfiltration", "High", ["LLM02"], ["ASI03"])),
    # gate-r37 defects: neither of these is evidence
    ({"articles": ["20% dos servidores do governo"]}, "Os alunos dos Santos.", ("other", "Medium", [], [])),
    ({"title": "Army deploys suicide drones"}, "", ("other", "Medium", [], [])),
])
def test_labels_follow_the_evidence(kw, summary, expected):
    assert labels(relabel.relabel_row(row(**kw), summary)) == expected


def test_medium_with_both_codes_proves_the_remote_code_execution_rule():
    out = relabel.relabel_row(row(severity="Medium"), "")
    assert labels(out) == ("rce", "Medium", ["LLM10"], ["ASI05"])


def test_row_the_substring_never_touched_is_unchanged():
    ransomware_only = row(owasp_llm=[], owasp_asi=["ASI05", "ASI10"])
    assert relabel.relabel_row(ransomware_only, "") is ransomware_only


def test_summary_is_evidence_only_and_never_written():
    summary = "A distinctive OECD sentence about a remote code execution flaw."
    assert "distinctive" not in json.dumps(relabel.relabel_row(row(), summary))


def test_record_matches_the_pinned_hashes():
    doc = json.loads(RECORD.read_text(encoding="utf-8"))
    pins = m.APPROVED_HELD_LABEL_CHANGES[0]
    assert (doc["base_sha256"], doc["result_sha256"]) == (pins["base_sha256"], pins["result_sha256"])


def _pin(monkeypatch, a: bytes, b: bytes, name="oecd_aim_full_incidents.json"):
    monkeypatch.setattr(m, "APPROVED_HELD_LABEL_CHANGES", ({
        **m.APPROVED_HELD_LABEL_CHANGES[0],
        "file": name, "base_sha256": hashlib.sha256(a).hexdigest(), "result_sha256": hashlib.sha256(b).hexdigest()},))


def test_guard_accepts_only_the_pinned_label_change(monkeypatch):
    before, after = (json.dumps([r]).encode() for r in (row(), relabel.relabel_row(row(), "")))
    name = "oecd_aim_full_incidents.json"
    assert not m._is_approved_label_change(name, before, after)  # not the pinned bytes
    _pin(monkeypatch, before, after)
    assert m._is_approved_label_change(name, before, after)
    assert not m._is_approved_label_change("airi_navigator_incidents.json", before, after)
    assert not m._is_approved_label_change(name, after, before)
    assert not m._is_approved_label_change(name, before, after + b" ")


@pytest.mark.parametrize("change", [{"title": "New title"}, {"source_id": "OECD-AIM-x"}, {"date": "2020-01-01"}])
def test_guard_refuses_a_pinned_change_that_is_not_label_only(monkeypatch, change):
    before, after = json.dumps([row()]).encode(), json.dumps([{**row(), **change}]).encode()
    _pin(monkeypatch, before, after)
    assert not m._is_approved_label_change("oecd_aim_full_incidents.json", before, after)
