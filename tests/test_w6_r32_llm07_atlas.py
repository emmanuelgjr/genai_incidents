"""W6 / audit R32: OWASP LLM07 (2026: Misinformation) must not map to MITRE ATLAS
AML.T0058 "Publish Poisoned Models" or its 2026.07+ successor AML.T0115.001, in ANY emitter.

The cell was wrong on 30 of 30 judged rows
(docs/audits/repo-audit-2026-12/W6-R32-sample-2026-12-04.md). Emitters covered:
merge_and_dedupe.LLM_TO_ATLAS (+ fill_taxonomy end to end, translation included),
parse_existing.LLM_TO_ATLAS, scrape_aiid.TAXONOMY_RULES (and map_taxonomy end to end, and the weekly refresh's
ingest_aiid_snapshot.build_entry that imports it),
ingest_external.ATLAS_TECH_TO_LLM (the reverse direction), the committed AIID ingest
file, and the built corpus.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import atlas_pin  # noqa: E402
import ingest_external  # noqa: E402
import merge_and_dedupe as mad  # noqa: E402
import parse_existing as pe  # noqa: E402
import scrape_aiid  # noqa: E402

OLD = "AML.T0058"
# The banned set follows the committed translation table, so a re-pin that renames
# AML.T0115.001 again keeps the test pointed at the right id.
BANNED = {OLD, atlas_pin.load_translations()[OLD], "AML.T0115.001"}


def test_banned_set_is_the_publish_poisoned_models_family():
    assert BANNED == {"AML.T0058", "AML.T0115.001"}


def test_merge_table_and_fill_taxonomy_do_not_emit_it_for_llm07():
    assert not BANNED & set(mad.LLM_TO_ATLAS.get("LLM07", []))
    e = mad.fill_taxonomy({"owasp_llm": ["LLM07"], "owasp_asi": [], "mitre_atlas": []})
    assert not BANNED & set(e["mitre_atlas"]), e["mitre_atlas"]


def test_legacy_table_does_not_emit_it_for_llm07():
    assert not BANNED & set(pe.LLM_TO_ATLAS.get("LLM07", []))
    atlas, _nist = pe.derive_atlas_and_nist(["LLM07"], [], "")
    assert not BANNED & set(atlas), atlas


def test_aiid_rules_do_not_emit_it():
    hits = [p for p, _llm, _asi, atlas, _v in scrape_aiid.TAXONOMY_RULES if BANNED & set(atlas)]
    assert not hits, hits
    tx = scrape_aiid.map_taxonomy({"title": "Chatbot hallucinated citations; deepfake misinformation",
                                   "description": "election disinformation"})
    assert "LLM07" in tx["owasp_llm"] and not BANNED & set(tx["mitre_atlas"]), tx


def test_reverse_map_does_not_send_it_to_llm07():
    bad = {t: c for t, c in ingest_external.ATLAS_TECH_TO_LLM.items() if t in BANNED and "LLM07" in c}
    assert not bad, bad


def test_committed_aiid_ingest_file_carries_no_rule_output_of_it():
    rows = json.loads((ROOT / "ingest" / "aiid_full.json").read_text(encoding="utf-8"))
    hits = [r["source_id"] for r in rows if BANNED & set(r.get("mitre_atlas") or [])]
    assert not hits, hits


def test_corpus_carries_it_only_where_a_source_said_so():
    """A row may still carry AML.T0115.001 if a source supplied it (a real poisoned-model
    publication); a table- or rule-derived one is this defect coming back."""
    rows = json.loads((ROOT / "data" / "incidents.json").read_text(encoding="utf-8"))["incidents"]
    bad = []
    for e in rows:
        atlas = e.get("mitre_atlas") or []
        methods = (e.get("label_method") or {}).get("mitre_atlas")
        for i, t in enumerate(atlas):
            if t in BANNED and (not isinstance(methods, list) or methods[i] != "source-provided"):
                bad.append((e["id"], t, methods[i] if isinstance(methods, list) else None))
    assert not bad, bad[:10]


def test_aiid_snapshot_ingest_path_does_not_emit_it():
    """The weekly refresh's AIID path (ingest_aiid_snapshot.build_entry, which imports
    scrape_aiid's rules) must regenerate ingest/aiid_full.json without the id, so the one-off
    re-derivation (scripts/audit/w6_r32_aiid_rule_rederive.py) is never needed again."""
    sys.path.insert(0, str(ROOT))
    import ingest_aiid_snapshot as ias

    row = {"incident_id": "999999", "date": "2026-12-01",
           "title": "Chatbot hallucinated legal citations in a court filing",
           "description": "A model hallucinated case law."}
    # kept through the continuity branch (an id already in the corpus), as on a real re-ingest
    entry, _relevant, _kept = ias.build_entry(row, {}, {}, {999999})
    assert entry is not None
    assert "LLM07" in entry["owasp_llm"] and not BANNED & set(entry["mitre_atlas"]), entry["mitre_atlas"]
