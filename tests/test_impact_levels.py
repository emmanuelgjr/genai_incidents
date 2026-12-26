"""U12 (D219): `impact_evidence`, `cia.potential` and validate.check_impact_levels.

The rejection tests mutate published entries, so they show the rule firing on real rows.
"""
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
import impact_levels as il
import merge_and_dedupe as m
import validate as v

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schema" / "incident.schema.json").read_text(encoding="utf-8"))
V3 = "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:{}/I:{}/A:{}"
V4 = "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:{}/VI:{}/VA:{}/SC:{}/SI:{}/SA:{}"
C, I, A = il.PROPERTIES


@pytest.fixture(scope="module")
def corpus():
    return json.loads((ROOT / "data" / "incidents.json").read_text(encoding="utf-8"))["incidents"]


def _errors(row):
    return list(jsonschema.Draft202012Validator(SCHEMA).iter_errors(row))


def _check(row):
    return v.check_impact_levels({"incidents": [row]})


def _pick(corpus, test):
    return copy.deepcopy(next(e for e in corpus if test(e)))


# --- the CVSS vector -----------------------------------------------------
@pytest.mark.parametrize("vector, want", [
    (V3.format("H", "L", "N"), [C, I]),
    (V3.format("N", "N", "H"), [A]),
    (V3.format("N", "N", "N"), []),
    (V3.format("L", "N", "N").replace("3.1", "3.0"), [C]),
    (V3.format("N", "H", "N") + "/E:P/RL:O/RC:C", [I]),
    (V3.format("N", "N", "N") + "/MC:H", []),               # environmental metrics are ignored
    (V4.format("H", "N", "N", "N", "N", "N"), [C]),
    (V4.format("N", "N", "N", "N", "L", "H"), [I, A]),      # subsequent system only
    (V4.format("L", "N", "N", "H", "N", "L"), [C, A]),
    (V4.format(*"NNNNNN"), []),
])
def test_potential_reads_the_base_impact(vector, want):
    assert il.potential(vector) == want


@pytest.mark.parametrize("vector", [
    "", "CVSS:3.1", "AV:N/AC:L/Au:N/C:P/I:P/A:P",
    V3.format("H", "H", "H").replace("3.1", "2.0"),
    V3.format("H", "H", "H").replace("3.1", "4.0"),
    V3.format("H", "H", "H") + "/C:N",                      # repeated
    V3.format("H", "H", "H") + "/",
    V3.format("H", "H", "X"), V3.format("H", "H", ""),
    V3.format("H", "H", "H").replace("/A:H", ""),
    V3.format("H", "H", "H").replace("AV:N", "AV:Q"),
    V4.format(*"HHHNNN").replace("/SA:N", ""),
])
def test_a_vector_that_cannot_be_parsed_raises_and_stops_the_build(vector):
    with pytest.raises(ValueError, match="cannot parse CVSS vector"):
        il.potential(vector)
    if vector:
        with pytest.raises(SystemExit, match="INC-1: cannot parse CVSS vector"):
            il.attach([{"id": "INC-1", "cvss_vector": vector}])


# --- the levels ----------------------------------------------------------
OBSERVED = {"observed": [{"property": I, "source": "https://example.org"}]}


@pytest.mark.parametrize("row, want", [
    ({}, ["not-assessed"]),
    ({"cia": OBSERVED}, ["sourced"]),
    ({"compliance": [{}]}, ["sourced"]),
    ({"losses": [{}]}, ["sourced"]),
    ({"harm_severity": [{}]}, ["rated"]),
    ({"cvss_vector": V3.format(*"NNN")}, ["technical"]),
    ({"cvss_vector": V3.format(*"HNN"), "harm_severity": [{}], "losses": [{}]}, ["sourced", "rated", "technical"]),
    ({"cia": {"potential": [C]}}, ["not-assessed"]),        # potential never counts as sourced
])
def test_levels_are_listed_strongest_first(row, want):
    il.attach([row])
    assert row["impact_evidence"] == want


def test_schema_and_code_hold_the_same_levels():
    assert SCHEMA["properties"]["impact_evidence"]["items"]["enum"] == list(il.LEVELS)


def test_attach_drops_leftovers_and_keeps_observed():
    shared = {**OBSERVED, "potential": [C, A]}
    row = {"cia": shared, "impact_evidence": ["technical"]}
    bare = {"cia": {"potential": [C]}}
    il.attach([row, bare])
    assert row == {"cia": OBSERVED, "impact_evidence": ["sourced"]}
    assert bare == {"impact_evidence": ["not-assessed"]}
    assert shared["potential"] == [C, A]  # the override's own object is not changed


def test_attaching_twice_gives_the_same_bytes():
    """A retained row arrives with the last build's copy. Its key order must not change on a rebuild."""
    rows = [{"id": "INC-1", "cvss_vector": V3.format(*"HNN"), "source_status": "retained"}, {"id": "INC-2"}]
    il.attach(rows)
    first = json.dumps(rows)
    il.attach(rows)
    assert json.dumps(rows) == first


