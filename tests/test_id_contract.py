"""The published-ID contract guard (scripts/id_contract.py; audit 2026-12 R06/R20/V1-N01/R17).

Every failure mode is exercised on a scratch git repo with release tags: a GOOD tree is
committed and tagged, then ONE input is corrupted in the working tree and the check must
fail naming that mode; `_restore` resets the tree so the next test starts from the good one.
Nothing here touches the tracked tree, the network or a model.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

import id_contract as c
import merge_and_dedupe as m

REPO = Path(c.__file__).resolve().parent.parent
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
       "-c", "tag.gpgsign=false"]


def _git(root, *args):
    return subprocess.run([*GIT, "-C", str(root), *args], capture_output=True, text=True, check=True)


def inc(n):
    return f"INC-{n:05d}"


def put(root, live, deps=(), hwm=None, acks=None, sources=None):
    """sources: {id: [source ids]} overriding the default per-id source ``s<number>``."""
    d = Path(root) / "data"
    d.mkdir(parents=True, exist_ok=True)
    sources = sources or {}
    rows = [{"id": i, "source_ids": sources.get(i, [f"s{c.num(i)}"])} if i else {"title": "keyless"}
            for i in live]
    (d / "incidents.json").write_text(json.dumps({"incidents": rows}), encoding="utf-8")
    (d / "id_deprecations.json").write_text(json.dumps({"deprecations": list(deps)}), encoding="utf-8")
    if hwm is not None:
        (d / "id_high_water.json").write_text(c.hwm_text(hwm), encoding="utf-8")
    elif (d / "id_high_water.json").exists():
        (d / "id_high_water.json").unlink()
    if acks is not None:
        (d / "id_merge_acks.json").write_text(json.dumps({"acks": acks}), encoding="utf-8")


def merged(frm, into):
    return {"from": inc(frm), "into": inc(into), "reason": "merged", "date": "2026-01-01"}


_HEAD: dict = {}
DEPS = [merged(1, 2),
        {"from": inc(5), "into": None, "reason": "out-of-scope", "date": "2026-01-02"},
        {"from": inc(6), "into": None, "reason": "out-of-scope", "date": "2026-01-02"}]


@pytest.fixture(scope="module")
def scratch(tmp_path_factory):
    """v1.0.0 published {1,2,3}; v1.1.0 published {2,3,4}; HEAD = v1.1.0 + tombstones for 5,6
    (minted, retired) and the mark 7 (id 7 was issued and vanished: the V1-N01 shape)."""
    root = tmp_path_factory.mktemp("idc")
    _git(root, "init", "-q")
    put(root, [inc(1), inc(2), inc(3)])
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "v1.0.0")
    _git(root, "tag", "v1.0.0")
    put(root, [inc(2), inc(3), inc(4)], DEPS, hwm=7, acks=[])
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "v1.1.0")
    _git(root, "tag", "v1.1.0")
    _HEAD["sha"] = _git(root, "rev-parse", "HEAD").stdout.strip()
    return root


@pytest.fixture(autouse=True)
def _restore(request, monkeypatch):
    monkeypatch.delenv(c.input_guard.BASELINE_ENV, raising=False)
    yield
    if "scratch" in request.fixturenames:
        scr = request.getfixturevalue("scratch")
        _git(scr, "reset", "-q", "--hard", _HEAD["sha"])  # tests may commit a new baseline
        _git(scr, "clean", "-fdq")


def run(root, capsys, *extra):
    rc = c.main(["--root", str(root), *extra])
    cap = capsys.readouterr()
    return rc, cap.out + cap.err


def test_good_tree_passes(scratch, capsys):
    rc, out = run(scratch, capsys)
    assert rc == 0 and "ok: 4 ids across 2 tags" in out and "high-water 7" in out


def test_real_corpus_passes_with_zero_findings(capsys):
    """The committed corpus honours the contract. Fires on any of the scratch mutations below
    applied to it (e.g. the id_high_water.json fall-back shown in the report)."""
    rc, out = run(REPO, capsys)
    assert rc == 0, out
    assert " ok: " in out and "ids across" in out


# ---- (a) tag continuity: the UNION of all tags, not only the latest ------------------------
def test_a_union_over_all_tags_catches_what_the_last_tag_alone_misses(scratch, capsys):
    put(scratch, [inc(2), inc(3), inc(4)], [d for d in DEPS if d["from"] != inc(1)], hwm=7, acks=[])
    rc, out = run(scratch, capsys)
    assert rc == 1 and "(a)" in out and "INC-00001" in out
    # the audit's R06 claim, reproduced: the LAST tag alone sees nothing missing
    last = {inc(2), inc(3), inc(4)}
    live = {inc(2), inc(3), inc(4)}
    assert last - live - {d["from"] for d in DEPS if d["from"] != inc(1)} == set()


def test_a_unreleased_baseline_id_dropped_without_tombstone_fails(scratch, capsys):
    """R20/R06-M02b shape: an id minted since the last tag and committed, then dropped silently."""
    put(scratch, [inc(2), inc(3), inc(4), inc(8)], DEPS, hwm=8, acks=[])
    _git(scratch, "add", "-A")
    _git(scratch, "commit", "-q", "-m", "mint 8")
    put(scratch, [inc(2), inc(3), inc(4), inc(9)], DEPS, hwm=9, acks=[])  # 8 vanished, 9 minted
    rc, out = run(scratch, capsys)
    assert rc == 1 and "(a)" in out and "INC-00008" in out


def test_a_whole_corpus_file_missing_fails(scratch, capsys):
    (scratch / "data" / "incidents.json").unlink()
    rc, out = run(scratch, capsys)
    assert rc == 1 and "incidents.json is missing" in out


def test_a_truncated_deprecations_file_fails(scratch, capsys):
    (scratch / "data" / "id_deprecations.json").write_text('{"deprecations": [', encoding="utf-8")
    rc, out = run(scratch, capsys)
    assert rc == 1 and "unreadable" in out


# ---- (b) duplicates ------------------------------------------------------------------------
def test_b_duplicate_id_fails(scratch, capsys):
    put(scratch, [inc(2), inc(3), inc(4), inc(4)], DEPS, hwm=7, acks=[])
    rc, out = run(scratch, capsys)
    assert rc == 1 and "(b) duplicate" in out and "INC-00004" in out


def test_b_row_without_id_fails(scratch, capsys):
    put(scratch, [inc(2), inc(3), inc(4), None], DEPS, hwm=7, acks=[])
    rc, out = run(scratch, capsys)
    assert rc == 1 and "(b) 1 row(s)" in out


def test_b_runs_without_git_metadata(tmp_path, capsys):
    put(tmp_path, [inc(1), inc(1)], hwm=1)
    rc, out = run(tmp_path, capsys)
    assert rc == 1 and "(b) duplicate" in out


# ---- (c) high-water mark -------------------------------------------------------------------
def test_c_minting_at_or_below_the_mark_fails_and_the_mark_is_what_catches_it(scratch, capsys):
    """V1-N01: 7 was issued then vanished. Re-issuing it is only detectable through the mark."""
    put(scratch, [inc(2), inc(3), inc(4), inc(7)], DEPS, hwm=7, acks=[])
    rc, out = run(scratch, capsys)
    assert rc == 1 and "(c)" in out and "INC-00007" in out and "id reuse" in out
    # mutation: without the mark the max id seen is 6, so INC-00007 looks like a fresh mint
    base = c.baseline_state(scratch, "HEAD")
    pub = {inc(1), inc(2), inc(3), inc(4)}
    live = [inc(2), inc(3), inc(4), inc(7)]
    assert c.check(live, DEPS, pub, 7, base, []) != []
    base_no_mark = dict(base, hwm=None)
    assert c.check(live, DEPS, pub, 7, base_no_mark, []) == []  # 7 > max seen (6): undetected


def test_c_mark_below_the_largest_id_fails(scratch, capsys):
    put(scratch, [inc(2), inc(3), inc(4)], DEPS, hwm=3, acks=[])
    rc, out = run(scratch, capsys)
    assert rc == 1 and "(c) high-water mark 3 is below" in out


def test_c_mark_that_fell_fails(scratch, capsys):
    put(scratch, [inc(2), inc(3), inc(4)], DEPS, hwm=6, acks=[])  # >= max seen (6), < baseline 7
    rc, out = run(scratch, capsys)
    assert rc == 1 and "fell from 7 to 6" in out


def test_c_missing_mark_fails(scratch, capsys):
    put(scratch, [inc(2), inc(3), inc(4)], DEPS, hwm=None, acks=[])
    rc, out = run(scratch, capsys)
    assert rc == 1 and "id_high_water.json is missing" in out


def test_c_fresh_mint_above_the_mark_passes(scratch, capsys):
    put(scratch, [inc(2), inc(3), inc(4), inc(8)], DEPS, hwm=8, acks=[])
    rc, out = run(scratch, capsys)
    assert rc == 0, out


def test_c_published_id_reissued_to_a_different_incident_fails(scratch, capsys):
    """V1-N01 by content: INC-00004 (published in v1.1.0 as source s4) now carries only source 'zzz'.
    The id is live, known to the baseline and above no mark, so only the key comparison sees it."""
    put(scratch, [inc(2), inc(3), inc(4)], DEPS, hwm=7, acks=[], sources={inc(4): ["zzz"]})
    rc, out = run(scratch, capsys)
    assert rc == 1 and "DIFFERENT incident" in out and "INC-00004" in out
    # a row that keeps one published source id and gains another is a normal enrichment: passes
    put(scratch, [inc(2), inc(3), inc(4)], DEPS, hwm=7, acks=[], sources={inc(4): ["s4", "zzz"]})
    assert run(scratch, capsys)[0] == 0


# ---- (d) a published id merged away must be acknowledged -----------------------------------
def _merge_3_into_2(scratch, acks):
    put(scratch, [inc(2), inc(4)], DEPS + [merged(3, 2)], hwm=7, acks=acks)


def test_d_new_merge_of_a_published_id_fails_without_ack(scratch, capsys):
    _merge_3_into_2(scratch, [])
    rc, out = run(scratch, capsys)
    assert rc == 1 and "(d)" in out and "INC-00003" in out and "id_merge_acks.json" in out


@pytest.mark.parametrize("ack, passes", [
    ({"from": inc(3), "into": inc(2), "reason": "swap of two ingest files reviewed by hand"}, True),
    ({"from": inc(3), "into": inc(4), "reason": "swap of two ingest files reviewed by hand"}, False),  # other into
    ({"from": inc(3), "into": inc(2), "reason": "ok"}, False),  # reason too short
    ({"from": inc(2), "into": inc(3), "reason": "swap of two ingest files reviewed by hand"}, False),  # reversed
])
def test_d_ack_must_match_exactly(scratch, capsys, ack, passes):
    _merge_3_into_2(scratch, [ack])
    rc, out = run(scratch, capsys)
    assert (rc == 0) is passes, out


def test_d_merge_of_an_id_minted_by_this_build_needs_no_ack(scratch, capsys):
    """INC-00008 is in no tag and not in the baseline: it was minted and merged inside this build."""
    put(scratch, [inc(2), inc(3), inc(4)], DEPS + [merged(8, 4)], hwm=8, acks=[])
    rc, out = run(scratch, capsys)
    assert rc == 0, out


def test_d_merge_of_a_baseline_live_unreleased_id_needs_an_ack(scratch, capsys):
    put(scratch, [inc(2), inc(3), inc(4), inc(8), inc(9)], DEPS, hwm=9, acks=[])
    _git(scratch, "add", "-A")
    _git(scratch, "commit", "-q", "-m", "mint 8, 9")
    put(scratch, [inc(2), inc(3), inc(4), inc(8)], DEPS + [merged(9, 8)], hwm=9, acks=[])
    rc, out = run(scratch, capsys)
    assert rc == 1 and "(d)" in out and "INC-00009" in out
    put(scratch, [inc(2), inc(3), inc(4), inc(8)], DEPS + [merged(9, 8)], hwm=9,
        acks=[{"from": inc(9), "into": inc(8), "reason": "duplicate minted by the same refresh"}])
    assert run(scratch, capsys)[0] == 0


def test_d_preexisting_merge_records_are_not_re_flagged(scratch, capsys):
    """HEAD already carries merged 1->2 (published id 1): unchanged records never need an ack."""
    rc, out = run(scratch, capsys)
    assert rc == 0, out


# ---- degradation is loud -------------------------------------------------------------------
def test_git_repo_without_tags_fails_closed(tmp_path, capsys):
    _git(tmp_path, "init", "-q")
    put(tmp_path, [inc(1)], hwm=1)
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "x")
    rc, out = run(tmp_path, capsys)
    assert rc == 1 and "no v* release tags" in out and "fetch-depth: 0" in out


def test_shallow_clone_fails_closed(scratch, tmp_path, capsys):
    clone = tmp_path / "shallow"
    subprocess.run(["git", "clone", "-q", "--depth", "1", scratch.as_uri(), str(clone)], check=True,
                   capture_output=True)
    rc, out = run(clone, capsys)
    assert rc == 1 and "shallow" in out and "fetch-depth: 0" in out


def test_tree_without_git_warns_and_skips_the_git_parts(tmp_path, capsys):
    put(tmp_path, [inc(1), inc(2)], hwm=2)
    rc, out = run(tmp_path, capsys)
    assert rc == 0 and "WARNING" in out and "no git metadata" in out


def test_unresolvable_baseline_is_fatal(scratch, capsys, monkeypatch):
    monkeypatch.setenv(c.input_guard.BASELINE_ENV, "no-such-rev")
    rc, out = run(scratch, capsys)
    assert rc == 1 and "does not resolve" in out


def test_corrupt_mark_is_fatal(scratch, capsys):
    (scratch / "data" / "id_high_water.json").write_text('{"high_water": "lots"}', encoding="utf-8")
    rc, out = run(scratch, capsys)
    assert rc == 1 and "non-negative" in out


# ---- the J1 next_id=1 path and the mint floor ----------------------------------------------
def _state_tree(tmp_path, monkeypatch, live, hwm):
    put(tmp_path, live, [], hwm=hwm)
    monkeypatch.setattr(m, "DATA", tmp_path / "data")
    monkeypatch.setattr(m, "DEPRECATIONS_PATH", tmp_path / "data" / "id_deprecations.json")
    return tmp_path


def test_j1_unparseable_incidents_json_does_not_restart_ids_at_1(tmp_path, monkeypatch):
    _state_tree(tmp_path, monkeypatch, [inc(1), inc(2)], 2)
    (tmp_path / "data" / "incidents.json").write_text('{"incidents": [{"id": "INC-0000', encoding="utf-8")
    with pytest.raises(SystemExit) as ei:
        m._load_prev_state()
    assert "R08" in str(ei.value) and "unreadable" in str(ei.value)


def test_mint_floor_is_the_mark_not_just_the_visible_ids(tmp_path, monkeypatch):
    """V1-N01 at mint time: the max id (INC-00009) vanished from live and tombstones; the counter
    must still start above it. Mutation: delete the mark file and it re-issues INC-00003."""
    _state_tree(tmp_path, monkeypatch, [inc(1), inc(2)], 9)
    assert m._load_prev_state()[2] == 10
    (tmp_path / "data" / "id_high_water.json").unlink()
    assert m._load_prev_state()[2] == 3  # what the build did before the mark existed


def test_mint_floor_rejects_a_corrupt_mark(tmp_path, monkeypatch):
    _state_tree(tmp_path, monkeypatch, [inc(1)], 1)
    (tmp_path / "data" / "id_high_water.json").write_text("{", encoding="utf-8")
    with pytest.raises(SystemExit):
        m._load_prev_state()


def test_j1_missing_incidents_json_beside_a_mark_is_not_a_first_build(tmp_path, monkeypatch):
    """`make clean` deletes data/incidents.json. With the mark present the build must refuse, not mint
    from 1. Mutation: on a78dc32c this returned next_id=1 (rc 0)."""
    _state_tree(tmp_path, monkeypatch, [inc(1), inc(2)], 17589)
    (tmp_path / "data" / "incidents.json").unlink()
    with pytest.raises(SystemExit) as ei:
        m._load_prev_state()
    assert "not a first build" in str(ei.value) and "git checkout -- data/incidents.json" in str(ei.value)


def test_j1_missing_incidents_json_with_no_mark_is_a_first_build(tmp_path, monkeypatch):
    _state_tree(tmp_path, monkeypatch, [inc(1)], 1)
    (tmp_path / "data" / "incidents.json").unlink()
    (tmp_path / "data" / "id_high_water.json").unlink()
    assert m._load_prev_state()[2] == 1


def test_r20_keyless_ingest_row_is_refused_at_the_row(tmp_path, monkeypatch, capsys):
    """R20: a row with no source_id and no CVE id was re-minted on every build (rc 0, mark rising).
    Run the real ingest loop on a keyless row and a keyed control; only the keyless one is refused."""
    ing = tmp_path / "ingest"
    ing.mkdir()
    base = {"title": "A reasonably long title", "description": "A description that is long enough to pass.",
            "date": "2026-01-01", "references": [{"url": "https://example.invalid/x"}]}
    assert m.normalize_entry({**base, "source_id": "K-1"}) is not None
    keyless = m.normalize_entry(dict(base))
    assert keyless is not None and not keyless.get("source_ids") and not keyless.get("cve_ids")  # the root cause
    m._require_identity_key(m.normalize_entry({**base, "source_id": "K-1"}), "good.json")  # control: no raise
    with pytest.raises(SystemExit) as ei:
        m._require_identity_key(keyless, "new_source.json")
    msg = str(ei.value)
    assert "R20" in msg and "new_source.json" in msg and "A reasonably long title" in msg


def test_r20_the_ingest_loop_calls_the_row_check():
    src = (REPO / "scripts" / "merge_and_dedupe.py").read_text(encoding="utf-8")
    assert "_require_identity_key(norm, src.name)" in src


def test_mark_is_written_after_the_corpus_it_describes():
    src = (REPO / "scripts" / "merge_and_dedupe.py").read_text(encoding="utf-8")
    assert src.index('_write_output(DATA / "incidents.json"') < src.index('_write_output(DATA / "id_high_water.json"')


def test_shallow_failure_names_the_fix(scratch, tmp_path, capsys):
    src = (REPO / "scripts" / "id_contract.py").read_text(encoding="utf-8")
    assert "fetch-depth: 0" in src.split("shallow (or unreadable)")[1][:300]


# ---- wiring --------------------------------------------------------------------------------
def test_wired_into_build_and_ci():
    mk = (REPO / "Makefile").read_text(encoding="utf-8")
    build = [ln for ln in mk.splitlines() if ln.startswith("build:")][0]
    assert "id-contract" in build and "python scripts/id_contract.py" in mk
    yml = (REPO / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
    assert yml.count("python scripts/id_contract.py") >= 1
    assert "fetch-depth: 0" in yml  # tags and history are needed; a depth-1 checkout fails closed
    assert "data/id_high_water.json" in yml  # in the generated-file drift paths
    src = (REPO / "scripts" / "merge_and_dedupe.py").read_text(encoding="utf-8")
    assert src.index("id_contract.enforce(") < src.index('_write_output(DATA / "incidents.json"')


def test_cli_exit_code_is_nonzero_on_violation(scratch):
    put(scratch, [inc(2), inc(3), inc(4), inc(4)], DEPS, hwm=7, acks=[])
    p = subprocess.run([sys.executable, str(REPO / "scripts" / "id_contract.py"), "--root", str(scratch)],
                       capture_output=True, text=True)
    assert p.returncode == 1 and "(b) duplicate" in p.stderr
