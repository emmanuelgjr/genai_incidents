"""N02 (new): title_key() maps any title with no ASCII letters/digits to the EMPTY
string, so every such CVE-less row within +-1 year of the first one is merged into
it by the fuzzy-title dedupe (merge_and_dedupe.py:469-473 title_key; :2377-2385).

Not R18: R18 is the 80-char truncation; this is the [^a-z0-9] strip producing a
shared key "" for every non-Latin title. Exposed today: the committed row with an
empty key (a Japanese-titled HIAI ledger row) is printed below.

Route: (1) corpus: rows whose title_key is "" (and how many rows have mostly
non-ASCII titles). (2) dedupe_entries on two unrelated incidents with Japanese /
Cyrillic titles, different sources, different URLs, no CVE, adjacent years.
Control (fire-proof): the same two rows with English titles must stay 2; the
pair with non-Latin titles but years 3 apart must stay 2 (the +-1 year rule).
"""
from __future__ import annotations

import sys

from _v1lib import REPO, load

sys.path.insert(0, str(REPO / "scripts"))
import merge_and_dedupe as m  # noqa: E402

rows = load(REPO, "data/incidents.json")["incidents"]
empty = [r["id"] for r in rows if m.title_key(r["title"]) == ""]
print(f"CLAIM N02 corpus: rows with an EMPTY title_key={len(empty)} {empty}; "
      f"their source families={sorted({s.split('-')[0] for r in rows if r['id'] in empty for s in r['source_ids']})}")


def raw(sid, title, url, year):
    return m.normalize_entry({"source_id": sid, "title": title, "year": year, "date": f"{year}-05-01",
                              "description": "Synthetic V1 probe row describing an AI incident in enough words.",
                              "references": [{"url": url, "title": "x"}]})


ja = "生成AIで偈の露洩事件"           # contains 'AI' -> key 'ai'
ja2 = "大学の採点システムが誤判定"  # pure CJK
ru = "Чат-бот банка раскрыл данные"  # pure Cyrillic
print(f"[info] keys: ja={m.title_key(ja)!r} ja2={m.title_key(ja2)!r} ru={m.title_key(ru)!r}")
s, _ = m.dedupe_entries([raw("HIAI-v1-a", ja2, "https://a.example.jp/1", 2025),
                         raw("OECD-AIM-v1-b", ru, "https://b.example.ru/2", 2026)])
c1, _ = m.dedupe_entries([raw("HIAI-v1-a", "University grading system misjudges students", "https://a.example.jp/1", 2025),
                          raw("OECD-AIM-v1-b", "Bank chatbot discloses customer data", "https://b.example.ru/2", 2026)])
c2, _ = m.dedupe_entries([raw("HIAI-v1-a", ja2, "https://a.example.jp/1", 2022),
                          raw("OECD-AIM-v1-b", ru, "https://b.example.ru/2", 2026)])
print(f"CLAIM N02 unrelated CJK + Cyrillic titles, no CVE, 1 year apart: 2 -> {len(s)} rows "
      f"(merged title kept: {s[0]['source_ids'] if len(s) == 1 else 'n/a'})")
print(f"CLAIM N02 control English titles: 2 -> {len(c1)}; control same non-Latin titles 4 years apart: 2 -> {len(c2)}")