def test_only_the_presence_of_ratings_counts_never_their_values(corpus):
    """D219 with D210: `impact_evidence` may say that ratings exist, not what they say."""
    row = _pick(corpus, REAL["rated"])
    assert _check(row) == []
    for value in (None, 0, 5):
        for record in row["harm_severity"]:
            record["highest_severity_score"] = value
            record["ratings"] = dict.fromkeys(record["ratings"], value)
        assert il.levels(row) == ["rated"] and _check(row) == []
    del row["harm_severity"]
    assert il.levels(row) == ["not-assessed"] and _check(row)


def test_neither_value_moves_updated(corpus):
    row = _pick(corpus, lambda e: e.get("cvss_vector") and e["cia"]["potential"])
    bare = {k: x for k, x in row.items() if k not in ("cia", "impact_evidence")}
    assert m._content_snapshot(row) == m._content_snapshot(bare)


def test_the_full_build_sets_both_and_no_other_field_depends_on_them(tmp_path, monkeypatch):
    from tests.test_merge_and_dedupe import _oecd_entry, _setup_tmp_repo
    data, ingest = _setup_tmp_repo(tmp_path, monkeypatch)
    rows = [{**_oecd_entry(f"SRC-{n}", f"Incident number {n}"), "tags": [],
             "references": [{"url": f"https://example.org/{n}"}]} for n in "AB"]
    rows[0]["cvss_vector"] = V3.format(*"HNN")

    def built():
        m.main()
        return {e["source_ids"][0]: e for e in
                json.loads((data / "incidents.json").read_text(encoding="utf-8"))["incidents"]}
    (ingest / "src.json").write_text(json.dumps(rows), encoding="utf-8")
    first = built()
    assert (first["SRC-A"]["cia"], first["SRC-A"]["impact_evidence"]) == ({"potential": [C]}, ["technical"])
    assert first["SRC-B"]["impact_evidence"] == ["not-assessed"] and "cia" not in first["SRC-B"]
    # A is dropped by its source: the retained copy is recomputed, not trusted
    (ingest / "src.json").write_text(json.dumps(rows[1:]), encoding="utf-8")
    doc = json.loads((data / "incidents.json").read_text(encoding="utf-8"))
    for e in doc["incidents"]:
        e.update(impact_evidence=["sourced"], cia={"potential": [A]})
    (data / "incidents.json").write_text(json.dumps(doc), encoding="utf-8")
    kept = built()["SRC-A"]
    assert kept["source_status"] == "retained"
    assert (kept["cia"], kept["impact_evidence"]) == ({"potential": [C]}, ["technical"])
    # without the step, every other field is the same
    (ingest / "src.json").write_text(json.dumps(rows), encoding="utf-8")
    with_step = built()
    monkeypatch.setattr(il, "attach", lambda rows: {})
    without = built()
    for e in (*with_step.values(), *without.values()):
        e.pop("cia", None)
        e.pop("impact_evidence", None)
    assert with_step == without


# --- published entries ---------------------------------------------------
def test_every_published_entry_has_a_level_and_all_agree_by_a_second_route(corpus):
    for e in corpus:
        lv, text = e["impact_evidence"], e.get("cvss_vector") or ""
        assert lv and (lv == ["not-assessed"]) == ("not-assessed" in lv), e["id"]
        assert ("technical" in lv) == bool(text) == ("potential" in (e.get("cia") or {})), e["id"]
        assert ("rated" in lv) == ("harm_severity" in e), e["id"]
        if text:  # by substring, not by the parser under test
            hit = [n for n, k in ((C, "C"), (I, "I"), (A, "A"))
                   if any(f"/{p}{k}:{x}" in text for p in ("", "V", "S") for x in "LH")]
            assert e["cia"]["potential"] == hit, e["id"]


REAL = {
    "v3 with an effect": lambda e: (e.get("cvss_vector") or "").startswith("CVSS:3") and e["cia"]["potential"] == [C],
    "v4 subsequent system only": lambda e: "/VC:N/VI:N/VA:N/" in (e.get("cvss_vector") or "") and e["cia"]["potential"],
    "vector says none": lambda e: e.get("cvss_vector") and e["cia"]["potential"] == [],
    "sourced": lambda e: "sourced" in e["impact_evidence"],
    "rated": lambda e: e["impact_evidence"] == ["rated"],
    "not assessed": lambda e: e["impact_evidence"] == ["not-assessed"],
    "retracted": lambda e: e.get("status") == "retracted",
    "retained": lambda e: e["source_status"] == "retained",
}


@pytest.mark.parametrize("kind", REAL)
def test_a_missing_or_wrong_level_fails_on_a_real_entry(corpus, kind):
    row = _pick(corpus, REAL[kind])
    assert _errors(row) == [] and _check(row) == []
    right = row["impact_evidence"]
    for wrong in (None, [], [*right, "rated"], ["sourced"] if right != ["sourced"] else ["technical"]):
        row["impact_evidence"] = wrong
        assert any("impact_evidence is" in p for p in _check(row)), wrong
    del row["impact_evidence"]
    assert any("impact_evidence is None" in p for p in _check(row))


