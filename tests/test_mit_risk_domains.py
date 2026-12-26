"""U13 (D222): the `mit_risk_domains` field, its build step and validate.check_mit_risk_domains."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import jsonschema
import pytest

import check_slim_projection
import export_huggingface as hf
import export_misp
import export_stix
import merge_and_dedupe as m
import mit_risk_domains as mit
import validate as v
from ingest_aiid_snapshot import build_entry

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schema" / "incident.schema.json").read_text(encoding="utf-8"))
FIELD = SCHEMA["properties"]["mit_risk_domains"]
D = mit.DOMAINS
LABELS = {1: D[0], 2: D[3], 10: D[6]}


def _row(*ids, **kw):
    row = {
        "id": "INC-99999", "title": "Test entry title", "date": "2026", "year": 2026,
        "category": "real-world", "description": "d" * 30, "severity": "Medium", "tier": "landmark",
        "source_ids": [f"AIID-{i}" for i in ids], "references": [{"url": "https://example.org"}],
        "source_status": "active", **kw,
    }
    mit.attach([row], LABELS)
    return row


def _errors(row):
    return list(jsonschema.Draft202012Validator(SCHEMA).iter_errors(row))


def _check(row):
    return v.check_mit_risk_domains({"incidents": [row]}, LABELS)


def _snapshot(tmp_path, *rows):
    p = tmp_path / "aiid_full.json"
    p.write_text(json.dumps([{"source_id": s, "tags": ["aiid", *t]} for s, t in rows]), encoding="utf-8")
    return p


# --- the closed list -----------------------------------------------------
def test_schema_and_code_hold_the_same_seven_domains():
    assert FIELD["items"]["properties"]["domain"]["enum"] == list(D)
    assert [d[:3] for d in D] == [f"{n}. " for n in range(1, 8)]


@pytest.mark.parametrize("domain", D)
def test_each_name_leads_to_the_tag_the_ingest_writes(domain):
    row = {"incident_id": "1", "title": "Chatbot jailbreak leaks data", "date": "2026-01-01", "description": ""}
    entry, _, _ = build_entry(row, {1: {"Incident ID": "1", "Risk Domain": domain}}, {}, {1})
    assert mit.TAG_PREFIX + mit.slug(domain) in entry["tags"]


# --- reading AIID's labels -----------------------------------------------
def test_load_reads_the_label_and_skips_an_unlabelled_incident(tmp_path):
    p = _snapshot(tmp_path, ("AIID-1", ["mit-risk-domain:3-misinformation"]), ("AIID-2", []))
    assert mit.load(p) == {1: "3. Misinformation"}
    assert mit.load(tmp_path / "absent.json") == {}


@pytest.mark.parametrize("rows", [
    [("AIID-1", ["mit-risk-domain:8-something-new"])],
    [("AIID-1", ["mit-risk-domain:3-misinformation", "mit-risk-domain:2-privacy-security"])],
    [("AIID-1", ["mit-risk-domain:3-misinformation"])] * 2,
    [("OECD-AIM-1", ["mit-risk-domain:3-misinformation"])],
])
def test_load_refuses_a_label_it_cannot_place(tmp_path, rows):
    with pytest.raises(ValueError, match="expected one known MIT risk domain tag"):
        mit.load(_snapshot(tmp_path, *rows))


# --- the build step ------------------------------------------------------
def test_attach_gives_one_ascending_record_per_labelled_id():
    assert _row(10, 2)["mit_risk_domains"] == [{"aiid_id": 2, "domain": D[3]}, {"aiid_id": 10, "domain": D[6]}]
    assert _row(1, 5)["mit_risk_domains"] == [{"aiid_id": 1, "domain": D[0]}]


def test_attach_never_guesses_and_clears_an_old_copy():
    stale = _row(5, mit_risk_domains=[{"aiid_id": 5, "domain": D[0]}], tags=["mit-risk-domain:3-misinformation"])
    assert "mit_risk_domains" not in stale


def test_a_retained_row_keeps_its_published_labels():
    old = [{"aiid_id": 7, "domain": D[1]}]
    row = _row(7, source_status="retained", mit_risk_domains=old)
    assert row["mit_risk_domains"] == old and _check(row) == []
    row["mit_risk_domains"] = [{"aiid_id": 8, "domain": D[1]}]
    assert _check(row)


def test_the_field_does_not_move_updated_and_is_not_read_by_the_corpus_rule():
    with_it = _row(1)
    without = {k: x for k, x in with_it.items() if k != "mit_risk_domains"}
    assert "mit_risk_domains" in with_it
    assert m._content_snapshot(with_it) == m._content_snapshot(without)
    assert m._classify_corpus_with_method(with_it, {}) == m._classify_corpus_with_method(without, {})


def test_the_full_build_attaches_the_field_after_everything_else(tmp_path, monkeypatch):
    from tests.test_merge_and_dedupe import _oecd_entry, _setup_tmp_repo
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    rows = [{**_oecd_entry(f"AIID-{i}", f"Incident number {i}"), "aiid_id": i, "tags": ["aiid", *t],
             "references": [{"url": f"https://incidentdatabase.ai/cite/{i}/"}]}
            for i, t in ((1, ["mit-risk-domain:3-misinformation"]), (2, []))]
    (ingest / "aiid_full.json").write_text(json.dumps(rows), encoding="utf-8")

    def built():
        return {e["aiid_id"]: e for e in
                json.loads((data / "incidents.json").read_text(encoding="utf-8"))["incidents"]}
    m.main()
    first = built()
    assert first[1]["mit_risk_domains"] == [{"aiid_id": 1, "domain": "3. Misinformation"}]
    assert "mit_risk_domains" not in first[2]
    monkeypatch.setattr(mit, "attach", lambda rows, labels: 0)
    m.main()
    second = built()
    first[1].pop("mit_risk_domains")
    second[1].pop("mit_risk_domains", None)
    assert first == second  # no other field depends on it


# --- the schema and the validator reject ---------------------------------
@pytest.mark.parametrize("value", [
    [], ["3. Misinformation"], [{"aiid_id": 1}], [{"domain": D[0]}], [{"aiid_id": 1, "domain": "Misinformation"}],
    [{"aiid_id": 1, "domain": "mit-risk-domain:3-misinformation"}], [{"aiid_id": "AIID-1", "domain": D[0]}],
    [{"aiid_id": 1, "domain": D[0], "checked": True}],
])
def test_schema_rejects_each_bad_value(value):
    row = _row(1)
    assert _errors(row) == []
    row["mit_risk_domains"] = value
    assert _errors(row)


@pytest.mark.parametrize("change", [
    lambda r: r.pop("mit_risk_domains"),                                             # all missing
    lambda r: r["mit_risk_domains"].pop(),                                           # one missing
    lambda r: r["mit_risk_domains"].append({"aiid_id": 11, "domain": D[1]}),         # extra
    lambda r: r["mit_risk_domains"].append(dict(r["mit_risk_domains"][1])),          # repeated
    lambda r: r["mit_risk_domains"][0].update(domain=D[1]),                          # wrong
    lambda r: r["mit_risk_domains"].reverse(),                                       # out of order
    # the two labels swapped between incidents: the set of domains on the row is unchanged
    lambda r: r.update(mit_risk_domains=[{"aiid_id": 1, "domain": D[3]}, {"aiid_id": 2, "domain": D[0]}]),
])
def test_validator_rejects_a_missing_extra_or_wrong_domain(change):
    row = _row(1, 2)
    assert _check(row) == []
    change(row)
    assert _errors(row) == []  # the schema cannot see it
    assert len(_check(row)) == 1


def test_validator_rejects_a_label_on_a_row_without_one():
    row = _row(5)
    assert _check(row) == []
    row["mit_risk_domains"] = [{"aiid_id": 5, "domain": D[0]}]
    assert _errors(row) == [] and _check(row)


def test_validate_main_runs_the_check(monkeypatch):
    class Reached(Exception):
        pass

    def probe(data, labels):
        raise Reached(len(labels))

    class NoSchemaCheck:
        def __init__(self, schema): pass
        def iter_errors(self, _): return iter(())

    monkeypatch.setattr(v.jsonschema, "Draft202012Validator", NoSchemaCheck)
    monkeypatch.setattr(v, "check_mit_risk_domains", probe)
    with pytest.raises(Reached) as ex:
        v.main()
    assert ex.value.args[0] > 0  # it is given the committed labels, not an empty map


# --- the committed corpus, by a second route -----------------------------
def test_on_every_published_row_the_field_and_the_tags_agree():
    rows = json.loads((ROOT / "data" / "incidents.json").read_text(encoding="utf-8"))["incidents"]
    n = 0
    for e in rows:
        tags = {t for t in e.get("tags") or [] if t.startswith(mit.TAG_PREFIX)}
        assert {mit.TAG_PREFIX + mit.slug(r["domain"]) for r in e.get("mit_risk_domains") or []} == tags, e["id"]
        n += bool(tags)
    assert n > 0


# --- exports and documentation -------------------------------------------
def test_hugging_face_keeps_the_field(tmp_path):
    import pyarrow.parquet as pq
    rows, feats = hf.uniform_rows([_row(5), _row(1, 2)])
    assert feats["mit_risk_domains"] == [{"aiid_id": "int64", "domain": "string"}]
    hf.write_parquet(rows, feats, tmp_path / "x.parquet")
    back = pq.read_table(tmp_path / "x.parquet").to_pylist()
    assert [r["mit_risk_domains"] for r in back] == [None, _row(1, 2)["mit_risk_domains"]]


def test_slim_stix_and_misp_do_not_carry_the_field(tmp_path, monkeypatch):
    full = _row(1)
    bare = copy.deepcopy(full)
    del bare["mit_risk_domains"]
    slim = check_slim_projection.load_slim_entry()
    assert slim(full) == slim(bare)
    assert export_stix.build_bundle([full]) == export_stix.build_bundle([bare])
    trees = []
    for name, row in (("full", full), ("bare", bare)):
        monkeypatch.setattr(export_misp, "OUT", tmp_path / name)
        export_misp.build([row])
        trees.append({p.name: p.read_bytes() for p in (tmp_path / name).iterdir()})
    assert trees[0] and trees[0] == trees[1]


def test_readers_are_told_the_limits():
    for claim in ("ASSIGNED BY A MODEL UPSTREAM", "this project has not checked it", "never guessed",
                  "Absence means no label was given", "NEVER AN INPUT to"):
        assert claim in FIELD["description"]
    doc = (ROOT / "docs" / "DATA_DICTIONARY.md").read_text(encoding="utf-8")
    section = " ".join(doc.split("## MIT risk domains (`mit_risk_domains`)")[1].split("\n## ")[0].split())
    assert "This project has not checked them" in section and "absence means no label was given" in section
    for name in (*D, "aiid_id", "domain"):
        assert f"`{name}`" in section
    assert "nobody here has checked it" in " ".join(hf.CARD.split())
