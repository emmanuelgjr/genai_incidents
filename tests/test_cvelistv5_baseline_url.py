"""D208: GitHub's robots.txt disallows /releases/download/, so the baseline
zip is fetched through the API address of the same asset."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import ingest_cvelistv5 as m  # noqa: E402


def test_the_api_address_is_used_and_asks_for_the_file(tmp_path, monkeypatch):
    api = "https://api.github.com/repos/CVEProject/cvelistV5/releases/assets/7"
    asset = {"name": f"x{m.BASELINE_MARKER}.zip", "size": 3, "url": api,
             "browser_download_url": "https://github.com/CVEProject/cvelistV5/releases/download/t/x.zip"}
    release = [{"tag_name": "t", "published_at": "2026-01-01T00:00:00Z", "assets": [asset]}]
    monkeypatch.setattr(m, "fetch_once", lambda *a, **k: (json.dumps(release).encode(), None))
    monkeypatch.setattr(m, "CACHE", tmp_path)
    seen = {}

    def fake(url, dest, **kw):
        seen.update(url=url, headers=kw.get("headers"))
        return "digest", 3

    monkeypatch.setattr(m, "fetch_to_file", fake)
    m.ensure_baseline(m.latest_baseline())
    # Without this header the API returns JSON about the file, not the file.
    assert seen == {"url": api, "headers": {"Accept": "application/octet-stream"}}