@pytest.mark.parametrize("kind", ["v3 with an effect", "v4 subsequent system only", "vector says none"])
def test_a_potential_that_contradicts_the_vector_fails_on_a_real_entry(corpus, kind):
    row = _pick(corpus, REAL[kind])
    right = row["cia"]["potential"]
    for wrong in ([], [C], [A], [C, I, A], [A, I, C]):
        if wrong != right:
            row["cia"]["potential"] = wrong
            assert _errors(row) == [] and any("cia.potential is" in p for p in _check(row)), wrong
    del row["cia"]
    assert any("cia.potential is None" in p for p in _check(row))


def test_a_leftover_after_the_vector_is_removed_fails_on_a_real_entry(corpus):
    row = _pick(corpus, REAL["v3 with an effect"])
    del row["cvss_vector"]
    problems = _check(row)
    assert any("cia.potential is" in p for p in problems) and any("impact_evidence is" in p for p in problems)


def test_a_changed_or_unreadable_vector_fails_on_a_real_entry(corpus):
    row = _pick(corpus, REAL["v3 with an effect"])
    row["cvss_vector"] = V3.format(*"NNH")
    assert any("cia.potential is" in p for p in _check(row))
    row["cvss_vector"] = "CVSS:3.1/AV:N"
    assert any("cannot parse CVSS vector" in p for p in _check(row))


@pytest.mark.parametrize("bad", [[], ["not-assessed", "rated"], ["rated", "rated"], ["typical"], "rated"])
def test_schema_rejects_a_bad_level_list(corpus, bad):
    row = _pick(corpus, REAL["rated"])
    assert _errors(row) == []
    row["impact_evidence"] = bad
    assert _errors(row)


def test_validate_main_runs_the_check(monkeypatch):
    class Reached(Exception):
        pass

    def probe(data):
        raise Reached

    class NoSchemaCheck:
        def __init__(self, schema): pass
        def iter_errors(self, _): return iter(())

    monkeypatch.setattr(v.jsonschema, "Draft202012Validator", NoSchemaCheck)
    monkeypatch.setattr(v, "check_impact_levels", probe)
    with pytest.raises(Reached):
        v.main()


# --- exports and documentation -------------------------------------------
def test_hugging_face_keeps_none_apart_from_no_vector(tmp_path, corpus):
    import pyarrow.parquet as pq
    rows = [_pick(corpus, REAL[k]) for k in ("v3 with an effect", "vector says none", "not assessed", "sourced")]
    rows, feats = hf.uniform_rows(rows)
    assert feats["impact_evidence"] == ["string"]
    hf.write_parquet(rows, feats, tmp_path / "x.parquet")
    some, none, absent, sourced = pq.read_table(tmp_path / "x.parquet").to_pylist()
    assert some["cia"]["potential"] == [C] and some["cia"]["observed"] is None
    assert none["cia"]["potential"] == [] and none["impact_evidence"] == ["technical"]
    assert absent["cia"] is None and absent["impact_evidence"] == ["not-assessed"]
    assert sourced["impact_evidence"][0] == "sourced"


def test_slim_stix_and_misp_do_not_carry_the_values(tmp_path, monkeypatch, corpus):
    full = _pick(corpus, REAL["v3 with an effect"])
    bare = {k: x for k, x in full.items() if k not in ("cia", "impact_evidence")}
    slim = check_slim_projection.load_slim_entry()
    assert slim(full) == slim(bare)
    assert export_stix.build_bundle([full]) == export_stix.build_bundle([bare])
    trees = []
    for name, row in (("full", full), ("bare", bare)):
        monkeypatch.setattr(export_misp, "OUT", tmp_path / name)
        export_misp.build([row])
        trees.append({p.name: p.read_bytes() for p in (tmp_path / name).iterdir()})
    assert trees[0] and trees[0] == trees[1]


def test_readers_are_told_that_potential_is_not_what_happened():
    evidence = SCHEMA["properties"]["impact_evidence"]["description"]
    pot = SCHEMA["properties"]["cia"]["properties"]["potential"]["description"]
    doc = " ".join((ROOT / "docs" / "DATA_DICTIONARY.md").read_text(encoding="utf-8").split())
    card = " ".join(hf.CARD.split())
    assert "ONLY `sourced` MAY BE DESCRIBED AS WHAT HAPPENED" in evidence
    assert "does NOT mean there was no impact" in evidence
    assert "not evidence that anything was affected" in pot and "AN EMPTY LIST MEANS THE VECTOR SAYS NONE" in pot
    assert "**Only `sourced` may be described as what happened**" in doc
    assert "An empty list means the vector says none" in doc and "waived late fee" in doc
    assert "**Only `sourced` may be described as what happened.**" in card
    assert "**It does not say that anything happened.**" in card and "An empty list means the vector says none" in card
    for level in il.LEVELS:
        assert f"| `{level}` |" in doc and f"`{level}`" in card
