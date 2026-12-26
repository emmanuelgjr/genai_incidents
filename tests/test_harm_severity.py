"""U6 (D210): the `harm_severity` schema field and validate.check_harm_severity.

One valid row, then one mutation per constraint. Each mutation test first requires the
unmutated row to pass, so a rejection can only come from the mutation.
"""
from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

import validate as v

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schema" / "incident.schema.json").read_text(encoding="utf-8"))
RECORD = SCHEMA["properties"]["harm_severity"]["items"]
CATEGORIES = (
    "physical_harm", "psychological_harm", "infrastructure_damage", "property_damage",
    "financial_loss", "environmental_damage", "toxic_or_malicious_content",
    "differential_treatment", "human_and_civil_rights", "democratic_norms",
    "epistemic_harm", "privacy", "child_sexual_exploitation_and_abuse",
)


def _record(aiid_id=1, /, **kw):
    r = {
        "aiid_id": aiid_id, "upstream_set": "incidents-arcola", "retrieved": "2026-12-24",
        "model": "gemini-3.5-flash", "prompt_version": "aiid.v2.1",
        "classified_at": "2026-09-27T02:22:08.351Z", "confidence": "High",
        "highest_severity_score": 2,
        "ratings": {**dict.fromkeys(CATEGORIES), "toxic_or_malicious_content": 2, "privacy": 1},
    }
    r.update(kw)
    return r


def _row(*records):
    return {
        "id": "INC-99999", "title": "Test entry title", "date": "2026", "year": 2026,
        "category": "real-world", "description": "d" * 30, "severity": "Medium",
        "source_ids": ["AIID-1", "AIID-23"], "aiid_id": 1,
        "references": [{"url": "https://example.org"}],
        "harm_severity": list(records),
    }


def _errors(row):
    return list(jsonschema.Draft202012Validator(SCHEMA).iter_errors(row))


def _check(row):
    return v.check_harm_severity({"incidents": [row]})


# --- valid ---------------------------------------------------------------
def test_two_records_on_one_row_are_valid():
    older = _record(23, upstream_set="incidents", model="anthropic/claude-sonnet-4", prompt_version=None)
    row = _row(_record(1), older)
    assert _errors(row) == [] and _check(row) == []


def test_the_field_is_optional():
    row = _row()
    del row["harm_severity"]
    assert _errors(row) == [] and _check(row) == []


def test_zero_and_not_rated_are_both_valid_and_distinct():
    zero = _record(1)
    zero["ratings"]["physical_harm"] = 0
    unrated = _record(1)
    assert unrated["ratings"]["physical_harm"] is None
    assert _errors(_row(zero)) == [] and _errors(_row(unrated)) == []
    assert zero["ratings"] != unrated["ratings"]


def test_all_zero_is_a_rating_but_all_null_is_not():
    rec = _record(1, highest_severity_score=0, ratings=dict.fromkeys(CATEGORIES, 0))
    assert _errors(_row(rec)) == []
    rec["ratings"] = dict.fromkeys(CATEGORIES)
    assert _errors(_row(rec))


@pytest.mark.parametrize("category", CATEGORIES)
@pytest.mark.parametrize("value, ok", [(0, True), (1, True), (5, True), (None, True),
                                       (-1, False), (6, False), (2.5, False), ("3", False), (True, False)])
def test_rating_range_in_every_category(category, value, ok):
    rec = _record(1)
    rec["ratings"]["privacy"] = 1
    rec["ratings"]["toxic_or_malicious_content"] = 2
    rec["ratings"][category] = value
    assert (_errors(_row(rec)) == []) is ok


# --- the schema rejects --------------------------------------------------
def test_schema_lists_exactly_the_thirteen_categories():
    ratings = RECORD["properties"]["ratings"]
    assert len(CATEGORIES) == 13
    assert tuple(ratings["properties"]) == CATEGORIES == tuple(ratings["required"])


