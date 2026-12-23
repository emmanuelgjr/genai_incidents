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


@pytest.mark.parametrize("text", ["an rce flaw", "remote code execution in x", "rce: patch now"])
def test_real_code_execution_still_labels(text):
    assert oecd.map_taxonomy(text) == (["LLM10"], ["ASI05"], "rce")
    assert oecd.severity_for(text) == "High"


def test_unsupported_row_loses_every_rce_label():
    out = relabel.relabel_row(row())
    assert (out["attack_vector"], out["severity"], out["owasp_llm"], out["owasp_asi"]) == ("other", "Medium", [], [])
    assert "Classified attack vector" not in out["description"]


@pytest.mark.parametrize("kw, expected", [
    ({"title": "Remote code execution in agent"}, ("rce", "High", ["LLM10"], ["ASI05"])),
    ({"articles": ["Gang uses AI ransomware"]}, ("rce", "High", [], ["ASI05"])),
    ({"title": "Chatbot linked to suicide"}, ("unsafe-advice", "Medium", ["LLM10"], [])),
    ({"title": "Data stolen by app"}, ("other", "High", [], [])),
    ({"severity": "Critical"}, ("other", "Critical", [], [])),
    ({"owasp_llm": ["LLM04", "LLM10"], "owasp_asi": ["ASI04", "ASI05"]}, ("supply-chain", "Medium", ["LLM04"], ["ASI04"])),
    ({"attack_vector": "deepfake", "owasp_llm": ["LLM10", "LLM07"]}, ("deepfake", "Medium", ["LLM07"], [])),
])
def test_labels_with_their_own_evidence_survive(kw, expected):
    out = relabel.relabel_row(row(**kw))
    assert (out["attack_vector"], out["severity"], out["owasp_llm"], out["owasp_asi"]) == expected


def test_row_the_substring_never_touched_is_unchanged():
    ransomware_only = row(owasp_llm=[], owasp_asi=["ASI05", "ASI10"])
    assert relabel.relabel_row(ransomware_only) is ransomware_only


def test_committed_file_is_relabelled_and_stable():
    rows = json.loads(relabel.TARGET.read_text(encoding="utf-8"))
    assert [r["source_id"] for r in rows if relabel.relabel_row(r) != r] == []
    doc = json.loads(RECORD.read_text(encoding="utf-8"))
    pins = m.APPROVED_HELD_LABEL_CHANGE
    assert (doc["base_sha256"], doc["result_sha256"]) == (pins["base_sha256"], pins["result_sha256"])
    assert hashlib.sha256(relabel.TARGET.read_bytes()).hexdigest() == pins["result_sha256"]


def _pin(monkeypatch, a: bytes, b: bytes, name="oecd_aim_full_incidents.json"):
    monkeypatch.setattr(m, "APPROVED_HELD_LABEL_CHANGE", {
        "file": name, "base_sha256": hashlib.sha256(a).hexdigest(), "result_sha256": hashlib.sha256(b).hexdigest()})


def test_guard_accepts_only_the_pinned_label_change(monkeypatch):
    before, after = (json.dumps([r]).encode() for r in (row(), relabel.relabel_row(row())))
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
