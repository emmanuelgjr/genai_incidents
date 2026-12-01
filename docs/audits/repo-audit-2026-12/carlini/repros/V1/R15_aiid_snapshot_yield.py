"""R15: the AIID weekly snapshot has no yield floor / required-column check, and a
corrupt data/incidents.json silently disables its preservation set.

Independent route (offline, no fetch): the snapshot CSV is not committed, but
ingest/aiid_full.json (its committed output) carries aiid_id/title/date for every
kept row. I re-apply build_entry's keep rule as read from
scripts/ingest_aiid_snapshot.py:283-291 (`keep = relevant or iid in existing_ids`),
calling the REAL is_security_relevant from scripts/scrape_aiid.py, under:
  S1 `description` column renamed (row.get("description") -> ""), corpus intact
  S2 same, and data/incidents.json unparseable (load_existing_aiid_ids -> set())
  S3 description intact (unknowable offline) -> use provenance's own 1,281/454.
I do NOT import ingest_aiid_snapshot.py (it imports a module this audit must not
open); the keep rule is 3 lines and is quoted from the code below.
Plus: the column names the script reads, and whether a missing one aborts.

Fire-proof: S1 vs S2 differ only in the preservation set, so a difference between
them is attributable to that set alone; if the auditor's "~454" were right for
S1, S1 would print ~454.
"""
from __future__ import annotations

import re
import sys

from _v1lib import REPO, load

sys.path.insert(0, str(REPO / "scripts"))
from scrape_aiid import is_security_relevant  # noqa: E402

src = (REPO / "scripts/ingest_aiid_snapshot.py").read_text(encoding="utf-8")
keep_rule = "elif iid in existing_ids:" in src and "if relevant:" in src
cols = sorted(set(re.findall(r'row(?:\.get)?\(?\[?"([^"]+)"', src)))
print(f"CLAIM R15 code: keep rule `relevant or iid in existing_ids` present={keep_rule}; "
      f"CSV columns read={cols}; header/required-column assertion present="
      f"{bool(re.search(r'fieldnames|DictReader\\(.*\\)\\.fieldnames|missing column', src))}; "
      f"yield floor present={bool(re.search(r'MIN_YIELD|yield', src, re.I))}; "
      f"only abort on output size: `if not out` present={'if not out:' in src}")

snap = load(REPO, "ingest/aiid_full.json")
prov = load(REPO, "ingest/aiid_full.provenance.json")
corpus = load(REPO, "data/incidents.json")["incidents"]
existing = set()
for e in corpus:
    if e.get("aiid_id"):
        existing.add(int(e["aiid_id"]))
    for s in e.get("source_ids") or []:
        mm = re.match(r"^AIID-(\d+)(?:-OECD)?$", str(s))
        if mm:
            existing.add(int(mm.group(1)))


def kept(existing_ids):
    n = rel = 0
    for r in snap:
        relevant = is_security_relevant({"title": r["title"], "description": ""})
        rel += relevant
        if relevant or int(r["aiid_id"]) in existing_ids:
            n += 1
    return n, rel


s1, rel1 = kept(existing)
s2, _ = kept(set())
print(f"CLAIM R15 committed: aiid_full rows={len(snap)}; provenance written/relevant/preserved="
      f"{prov['entries_written']}/{prov['entries_security_relevant']}/{prov['entries_preserved_for_continuity']}; "
      f"AIID ids in corpus={len(existing)}; snapshot rows whose id is in the corpus="
      f"{sum(int(r['aiid_id']) in existing for r in snap)}")
print(f"CLAIM R15 S1 description column renamed, corpus intact: {len(snap)} -> {s1} kept "
      f"(relevant by title alone={rel1})")
print(f"CLAIM R15 S2 description renamed AND incidents.json unparseable: {len(snap)} -> {s2} kept")
print(f"CLAIM R15 S3 description intact, incidents.json unparseable: {len(snap)} -> "
      f"{prov['entries_security_relevant']} kept (provenance's own relevant count; "
      f"{prov['entries_preserved_for_continuity']} preserved rows lost)")
