"""Plan U6: the MIT ratings fetch keeps no upstream text, checks the layout first and can resume."""
import json
import sys
import urllib.error
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import ingest_mit_harm_severity as mit  # noqa: E402

TEXT = "A narrative sentence that must never be stored."


def payload(aiid, **over):
    rec = {"incidentId": aiid, "summary": TEXT, "highestSeverityScore": 3, "model": "m-1", "promptVersion": "v1",
           "classifiedAt": "2026-09-27T02:22:08.351Z", "confidence": "High"}
    for n in range(13):
        rec |= {f"c{n}SeverityDirect": n % 6, f"c{n}SeverityIndirect": 4, f"c{n}HarmCaused": TEXT}
    return {"data": [rec | over]}


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(mit.time, "sleep", lambda s: None)


def fetcher(answers, seen=None):
    def fetch(url, min_interval):
        aiid = int(url.rsplit("=", 1)[1])
        if seen is not None:
            seen.append(aiid)
        a = answers(aiid)
        if isinstance(a, Exception):
            raise a
        return json.dumps(a).encode(), None
    return fetch


def http(code):
    return urllib.error.HTTPError("u", code, "x", None, None)


def test_only_ratings_and_provenance_are_kept(tmp_path):
    p = tmp_path / "c.jsonl"
    done = mit.run([1, 2, 3], fetcher(payload), p)
    assert set(done) == {1, 2, 3}
    assert set(done[1]["fields"]) == {f"c{n}SeverityDirect" for n in range(13)} | set(mit.META)
    assert TEXT not in p.read_text(encoding="utf-8")


@pytest.mark.parametrize("bad", [
    lambda i: payload(i, incidentId=i + 1),              # a different incident's record
    lambda i: payload(i, c0SeverityDirect="3"),          # not a number
    lambda i: payload(i, c0SeverityDirect=2.5),
    lambda i: payload(i, c0SeverityDirect=True),
    lambda i: payload(i, confidence="x" * 101),          # text where a label should be
    lambda i: {"data": payload(i)["data"] * 2},          # two records
    lambda i: {"data": []},
])
def test_unexpected_layout_stops_before_the_full_run(tmp_path, capsys, bad):
    seen = []
    with pytest.raises(SystemExit):
        mit.run([1, 2, 3, 4], fetcher(bad, seen), tmp_path / "c.jsonl")
    assert seen == [1]
    assert TEXT not in capsys.readouterr().out


def test_missing_metadata_is_a_layout_error():
    p = payload(1)
    del p["data"][0]["model"]
    with pytest.raises(mit.Layout, match="model"):
        mit.capture(p, 1)


@pytest.mark.parametrize("code", [401, 403, 429])
def test_stops_at_once_when_the_host_refuses(tmp_path, code):
    seen = []
    with pytest.raises(SystemExit, match=str(code)):
        mit.run([1, 2, 3], fetcher(lambda i: payload(i) if i == 1 else http(code), seen), tmp_path / "c.jsonl")
    assert seen == [1, 2]
    assert set(mit.load_captures(tmp_path / "c.jsonl")) == {1}


def test_resumes_and_retries_only_failures(tmp_path):
    p = tmp_path / "c.jsonl"
    ids = [1, 2, 3, 4, 5]
    mit.run(ids, fetcher(lambda i: http(500) if i == 4 else (http(404) if i == 5 else payload(i))), p)
    with p.open("a", encoding="utf-8") as fh:
        fh.write('{"aiid_id": 9, "fie')  # an interrupted write
    assert set(mit.load_captures(p)) == {1, 2, 3, 5}
    p.write_text(p.read_text(encoding="utf-8").rsplit("\n", 1)[0] + "\n", encoding="utf-8")
    seen = []
    done = mit.run(ids, fetcher(payload, seen), p)
    assert seen == [4]
    assert done[5]["fields"] is None


def test_stops_after_repeated_failures(tmp_path):
    seen = []
    with pytest.raises(SystemExit):
        mit.run(list(range(1, 50)), fetcher(lambda i: payload(i) if i <= 3 else {"data": []}, seen), tmp_path / "c.jsonl")
    assert seen == list(range(1, 3 + mit.MAX_BAD_IN_A_ROW + 1))


def test_wanted_ids_reads_every_aiid_id_once():
    rows = [{"source_ids": ["AIID-5", "CVE-1"]}, {"source_ids": ["AIID-5", "AIID-2", "AIID-7-OECD"]}, {}]
    assert mit.wanted_ids(rows) == [2, 5]
