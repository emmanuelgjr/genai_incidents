"""D182: the Hugging Face bundle must load through `datasets.load_dataset`.

v2.14.0 shipped a JSONL whose sparse key `disclosure_date` first appears at
byte 38.6 MB; the loader fixed its schema from the first block and raised.
No test called the loader. These do.

The load tests need the `datasets` package. CI installs it and sets
REQUIRE_DATASETS=1, which turns a missing package into a FAILURE rather than
a skip (a skipped check cannot fail). Locally they skip when it is absent.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

import export_huggingface as hf

DATA = Path(__file__).resolve().parents[1] / "data"


def _datasets():
    if os.environ.get("REQUIRE_DATASETS") == "1":
        import datasets  # noqa: F401  (ImportError = failure, by design)
        return datasets
    return pytest.importorskip("datasets")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("hf")
    n, jsonl = hf.build(out)
    return out, n, jsonl


def _rows(jsonl):
    return [json.loads(l) for l in jsonl.read_text(encoding="utf-8").split("\n") if l]


def test_every_row_has_the_same_key_set(built):
    _, n, jsonl = built
    rows = _rows(jsonl)
    assert len(rows) == n
    keys = set().union(*(r.keys() for r in rows))
    ragged = [r["id"] for r in rows if set(r.keys()) != keys]
    assert not ragged, f"{len(ragged)} rows lack some keys, e.g. {ragged[:3]}"
    # the key that broke v2.14.0, and the generic guarantee it stands for
    assert "disclosure_date" in keys


def test_nested_struct_keys_are_uniform_too(built):
    _, _, jsonl = built
    for field in ("content_license", "source_freshness", "status_reason"):
        shapes = {tuple(r[field].keys()) for r in _rows(jsonl) if r.get(field)}
        assert len(shapes) <= 1, f"{field} has differing key sets: {shapes}"


def test_non_null_values_equal_the_source_rows(built):
    """Null-filling adds keys; it must not change a single existing value."""
    _, _, jsonl = built
    src = {e["id"]: e for e in json.loads(
        (DATA / "incidents.json").read_text(encoding="utf-8"))["incidents"]}

    def strip(v):
        if isinstance(v, dict):
            return {k: strip(x) for k, x in v.items() if x is not None}
        if isinstance(v, list):
            return [strip(x) for x in v]
        return v
    for r in _rows(jsonl):
        assert strip(r) == strip(src[r["id"]]), r["id"]


def test_load_dataset_on_the_built_folder_like_the_hub(built, tmp_path):
    ds_mod = _datasets()
    out, n, _ = built
    ds = ds_mod.load_dataset(str(out), split="train", cache_dir=str(tmp_path))
    assert len(ds) == n == json.loads(
        (DATA / "stats.json").read_text(encoding="utf-8"))["incident_count"]
    keys = set().union(*(r.keys() for r in _rows(out / "incidents.jsonl")))
    assert set(ds.column_names) == keys
    want = sum(1 for r in _rows(out / "incidents.jsonl") if r["disclosure_date"] is not None)
    assert want > 0
    assert n - ds["disclosure_date"].count(None) == want


def test_the_load_test_fires_on_the_v2_14_0_shape(built, tmp_path):
    """Control: the pre-fix verbatim dump (sparse keys, no declared schema)
    must fail to load, else the test above could pass vacuously."""
    ds_mod = _datasets()
    old = tmp_path / "old"
    old.mkdir()
    rows = json.loads((DATA / "incidents.json").read_text(encoding="utf-8"))["incidents"]
    from entry_status import stands
    with (old / "incidents.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for e in rows:
            if stands(e):
                fh.write(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n")
    (old / "README.md").write_text(
        "---\nconfigs:\n  - config_name: default\n    data_files: incidents.jsonl\n---\n",
        encoding="utf-8")
    with pytest.raises(Exception):
        ds_mod.load_dataset(str(old), split="train", cache_dir=str(tmp_path / "c"))


def test_documented_raw_jsonl_recipe_runs_verbatim(built, tmp_path, monkeypatch):
    """Executes the card's own "Loading the raw JSONL file" snippet, unedited,
    in the built folder, and checks the row count."""
    _datasets()
    import re
    out, n, _ = built
    card = (out / "README.md").read_text(encoding="utf-8")
    sec = card.split("### Loading the raw JSONL file", 1)[1].split("### ", 1)[0]
    code = re.search("```python" + chr(10) + "(.*?)```", sec, re.S).group(1)
    assert "features=features" in code
    monkeypatch.chdir(out)
    monkeypatch.setenv("HF_DATASETS_CACHE", str(tmp_path / "cache"))
    ns: dict = {}
    exec(compile(code, "card-snippet", "exec"), ns)
    assert len(ns["ds"]) == n
    assert n == json.loads((DATA / "stats.json").read_text(encoding="utf-8"))["incident_count"]
