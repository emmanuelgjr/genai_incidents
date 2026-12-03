"""Revoked tombstones (R02/D184 RU-08) vs export_integrity's content check: the Pages job went red on
main because the checker counted the 12 revoked x-genai-incident SDOs as live. Synthetic trees only."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import export_integrity as ei  # noqa: E402
from test_export_content_verify import STANDING, _tree  # noqa: E402

TOMB = {"type": "x-genai-incident", "id": "x-genai-incident--aaaa", "x_incident_id": "INC-9", "revoked": True}
REL = {"type": "relationship", "id": "relationship--bbbb", "revoked": True}
LEDGER_OBJS = [{"id": TOMB["id"], "type": "x-genai-incident", "x_incident_id": "INC-9"},
               {"id": REL["id"], "type": "relationship"}]


def _with(root: Path, extra_objs, ledger=LEDGER_OBJS):
    _tree(root)
    (root / "data" / "feed_withdrawals.json").write_text(
        json.dumps({"withdrawals": [{"objects": ledger}]}), encoding="utf-8")
    for p in [root / "docs/data/incidents.stix.json",
              *(root / "docs/taxii2/api/collections").glob("*/objects.json")]:
        d = json.loads(p.read_text(encoding="utf-8"))
        d["objects"] += extra_objs
        p.write_text(json.dumps(d), encoding="utf-8")
    return root


def test_a_tombstone_matching_ledger_passes(tmp_path):
    assert ei.export_content_errors(_with(tmp_path, [TOMB, REL]), {"docs/data", "docs/taxii2", "docs/misp"}) == []


def test_b_tombstone_not_in_ledger_fails(tmp_path):
    stray = {**REL, "id": "relationship--zzzz"}
    errs = ei.export_content_errors(_with(tmp_path, [TOMB, REL, stray]))
    assert errs and all("not in ledger ['relationship--zzzz']" in e for e in errs) and len(errs) == 2


def test_b2_ledger_object_missing_from_export_fails(tmp_path):
    assert any("missing ['relationship--bbbb']" in e for e in ei.export_content_errors(_with(tmp_path, [TOMB])))


def test_c_live_extra_incident_still_fails(tmp_path):
    live = {"type": "x-genai-incident", "id": "x-genai-incident--cccc", "x_incident_id": "INC-77"}
    errs = ei.export_content_errors(_with(tmp_path, [TOMB, REL, live]))
    assert errs and all("extra ['INC-77']" in e for e in errs)


def test_d_id_both_revoked_and_standing_fails(tmp_path):
    both = {**TOMB, "id": "x-genai-incident--dddd", "x_incident_id": STANDING[0]}
    errs = ei.export_content_errors(_with(tmp_path, [TOMB, REL, both],
                                          LEDGER_OBJS + [{"id": both["id"], "type": "x-genai-incident"}]))
    assert errs and all("both revoked and standing" in e and STANDING[0] in e for e in errs)
