"""R11: the drift and release-tense sweeps cover every live doc (mutants M11, M13b, M34, M35)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import check_live_docs as cld  # noqa: E402
import check_stats_drift as drift  # noqa: E402

ROOT = cld.ROOT
BASE = json.loads((ROOT / cld.BASELINE).read_text(encoding="utf-8"))


def _mutate(rel: str, sentence: str, is_notes=False):
    """Findings for the live doc with `sentence` inserted before its first '## ' (as the audit mutants do)."""
    text = (ROOT / rel).read_text(encoding="utf-8")
    i = text.find("\n## ")
    mut = text[:i] + "\n" + sentence + "\n" + text[i:] if i != -1 else text + "\n" + sentence + "\n"
    found = cld.collect(ROOT)
    found[rel] = dict(cld.findings_for_text(mut, is_notes))
    return cld.compare(found, BASE)


def test_real_tree_is_clean_against_baseline():
    assert cld.check(ROOT) == []


def test_live_file_list_covers_every_named_surface():
    names = {r for r, _ in cld.live_files(ROOT)}
    for want in ("README.md", "NOTICE-DATA", "INCLUSION.md", ".reuse/dep5", "docs/DATA_DICTIONARY.md",
                 "docs/SOURCE_LICENSES.md", "docs/TAXONOMIES.md", "docs/VERSIONING.md", "docs/DATASHEET.md"):
        assert want in names
    assert any(n.startswith("docs/releases/v") for n in names)          # the latest release notes
    assert not any("audits" in n or n in ("CHANGELOG.md", "PROGRESS.md", "CORRECTIONS.md") for n in names)


def test_m11_unseparated_total_fails_in_readme_via_drift_sweep():
    errs = drift.check_unmarked_totals("README.md", "The dataset holds 16123 incidents.\n")
    assert errs and "16123" in errs[0]
    assert drift.check_unmarked_totals("README.md", "INC-16123 and 2026 incidents and 1234 rows.\n") == []


def test_m11_unseparated_total_fails_in_live_doc_sweep():
    errs = _mutate("docs/DATA_DICTIONARY.md", "The dataset holds 16123 incidents.")
    assert len(errs) == 1 and "16123" in errs[0]


def test_m13b_next_release_in_data_dictionary_fails():
    errs = _mutate("docs/DATA_DICTIONARY.md", "The TAXII 2.1 server will be added in the next release.")
    assert len(errs) == 1 and "next release" in errs[0] and errs[0].startswith("docs/DATA_DICTIONARY.md")


def test_m34_stale_total_in_data_dictionary_fails():
    errs = _mutate("docs/DATA_DICTIONARY.md", "The corpus holds 15,780 incidents (stale).")
    assert len(errs) == 1 and "15,780" in errs[0]


def test_m35_stale_total_in_source_licenses_fails():
    errs = _mutate("docs/SOURCE_LICENSES.md", "The corpus holds 15,780 incidents (stale).")
    assert len(errs) == 1 and "15,780" in errs[0]


def test_swapping_one_baselined_literal_for_another_still_fails():
    found = cld.collect(ROOT)
    f = dict(found["docs/DATA_DICTIONARY.md"])
    f.pop("group:3,767")
    f["group:3,958"] = 1
    found["docs/DATA_DICTIONARY.md"] = f
    errs = cld.compare(found, BASE)
    assert any("3,958" in e for e in errs) and any("3,767" in e and "fixed" in e for e in errs)


def test_release_phrases_and_markers():
    c = cld.findings_for_text("a +main label, DRAFT, not yet in a PyPI release, next release\n")
    assert set(c) == {"phrase:+main", "phrase:DRAFT", "phrase:not yet in a pypi release", "phrase:next release"}
    # marker-wrapped totals are the sanctioned form and are not findings
    assert not cld.findings_for_text("holds <!-- stats:incident_count -->15,999<!-- /stats:incident_count --> incidents\n")
    # release notes may discuss +main and quote totals, but not promise a next release
    n = cld.findings_for_text("labels read +main; 15,999 rows; ships in the next release\n", is_notes=True)
    assert set(n) == {"phrase:next release"}


CARD_MUTANT = "The TAXII 2.1 server ships in the next release; the LLM rewrite is not yet in a PyPI release."


def test_hf_card_source_is_swept_for_release_tense():
    import export_huggingface
    assert cld.check_card(export_huggingface.CARD) == []
    errs = cld.check_card(export_huggingface.CARD + " " + CARD_MUTANT)
    assert len(errs) == 2 and any("next release" in e for e in errs) and any("pypi release" in e for e in errs)


def test_hf_card_mutant_fails_the_drift_gate_end_to_end(monkeypatch):
    import export_huggingface
    monkeypatch.setattr(export_huggingface, "CARD", export_huggingface.CARD + " " + CARD_MUTANT)
    assert drift.main() == 1


def test_wider_release_tense_phrases():
    for phrase in ("the upcoming release", "it will ship in 2.15", "will land in a later cut"):
        assert cld.findings_for_text(phrase + " ", is_notes=True), phrase


# --- FU-CODE W2-F: wrapped phrases and phrases inside stats-marker spans -------------------------
NL = chr(10)


def _phrases(text, is_notes=False, stats=None):
    return {k for k in cld.findings_for_text(text, is_notes, stats) if k.startswith("phrase:")}


def test_w2f_phrase_split_across_a_line_wrap_is_found():
    assert _phrases("This ships in the next" + NL + "release of the dataset.") == {"phrase:next release"}
    assert _phrases("This ships in the next" + NL + "   release of the dataset.") == {"phrase:next release"}
    assert _phrases("> quoted: the next" + NL + "> release will add it.") == {"phrase:next release"}
    assert _phrases("will" + NL + "ship" + NL + "in v9", is_notes=True) == {"phrase:will ship in"}


def test_w2f_wrapped_phrase_counts_like_the_unwrapped_one():
    assert cld.findings_for_text("next release") == cld.findings_for_text("next" + NL + "release")


def test_w2f_phrase_inside_a_stats_marker_span_is_found():
    t = "Count <!-- stats:incident_count -->coming in the next release<!-- /stats:incident_count --> total."
    assert _phrases(t) == {"phrase:next release"}
    assert _phrases(t, is_notes=True) == {"phrase:next release"}
    assert cld.check_card(t) and "next release" in cld.check_card(t)[0]


def test_w2f_marker_span_numbers_are_still_ignored_and_clean_prose_is_clean():
    t = "Holds <!-- stats:incident_count -->15,999<!-- /stats:incident_count --> incidents."
    assert cld.findings_for_text(t) == cld.Counter()
    assert _phrases("The release is next" + NL + "to the other one.") == set()


def test_w2f_docstring_matches_code():
    doc = cld.__doc__
    assert "first three only" not in doc
    # the notes regex omits exactly "+main"
    assert "+main" not in cld.NOTES_PHRASE_RE.pattern and "next release" in cld.NOTES_PHRASE_RE.pattern
    assert "EXCEPT" in doc and "+main" in doc


def test_w2f_phrase_does_not_span_a_paragraph_break():
    assert _phrases("The release is next" + NL + NL + "release: see notes.") == set()
    assert _phrases("is next" + NL + "   " + NL + "release") == set()
    assert _phrases("is next" + NL + "release") == {"phrase:next release"}      # a single wrap still matches


# --- LDS-FIX: a generated `stats:version` span may hold "+main" (D132) ----------------------------
def _tmp_root(tmp_path, readme, version="2.14.0+main"):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "stats.json").write_text(json.dumps({"version": version}), encoding="utf-8")
    (tmp_path / "CHANGELOG.md").write_text("# Changelog\n", encoding="utf-8")
    (tmp_path / "README.md").write_text(readme, encoding="utf-8")
    return tmp_path


def _readme_errors(tmp_path, readme, version="2.14.0+main"):
    return cld.compare(cld.collect(_tmp_root(tmp_path, readme, version)), {})


def test_lds_rendered_version_span_with_plus_main_passes(tmp_path):
    r = "Version <!-- stats:version -->2.14.0+main<!-- /stats:version --> here.\n"
    assert _readme_errors(tmp_path, r) == []


def test_lds_plus_main_outside_a_span_still_fails(tmp_path):
    r = "Version <!-- stats:version -->2.14.0+main<!-- /stats:version --> and 2.14.0+main here.\n"
    errs = _readme_errors(tmp_path, r)
    assert len(errs) == 1 and "+main" in errs[0] and "x1" in errs[0]
    assert "outside any" not in errs[0]


def test_lds_hand_typed_phrase_inside_a_span_still_fails(tmp_path):
    r = "Version <!-- stats:version -->coming in the next release<!-- /stats:version -->.\n"
    errs = _readme_errors(tmp_path, r)
    assert len(errs) == 1 and "next release" in errs[0]


def test_lds_stale_plus_main_span_that_is_not_the_rendered_value_fails(tmp_path):
    r = "Version <!-- stats:version -->2.14.0+main<!-- /stats:version -->.\n"
    errs = _readme_errors(tmp_path, r, version="2.14.0")
    assert len(errs) == 1 and "+main" in errs[0]


def test_lds_without_stats_nothing_is_exempt():
    t = "<!-- stats:version -->2.14.0+main<!-- /stats:version -->"
    assert _phrases(t) == {"phrase:+main"}
    assert _phrases(t, stats={"version": "2.14.0+main"}) == set()
