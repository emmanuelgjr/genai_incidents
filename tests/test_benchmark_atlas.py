"""WS2-T1 / invariant 8: the ATLAS benchmark gate.

Every check here is paired with the input that makes it fail (working agreement
6): the gate is shown to fire on deliberately degraded heuristics, the doc-drift
check on a tampered page, and the fingerprint check on a different pin. Runs
in-process under the autouse D145 network guard; the benchmark reads only
committed files.
"""

from __future__ import annotations

import copy
import json
import re

import pytest

import benchmark_atlas as b
import merge_and_dedupe as mad
import parse_existing as pe


@pytest.fixture(scope="module")
def baseline():
    return b._load_json(b.BASELINE_PATH)


@pytest.fixture(scope="module")
def head():
    return b.run()


def test_check_passes_at_head(capsys):
    assert b.main(["--check"]) == 0
    assert "gate OK" in capsys.readouterr().out


_TECH_ID = re.compile(r"AML\.T\d{4}(?:\.\d{3})?")


def _leaks(gold, text_rows, pub_rows, overlap):
    """Every (case study, system, id) where an ATLAS technique id -- gold or not --
    appears anywhere in the object a heuristic receives. Scans the serialized
    input, so a leak through ANY field (labels, tags, description) is caught."""
    found = []
    for cs in overlap:
        for name, inp in (("merge_text", b.merge_text_input(text_rows[cs])),
                          ("merge_as_ingested", b.merge_text_input(text_rows[cs], keep_vector=True)),
                          ("merge_owasp/legacy_owasp", b.merge_owasp_input(pub_rows[cs]))):
            for t in sorted(set(_TECH_ID.findall(json.dumps(inp)))):
                found.append((cs, name, t, t in gold[cs]))
    return found


def test_no_gold_id_reaches_a_heuristic_input():
    """No technique id appears in any heuristic input. This does NOT show the OWASP
    inputs are independent of MITRE (curated codes; see LABEL_QUALITY.md), only
    that no id is passed through."""
    gold, _ = b.load_gold()
    overlap, text_rows, pub_rows, _ = b.load_inputs(gold)
    assert _leaks(gold, text_rows, pub_rows, overlap) == []


def test_leak_check_fires_when_atlas_is_not_withheld(monkeypatch):
    """Fire-proof 1: undo the withholding of mitre_atlas on the published row."""
    gold, _ = b.load_gold()
    overlap, text_rows, pub_rows, _ = b.load_inputs(gold)
    monkeypatch.setattr(b, "merge_owasp_input", lambda row: copy.deepcopy(row))
    leaks = _leaks(gold, text_rows, pub_rows, overlap)
    assert any(is_gold for *_, is_gold in leaks), leaks[:5]


def test_leak_check_fires_on_one_injected_gold_id():
    """Fire-proof 2: one gold id smuggled into one text row's description."""
    gold, _ = b.load_gold()
    overlap, text_rows, pub_rows, _ = b.load_inputs(gold)
    cs = overlap[0]
    tid = sorted(gold[cs])[0]
    text_rows = dict(text_rows)
    text_rows[cs] = dict(text_rows[cs], description=text_rows[cs]["description"] + " uses " + tid)
    assert _leaks(gold, text_rows, pub_rows, overlap) == [
        (cs, "merge_text", tid, True), (cs, "merge_as_ingested", tid, True)]


def test_benchmark_call_matches_the_build(head):
    """Independent route: step 4c's fill_taxonomy only ever ADDS ids, so whatever the
    benchmark's re-run of it predicts must already be on the shipped row. Fails if the
    benchmark drifted from the build's code path."""
    for cs in head["overlap"]:
        assert set(head["preds"]["merge_owasp"][cs]) <= set(head["preds"]["published"][cs]), cs


