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


def test_a_second_fetch_does_not_start(tmp_path):
    lock = tmp_path / "x" / "c.lock"
    with mit.only_one(lock):
        with pytest.raises(SystemExit, match="already running"):
            with mit.only_one(lock):
                pass
    with mit.only_one(lock):  # released afterwards
        pass


def test_the_fetch_takes_the_lock(monkeypatch, tmp_path):
    monkeypatch.setattr(mit, "CAPTURE", tmp_path / "captures.jsonl")
    monkeypatch.setattr(mit, "wanted_ids", lambda rows: [])
    monkeypatch.setattr(mit, "run", lambda *a: pytest.fail("fetched beside another copy"))
    monkeypatch.setattr(sys, "argv", ["x", "--fetch"])
    with mit.only_one(tmp_path / "captures.lock"), pytest.raises(SystemExit, match="already running"):
        mit.main()


def test_wanted_ids_reads_every_aiid_id_once():
    rows = [{"source_ids": ["AIID-5", "CVE-1"]}, {"source_ids": ["AIID-5", "AIID-2", "AIID-7-OECD"]}, {}]
    assert mit.wanted_ids(rows) == [2, 5]


# --- the committed file, and putting ratings on entries -----------------------------------------
import harm_severity as hs  # noqa: E402

FAKE_MAP = {f"c{n}SeverityDirect": c for n, c in enumerate(mit.CATEGORIES)}


def built(*ids, **over):
    caps = {i: {"fields": mit.capture(payload(i, **over), i), "upstream_set": "incidents-arcola",
                "retrieved": "2026-12-24"} for i in ids}
    return mit.build(caps, FAKE_MAP)


def test_built_records_pass_the_schema(tmp_path):
    import jsonschema
    schema = json.loads((ROOT / "schema/incident.schema.json").read_text(encoding="utf-8"))
    item = {**schema["properties"]["harm_severity"], "$defs": schema["$defs"]}
    path = tmp_path / "s.json"
    path.write_text(json.dumps(built(1, 2, promptVersion=None, c4SeverityDirect=None)), encoding="utf-8")
    recs = hs.load(path)
    jsonschema.Draft202012Validator(item).validate([recs[1], recs[2]])
    assert recs[1]["ratings"]["physical_harm"] == 0          # a 0 stays a 0
    assert recs[1]["ratings"]["financial_loss"] is None      # not rated stays not rated


def test_build_refuses_an_unknown_or_missing_category():
    caps = {1: {"fields": mit.capture(payload(1), 1) | {"newSeverityDirect": 1}, "upstream_set": "incidents-arcola",
                "retrieved": "2026-12-24"}}
    with pytest.raises(ValueError, match="newSeverityDirect"):
        mit.build(caps, FAKE_MAP)
    with pytest.raises(ValueError, match="13 categories"):
        mit.build({}, dict(list(FAKE_MAP.items())[:12]))


def test_attach_follows_the_rows_own_aiid_ids():
    recs = {int(k): r for k, r in built(1, 23).get("records").items()}
    rows = [{"source_ids": ["AIID-23", "AIID-1", "CVE-X"], "severity": "Low"},      # two incidents merged into one row
            {"source_ids": ["AIID-9"], "harm_severity": [recs[1]], "severity": "High"},   # an old copy on the wrong row
            {"source_ids": ["AIID-1-OECD"]}, {}]
    assert hs.attach(rows, recs) == 1
    assert [r["aiid_id"] for r in rows[0]["harm_severity"]] == [1, 23]
    assert rows[0]["severity"] == "Low"
    assert rows[1:] == [{"source_ids": ["AIID-9"], "severity": "High"}, {"source_ids": ["AIID-1-OECD"]}, {}]
    rows[0]["harm_severity"][0]["ratings"]["privacy"] = 1
    assert recs[1]["ratings"]["privacy"] == 5                # rows do not share a record


def test_load_refuses_a_record_filed_under_the_wrong_incident(tmp_path):
    data = built(1)
    data["records"]["2"] = data["records"].pop("1")
    (tmp_path / "s.json").write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="record 2"):
        hs.load(tmp_path / "s.json")
    assert hs.load(tmp_path / "absent.json") == {}


def test_no_other_script_reads_the_ratings():
    """D210: the ratings never feed another field. The merge may only attach them, as its last step."""
    users = {p.name for p in (ROOT / "scripts").glob("*.py") if "harm_severity" in p.read_text(encoding="utf-8")}
    users.discard("export_huggingface.py")  # names the field in the dataset card's text; exports whole rows
    # D219: reads only whether ratings are present, never their values (tests/test_impact_levels.py proves it)
    users.remove("impact_levels.py")
    assert users == {"harm_severity.py", "ingest_mit_harm_severity.py", "input_guard.py", "merge_and_dedupe.py",
                     "validate.py"}
    merge = [ln.strip() for ln in (ROOT / "scripts/merge_and_dedupe.py").read_text(encoding="utf-8").splitlines()
             if "harm_severity" in ln and not ln.strip().startswith("#")]
    assert merge == [
        "import harm_severity  # noqa: E402",
        'INGEST_SIDE_FILES = frozenset({"cisa_kev.json", "cve_rejections.json", "mit_harm_severity.json"})',
        "n_harm = harm_severity.attach(deduped, harm_severity.load(INGEST / harm_severity.SNAPSHOT.name))"]
