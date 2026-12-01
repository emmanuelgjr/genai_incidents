"""WS2-T1 / invariant 8: the ATLAS benchmark gate.

Every check here is paired with the input that makes it fail (working agreement
6): the gate is shown to fire on deliberately degraded heuristics, the doc-drift
check on a tampered page, and the fingerprint check on a different pin. Runs
in-process under the autouse D145 network guard; the benchmark reads only
committed files.
"""

from __future__ import annotations

import copy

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


def test_gold_is_never_an_input(head):
    """The vacuous build would feed MITRE's ids back in. The text rows carry none,
    and every label field is blanked before the heuristic sees the row."""
    gold, _ = b.load_gold()
    overlap, text_rows, pub_rows, _ = b.load_inputs(gold)
    for cs in overlap:
        stripped = b._strip_all_labels(text_rows[cs], keep_vector=False)
        for f in ("mitre_atlas", "mitre_atlas_tactics", "owasp_llm", "owasp_asi", "nist_ai_rmf"):
            assert stripped[f] == []
        assert stripped["attack_vector"] == ""
        withheld = b.run_merge_owasp(pub_rows[cs])
        assert set(withheld["mitre_atlas"]) <= set(pub_rows[cs].get("mitre_atlas") or [])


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


def test_gate_fires_when_merge_table_is_emptied(baseline):
    saved = dict(mad.LLM_TO_ATLAS)
    errs = _fails(baseline, mad.LLM_TO_ATLAS.clear, lambda: mad.LLM_TO_ATLAS.update(saved))
    assert any(e.startswith("invariant 8: merge_owasp") for e in errs), errs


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
