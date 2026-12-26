"""D215, D216, D218: the 22 hand-checked AI attack cases (ingest/ai_attack_cases_2026.json)."""
import copy
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import ingest_hackingincidents as H  # noqa: E402
import ingest_swarmproof as S  # noqa: E402
import merge_and_dedupe as M  # noqa: E402

FILE = "ai_attack_cases_2026.json"
ROWS = json.loads((ROOT / "ingest" / FILE).read_text(encoding="utf-8"))
ATTACH = json.loads((ROOT / "ingest" / "ai_attack_cases_2026.attach.json").read_text(encoding="utf-8"))
CASES = json.loads((ROOT / "docs/audits/import-ai-attack-cases-2026-12-25.json").read_text(encoding="utf-8"))["cases"]
# Sites that refused any of the tools used (docs/INGESTION_CONDUCT.md, register entry 5), and the lead list.
REFUSED = {
    "bleepingcomputer.com", "theregister.com", "expreso.com.pe", "rocket-boys.co.jp", "computerweekly.com", "sec.gov",
    "lainyzine.com", "socradar.io", "govinfosecurity.com", "darkreading.com", "fourweekmba.com", "esecurityplanet.com",
    "topclassactions.com", "chapro.jp", "marketscreener.com", "cjlogistics.com", "nigelwalsh.com",
}


def _published():
    inc = json.loads((ROOT / "data/incidents.json").read_text(encoding="utf-8"))["incidents"]
    return {s: e for e in inc for s in e["source_ids"]}


def test_every_row_is_its_own_published_entry():
    pub = _published()
    ids = [r["source_id"] for r in ROWS]
    assert len(ids) == len(set(ids)) == 22
    assert len({pub[s]["id"] for s in ids}) == 22
    assert all(pub[s]["source_ids"] == [s] for s in ids)


def test_shared_bulletin_does_not_fold_separate_incidents():
    pub = _published()
    cursor = "SWARMPROOF-2026-cursor-fireworks-key-agent-traces-extension-compromise"
    assert len({pub[s]["id"] for s in (cursor, "CASE-2026-uber-fireworks", "CASE-2026-notion-ai-fireworks")}) == 3
    # The exemption is what keeps them apart: the same page is cited by all three.
    key = ATTACH["fold_exempt_urls"][0]
    for s in (cursor, "CASE-2026-uber-fireworks", "CASE-2026-notion-ai-fireworks"):
        assert key in {M.normalize_url(r["url"]) for r in pub[s]["references"]}


def test_shared_incident_list_does_not_fold_chatplus_into_notion_ai():
    pub = _published()
    pair = [pub[s] for s in ("CASE-2026-chatplus", "CASE-2026-notion-ai-fireworks")]
    assert pair[0]["id"] != pair[1]["id"]
    shared = set.intersection(*({M.normalize_url(r["url"]) for r in e["references"]} for e in pair))
    assert shared and shared <= set(ATTACH["fold_exempt_urls"])


def test_references_were_opened_and_come_from_allowed_sites():
    opened = {s["url"] for c in CASES for s in c["sources"] if s["opened"]}
    for row in ROWS + ATTACH["attachments"]:
        assert row["references"]
        for r in row["references"]:
            assert r["url"] in opened
            assert urlparse(r["url"]).netloc.lower().removeprefix("www.") not in REFUSED


def test_refused_sites_match_the_access_register():
    text = (ROOT / "docs/INGESTION_CONDUCT.md").read_text(encoding="utf-8")
    entry = text.split("### 5. One-time reads of news")[1].split("\n### ")[0]
    listed = set(re.findall(r"`([a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|io|jp|pe|gov|org|net))`", entry))
    assert listed - {"staradvertiser.com"} == REFUSED - {"nigelwalsh.com"}  # staradvertiser.com looped, it did not refuse


def test_every_row_says_what_ai_had_to_do_with_it():
    said = re.compile(r"\bAI\b|\bAI-|agentic|chatbot|language model|LLM|QommonsAI|generative", re.I)
    assert [r["source_id"] for r in ROWS if not said.search(r["title"] + " " + r["description"])] == []


def test_attack_type_is_only_what_the_file_states():
    # A row without one must stay `other`: the keyword rules once read "no data leak" as a leak.
    pub = _published()
    assert {r["source_id"]: pub[r["source_id"]]["attack_vector"] for r in ROWS} == {
        r["source_id"]: r.get("attack_vector", "other") for r in ROWS}


def test_checked_cases_are_landmark_and_suspected_ones_are_not_high_confidence():
    pub = _published()
    assert {pub[r["source_id"]]["tier"] for r in ROWS} == {"landmark"}
    got = {r["source_id"]: pub[r["source_id"]]["confidence"] for r in ROWS}
    assert got == {r["source_id"]: "medium" if "ai-evidence:suspected" in r["tags"] else "high" for r in ROWS}
    assert sorted(got.values()).count("medium") == 7


def test_no_row_claims_a_severity():
    for row in ROWS:
        assert "severity" not in row
        n = M.normalize_entry(copy.deepcopy(row), source_file=FILE)
        assert n["label_method" if "label_method" in n else M.lp.TRACK]["severity"] == "default"


def test_verdicts_match_what_was_imported():
    verdicts = [c["verdict"] for c in CASES]
    assert (len(CASES), verdicts.count("import"), verdicts.count("hold"), verdicts.count("reject"),
            verdicts.count("duplicate")) == (27, 23, 2, 1, 1)
    assert [a["target"]["inc_id"] for a in ATTACH["attachments"]] == ["INC-17591"]


def test_older_pinned_sources_do_not_match_against_these_rows():
    row = {"id": "INC-90001", "source_ids": ["CASE-2026-x"], "title": "t", "references": []}
    other = dict(row, id="INC-90002", source_ids=["RES-x"])
    for mod in (H, S):
        assert mod.CorpusMatcher([row]).by_id == {}
        assert "INC-90002" in mod.CorpusMatcher([other]).by_id  # control