def test_overlap_and_exclusions_account_for_every_case_study(head):
    gold, _ = b.load_gold()
    assert set(head["overlap"]) | {k for k in head["excluded"] if k in gold} == set(gold)
    assert not set(head["overlap"]) & set(head["excluded"])


def _fails(baseline, mutate, restore):
    mutate()
    try:
        return b.check_gate(b.run(), baseline)
    finally:
        restore()


def test_gate_fires_when_one_merge_cell_is_dropped(baseline):
    saved = mad.LLM_TO_ATLAS["LLM01"]
    errs = _fails(baseline, lambda: mad.LLM_TO_ATLAS.pop("LLM01"),
                  lambda: mad.LLM_TO_ATLAS.__setitem__("LLM01", saved))
    assert any("merge_text parent micro_f1" in e for e in errs), errs
    assert b.check_gate(b.run(), baseline) == []  # restored


# Measured at the ATLAS 2026.11 baseline (RCF-F2, 2026-12-16): emptying
# LLM_TO_ATLAS alone drops merge_owasp parent micro F1 by 1.88 points, BELOW the
# 2-point tolerance (on the 2026.10 trees it was 2.33, 0.1969 -> 0.1736, so the old
# version of this test asserted merge_owasp fired). The +/-0.05 pin catches a TP
# change (~0.3 pt) but not a single FP or FN (~0.03 pt). Re-pinned 1.88 -> 1.81 on 2026-12-23
# (plan U4: one benchmark row lost a default LLM04). Detection of "the LLM table is gone" now rests
# on merge_text; merge_owasp still fires when both OWASP->ATLAS tables are emptied.
_SINGLE_TABLE_MERGE_OWASP_DROP_PT = 1.81


def _emptied(baseline, *tables):
    saved = [dict(t) for t in tables]
    for t in tables:
        t.clear()
    try:
        res = b.run()
    finally:
        for t, s in zip(tables, saved):
            t.update(s)
    return res, b.check_gate(res, baseline)


def test_gate_fires_when_merge_table_is_emptied(baseline):
    res, errs = _emptied(baseline, mad.LLM_TO_ATLAS)
    assert errs, "emptying LLM_TO_ATLAS must fail the gate"
    assert all(e.startswith("invariant 8: merge_text") for e in errs), errs
    assert any("merge_text parent micro_f1" in e for e in errs), errs
    # merge_owasp alone no longer resolves this mutation; pin the measured margin so a
    # re-baseline that moves it (either way) is visible here, not silent.
    drop = (baseline["gated"]["merge_owasp"]["parent"]["micro_f1"]
            - b.gated_metrics(res)["merge_owasp"]["parent"]["micro_f1"]) * 100
    assert drop < b.TOLERANCE_POINTS, drop
    assert drop == pytest.approx(_SINGLE_TABLE_MERGE_OWASP_DROP_PT, abs=0.05), drop
    assert b.check_gate(b.run(), baseline) == []  # restored


def test_gate_fires_on_merge_owasp_when_both_owasp_tables_are_emptied(baseline):
    _, errs = _emptied(baseline, mad.LLM_TO_ATLAS, mad.ASI_TO_ATLAS)
    owasp = [e for e in errs if e.startswith("invariant 8: merge_owasp")]
    assert any("merge_owasp parent micro_f1" in e for e in owasp), errs
    assert any("merge_owasp exact micro_f1" in e for e in owasp), errs
    assert b.check_gate(b.run(), baseline) == []  # restored


def test_gate_fires_when_classifier_breaks(baseline, monkeypatch):
    monkeypatch.setattr(mad, "classify_attack_vector", lambda text: None)
    errs = b.check_gate(b.run(), baseline)
    assert any("merge_text exact micro_f1" in e for e in errs), errs


def test_gate_fires_when_legacy_table_is_emptied(baseline):
    saved = dict(pe.LLM_TO_ATLAS)
    errs = _fails(baseline, pe.LLM_TO_ATLAS.clear, lambda: pe.LLM_TO_ATLAS.update(saved))
    assert any(e.startswith("invariant 8: legacy_owasp") for e in errs), errs


