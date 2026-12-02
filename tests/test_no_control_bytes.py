"""R12 / RESULT row 6: no control bytes in tracked text, no new mojibake in shipped rows.

Fire inputs are built NUMERICALLY (bytes([7]), chr(0xE2)...) -- never a typed escape.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_text_hygiene as th  # noqa: E402

BEL = bytes([7])
BACKSPACE = bytes([8])
DEL = bytes([127])


def _repo(tmp_path, files: dict[str, bytes], rows=None):
    for rel, data in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    (tmp_path / "data").mkdir(parents=True, exist_ok=True)
    (tmp_path / "data" / "incidents.json").write_text(
        json.dumps({"incidents": rows or []}), encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
    return tmp_path


EMPTY_BASE = {"control_bytes": {}, "mojibake_fields": [], "corpus_control_chars": []}


def test_real_repo_is_clean_against_pinned_baseline():
    assert th.check(th.ROOT) == []


@pytest.mark.parametrize("bad", [BEL, BACKSPACE, DEL, bytes([0]), bytes([27])])
def test_control_byte_in_tracked_text_fails(tmp_path, bad):
    r = _repo(tmp_path, {"README.md": b"# Title\nholds " + bad + b" text\n"})
    errs = th.check(r, EMPTY_BASE)
    assert len(errs) == 1 and errs[0].startswith("README.md: 1 control byte")


def test_tab_lf_cr_are_allowed(tmp_path):
    r = _repo(tmp_path, {"a.md": b"a\tb\r\nc\n"})
    assert th.check(r, EMPTY_BASE) == []


def test_baseline_pins_count_and_new_occurrences_fail(tmp_path):
    r = _repo(tmp_path, {"a.py": BACKSPACE * 2, "b.py": BEL})
    base = {**EMPTY_BASE, "control_bytes": {"a.py": {"8": 2}}}
    errs = th.check(r, base)
    assert len(errs) == 1 and errs[0].startswith("b.py")          # new file fails
    base = {**EMPTY_BASE, "control_bytes": {"a.py": {"8": 1}, "b.py": {"7": 1}}}
    assert any(e.startswith("a.py") for e in th.check(r, base))     # count rose
    base = {**EMPTY_BASE, "control_bytes": {"a.py": {"8": 3}, "b.py": {"7": 1}}}
    assert any("lower" in e for e in th.check(r, base))             # baseline stale


def test_byte_swap_with_same_count_fails(tmp_path):
    """One 0x08 removed and one 0x0c added keeps the per-file count; it must still fail."""
    r = _repo(tmp_path, {"a.py": BACKSPACE * 3 + bytes([12])})
    base = {**EMPTY_BASE, "control_bytes": {"a.py": {"8": 4}}}
    errs = th.check(r, base)
    assert any("0x0c" in e and "allows 0" in e for e in errs)
    assert any("0x08" in e and "baseline pins 4" in e for e in errs)
    assert th.check(r, {**EMPTY_BASE, "control_bytes": {"a.py": {"8": 3, "12": 1}}}) == []


def test_binary_extensions_skipped(tmp_path):
    r = _repo(tmp_path, {"x.png": BEL * 5})
    assert th.check(r, EMPTY_BASE) == []


def test_control_char_in_decoded_json_string_fails(tmp_path):
    row = {"id": "INC-1", "title": "bad" + chr(7) + "title"}   # JSON-escaped on disk, invisible to the raw scan
    r = _repo(tmp_path, {}, rows=[row])
    errs = th.check(r, EMPTY_BASE)
    assert errs == ["data/incidents.json INC-1:title: new control character (not in the pinned baseline)"]


def _mojibake(good: str) -> str:
    return good.encode("utf-8").decode("cp1252")


GOOD = ["OpenVINO" + chr(0x2122), "caf" + chr(0xE9), "Z" + chr(0xFC) + "rich", "se" + chr(0xF1) + "or",
        "S" + chr(0xE3) + "o Paulo", chr(0x4E2D) + chr(0x6587), "na" + chr(0xEF) + "ve"]


@pytest.mark.parametrize("good", GOOD)
def test_detector_controls_correct_text_passes_and_twin_fails(good):
    assert th.mojibake_kind(good) is None
    twin = _mojibake(good)
    assert twin != good
    assert th.mojibake_kind(twin) == "utf8-as-cp1252"


def test_new_mojibake_row_fails_and_pinned_one_passes(tmp_path):
    row = {"id": "INC-9", "references": [{"title": _mojibake("OpenVINO" + chr(0x2122))}]}
    r = _repo(tmp_path, {}, rows=[row])
    assert th.check(r, EMPTY_BASE) == ["data/incidents.json INC-9:references: new mojibake (not in the pinned baseline)"]
    assert th.check(r, {**EMPTY_BASE, "mojibake_fields": ["INC-9:references"]}) == []
    # fixed upstream but still pinned -> baseline must shrink
    assert th.check(_repo(tmp_path / "x", {}, rows=[]), {**EMPTY_BASE, "mojibake_fields": ["INC-9:references"]})
