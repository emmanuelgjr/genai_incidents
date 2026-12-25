"""Plan U9: AIRI's severity score runs 1 to 5, and a placeholder never beats a stated severity."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

import ingest_airi_navigator as airi
import label_provenance as lp
import merge_and_dedupe as m
import rescale_airi_severity as rescale

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / "docs" / "audits" / "U9-airi-severity-2026-12-25.json"
AFTER = {1: "Low", 2: "Medium", 3: "High", 4: "Critical", 5: "Critical"}


def upstream(score):
    return {"id": "826", "title": "826. A chatbot incident", "description": "A description that is long enough.",
            "date": "2024-02-28", "severity_highest": score}


@pytest.mark.parametrize("score, label", AFTER.items())
def test_every_level_of_the_scale_is_mapped(score, label):
    row = airi.normalize_row(upstream(str(score)))
    assert (row["severity"], row["airi_severity"]) == (label, score)


@pytest.mark.parametrize("score", ["0", "6", "", "High"])
def test_an_unknown_score_stops_the_ingest_instead_of_becoming_medium(score):
    with pytest.raises(ValueError, match="unknown AIRI severity"):
        airi.normalize_row(upstream(score))


def test_the_committed_file_follows_the_scale():
    rows = json.loads(rescale.TARGET.read_text(encoding="utf-8"))
    assert {r["airi_severity"] for r in rows} == set(AFTER)
    assert [r["source_id"] for r in rows if r["severity"] != AFTER[r["airi_severity"]]] == []


def page(score):
    return '{\\"id\\":\\"826\\",\\"title\\":\\"x\\",\\"severity\\":{\\"direct\\":{\\"physical\\":3},\\"highest\\":%d}}' % score


def test_the_score_is_read_from_the_page():
    assert rescale.page_scores(page(4)) == {"AIID-826": 4}


def test_rescale_changes_only_the_label_and_the_score():
    row = {"source_id": "AIID-826", "title": "t", "severity": "Medium"}
    assert rescale.rescale_row(row, {"AIID-826": 4}) == {**row, "severity": "Critical", "airi_severity": 4}


@pytest.mark.parametrize("row, scores", [
    ({"severity": "High"}, {"AIID-826": 4}),                           # the old table made 4 Medium, not High
    ({"severity": "Medium"}, {}),                                      # not on the page
    ({"severity": "Critical", "airi_severity": 4}, {"AIID-826": 4}),   # already done
])
def test_rescale_stops_when_the_evidence_does_not_fit(row, scores):
    with pytest.raises(SystemExit):
        rescale.rescale_row({"source_id": "AIID-826", **row}, scores)


def test_guard_pins_this_change_to_the_severity_fields(monkeypatch):
    doc, pins = json.loads(RECORD.read_text(encoding="utf-8")), m.APPROVED_HELD_LABEL_CHANGES[1]
    assert (doc["base_sha256"], doc["result_sha256"]) == (pins["base_sha256"], pins["result_sha256"])
    row = {"source_id": "AIID-826", "title": "t", "severity": "Medium"}
    done = {**row, "severity": "Critical", "airi_severity": 4}
    for after, ok in ((done, True), ({**done, "title": "new"}, False)):
        a, b = json.dumps([row]).encode(), json.dumps([after]).encode()
        monkeypatch.setattr(m, "APPROVED_HELD_LABEL_CHANGES", (
            {**pins, "base_sha256": hashlib.sha256(a).hexdigest(), "result_sha256": hashlib.sha256(b).hexdigest()},))
        assert m._is_approved_label_change(pins["file"], a, b) is ok


def entry(severity, method, tags=("airi-navigator",)):
    return {"severity": severity, "tags": list(tags), "references": [], "date": "2024", "year": 2024, lp.TRACK: {"severity": method}}


@pytest.mark.parametrize("first, second, expected", [
    (("Medium", "default"), ("Low", "mapping-table"), ("Low", "mapping-table")),
    (("Low", "mapping-table"), ("Medium", "default"), ("Low", "mapping-table")),
    (("Medium", "default"), ("High", "rule"), ("High", "rule")),
    (("Low", "mapping-table"), ("Critical", "rule"), ("Critical", "rule")),   # two stated values: higher wins
    (("Medium", "default"), ("Medium", "mapping-table"), ("Medium", "mapping-table")),
    (("Medium", "default"), ("High", "default"), ("High", "default")),
])
def test_a_placeholder_never_beats_a_stated_severity(first, second, expected):
    target = entry(*first)
    m.merge_into(target, entry(*second))
    assert (target["severity"], target[lp.TRACK]["severity"]) == expected


def test_other_sources_keep_the_old_merge_rule():
    target = entry("Medium", "default", tags=())
    m.merge_into(target, entry("Low", "source-provided", tags=()))
    assert (target["severity"], target[lp.TRACK]["severity"]) == ("Medium", "default")
