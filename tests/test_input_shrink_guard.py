"""W1-4.1: the merge-input shrink guard and the R08 fail-closed loaders.

Every guarded input is copied into a scratch git repo, committed (the baseline),
then replaced with a WELL-FORMED SHORT version of itself. The guard must refuse
each one, accept it with an exact acknowledgement, and refuse a stale or
mismatched acknowledgement. Nothing here touches the tracked tree.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import input_guard as g
import merge_and_dedupe as m

REPO = Path(m.__file__).resolve().parent.parent
INPUTS = g.enumerate_inputs(REPO)
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]


def _run(root, *args):
    return subprocess.run([*GIT, "-C", str(root), *args], capture_output=True, text=True, check=True)


@pytest.fixture(scope="module")
def scratch(tmp_path_factory):
    root = tmp_path_factory.mktemp("guardrepo")
    for rel, _mode in INPUTS:
        dst = root / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, dst)
    shutil.copyfile(REPO / g.ACKS_REL, root / g.ACKS_REL)
    _run(root, "init", "-q")
    _run(root, "add", "-A")
    _run(root, "commit", "-q", "-m", "baseline")
    return root


@pytest.fixture(autouse=True)
def _restore(request, monkeypatch):
    monkeypatch.delenv(g.BASELINE_ENV, raising=False)
    yield
    if "scratch" in request.fixturenames:
        scr = request.getfixturevalue("scratch")
        _run(scr, "checkout", "-q", "--", ".")
        _run(scr, "clean", "-fdq")


def _shrink(doc, key):
    """doc with the `key` collection (or the root list) cut to half."""
    tgt = doc if key == "" else doc[key]
    new = tgt[: len(tgt) // 2] if isinstance(tgt, list) else dict(list(tgt.items())[: len(tgt) // 2])
    if key == "":
        return new
    return {**doc, key: new}


def _mine(res, rel):
    return [v for v in res["violations"] if v.startswith(rel + " ")]


def test_clean_tree_has_no_shrink(scratch):
    res = g.check_inputs(scratch)
    assert not res["violations"] and res["checked"] == len(INPUTS)


@pytest.mark.parametrize("rel,mode", INPUTS, ids=[r for r, _ in INPUTS])
def test_well_formed_short_input_is_refused_then_acked(scratch, rel, mode):
    path = scratch / rel
    doc = json.loads(path.read_text(encoding="utf-8"))
    ms = g._measures_for(rel, mode, doc)
    key = next((k for k, _ in ms if g._count(doc, k, "len") > 1), None)
    if key is None:
        pytest.skip(f"{rel}: no collection with more than one member at baseline")
    path.write_text(json.dumps(_shrink(doc, key)), encoding="utf-8")  # valid JSON, fewer rows
    mine = _mine(g.check_inputs(scratch), rel)
    assert mine, f"guard did not fire for {rel}"
    acks = []
    for v in mine:
        label = v[len(rel) + 2: v.index("]: ")]
        old, new = v[v.index("]: ") + 3:].split(" vs ")[0].split(" -> ")
        acks.append({"path": rel, "measure": label, "baseline_count": int(old), "new_count": int(new),
                     "reason": "test acknowledgement for a deliberate shrink"})
    ledger = scratch / g.ACKS_REL
    ledger.write_text(json.dumps({"acks": acks}), encoding="utf-8")
    res2 = g.check_inputs(scratch)
    assert not _mine(res2, rel) and len(res2["acked"]) >= len(mine)
    # a wrong new_count, or a reason too short to review, excuses nothing
    ledger.write_text(json.dumps({"acks": [dict(a, new_count=a["new_count"] + 1) for a in acks]}), encoding="utf-8")
    assert _mine(g.check_inputs(scratch), rel)
    ledger.write_text(json.dumps({"acks": [dict(a, reason="short") for a in acks]}), encoding="utf-8")
    assert _mine(g.check_inputs(scratch), rel)


def test_h1_c2_one_key_short_cwe_attack_vector(scratch):
    p = scratch / "mappings/cwe_attack_vector.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc["cwe_to_vector"].popitem()
    p.write_text(json.dumps(doc), encoding="utf-8")
    assert any("cwe_attack_vector.json [cwe_to_vector]" in v for v in g.check_inputs(scratch)["violations"])


def test_h1_c3_one_retraction_short_cve_rejections(scratch):
    p = scratch / "ingest/cve_rejections.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    rejected = [k for k, v in doc["states"].items() if v.get("state") == "REJECTED"]
    assert rejected
    del doc["states"][rejected[0]]
    p.write_text(json.dumps(doc), encoding="utf-8")
    assert any("cve_rejections.json [states]" in v for v in g.check_inputs(scratch)["violations"])


def test_cwe_capec_pair_loss_inside_rows_is_caught(scratch):
    """Row count unchanged, a CAPEC id dropped from a row: only the sumlen measure sees it."""
    p = scratch / "mappings/cwe_capec.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    k = next(c for c, v in doc["cwe_to_capec"].items() if len(v) > 1)
    doc["cwe_to_capec"][k] = doc["cwe_to_capec"][k][:-1]
    p.write_text(json.dumps(doc), encoding="utf-8")
    vs = g.check_inputs(scratch)["violations"]
    assert any("[cwe_to_capec[sumlen]]" in v for v in vs) and not any("[cwe_to_capec]:" in v for v in vs)


def test_key_rename_counts_as_shrink(scratch):
    p = scratch / "ingest/cisa_kev.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc["renamed"] = doc.pop("vulnerabilities")
    p.write_text(json.dumps(doc), encoding="utf-8")
    assert any("cisa_kev.json [vulnerabilities]" in v for v in g.check_inputs(scratch)["violations"])


def test_missing_file_counts_as_shrink(scratch):
    (scratch / "data/curation_overrides.json").unlink()
    assert any("curation_overrides.json" in v and "(file missing)" in v
               for v in g.check_inputs(scratch)["violations"])


@pytest.mark.parametrize("rel", ["ingest/aiid_full.json", "ingest/cisa_kev.json", "mappings/veris.json",
                                 "mappings/owasp_llm_top10_2026.json", "ingest/wave13_hackingincidents.attach.json"])
def test_deleted_globbed_input_is_a_shrink(scratch, rel):
    """A file in the baseline but DELETED from the tree must be enumerated and refused."""
    (scratch / rel).unlink()
    assert any(v.startswith(rel + " ") and "(file missing)" in v for v in g.check_inputs(scratch)["violations"])


def test_snapshot_with_no_measurable_collection_fails_closed(scratch):
    """Zero measures = a guard that checks nothing; refuse instead of passing silently."""
    (scratch / "ingest/odd_shape.json").write_text('{"items": [1, 2, 3]}', encoding="utf-8")
    _run(scratch, "add", "ingest/odd_shape.json")
    _run(scratch, "commit", "-q", "-m", "odd")
    try:
        with pytest.raises(SystemExit, match="no row collection"):
            g.check_inputs(scratch)
    finally:
        _run(scratch, "reset", "-q", "--hard", "HEAD^1")


def test_growth_and_new_file_are_fine(scratch):
    p = scratch / "mappings/cwe_attack_vector.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc["cwe_to_vector"]["CWE-99999"] = "other"
    p.write_text(json.dumps(doc), encoding="utf-8")
    (scratch / "ingest/brand_new_source.json").write_text("[]", encoding="utf-8")
    res = g.check_inputs(scratch)
    assert not res["violations"] and "ingest/brand_new_source.json" in res["new"]


def test_corrupt_current_input_is_fatal(scratch):
    (scratch / "mappings/veris.json").write_text("{ truncated", encoding="utf-8")
    with pytest.raises(SystemExit, match="unparseable"):
        g.check_inputs(scratch)


def test_unresolvable_baseline_fails_closed(scratch, monkeypatch):
    for bad in ("no-such-rev-xyz", ""):
        monkeypatch.setenv(g.BASELINE_ENV, bad)
        with pytest.raises(SystemExit, match="does not resolve"):
            g.check_inputs(scratch)


def test_pr_base_baseline_catches_what_head_misses(scratch, monkeypatch):
    """PR CI: the checkout already contains the change. HEAD is vacuous; HEAD^1 is not."""
    p = scratch / "mappings/cwe_attack_vector.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc["cwe_to_vector"].popitem()
    p.write_text(json.dumps(doc), encoding="utf-8")
    _run(scratch, "commit", "-q", "-am", "shrink")
    try:
        assert not g.check_inputs(scratch)["violations"]  # vs HEAD: vacuous
        monkeypatch.setenv(g.BASELINE_ENV, "HEAD^1")
        assert g.check_inputs(scratch)["violations"]  # vs the PR base: fires
    finally:
        _run(scratch, "reset", "-q", "--hard", "HEAD^1")


def test_no_git_metadata_skips_loudly(tmp_path, capsys):
    res = g.check_inputs(tmp_path)
    assert res["skipped"] and "SKIPPED" in capsys.readouterr().err


def test_shallow_clone_cannot_resolve_pr_base(scratch, tmp_path, monkeypatch):
    dst = tmp_path / "shallow"
    _run(tmp_path, "clone", "-q", "--depth", "1", scratch.as_uri(), str(dst))
    assert _run(dst, "rev-parse", "--is-shallow-repository").stdout.strip() == "true"
    assert g.check_inputs(dst)["checked"] == len(INPUTS)  # tip tree is complete: HEAD works
    monkeypatch.setenv(g.BASELINE_ENV, "HEAD^1")
    with pytest.raises(SystemExit, match="does not resolve"):
        g.check_inputs(dst)


def test_ack_file_corrupt_is_fatal(scratch):
    (scratch / g.ACKS_REL).write_text("{ nope", encoding="utf-8")
    with pytest.raises(SystemExit, match="acknowledgement ledger"):
        g.check_inputs(scratch)


def test_real_tree_has_no_shrink_vs_head():
    """Wired into the build: the tracked tree itself is clean vs HEAD."""
    assert not g.check_inputs(REPO)["violations"]


# ---- R08: committed curation/mapping inputs fail closed -------------------------------

LOADERS = [
    ("CURATION_OVERRIDES_PATH", "_load_curation_overrides"),
    ("_CWE_CAPEC_PATH", "_load_cwe_capec"),
    ("CWE_VECTOR_PATH", "load_cwe_vector_map"),
    ("CISA_KEV_PATH", "_load_cisa_kev"),
    ("CVE_REJECTIONS_PATH", "_load_cve_rejections"),
    ("CVE_REJECTIONS_PATH", "_load_cve_disputes"),
    ("SOURCE_FRESHNESS_PATH", "_load_source_freshness_registry"),
    ("DEPRECATIONS_PATH", "_load_deprecated_ids"),
]


@pytest.mark.parametrize("attr,fn", LOADERS)
@pytest.mark.parametrize("body", ["", '{"overrides": {"a": ', "[1,"])
def test_truncated_input_aborts_not_empty(tmp_path, monkeypatch, attr, fn, body):
    p = tmp_path / "x.json"
    p.write_text(body, encoding="utf-8")
    monkeypatch.setattr(m, attr, p)
    with pytest.raises(SystemExit, match="R08"):
        getattr(m, fn)()


def test_missing_file_semantics(tmp_path):
    """A missing file returns the caller's default (tmp trees have no mappings) unless required;
    in the repo a deleted committed input is refused by the shrink guard (test_missing_file_counts_as_shrink)."""
    gone = tmp_path / "gone.json"
    assert m._load_committed_json(gone, {"d": 1}) == {"d": 1}
    with pytest.raises(SystemExit, match="R08"):
        m._load_committed_json(gone, required=True)


@pytest.mark.parametrize("fn", ["_load_prev_incidents", "_load_prev_state"])
def test_corrupt_prior_incidents_aborts_but_missing_is_a_first_build(tmp_path, monkeypatch, fn):
    monkeypatch.setattr(m, "DATA", tmp_path)
    assert getattr(m, fn)() is not None  # missing: first build, tolerated
    (tmp_path / "incidents.json").write_text('{"incidents": [{"id": "INC-00001"', encoding="utf-8")
    with pytest.raises(SystemExit, match="R08"):
        getattr(m, fn)()


def test_real_tree_loaders_still_load():
    assert m._load_curation_overrides() and m._load_cwe_capec() and m.load_cwe_vector_map()
    assert m._load_cisa_kev() and m._load_cve_rejections()


@pytest.mark.parametrize("rel", ["data/curation_overrides.json", "mappings/mitre_atlas.json"])
def test_truncated_input_makes_merge_exit_nonzero(tmp_path, rel):
    """End to end: a merge process whose input is truncated exits non-zero (not rc 0)."""
    root = tmp_path / "tree"
    for d in ("scripts", "schema", "mappings", "data"):
        shutil.copytree(REPO / d, root / d, ignore=shutil.ignore_patterns("__pycache__", "archive"))
    (root / "ingest").mkdir()
    for n in ("__init__.py", "common.py", "robots.py"):
        shutil.copyfile(REPO / "ingest" / n, root / "ingest" / n)
    (root / rel).write_text((root / rel).read_text(encoding="utf-8")[:200], encoding="utf-8")
    r = subprocess.run([sys.executable, str(root / "scripts" / "merge_and_dedupe.py")],
                       capture_output=True, text=True, cwd=root,
                       env={**os.environ, "MERGE_ALLOW_MISSING_LEGACY": "1"})
    assert r.returncode != 0
    assert "R08" in (r.stderr + r.stdout)
