"""FU-CODE W1-F: ingest scripts must fail closed when a committed JSON they use as a guard exists
but is unreadable. Each test plants a corrupt file (the input that makes the check fail)."""

from __future__ import annotations

import json

import pytest

import ingest_aiaaic_sheet as aiaaic
import ingest_aiid_snapshot as aiid
import ingest_oecd_aim as aim


def test_aiid_corrupt_corpus_fails_closed(tmp_path, monkeypatch):
    (tmp_path / "incidents.json").write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(aiid, "DATA", tmp_path)
    with pytest.raises(SystemExit, match="invariant 3"):
        aiid.load_existing_aiid_ids()


def test_aiid_non_utf8_corpus_fails_closed(tmp_path, monkeypatch):
    (tmp_path / "incidents.json").write_bytes(bytes([0xFF, 0xFE, 0x00, 0x80]))
    monkeypatch.setattr(aiid, "DATA", tmp_path)
    with pytest.raises(SystemExit):
        aiid.load_existing_aiid_ids()


def test_aiid_missing_corpus_is_empty_first_build(tmp_path, monkeypatch):
    monkeypatch.setattr(aiid, "DATA", tmp_path)
    assert aiid.load_existing_aiid_ids() == set()


def test_aiid_valid_corpus_still_reads_ids(tmp_path, monkeypatch):
    (tmp_path / "incidents.json").write_text(
        json.dumps({"incidents": [{"aiid_id": 6}, {"source_ids": ["AIID-12-OECD"]}]}), encoding="utf-8")
    monkeypatch.setattr(aiid, "DATA", tmp_path)
    assert aiid.load_existing_aiid_ids() == {6, 12}


def test_aiaaic_committed_count(tmp_path):
    p = tmp_path / "o.json"
    assert aiaaic.committed_count(p) == 0
    p.write_text(json.dumps([1, 2, 3]), encoding="utf-8")
    assert aiaaic.committed_count(p) == 3
    p.write_text("[1, 2,", encoding="utf-8")
    with pytest.raises(SystemExit, match="yield floor"):
        aiaaic.committed_count(p)


def test_aim_load_accumulated(tmp_path):
    p = tmp_path / "o.json"
    assert aim.load_accumulated(p) == []
    p.write_text(json.dumps([{"a": 1}]), encoding="utf-8")
    assert aim.load_accumulated(p) == [{"a": 1}]
    p.write_text("garbage", encoding="utf-8")
    with pytest.raises(SystemExit):
        aim.load_accumulated(p)
    p.write_text(json.dumps({"not": "a list"}), encoding="utf-8")
    with pytest.raises(SystemExit):
        aim.load_accumulated(p)


def test_restore_hint_is_a_repo_relative_path_that_git_can_resolve(tmp_path, monkeypatch, capsys):
    """The hint was the bare basename; from the repo root `git checkout -- <name>` matches nothing."""
    for mod, call in ((aiaaic, aiaaic.committed_count), (aim, aim.load_accumulated)):
        monkeypatch.setattr(mod, "ROOT", tmp_path)
        p = tmp_path / "ingest" / "x_incidents.json"
        p.parent.mkdir(exist_ok=True)
        p.write_text("garbage", encoding="utf-8")
        with pytest.raises(SystemExit) as ei:
            call(p)
        assert "git checkout -- ingest/x_incidents.json" in str(ei.value)