def test_gate_tolerates_two_points_exactly(head, baseline):
    """The boundary: 2.0 points down passes, just over fails."""
    for delta, should_fail in ((0.02, False), (0.0201, True)):
        fake = copy.deepcopy(baseline)
        fake["gated"]["legacy_owasp"]["exact"]["micro_f1"] = round(
            b.gated_metrics(head)["legacy_owasp"]["exact"]["micro_f1"] + delta, 4)
        errs = b.check_gate(head, fake)
        assert bool(errs) is should_fail, (delta, errs)


def test_gate_refuses_a_different_pin_or_case_set(head, baseline):
    fake = copy.deepcopy(baseline)
    fake["atlas_version"] = "1999.01"
    assert any("ground truth changed" in e for e in b.check_gate(head, fake))
    fake = copy.deepcopy(baseline)
    fake["case_studies"] = fake["case_studies"][:-1]
    assert any("case-study set differs" in e for e in b.check_gate(head, fake))


def test_doc_drift_is_detected(tmp_path, monkeypatch, capsys):
    doc = b.DOC_PATH.read_text(encoding="utf-8")
    tampered = tmp_path / "LABEL_QUALITY.md"
    # alter one generated figure inside the block
    i = doc.index(b.BEGIN)
    j = doc.index("| merge_text | yes |", i)
    tampered.write_text(doc[:j] + doc[j:].replace("| merge_text | yes | ", "| merge_text | yes | 9", 1),
                        encoding="utf-8")
    monkeypatch.setattr(b, "DOC_PATH", tampered)
    assert b.main(["--check"]) == 1
    assert "generated block is stale" in capsys.readouterr().out


def test_one_pass_rebaseline_leaves_check_green(tmp_path, monkeypatch, capsys):
    """The command the gate's own failure message prescribes
    (`--write-baseline --write-docs`) must leave `--check` green in ONE pass. Before
    the RCF-F2 fix the doc block was rendered before the new baseline was written,
    so it embedded the OLD baseline and `--check` reported the block stale."""
    stale = copy.deepcopy(b._load_json(b.BASELINE_PATH))
    stale["atlas_version"], stale["measured"] = "1999.01", "1999-01-01"
    for levels in stale["gated"].values():
        for cell in levels.values():
            for k in cell:
                cell[k] = round(cell[k] + 0.01, 4)
    bp, dp = tmp_path / "baseline.json", tmp_path / "LABEL_QUALITY.md"
    bp.write_text(json.dumps(stale), encoding="utf-8")
    dp.write_text(b.DOC_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setattr(b, "BASELINE_PATH", bp)
    monkeypatch.setattr(b, "DOC_PATH", dp)
    assert b.main(["--write-baseline", "--write-docs"]) == 0
    capsys.readouterr()
    assert b.main(["--check"]) == 0, capsys.readouterr().out
    assert "1999.01" not in dp.read_text(encoding="utf-8")


def test_missing_input_is_exit_2(tmp_path, monkeypatch):
    monkeypatch.setattr(b, "ATLAS_FULL_PATH", tmp_path / "absent.json")
    assert b.main([]) == 2


def test_unarmed_metrics_are_labelled(head):
    """A metric whose baseline is <= the tolerance cannot fail the gate; the page must
    say so rather than let it read as protection."""
    block = b.render_block(head)
    base = b._load_json(b.BASELINE_PATH)
    for s in b.GATED:
        for lv in b.LEVELS:
            for m in ("micro_f1", "macro_f1"):
                v = base["gated"][s][lv][m]
                row = next(line for line in block.splitlines() if line.startswith(f"| {s} | {lv} | {m} |"))
                assert row.endswith("| **no** |") == (v * 100 <= base["tolerance_points"]), row
