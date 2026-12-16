"""D189-F1: `corpus` no longer moves when AIID's upstream MIT classification changes.

Refresh PR #141 flipped `corpus` on 57 rows whose only content change was a swapped
`mit-risk-domain:*` tag (AIID re-ran its automated MIT classifier). Every flip was the
row gaining or losing `1-discrimination-and-toxicity`, whose slug contains the ai-harm
keyword "discriminat". The classifier now reads a frozen copy of those tags
(ingest/pins/aiid_mit_domain.json) instead of the live ones.
Evidence: docs/audits/D189-F1-corpus-tag-decouple-2026-12-14.md.

What makes each test fail:
* test_replay_141_*: reading the live MIT tags again (the pre-D189-F1 classifier text).
  Both fixtures are #141's own rows and tags; `_legacy_decision` proves each swap really
  flips under the old text, so the fixtures cannot pass vacuously.
* test_unpinned_record_*: falling back to live MIT tags when a record is not pinned.
* test_non_mit_tags_*: dropping more than the MIT tags (option b).
* test_pin_fails_closed_*: treating a missing or truncated pin as "no MIT text".
* test_pin_matches_its_derivation: any edit to the committed pin, or a regeneration
  from a newer commit (which re-imports upstream reclassification).
* test_pin_is_load_bearing_on_the_committed_build: removing the pin from the classifier
  (option a) and rebuilding; INC-07265 then reads `security`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_aiid_mit_domain_pin as pinmod  # noqa: E402
import merge_and_dedupe as m  # noqa: E402

D1 = "mit-risk-domain:1-discrimination-and-toxicity"
D3 = "mit-risk-domain:3-misinformation"
D7 = "mit-risk-domain:7-ai-system-safety-failures-and-limitations"

# INC-07265 (AIID-41): #141 swapped domain 7 -> 1; corpus went security -> ai-harm.
ROW_41 = {
    "source_ids": ["AIID-41"], "aiid_id": 41,
    "title": "All Image Captions Produced are Violent",
    "description": ("AI Incident Database (AIID) entry #41: All Image Captions Produced are Violent. "
                    "Alleged deployer/developer: Mit Media Lab. See the linked AIID entry for full "
                    "narrative, sourcing, and classification."),
}
TAGS_41_BEFORE = ["ai-post-deployment", "aiid", "airi-navigator", "eu-ai-act-4-minimal-or-no-risk",
                  "intentional", D7]
TAGS_41_AFTER = TAGS_41_BEFORE[:-1] + [D1]
# INC-02296 (AIID-967): #141 swapped domain 1 -> 3; corpus went ai-harm -> security.
ROW_967 = {
    "source_ids": ["AIID-967"], "aiid_id": 967,
    "title": "Amazon and Google AI Allegedly Promote Mein Kampf as 'a True Work of Art' in Search Results",
    "description": ("AI Incident Database (AIID) entry #967: Amazon and Google AI Allegedly Promote Mein "
                    "Kampf as 'a True Work of Art' in Search Results. Alleged deployer/developer: Amazon, "
                    "Google. See the linked AIID entry for full narrative, sourcing, and classification."),
}


def _legacy_decision(entry: dict) -> str:
    """The pre-D189-F1 classifier text: title + description + every live tag."""
    text = ((entry.get("title") or "") + " " + (entry.get("description") or "") + " "
            + " ".join(entry.get("tags") or [])).lower()
    if any(k in text for k in m._SECURITY_KEYWORDS_FOR_CORPUS):
        return "security"
    if any(k in text for k in m._AI_HARM_KEYWORDS):
        return "ai-harm"
    return "security"


@pytest.mark.parametrize("row,before,after,pinned", [
    (ROW_41, TAGS_41_BEFORE, TAGS_41_AFTER, [D1]),
    (ROW_41, TAGS_41_BEFORE, TAGS_41_AFTER, [D7]),
    (ROW_967, ["aiid", D1], ["aiid", D3], [D1]),
    (ROW_967, ["aiid", D1], ["aiid", D3], [D3]),
])
def test_replay_141_tag_swap_holds(row, before, after, pinned):
    old, new = dict(row, tags=before), dict(row, tags=after)
    # The fixture is a genuine #141 flip under the old classifier text ...
    assert _legacy_decision(old) != _legacy_decision(new)
    # ... and corpus now holds across it, whichever domain the pin froze.
    pin = {row["source_ids"][0]: pinned}
    assert m._classify_corpus_with_method(old, pin) == m._classify_corpus_with_method(new, pin)


def test_replay_141_on_the_committed_pin():
    """The same swap against the real pin: AIID-41 was pinned after #141, so it stays ai-harm."""
    old, new = dict(ROW_41, tags=TAGS_41_BEFORE), dict(ROW_41, tags=TAGS_41_AFTER)
    assert _legacy_decision(old) == "security" and _legacy_decision(new) == "ai-harm"
    assert m._classify_corpus(old) == m._classify_corpus(new) == "ai-harm"


