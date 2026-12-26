"""D215: the `cia`, `compliance` and `losses` schema fields and validate.check_impact_fields.

One valid row, then one mutation per constraint. Each mutation test first requires the
unmutated row to pass, so a rejection can only come from the mutation.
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
import merge_and_dedupe as m
import validate as v
from impact_fields import LOSS_TYPES

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schema" / "incident.schema.json").read_text(encoding="utf-8"))
PROPS, DEFS = SCHEMA["properties"], SCHEMA["$defs"]
FIELDS = ("cia", "compliance", "losses")
A, B = "https://example.org/ruling", "https://example.org/news"


def _row():
    return {
        "id": "INC-99999", "title": "Test entry title", "date": "2026", "year": 2026,
        "category": "real-world", "description": "d" * 30, "severity": "Medium",
        "tier": "landmark", "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N",
        "references": [{"url": A}, {"url": B}],
        "cia": {
            "observed": [{"property": "integrity", "source": A}, {"property": "availability", "source": B}],
            "potential": ["confidentiality"],
        },
        "compliance": [{"regime": "GDPR", "status": "investigation", "source": A},
                       {"regime": "GDPR", "status": "penalty", "source": B}],
        "losses": [
            {"type": "Third-party liability", "status": "reported", "cost_stated": True, "source": A,
             "summary": "A tribunal ordered the operator to pay the customer."},
            {"type": "Reputational harm", "status": "alleged", "cost_stated": False, "source": B,
             "summary": "The customer says trust in the service fell."},
        ],
    }


def _errors(row):
    return list(jsonschema.Draft202012Validator(SCHEMA).iter_errors(row))


def _check(row):
    return v.check_impact_fields({"incidents": [row]})


def _set(row, path, value):
    *parents, last = path
    for p in parents:
        row = row[p]
    row[last] = value


# --- valid ---------------------------------------------------------------
def test_a_full_row_is_valid():
    assert _errors(_row()) == [] and _check(_row()) == []


@pytest.mark.parametrize("field", FIELDS)
def test_each_field_is_optional(field):
    row = _row()
    del row[field]
    assert _errors(row) == [] and _check(row) == []


def test_observed_and_potential_can_each_stand_alone():
    for key in ("observed", "potential"):
        row = _row()
        del row["cia"][key]
        assert _errors(row) == [] and _check(row) == []


# --- the loss types ------------------------------------------------------
def test_the_twelve_loss_types_are_the_approved_names():
    assert tuple(LOSS_TYPES) == (
        "Privacy liability", "Regulatory fines and penalties", "Breach response costs",
        "Business interruption", "Supplier business interruption", "Data and model restoration",
        "Intellectual property loss", "Third-party liability", "Content and media liability",
        "Contractual penalties", "Fraud and extortion", "Reputational harm")


def test_schema_and_code_hold_the_same_loss_types():
    assert DEFS["loss_type"]["enum"] == list(LOSS_TYPES)
    covers = DEFS["loss_type"]["description"].split("What each covers. ")[1]
    assert covers == " ".join(f"{name}: {text}." for name, text in LOSS_TYPES.items())
    assert PROPS["losses"]["items"]["properties"]["type"] == {"$ref": "#/$defs/loss_type"}


@pytest.mark.parametrize("name", LOSS_TYPES)
def test_every_loss_type_is_accepted(name):
    row = _row()
    row["losses"] = [{**row["losses"][0], "type": name}]
    assert _errors(row) == [] and _check(row) == []


# --- the schema rejects --------------------------------------------------
@pytest.mark.parametrize("path, value", [
    # a bare list does not say whether it is observed or potential
    (("cia",), ["integrity"]),
    (("cia",), {}),
    (("cia", "properties"), ["integrity"]),
    (("cia", "observed"), []),
    (("cia", "observed"), ["integrity"]),
    (("cia", "observed", 0, "property"), "safety"),
    (("cia", "observed", 0, "basis"), "potential"),
    (("cia", "potential"), []),
    (("cia", "potential"), ["C"]),
    (("cia", "potential"), ["integrity", "integrity"]),
    (("cia", "potential"), [{"property": "integrity", "source": A}]),
    (("compliance",), []),
    (("compliance",), ["GDPR"]),
    (("compliance", 0, "status"), "fined"),
    (("compliance", 0, "regime"), ""),
    (("compliance", 0, "regime"), " GDPR"),
    (("compliance", 0, "regime"), "GDPR\nHIPAA"),
    (("compliance", 0, "regime"), "x" * 101),
    (("compliance", 0, "note"), "text"),
    (("losses",), []),
    (("losses", 0, "type"), "third-party liability"),
    (("losses", 0, "type"), "Ransom"),
    (("losses", 0, "status"), "potential"),
    *((("losses", 0, "cost_stated"), x) for x in (None, "true", "no", 0, 1, 650)),
    (("losses", 0, "summary"), "Paid."),
    (("losses", 0, "summary"), "First line of text.\n"),
    (("losses", 0, "summary"), "First line.\nSecond line."),
    (("losses", 0, "summary"), "x" * 241),
    (("losses", 0, "amount"), 650),
    (("losses", 0, "source"), "example.org/ruling"),
    (("losses", 0, "source"), "mailto:press@example.org"),
])
def test_schema_rejects_each_bad_value(path, value):
    row = _row()
    assert _errors(row) == []
    _set(row, path, value)
    assert _errors(row)


@pytest.mark.parametrize("path, key", [
    *((("cia", "observed", 0), k) for k in ("property", "source")),
    *((("compliance", 0), k) for k in ("regime", "status", "source")),
    *((("losses", 0), k) for k in ("type", "status", "cost_stated", "summary", "source")),
])
def test_every_record_key_is_required(path, key):
    row = _row()
    record = row
    for p in path:
        record = record[p]
    assert _errors(row) == []
    del record[key]
    assert _errors(row)


def test_potential_needs_a_cvss_vector_and_observed_does_not():
    row = _row()
    assert _errors(row) == []
    del row["cvss_vector"]
    assert any("'cvss_vector' is a required property" in e.message for e in _errors(row))
    del row["cia"]["potential"]
    assert _errors(row) == []


# --- the validator rejects what a schema cannot express ------------------
@pytest.mark.parametrize("path, value, message", [
    (("cia", "observed", 1, "property"), "integrity", "cia.observed repeats integrity"),
    (("compliance", 1, "status"), "investigation", "compliance repeats GDPR / investigation"),
    (("losses", 1, "type"), "Third-party liability", "losses repeats Third-party liability"),
])
def test_validator_rejects_a_repeat(path, value, message):
    row = _row()
    assert _check(row) == []
    _set(row, path, value)
    assert _errors(row) == []  # the schema cannot see it
    assert _check(row) == [f"INC-99999: {message}"]


def test_a_regime_repeat_is_found_despite_case_and_spacing():
    row = _row()
    row["compliance"] = [{"regime": r, "status": "cited", "source": A} for r in ("EU AI Act", "eu  ai act")]
    assert _errors(row) == [] and len(_check(row)) == 1


@pytest.mark.parametrize("path", [("cia", "observed", 0), ("compliance", 0), ("losses", 0)])
@pytest.mark.parametrize("url", ["https://example.org/other", A + "/", A.replace("https", "http")])
def test_validator_rejects_a_source_that_is_not_a_reference(path, url):
    row = _row()
    assert _check(row) == []
    _set(row, (*path, "source"), url)
    assert _errors(row) == []
    problems = _check(row)
    assert len(problems) == 1 and "is not the url of one of the entry's references" in problems[0]


def test_validator_rejects_a_source_whose_reference_was_removed():
    row = _row()
    row["references"] = [{"url": A}]
    assert _errors(row) == []
    assert len(_check(row)) == 3  # one record per field cites B


@pytest.mark.parametrize("bad", [None, "text", 1, {"observed": "x"}, ["x"], [{"source": {}}], [{"type": []}]])
def test_malformed_values_are_left_to_the_schema_without_a_crash(bad):
    row = {**_row(), **dict.fromkeys(FIELDS, bad)}
    assert _errors(row)
    _check(row)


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
    monkeypatch.setattr(v, "check_impact_fields", probe)
    with pytest.raises(Reached):
        v.main()


# --- the build and the exports -------------------------------------------
def _updated_after(change):
    """`updated` once a row that was last built as `_row()` is rebuilt with `change` applied."""
    before = {**_row(), "source_ids": ["S-1"]}
    after = copy.deepcopy(before)
    change(after)
    m._apply_history(after, {"S-1": ("2026-01-01", "2026-02-02", m._content_snapshot(before))})
    return after["updated"]


@pytest.mark.parametrize("change", [
    lambda r: r["cia"]["observed"].pop(),
    lambda r: r["compliance"].pop(),
    lambda r: r["losses"].pop(),
    lambda r: r["losses"][0].update(cost_stated=False),
])
def test_a_change_in_what_a_source_reports_moves_updated(change):
    assert _updated_after(lambda r: None) == "2026-02-02"
    assert _updated_after(change) == str(m.utc_today())


def test_potential_alone_does_not_move_updated():
    assert _updated_after(lambda r: r["cia"].pop("potential")) == "2026-02-02"


def test_a_curation_override_puts_the_fields_on_a_row_unchanged():
    full = _row()
    row = {k: x for k, x in _row().items() if k not in FIELDS} | {"source_ids": ["S-1"]}
    assert m.apply_curation_overrides([row], {"S-1": {f: full[f] for f in FIELDS}}) == 1
    assert {f: row[f] for f in FIELDS} == {f: full[f] for f in FIELDS}


def test_hugging_face_keeps_the_fields_with_observed_and_potential_apart(tmp_path):
    import pyarrow.parquet as pq
    observed_only, potential_only, neither = _row(), _row(), _row()
    del observed_only["cia"]["potential"]
    del potential_only["cia"]["observed"]
    for f in FIELDS:
        del neither[f]
    rows, feats = hf.uniform_rows([neither, observed_only, potential_only])
    assert feats["cia"] == {"observed": [{"property": "string", "source": "string"}], "potential": ["string"]}
    assert "- name: losses" in hf.features_yaml(feats, len(rows))
    hf.write_parquet(rows, feats, tmp_path / "x.parquet")
    back = pq.read_table(tmp_path / "x.parquet").to_pylist()
    assert [back[0][f] for f in FIELDS] == [None, None, None]
    assert back[1]["cia"] == {"observed": observed_only["cia"]["observed"], "potential": None}
    assert back[2]["cia"] == {"observed": None, "potential": ["confidentiality"]}
    assert back[1]["compliance"] == observed_only["compliance"]
    assert back[1]["losses"] == observed_only["losses"]


def test_slim_stix_and_misp_do_not_change_when_a_row_has_the_fields(tmp_path, monkeypatch):
    """They do not carry the fields (as with harm_severity), and a row that has them exports cleanly."""
    full = _row()
    bare = {k: x for k, x in full.items() if k not in FIELDS}
    slim = check_slim_projection.load_slim_entry()
    assert slim(full) == slim(bare)
    assert export_stix.build_bundle([full]) == export_stix.build_bundle([bare])
    trees = []
    for name, row in (("full", full), ("bare", bare)):
        monkeypatch.setattr(export_misp, "OUT", tmp_path / name)
        export_misp.build([row])
        trees.append({p.name: p.read_bytes() for p in (tmp_path / name).iterdir()})
    assert trees[0] and trees[0] == trees[1]


# --- what readers are told -----------------------------------------------
def test_descriptions_state_the_limits():
    for f in FIELDS:
        assert "not recorded, NOT that" in PROPS[f]["description"], f
    assert "NOT that this project measured a financial loss" in PROPS["losses"]["description"]
    cost = PROPS["losses"]["items"]["properties"]["cost_stated"]["description"]
    assert "does not mean there was none" in cost and "DO NOT read a record with false as a proven" in cost
    cia = PROPS["cia"]["properties"]
    assert cia["observed"]["description"].startswith("OBSERVED:")
    assert cia["potential"]["description"].startswith("POTENTIAL, NOT OBSERVED:")


def test_dictionary_documents_every_key_and_value():
    doc = (ROOT / "docs" / "DATA_DICTIONARY.md").read_text(encoding="utf-8")
    section = doc.split("## Reported impact (`cia`, `compliance`, `losses`)")[1].split("\n## ")[0]
    assert "it is not recorded. It does not mean there was no impact" in " ".join(section.split())
    assert "Do not read a record with `false` as a proven financial loss" in section
    names = [*FIELDS, *PROPS["cia"]["properties"], *DEFS["cia_property"]["enum"]]
    for f in ("compliance", "losses"):
        keys = PROPS[f]["items"]["properties"]
        names += [*keys, *keys["status"]["enum"]]
    for name in names:
        assert f"`{name}`" in section, name
    table = section.split("| Loss type | What it covers |\n|---|---|\n")[1].split("\n\n")[0]
    assert table.splitlines() == [f"| {name} | {text} |" for name, text in LOSS_TYPES.items()]
