"""H1 class (e): U+FFFD and mojibake in the ingest snapshots and in shipped data.

Read-only. No network.
  E1  U+FFFD census over every ingest/*.json (JSON files only; no .py is read)
      and over data/incidents.json; each ingest hit traced to the shipped row
      that now carries its source_id, and whether the FFFD text itself ships.
  E2  Mojibake census over data/incidents.json by an independent round-trip
      detector (not a character-list regex):
        utf8-as-cp1252/latin1: a run of U+0080..U+00FF / cp1252-specials that
          re-encodes to bytes which decode as strict UTF-8 into different text;
        gbk-as-latin1: a run of >=4 U+00A1..U+00FF chars whose latin-1 bytes
          decode as strict GBK into text containing CJK ideographs.
      Each flagged string is traced to the ingest/*.json files holding it
      byte-identically.
  FIRE  the detector on hand-made controls: correctly encoded German, French,
      Spanish, Chinese, Portuguese must give 0; their mojibake twins must give 1.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[6]

RUN = re.compile("[\u0080-ÿŒœŠšŸŽžƒˆ˜"
                 "–—‘-„†-•…‰‹›€™]{2,}")
LAT = re.compile("[¡-ÿ]{4,}")
CJK = re.compile("[一-鿿]")


def _to_bytes(run: str) -> bytes | None:
    out = bytearray()
    for ch in run:
        try:
            out += ch.encode("cp1252")
        except UnicodeEncodeError:
            if ord(ch) < 256:
                out.append(ord(ch))
            else:
                return None
    return bytes(out)


def kind(s: str) -> str | None:
    for m in RUN.finditer(s):
        b = _to_bytes(m.group(0))
        if b is None:
            continue
        try:
            t = b.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if t != m.group(0):
            return "utf8-as-cp1252"
    for m in LAT.finditer(s):
        try:
            t = m.group(0).encode("latin-1").decode("gbk")
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
        if CJK.search(t):
            return "gbk-as-latin1"
    return None


def walk(o, p=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, f"{p}.{k}")
    elif isinstance(o, list):
        for v in o:
            yield from walk(v, f"{p}[]")
    elif isinstance(o, str):
        yield p, o


def fire() -> tuple[int, int]:
    good = ["Grok-Chatbot von Musk schränkt Bildgenerierung ein",
            "L'Europe prête à punir Snapchat",
            "contra mujeres: desde sextorsión a estafas",
            "人脸识别技术", "São Paulo, ação rápida",
            "ICE’s Smart Glasses — a review", "naïve café à la crème"]
    bad = [g.encode("utf-8").decode("cp1252", errors="replace") for g in good[:3]]
    bad.append("人脸识别技术".encode("gbk").decode("latin-1"))
    bad.append("ICE’s Smart Glasses".encode("utf-8").decode("cp1252"))
    return sum(1 for g in good if kind(g)), sum(1 for b in bad if kind(b))


def main() -> None:
    fg, fb = fire()
    print(f"CLAIM H1-E-FIRE controls_good_flagged={fg}/7 (must be 0) mojibake_twins_flagged={fb}/5 (must be 5)")

    ingest = {}
    for p in sorted((REPO / "ingest").glob("*.json")):
        ingest[p.name] = p.read_text(encoding="utf-8")
    data = json.loads((REPO / "data" / "incidents.json").read_text(encoding="utf-8"))["incidents"]
    by_sid = defaultdict(list)
    for r in data:
        for s in r.get("source_ids") or []:
            by_sid[s].append(r)

    # E1
    per_file = {n: t.count("�") for n, t in ingest.items() if "�" in t}
    print(f"CLAIM H1-E1 ingest_fffd_by_file={per_file}")
    for n in per_file:
        obj = json.loads(ingest[n])
        rows = obj if isinstance(obj, list) else next((obj[k] for k in ("incidents", "entries", "data") if isinstance(obj, dict) and k in obj), [])
        for r in rows if isinstance(rows, list) else []:
            hits = [(p, s.count("�")) for p, s in walk(r) if "�" in s]
            if not hits:
                continue
            sid = r.get("source_id")
            shipped = by_sid.get(sid, [])
            fffd_text = [s for p, s in walk(r) if "�" in s]
            ships_text = any(any(t == s for _, s in walk(x)) for x in shipped for t in fffd_text)
            print(f"  E1 {n} source_id={sid} fields={hits} -> shipped_as={[x['id'] for x in shipped]} "
                  f"fffd_text_ships={ships_text} shipped_description_source="
                  f"{[x.get('cve_ids') for x in shipped]}")
    data_fffd = sum(1 for r in data for _, s in walk(r) if "�" in s)
    print(f"CLAIM H1-E1 data_incidents_fffd_fields={data_fffd}")

    # E2
    hits = []
    for r in data:
        for p, s in walk(r):
            k = kind(s)
            if k:
                hits.append((r["id"], p, k, s))
    rows = sorted({h[0] for h in hits})
    by_kind = Counter(h[2] for h in hits)
    by_field = Counter(h[1] for h in hits)
    origin = Counter()
    for _, _, _, s in hits:
        enc = json.dumps(s, ensure_ascii=False)[1:-1]
        files = [n for n, t in ingest.items() if enc in t]
        origin[",".join(files) or "NOT-IN-INGEST"] += 1
    print(f"CLAIM H1-E2 mojibake_fields={len(hits)} rows={len(rows)} kinds={dict(by_kind)} "
          f"fields={dict(by_field)} origin={dict(origin)}")
    for i, p, k, s in hits:
        print(f"  E2 {i} {p} {k} {ascii(s[:90])}")


if __name__ == "__main__":
    main()
