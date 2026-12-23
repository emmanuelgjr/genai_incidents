"""The site's feed, sitemap and label-basis fields."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

import gen_docs_core_data as core
import gen_site_feeds as feeds

ROOT = Path(__file__).resolve().parents[1]
ATOM = "{http://www.w3.org/2005/Atom}"


def row(n, **kw):
    base = {"id": f"INC-{n:05d}", "title": f"Case {n}", "date": "2026-01-02", "year": 2026,
            "added": "2026-02-01", "tier": "landmark"}
    return {**base, **kw}


def test_feed_keeps_only_standing_landmark_rows_newest_first():
    rows = [
        row(1, added="2026-01-01"),
        row(2, added="2026-03-01"),
        row(3, added="2026-04-01", tier="feed"),
        row(4, added="2026-04-01", status="retracted"),
        row(5, added="2026-04-01", status="unverified"),
        row(6, added="2026-02-01", status="disputed"),
    ]
    assert [r["id"] for r in feeds.feed_rows(rows)] == ["INC-00002", "INC-00006", "INC-00001"]


def test_feed_is_well_formed_and_escapes_titles():
    xml = feeds.build_feed([row(1, title='<script>alert("x")</script> & co')])
    entry = ET.fromstring(xml).find(f"{ATOM}entry")
    assert entry.find(f"{ATOM}title").text == '<script>alert("x")</script> & co'
    assert entry.find(f"{ATOM}link").get("href").endswith("#id=INC-00001")
    assert "<script" not in xml


def test_sitemap_lists_home_and_each_year_once():
    xml = feeds.build_sitemap([row(1), row(2), row(3, year=2024)], "2026-12-20")
    locs = [e.text for e in ET.fromstring(xml).iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
    assert locs == [feeds.SITE, f"{feeds.SITE}incidents/2026.html", f"{feeds.SITE}incidents/2024.html"]


def test_core_payload_reports_how_each_label_was_set(tmp_path, monkeypatch):
    slim = {"incidents": [row(1, severity="Medium", attack_vector="rce"), row(2, severity="High")]}
    full = [
        {"id": "INC-00001", "label_method": {"severity": "default", "attack_vector": "rule"}},
        {"id": "INC-00002"},
    ]
    (tmp_path / "min.json").write_text(json.dumps(slim), encoding="utf-8")
    (tmp_path / "full.json").write_text(json.dumps(full), encoding="utf-8")
    full = core.load_full_rows(tmp_path / "full.json")
    monkeypatch.setattr(core, "SRC", tmp_path / "min.json")
    monkeypatch.setattr(core, "DOCS_DATA", tmp_path)
    monkeypatch.setattr(core, "CORE_OUT", tmp_path / "core.json")
    monkeypatch.setattr(core, "DETAIL_DIR", tmp_path / "detail")
    monkeypatch.setattr(core, "load_full_rows", lambda: full)
    assert core.main() == 0
    one, two = json.loads((tmp_path / "core.json").read_text(encoding="utf-8"))["incidents"]
    assert (one["severity_basis"], one["vector_basis"]) == ("default", "rule")
    assert "severity_basis" not in two and "vector_basis" not in two


@pytest.mark.parametrize("ids, want", [
    (["AIID-12", "OECD-AIM-2024-01-01-ab12"], "AI Incident Database"),
    (["CVE-2025-1", "AVID-2025-R1"], "Security advisories"),
    (["GHSA-aaaa-bbbb-cccc"], "Security advisories"),
    (["OECD-AIM-2024-01-01-ab12"], "OECD AI Incidents"),
    (["AIAAIC1953"], "AIAAIC"),
    (["ATLAS-AML.CS0036"], "Research and other"),
    ([], "Research and other"),
])
def test_each_entry_gets_one_source_group(ids, want):
    assert core.source_group(ids) == want


def test_every_recording_has_a_still_image():
    page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    pairs = re.findall(r'<img src="([^"]+)" data-gif="([^"]+)"', page)
    assert len(pairs) == 4
    for still, gif in pairs:
        assert (ROOT / "docs" / still).is_file() and (ROOT / "docs" / gif).is_file()
