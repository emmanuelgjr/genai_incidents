"""D132: no surface pairs a release version with post-release counts.

Each test names the input that makes the check fail (CLAUDE.md agreement 6).
"""

from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_stats_drift as checker  # noqa: E402
import release_label as rl  # noqa: E402

ROWS = [{"id": "INC-1", "status": None, "tier": "landmark"}, {"id": "INC-2", "status": "retracted"}]
MARK = {"version": "2.13.0", "released": "2026-10-13", "tag": "v2.13.0",
        "rows_sha256": rl.rows_digest(ROWS), **rl.derive_counts(ROWS)}
CL = "## [Unreleased]\n\n## [2.13.0] — 2026-10-13\n"


def _stats(label, rows=ROWS):
    return {"version": label, **rl.derive_counts(rows), "last_release": MARK}


def _surf(label):
    return {"slim version_label": label}


def test_label_plain_when_rows_equal_release():
    assert rl.version_label(ROWS, MARK) == "2.13.0"


def test_label_main_when_one_row_differs_even_if_counts_equal():
    # input: same counts, one row's tier swapped -- an aggregate cannot see it
    rows = copy.deepcopy(ROWS)
    rows[0]["tier"] = "feed"; rows[1]["tier"] = "landmark"
    assert rl.version_label(rows, MARK) == "2.13.0+main"


def test_clean_main_and_clean_release_pass():
    new = ROWS + [{"id": "INC-3", "status": None}]
    assert checker.check_release_label(_stats("2.13.0+main", new), new, CL, _surf("2.13.0+main")) == []
    assert checker.check_release_label(_stats("2.13.0"), ROWS, CL, _surf("2.13.0")) == []


def test_plain_version_beside_post_release_counts_fails():
    # input: the pre-D132 state -- plain 2.13.0 with grown rows/counts
    new = ROWS + [{"id": "INC-3", "status": None, "tier": "landmark"}]
    errs = checker.check_release_label(_stats("2.13.0", new), new, CL, _surf("2.13.0"))
    assert any("plain release version but the rows differ" in e for e in errs)
    assert any("incident_count" in e and "D132" in e for e in errs)


def test_surface_with_plain_version_fails():
    # input: one surface (e.g. the slim file the site reads) still plain
    new = ROWS + [{"id": "INC-3", "status": None}]
    errs = checker.check_release_label(_stats("2.13.0+main", new), new, CL, _surf("2.13.0"))
    assert any("slim version_label" in e for e in errs)


def test_main_label_on_release_rows_fails():
    assert checker.check_release_label(_stats("2.13.0+main"), ROWS, CL, _surf("2.13.0+main"))


def test_forgotten_mark_release_fails():
    # input: CHANGELOG cut 2.14.0 but the marker still names 2.13.0
    cl = "## [2.14.0] — 2026-11-01\n" + CL
    assert any("mark_release" in e for e in checker.check_release_label(
        _stats("2.13.0"), ROWS, cl, _surf("2.13.0")))


def _released_rows(tag, digest):
    """The rows the marker must describe: the tag's. On the release PR the tag cannot exist
    yet (the tag goes on the merge commit), so there it is the committed tree, but only if
    the marker's digest already names those rows. None: nothing to compare with."""
    def show(rev):
        r = subprocess.run(["git", "show", f"{rev}:data/incidents.json"], cwd=ROOT, capture_output=True)
        return json.loads(r.stdout.decode("utf-8"))["incidents"] if r.returncode == 0 else None

    rows = show(f"{tag}^{{}}")
    if rows is not None:
        return rows
    others = subprocess.run(["git", "tag", "-l", "v*"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    head = show("HEAD") if others else None  # no release tag at all means tags were not fetched
    return head if head is not None and rl.rows_digest(head) == digest else None


def test_marker_matches_tag_when_tag_present():
    """Independent re-derivation from the tag, or from the committed tree before the tag exists.
    Skipped (which fails CI) where tags are not fetched or the marker names other rows."""
    m = rl.load_marker()
    rows = _released_rows(m["tag"], m["rows_sha256"])
    if rows is None:
        pytest.skip(f"tag {m['tag']} not present, and the marker does not describe the committed rows")
    assert rl.rows_digest(rows) == m["rows_sha256"]
    for k, v in rl.derive_counts(rows).items():
        assert m[k] == v, k


def test_untagged_marker_is_only_checked_against_rows_it_describes(monkeypatch):
    assert _released_rows("v0.0.0-absent", "0" * 64) is None  # a marker for other rows
    head = json.loads(subprocess.run(["git", "show", "HEAD:data/incidents.json"], cwd=ROOT,
                                     capture_output=True).stdout.decode("utf-8"))["incidents"]
    assert _released_rows("v0.0.0-absent", rl.rows_digest(head)) == head
    real = subprocess.run
    monkeypatch.setattr(subprocess, "run", lambda a, **k: real(
        a if a[1] != "tag" else ["git", "tag", "-l", "no-such-tag"], **k))
    assert _released_rows("v0.0.0-absent", rl.rows_digest(head)) is None  # tags not fetched


def test_committed_tree_label_matches_build():
    stats = json.loads((ROOT / "data" / "stats.json").read_text(encoding="utf-8"))
    rows = json.loads((ROOT / "data" / "incidents.json").read_text(encoding="utf-8"))["incidents"]
    assert stats["version"] == rl.version_label(rows)


def test_core_payload_carries_version_label(tmp_path, monkeypatch):
    """Defect 1 of the D132 gate: the site reads incidents.core.json, whose builder
    used to drop version_label. Input that fails it: a slim file with a label
    whose core output lacks/changes it."""
    import gen_docs_core_data as g
    src = tmp_path / "min.json"
    src.write_text(json.dumps({"version": "2.13.0", "version_label": "2.13.0+main",
                               "generated": "x", "incidents": [{"id": "INC-1", "year": 2024}]}),
                   encoding="utf-8")
    out = tmp_path / "d"
    monkeypatch.setattr(g, "SRC", src)
    monkeypatch.setattr(g, "DOCS_DATA", out)
    monkeypatch.setattr(g, "CORE_OUT", out / "incidents.core.json")
    monkeypatch.setattr(g, "DETAIL_DIR", out / "detail")
    g.main()
    core = json.loads((out / "incidents.core.json").read_text(encoding="utf-8"))
    assert core["version_label"] == "2.13.0+main"
    # and the drift check rejects a plain label on the core surface
    new = ROWS + [{"id": "INC-3", "status": None}]
    assert checker.check_release_label(_stats("2.13.0+main", new), new, CL,
                                       {"core": "2.13.0"})
