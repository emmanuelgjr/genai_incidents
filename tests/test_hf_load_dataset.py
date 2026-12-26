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
        # type-exact: (type, value) so 7 != 7.0 and True != 1
        if isinstance(v, dict):
            return {k: strip(x) for k, x in v.items() if x is not None}
        if isinstance(v, list):
            return [strip(x) for x in v]
        return (type(v).__name__, v)
    for r in _rows(jsonl):
        assert strip(r) == strip(src[r["id"]]), r["id"]


def _norm(v):
    """Loaded value -> JSON-file value. Only date32 values (-> isoformat) are
    normalised; None is handled by the caller (added nulls)."""
    import datetime
    if isinstance(v, datetime.datetime):
        raise AssertionError(f"timestamp where a date was declared: {v!r}")
    if isinstance(v, datetime.date):
        return v.isoformat()
    if isinstance(v, dict):
        return {k: _norm(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_norm(x) for x in v]
    return v


def _same(loaded, filed):
    """Value-by-value, type-exact. A loaded null is equal to a null in the file."""
    if isinstance(filed, dict):
        return (isinstance(loaded, dict) and loaded.keys() == filed.keys()
                and all(_same(loaded[k], filed[k]) for k in filed))
    if isinstance(filed, list):
        return (isinstance(loaded, list) and len(loaded) == len(filed)
                and all(_same(a, b) for a, b in zip(loaded, filed)))
    return type(loaded) is type(filed) and loaded == filed


def assert_loaded_equals_file(ds, jsonl):
    rows = _rows(jsonl)
    assert len(ds) == len(rows)
    bad = []
    for i, (got, want) in enumerate(zip(ds, rows)):
        if not _same(_norm(got), want):
            bad.append(want["id"])
    assert not bad, f"{len(bad)} loaded rows differ from their JSONL line, e.g. {bad[:3]}"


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
    assert_loaded_equals_file(ds, out / "incidents.jsonl")


def test_the_load_test_fires_on_the_v2_14_0_shape(built, tmp_path):
    """Control: the pre-fix verbatim dump (sparse keys, no declared schema)
    must fail to load, else the test above could pass vacuously.

    The failure needs a sparse key that is absent from the loader's first
    block. Rows carrying `disclosure_date` are therefore written last, as they
    fell in v2.14.0, instead of relying on where today's data puts them (the
    D215 rows carry the key and sort first, which made this control pass)."""
    ds_mod = _datasets()
    old = tmp_path / "old"
    old.mkdir()
    rows = json.loads((DATA / "incidents.json").read_text(encoding="utf-8"))["incidents"]
    from entry_status import stands
    rows = sorted(rows, key=lambda e: "disclosure_date" in e)  # stable: order is otherwise kept
    with (old / "incidents.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for e in rows:
            if stands(e):
                fh.write(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n")
    (old / "README.md").write_text(
        "---\nconfigs:\n  - config_name: default\n    data_files: incidents.jsonl\n---\n",
        encoding="utf-8")
    with pytest.raises(Exception):
        ds_mod.load_dataset(str(old), split="train", cache_dir=str(tmp_path / "c"))


def test_documented_direct_file_recipe_runs_verbatim(built, tmp_path, monkeypatch):
    """Executes the card's own "Loading the files directly" snippet, unedited,
    in the built folder, and checks every row against the JSONL."""
    _datasets()
    import re
    out, n, _ = built
    card = (out / "README.md").read_text(encoding="utf-8")
    sec = card.split("### Loading the files directly", 1)[1].split("### ", 1)[0]
    code = re.search("```python" + chr(10) + "(.*?)```", sec, re.S).group(1)
    assert "incidents.parquet" in code
    monkeypatch.chdir(out)
    monkeypatch.setenv("HF_DATASETS_CACHE", str(tmp_path / "cache"))
    ns: dict = {}
    exec(compile(code, "card-snippet", "exec"), ns)
    assert len(ns["ds"]) == n
    assert_loaded_equals_file(ns["ds"], out / "incidents.jsonl")
    assert n == json.loads((DATA / "stats.json").read_text(encoding="utf-8"))["incident_count"]


def test_card_features_equal_the_parquet_schema(built):
    """The card's declared schema and the file's own schema must be one schema."""
    import pyarrow.parquet as pq
    import yaml
    Features = _datasets().Features  # the module's guard: skip locally, FAIL under REQUIRE_DATASETS=1
    out, _, _ = built
    card = (out / "README.md").read_text(encoding="utf-8").split("---")[1]
    declared = Features._from_yaml_list(yaml.safe_load(card)["dataset_info"]["features"])
    assert declared.arrow_schema.equals(pq.read_schema(out / "incidents.parquet"))


def test_the_card_reads_the_parquet_and_the_jsonl_is_not_the_config(built):
    out, _, _ = built
    card = (out / "README.md").read_text(encoding="utf-8")
    assert "data_files: incidents.parquet" in card
    assert "data_files: incidents.jsonl" not in card
    assert (out / "incidents.parquet").exists()


def test_parquet_rows_equal_the_jsonl_rows_without_the_loader(built):
    """Independent of `datasets`: read the Parquet with pyarrow only."""
    import pyarrow.parquet as pq   # a requirement now: a missing import is a failure
    import datetime
    out, n, jsonl = built
    t = pq.read_table(out / "incidents.parquet")
    assert t.num_rows == n
    got = t.to_pylist()
    assert all(isinstance(r["added"], datetime.date) for r in got)
    assert all(isinstance(r["date"], str) for r in got)
    for g, w in zip(got, _rows(jsonl)):
        assert _same(_norm(g), w), w["id"]


def _synthetic_corpus(tmp_path, monkeypatch, rows=12_000, pad=1_500):
    """A corpus whose first ~10 MB read-block holds ONLY full-ISO `date`s and
    whose last row has a partial one (so `date` is declared string). The
    default `datasets` JSON chunk is 10 MB: a chunk that is all full dates is
    inferred as timestamp. This does not depend on where today's data puts its
    boundaries: it is larger than one chunk by construction."""
    src = tmp_path / "data"
    src.mkdir()
    base = {"title": "t", "severity": "low", "quality_tier": "auto", "tier": "feed",
            "corpus": "security", "description": "x" * pad, "year": 2024}
    inc = []
    for i in range(rows):
        d = "2024-%02d-%02d" % (1 + i % 12, 1 + i % 28)
        inc.append({**base, "id": f"INC-{i:05d}", "date": d})
    inc[-1]["date"] = "2024-05"
    (src / "incidents.json").write_text(json.dumps({"incidents": inc}), encoding="utf-8")
    monkeypatch.setattr(hf, "DATA", src)
    out = tmp_path / "hf"
    n, jsonl = hf.build(out)
    assert jsonl.stat().st_size > (11 << 20)   # more than one 10 MiB chunk
    return out, n, jsonl


def test_date_survives_a_chunk_of_only_full_dates(tmp_path, monkeypatch):
    """HF-DATE regression: on the pre-fix export this returns
    '2024-01-01 00:00:00' for the first thousands of rows."""
    ds_mod = _datasets()
    out, n, jsonl = _synthetic_corpus(tmp_path, monkeypatch)
    ds = ds_mod.load_dataset(str(out), split="train", cache_dir=str(tmp_path / "c"))
    assert len(ds) == n
    assert_loaded_equals_file(ds, jsonl)
    assert ds[0]["date"] == "2024-01-01" and ds[n - 1]["date"] == "2024-05"


def test_the_json_loader_really_does_corrupt_dates_on_that_corpus(tmp_path, monkeypatch):
    """Control: loading the same JSONL through the loader the card warns about
    must differ, else the test above could pass without the fix."""
    ds_mod = _datasets()
    out, n, jsonl = _synthetic_corpus(tmp_path, monkeypatch)
    try:
        ds = ds_mod.load_dataset("json", data_files=str(jsonl), split="train",
                                 cache_dir=str(tmp_path / "c2"))
    except Exception as e:
        # failing outright is the other documented symptom, and only that one
        chain, cur = [], e
        while cur is not None:
            chain.append(str(cur))
            cur = cur.__cause__
        assert "timestamp" in " | ".join(chain), chain   # the date-inference failure, not any error
        return
    assert ds[0]["date"] != "2024-01-01"
    assert ds[0]["date"] == "2024-01-01 00:00:00"


def test_all_iso_date_fields_are_typed_date32_and_partial_ones_are_not(built):
    import re
    feats = hf.infer_features(_rows(built[2]))
    assert feats["added"] == "date32" and feats["disclosure_date"] == "date32"
    assert feats["date"] == "string"      # holds partial values such as 2023-04
    assert feats["source_freshness"]["as_of"] == "date32"
    iso = re.compile(r"\d{4}-\d{2}-\d{2}")

    def walk(t, vals, name):
        if t == "date32":
            assert vals and all(iso.fullmatch(v) for v in vals), name
        elif isinstance(t, dict):
            for k in t:
                walk(t[k], [x[k] for x in vals if isinstance(x, dict) and x.get(k) is not None], f"{name}.{k}")
        elif isinstance(t, list):
            walk(t[0], [y for x in vals for y in x], name + "[]")
        elif t == "string":
            vs = [v for v in vals if isinstance(v, str)]
            assert not (vs and all(iso.fullmatch(v) for v in vs)), f"{name}: all-ISO but typed string"
    rows = _rows(built[2])
    for k, t in feats.items():
        walk(t, [r[k] for r in rows if r[k] is not None], k)