@pytest.mark.parametrize("category", CATEGORIES)
def test_a_missing_category_is_rejected(category):
    rec = _record(1)
    rec["ratings"].update(privacy=1, toxic_or_malicious_content=2)
    assert _errors(_row(rec)) == []
    del rec["ratings"][category]
    assert _errors(_row(rec))


@pytest.mark.parametrize("key", sorted(_record()))
def test_every_record_key_is_required(key):
    rec = _record(1)
    assert _errors(_row(rec)) == []
    del rec[key]
    assert _errors(_row(rec))


@pytest.mark.parametrize("key", sorted(set(_record()) - {"prompt_version"}))
def test_only_prompt_version_may_be_null(key):
    assert _errors(_row(_record(1, prompt_version=None))) == []
    assert _errors(_row(_record(1, **{key: None})))


@pytest.mark.parametrize("change", [
    # unknown keys, including the two kinds of upstream data the ruling leaves out
    {"summary": "text"},
    {"physicalHarmSeverityIndirect": 2},
    # out of range or wrong type
    {"highest_severity_score": 6}, {"highest_severity_score": -1}, {"highest_severity_score": "2"},
    {"aiid_id": 0}, {"aiid_id": "AIID-1"},
    {"upstream_set": "arcola"},
    {"retrieved": "2026-12"}, {"retrieved": "24/12/2026"},
    {"classified_at": "2026-09-27"},
    {"model": ""}, {"prompt_version": ""},
    # prose does not fit in the provenance strings
    {"model": "The model judged the harm severe."},
    {"prompt_version": "a prompt about harm"},
    {"confidence": "High, because the report names a victim"},
])
def test_schema_rejects_each_bad_record(change):
    assert _errors(_row(_record(1))) == []
    assert _errors(_row(_record(1, **change)))


@pytest.mark.parametrize("extra", ["physical_harm_indirect", "physical_harm_caused", "overall"])
def test_unknown_rating_key_is_rejected(extra):
    rec = _record(1)
    rec["ratings"][extra] = 1
    assert _errors(_row(rec))


def test_an_empty_array_or_a_bare_record_is_rejected():
    assert _errors(_row())
    row = _row(_record(1))
    row["harm_severity"] = row["harm_severity"][0]
    assert _errors(row)


# --- the validator rejects what a schema cannot express ------------------
def test_validator_rejects_an_id_that_is_not_on_the_row():
    row = _row(_record(7))
    assert _errors(row) == []
    assert any("AIID-7, which is not in source_ids" in p for p in _check(row))


@pytest.mark.parametrize("ids", [(1, 1), (23, 1)])
def test_validator_rejects_repeated_or_unordered_ids(ids):
    row = _row(*(_record(i) for i in ids))
    assert _errors(row) == []
    assert any("not strictly ascending" in p for p in _check(row))


def test_validate_main_runs_the_check(monkeypatch):
    """The rule is wired into validate.py, not only defined there."""
    class Reached(Exception):
        pass

    def probe(data):
        raise Reached(len(data["incidents"]))

    class NoSchemaCheck:  # validating the whole corpus is not what this test is about
        def __init__(self, schema): pass
        def iter_errors(self, _): return iter(())

    monkeypatch.setattr(v.jsonschema, "Draft202012Validator", NoSchemaCheck)
    monkeypatch.setattr(v, "check_harm_severity", probe)
    with pytest.raises(Reached):
        v.main()


# --- what readers are told -----------------------------------------------
def test_description_states_the_limits():
    text = SCHEMA["properties"]["harm_severity"]["description"]
    for claim in ("MODEL-GENERATED UPSTREAM", "has not reviewed", "NOT COMPARABLE with `severity`",
                  "NEVER AN INPUT to `severity`"):
        assert claim in text


def test_dictionary_documents_every_key():
    doc = (ROOT / "docs" / "DATA_DICTIONARY.md").read_text(encoding="utf-8")
    section = doc.split("## MIT harm-severity ratings (`harm_severity`)")[1].split("\n## ")[0]
    for key in (*RECORD["properties"], *CATEGORIES, *RECORD["properties"]["upstream_set"]["enum"]):
        assert f"`{key}`" in section, key
