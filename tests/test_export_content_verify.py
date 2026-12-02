"""R22: verify_all re-derives export content from the corpus and can require trees (M20, M21)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import export_integrity as ei  # noqa: E402

ROWS = [
    {"id": "INC-1", "cve_ids": ["CVE-2024-0001"]},
    {"id": "INC-2", "cve_ids": ["CVE-2024-0002", "CVE-2024-0003"], "rejected_cve_ids": ["CVE-2024-0003"]},
    {"id": "INC-3"},
    {"id": "INC-4", "status": "retracted", "cve_ids": ["CVE-2024-0009"]},
]
STANDING = ["INC-1", "INC-2", "INC-3"]
VULNS = ["CVE-2024-0001", "CVE-2024-0002"]


def _objects(ids=STANDING, vulns=VULNS):
    return ([{"type": "identity", "name": "x"}]
            + [{"type": "x-genai-incident", "x_incident_id": i} for i in ids]
            + [{"type": "vulnerability", "name": v} for v in vulns])


def _tree(root: Path, ids=STANDING, vulns=VULNS, misp_ids=STANDING):
    (root / "data").mkdir(parents=True)
    (root / "data" / "incidents.json").write_text(json.dumps({"incidents": ROWS}), encoding="utf-8")
    (root / "data" / "stats.json").write_text(json.dumps({"incident_count": 3}), encoding="utf-8")
    (root / "docs" / "data").mkdir(parents=True)
    (root / "docs" / "data" / "incidents.stix.json").write_text(
        json.dumps({"type": "bundle", "objects": _objects(ids, vulns)}), encoding="utf-8")
    coll = root / "docs" / "taxii2" / "api" / "collections" / "c1"
    coll.mkdir(parents=True)
    (coll / "objects.json").write_text(json.dumps({"objects": _objects(ids, vulns)}), encoding="utf-8")
    (root / "docs" / "misp").mkdir(parents=True)
    attrs = [{"Tag": [{"name": ei.INCIDENT_TAG_PREFIX + i + '"'}]} for i in misp_ids]
    (root / "docs" / "misp" / "ev1.json").write_text(json.dumps({"Event": {"Attribute": attrs}}), encoding="utf-8")
    (root / "docs" / "misp" / "manifest.json").write_text("{}", encoding="utf-8")
    return root


def test_consistent_tree_is_clean(tmp_path):
    assert ei.export_content_errors(_tree(tmp_path), {"docs/data", "docs/taxii2", "docs/misp"}) == []


def test_m21_sdo_removed_from_stix_and_taxii_fails_even_if_sums_were_regenerated(tmp_path):
    r = _tree(tmp_path, ids=STANDING[:-1])           # sums are not consulted at all by this check
    errs = ei.export_content_errors(r)
    assert len(errs) == 2 and all("2 x-genai-incident SDO(s)" in e and "INC-3" in e for e in errs)


def test_extra_sdo_and_duplicate_fail(tmp_path):
    errs = ei.export_content_errors(_tree(tmp_path, ids=STANDING + ["INC-4"]))     # a retracted row leaked in
    assert errs and "extra ['INC-4']" in errs[0]
    errs = ei.export_content_errors(_tree(tmp_path / "d", ids=STANDING + ["INC-1"]))
    assert errs and "distinct" in errs[0]


def test_vulnerability_sdo_missing_or_rejected_cve_present_fails(tmp_path):
    assert any("vulnerability SDO set differs" in e for e in ei.export_content_errors(_tree(tmp_path, vulns=VULNS[:1])))
    errs = ei.export_content_errors(_tree(tmp_path / "d", vulns=VULNS + ["CVE-2024-0003"]))   # rejected CVE must not ship
    assert any("CVE-2024-0003" in e for e in errs)


def test_misp_incident_id_set_must_match(tmp_path):
    errs = ei.export_content_errors(_tree(tmp_path, misp_ids=STANDING[:2]))
    assert len(errs) == 1 and errs[0].startswith("docs/misp") and "missing ['INC-3']" in errs[0]


def test_stats_incident_count_disagreement_fails(tmp_path):
    r = _tree(tmp_path)
    (r / "data" / "stats.json").write_text(json.dumps({"incident_count": 4}), encoding="utf-8")
    assert ei.export_content_errors(r)


def test_m20_required_trees_missing_fails_but_unrequired_subset_passes(tmp_path):
    r = _tree(tmp_path)
    import shutil
    shutil.rmtree(r / "docs" / "taxii2")
    shutil.rmtree(r / "docs" / "misp")
    assert ei.export_content_errors(r) == []                                  # subset passes without --require
    errs = ei.export_content_errors(r, {"docs/data", "docs/taxii2", "docs/misp"})
    assert any(e.startswith("docs/taxii2") for e in errs) and any(e.startswith("docs/misp") for e in errs)
    errs = ei.verify_all(r, require=("docs/data", "docs/taxii2", "docs/misp"))
    assert any("docs/taxii2: required tree is missing" in e for e in errs)
    assert any("docs/misp: required tree is missing" in e for e in errs)


def test_required_docs_data_needs_the_stix_bundle(tmp_path):
    r = _tree(tmp_path)
    (r / "docs" / "data" / "incidents.stix.json").unlink()
    assert ei.export_content_errors(r) == []
    assert any("incidents.stix.json: missing" in e for e in ei.export_content_errors(r, {"docs/data"}))


def test_unknown_required_tree_name_is_an_error(tmp_path):
    assert any("unknown tree" in e for e in ei.verify_all(_tree(tmp_path), require=("docs/typo",)))


def test_workflows_require_all_three_trees():
    root = Path(__file__).resolve().parents[1]
    for rel in (".github/workflows/pages.yml", ".github/workflows/release-assets.yml"):
        t = (root / rel).read_text(encoding="utf-8")
        assert "verify_data_integrity.py --require docs/data,docs/taxii2,docs/misp" in t, rel
