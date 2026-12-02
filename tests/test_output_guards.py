"""R10 / H2-E1: per-entity output guards (slim projection + declared-field delta). Mutant M32."""
import copy
import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_field_delta as fd  # noqa: E402
import check_slim_projection as sp  # noqa: E402

REAL = sp.ROOT


def test_real_slim_copies_match_projection():
    assert sp.check(REAL) == []


def _slim_root(tmp_path, n=40):
    (tmp_path / "scripts").mkdir()
    shutil.copy(REAL / "scripts" / "merge_and_dedupe.py", tmp_path / "scripts" / "merge_and_dedupe.py")
    full = json.loads((REAL / "data" / "incidents.json").read_text(encoding="utf-8"))["incidents"][:n]
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "incidents.json").write_text(json.dumps({"incidents": full}), encoding="utf-8")
    fn = sp.load_slim_entry(tmp_path)
    slim = {"incidents": [fn(e) for e in full]}
    for rel in sp.SLIM_COPIES:
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(slim), encoding="utf-8")
    return tmp_path, slim, full


def test_slim_severity_swap_fails_naming_the_rows(tmp_path):
    root, slim, full = _slim_root(tmp_path)
    assert sp.check(root) == []
    a, b = next((i, j) for i in range(len(full)) for j in range(i + 1, len(full))
                if full[i].get("severity") != full[j].get("severity"))
    bad = copy.deepcopy(slim)
    bad["incidents"][a]["severity"], bad["incidents"][b]["severity"] = (
        bad["incidents"][b]["severity"], bad["incidents"][a]["severity"])
    p = root / "src/genai_incidents/data/incidents.min.json"      # one copy only (the wheel's)
    p.write_text(json.dumps(bad), encoding="utf-8")
    errs = sp.check(root)
    assert len(errs) == 2 and all("severity" in e and e.startswith("src/genai_incidents") for e in errs)


def test_slim_missing_copy_and_dropped_row_fail(tmp_path):
    root, slim, _ = _slim_root(tmp_path)
    (root / "docs/data/incidents.min.json").unlink()
    (root / "data/incidents.min.json").write_text(json.dumps({"incidents": slim["incidents"][1:]}), encoding="utf-8")
    errs = sp.check(root)
    assert any("missing" in e for e in errs) and any("ids/order differ" in e for e in errs)


def test_slim_guard_fails_closed_when_projection_not_found(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "merge_and_dedupe.py").write_text("def main():\n    pass\n", encoding="utf-8")
    with pytest.raises(RuntimeError):
        sp.load_slim_entry(tmp_path)


ROWS = [{"id": "INC-1", "severity": "high", "title": "a"}, {"id": "INC-2", "severity": "low", "title": "b"},
        {"id": "INC-3", "severity": "low", "title": "c"}]


def _swap(rows):
    r = copy.deepcopy(rows)
    r[0]["severity"], r[1]["severity"] = r[1]["severity"], r[0]["severity"]
    return r


def test_m32_severity_swap_is_undeclared_and_fails():
    changed, added, removed = fd.row_deltas(ROWS, _swap(ROWS))
    assert set(changed["severity"]) == {"INC-1", "INC-2"}
    errs = fd.evaluate(changed, added, removed, [])
    assert len(errs) == 1 and errs[0].startswith("UNDECLARED: field 'severity' changed on 2 row(s)")


def test_declaration_by_ids_or_count_passes_and_is_exact():
    ch, ad, rm = fd.row_deltas(ROWS, _swap(ROWS))
    ok_ids = [{"field": "severity", "ids": ["INC-1", "INC-2"], "reason": "x"}]
    ok_cnt = [{"field": "severity", "count": 2, "reason": "x"}]
    assert fd.evaluate(ch, ad, rm, ok_ids) == [] and fd.evaluate(ch, ad, rm, ok_cnt) == []
    assert fd.evaluate(ch, ad, rm, [{"field": "severity", "ids": ["INC-1"], "reason": "x"}])      # too narrow
    assert fd.evaluate(ch, ad, rm, [{"field": "severity", "count": 3, "reason": "x"}])            # wrong count
    assert fd.evaluate(ch, ad, rm, ok_cnt + [{"field": "title", "count": 1, "reason": "x"}])      # unused extra


def test_stale_declaration_fails_when_nothing_changed():
    ch, ad, rm = fd.row_deltas(ROWS, ROWS)
    errs = fd.evaluate(ch, ad, rm, [{"field": "severity", "count": 2, "reason": "x"}])
    assert len(errs) == 1 and "stale declaration" in errs[0]


def test_removed_row_always_fails_even_if_declared_and_added_needs_declaration():
    ch, ad, rm = fd.row_deltas(ROWS, ROWS[:2])
    assert rm == ["INC-3"]
    assert any("REMOVED" in e for e in fd.evaluate(ch, ad, rm, [{"field": "@added", "count": 1, "reason": "x"}]))
    ch, ad, rm = fd.row_deltas(ROWS[:2], ROWS)
    assert fd.evaluate(ch, ad, rm, [])                       # undeclared addition
    assert fd.evaluate(ch, ad, rm, [{"field": "@added", "count": 1, "reason": "x"}]) == []


@pytest.mark.parametrize("bad", ["{", '{"schema": 2, "declarations": []}', '{"schema": 1, "declarations": [{"field": "x", "count": 1}]}',
                                 '{"schema": 1, "declarations": [{"field": "x", "count": 1, "ids": [], "reason": "r"}]}'])
def test_malformed_declarations_raise(bad):
    with pytest.raises(fd.CheckError):
        fd.load_declarations(bad)


def test_committed_declarations_file_is_valid():
    # content is judged against the baseline by check_field_delta.py in CI, not here
    fd.load_declarations((fd.ROOT / fd.DECL_PATH).read_text(encoding="utf-8"))