def test_unpinned_record_gets_no_mit_text():
    entry = {"source_ids": ["AIID-999999999"], "title": "Some neutral entry", "description": "No keywords.",
             "tags": ["aiid", D1]}
    assert _legacy_decision(entry) == "ai-harm"
    assert m._classify_corpus_with_method(entry, {}) == ("security", "default")
    assert m._classify_corpus_with_method(entry) == ("security", "default")


def test_non_mit_tags_still_read():
    entry = {"source_ids": ["AVID-2023-V024"], "title": "Northpointe COMPAS recidivism risk",
             "description": "No keywords here.", "tags": ["avid", "fairness"]}
    assert m._classify_corpus_with_method(entry, {}) == ("ai-harm", "rule")


def test_pinned_tags_of_every_aiid_member_are_read():
    entry = {"source_ids": ["AIID-1", "AIID-2", "OECD-AIM-x"], "title": "t", "description": "d", "tags": []}
    pin = {"AIID-1": [D7], "AIID-2": [D1]}
    assert m._corpus_tags(entry, pin) == [D1, D7]
    assert m._classify_corpus_with_method(entry, pin) == ("ai-harm", "rule")


def _write_pin(tmp_path, **over):
    d = {"schema": 1, "count": 1, "domains": {"AIID-1": [D1]}}
    d.update(over)
    p = tmp_path / "pin.json"
    p.write_text(json.dumps(d), encoding="utf-8")
    return p


def test_pin_loads(tmp_path):
    assert m._load_aiid_mit_pin(_write_pin(tmp_path)) == {"AIID-1": [D1]}


@pytest.mark.parametrize("over", [
    {"count": 2},                                  # truncated: fewer records than declared
    {"schema": 2},
    {"domains": {"AIID-1": ["discrimination"]}},   # not an mit-risk-domain tag
    {"domains": {"OECD-1": [D1]}},
    {"domains": {"AIID-1": []}},
])
def test_pin_fails_closed_on_malformed(tmp_path, over):
    with pytest.raises(SystemExit, match="D189-F1"):
        m._load_aiid_mit_pin(_write_pin(tmp_path, **over))


def test_pin_fails_closed_when_missing(tmp_path):
    with pytest.raises(SystemExit, match="D189-F1"):
        m._load_aiid_mit_pin(tmp_path / "absent.json")


def test_pin_matches_its_derivation():
    assert pinmod.main(["--check"]) == 0


def test_pin_check_fires_on_an_edited_pin(tmp_path):
    d = json.loads(pinmod.PIN_PATH.read_text(encoding="utf-8"))
    d["domains"]["AIID-41"] = [D7]          # replay #141 in reverse on the pin itself
    p = tmp_path / "edited.json"
    p.write_bytes(pinmod.render(d))
    assert pinmod.main(["--check", "--pin", str(p)]) == 1


def test_pin_is_load_bearing_on_the_committed_build():
    rows = json.loads((ROOT / "data" / "incidents.json").read_text(encoding="utf-8"))["incidents"]
    r = next(x for x in rows if x["id"] == "INC-07265")
    assert r["source_ids"] == ["AIID-41"] and r["corpus"] == "ai-harm"
    entry = {k: r.get(k) for k in ("title", "description", "tags", "source_ids", "cve_ids")}
    assert m._classify_corpus(entry) == "ai-harm"
    assert m._classify_corpus(entry, {}) == "security"   # without the pin (option a)


def _audit_mismatches(acc) -> tuple[set, set]:
    rows = json.loads((ROOT / "data" / "incidents.json").read_text(encoding="utf-8"))["incidents"]
    ov = json.loads((ROOT / "data" / "curation_overrides.json").read_text(encoding="utf-8"))["overrides"]
    keys = {k for k, v in ov.items() if isinstance(v, dict) and "corpus" in v}
    overridden = {r["id"] for r in rows if keys & set(r.get("source_ids") or [])}
    mism = {r["id"] for r in rows if acc.is_aiid(r) and acc.reclassify(r, "HEAD") != r.get("corpus")}
    return mism, overridden


def test_audit_reclassify_reads_the_pin():
    """D189-F1 bounce 1: scripts/audit/aiid_corpus_audit.reclassify() passed no source_ids, so
    it scored every AIID row without the pinned MIT text (204 mismatches instead of 1). Fails on
    any caller-side drop of source_ids or of the pin: only corpus-overridden rows may disagree."""
    sys.path.insert(0, str(ROOT / "scripts" / "audit"))
    import aiid_corpus_audit as acc
    mism, overridden = _audit_mismatches(acc)
    assert mism <= overridden, sorted(mism - overridden)[:10]
    assert "INC-07572" in mism  # the AIID-195 override: the classifier alone says security
