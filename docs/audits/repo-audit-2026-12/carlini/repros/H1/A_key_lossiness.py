"""H1 class (a): N02 variants. Every other identity/normalisation key in the
build, checked for lossiness (non-ASCII, empty, case, whitespace) that merges or
splits rows. Read-only; imports the REAL functions from scripts/merge_and_dedupe.py.

Census population: every row of every ingest/*.json (JSON only), normalised
with the real normalize_entry where a key needs it.
  A1 normalize_url: distinct raw URLs that collapse to one key ONLY through the
     path lowercasing; reported by host so case-sensitive hosts stand out.
  A2 normalize_entry reference filter `url.startswith("http")`: refs whose URL is
     http(s) case- or whitespace-insensitively but fails the filter (dropped).
  A3 normalize_entry CVE regex (case-sensitive, no strip): CVE-shaped values dropped.
  A4 source_id keys: whitespace, or case variants of one id across sources.
  A5 title_key beyond N02's empty key: non-empty keys shared by records whose
     titles differ only in non-ASCII content AND that carry disjoint
     source_id/CVE keys (a true cross-incident collision).
FIRE: each detector run on a hand-made input that must trigger it.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[6]
sys.path.insert(0, str(REPO / "scripts"))
from merge_and_dedupe import normalize_entry, normalize_url, title_key  # noqa: E402

CVE_RE = re.compile(r"^CVE-\d{4}-\d{4,9}$")


def strip_path(u: str) -> str:
    u = re.sub(r"^https?://(www\.)?", "", u, flags=re.I).split("#", 1)[0]
    return u.split("?", 1)[0].rstrip("/")


def a1(urls_by_key) -> list:
    return [(k, sorted(v)) for k, v in urls_by_key.items()
            if len({strip_path(x) for x in v}) > 1]


def a2(url: str) -> bool:
    return not url.startswith("http") and url.strip().lower().startswith("http")


def a3(c) -> bool:
    return isinstance(c, str) and not CVE_RE.match(c) and bool(re.match(r"^\s*cve-\d{4}-\d{4,9}\s*$", c, re.I))


def rows_of(obj):
    if isinstance(obj, dict):
        obj = next((obj[k] for k in ("incidents", "entries", "data") if k in obj), [])
    return [r for r in obj if isinstance(r, dict)] if isinstance(obj, list) else []


def fire() -> str:
    k = defaultdict(set)
    for u in ("https://youtu.be/AbCdEf", "https://youtu.be/abcdef"):
        k[normalize_url(u)].add(u)
    f1 = len(a1(k)) == 1
    f2 = a2("HTTPS://example.org/x") and a2(" https://example.org/x") and not a2("https://example.org/x")
    raw = {"title": "Example incident title", "description": "x" * 30, "year": 2024,
           "references": [{"url": "HTTPS://example.org/x"}], "source_id": "T-1"}
    f2b = normalize_entry(raw) is None  # the only ref is dropped -> whole row dropped
    f3 = a3("cve-2024-12345") and a3("CVE-2024-12345 ") and not a3("CVE-2024-12345")
    f5 = title_key("ИИ обман ChatGPT") == title_key("ChatGPT 诈骗")
    return f"a1={f1} a2={f2} a2_row_dropped={f2b} a3={f3} a5={f5}"


def main() -> None:
    print(f"CLAIM H1-A-FIRE {fire()} (all must be True)")
    recs = []
    for p in sorted((REPO / "ingest").glob("*.json")):
        for r in rows_of(json.loads(p.read_text(encoding="utf-8"))):
            recs.append((p.name, r))
    urls = defaultdict(set)
    n2 = n3 = 0
    ws = []
    case = defaultdict(set)
    for _, r in recs:
        for ref in r.get("references") or []:
            if isinstance(ref, dict) and isinstance(ref.get("url"), str):
                u = ref["url"]
                if u.startswith("http"):
                    urls[normalize_url(u)].add(u)
                n2 += a2(u)
        cv = r.get("cve_ids") or []
        cv = [cv] if isinstance(cv, str) else list(cv)
        if r.get("cve_id"):
            cv.append(r["cve_id"])
        n3 += sum(1 for c in cv if a3(c))
        for s in [r.get("source_id")] + list(r.get("source_ids") or []) + list(r.get("extra_source_ids") or []):
            if isinstance(s, str):
                if s != s.strip() or re.search(r"\s", s):
                    ws.append(s)
                case[s.upper()].add(s)
    c1 = a1(urls)
    hosts = Counter(k.split("/")[0] for k, _ in c1)
    print(f"CLAIM H1-A1 ingest_rows={len(recs)} url_keys={len(urls)} path_case_collisions={len(c1)} hosts={dict(hosts)}")
    for k, v in c1:
        print(f"  A1 {k[:70]} <- {v[:3]}")
    print(f"CLAIM H1-A2 refs_dropped_by_scheme_case_or_space={n2}")
    print(f"CLAIM H1-A3 cve_values_dropped_by_case_or_space={n3}")
    print(f"CLAIM H1-A4 source_ids_with_whitespace={len(ws)} case_variant_groups={sum(1 for v in case.values() if len(v) > 1)}")

    norm = []
    for n, r in recs:
        e = normalize_entry(r)
        if e:
            norm.append((n, e))
    by = defaultdict(list)
    for n, e in norm:
        by[title_key(e["title"])].append((n, e))
    groups = cross = 0
    ex = []
    for k, v in by.items():
        if not k or len({e["title"] for _, e in v}) < 2:
            continue
        if not any(re.search(r"[^\x00-\x7f]", e["title"]) for _, e in v):
            continue
        groups += 1
        keysets = [set(e.get("source_ids") or []) | set(e.get("cve_ids") or []) for _, e in v]
        disjoint = [(i, j) for i in range(len(v)) for j in range(i + 1, len(v))
                    if not (keysets[i] & keysets[j]) and abs(v[i][1]["year"] - v[j][1]["year"]) <= 1
                    and not (v[i][1].get("cve_ids") and v[j][1].get("cve_ids"))]
        if disjoint:
            cross += 1
            ex.append((k[:50], [v[i][1]["source_ids"][:1] for i, _ in disjoint[:2]]))
    print(f"CLAIM H1-A5 nonempty_title_key_groups_differing_only_in_nonascii={groups} "
          f"with_disjoint_keys_within_1y_and_cve_guard_vacuous={cross}")
    for e in ex[:10]:
        print(f"  A5 {ascii(e)}")


if __name__ == "__main__":
    main()
