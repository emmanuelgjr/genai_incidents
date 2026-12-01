"""N01 (new): a published id that vanishes without a tombstone is RE-ISSUED to
unrelated content, because the mint counter is max(live ids U deprecated `from`
ids) + 1 (merge_and_dedupe.py:_load_prev_state, :2072-2077) and nothing records
ids that were published and then dropped.

R06/R20 say a vanished row is re-minted under a NEW id. This is the converse and
worse for citers: the OLD id comes back naming a DIFFERENT incident.

Route (scratch clones only), one realistic path that needs no code mutation:
  build 1: ingest a keyless row A (gets the next id, published)
  build 2: upstream drops A (a quiet week: nothing new arrives)
  build 3: a new, keyed, unrelated row B arrives
Observe B's id, whether A's id has a deprecation record, and validate's rc.
Control (fire-proof): identical sequence with A KEYED. Retention must carry A
(source_status=retained) and B must get a fresh, higher id. If the control also
re-issued A's id, the mechanism would be something else and this claim is void.
"""
from __future__ import annotations

import json

from _v1lib import load, make_clone, run


def row(title, url, sid=None):
    r = {"title": title, "year": 2026, "date": "2026-11-01",
         "description": "Synthetic V1 probe row, scratch clone only, describing an AI incident.",
         "references": [{"url": url, "title": "probe"}]}
    if sid:
        r["source_id"] = sid
    return r


A = dict(title="V1 probe incident A: chatbot leaks support tickets", url="https://example.invalid/v1/a")
B = dict(title="V1 probe incident B: image model generates unrelated output", url="https://example.invalid/v1/b",
         sid="V1PROBE-B")
for label, a_sid in (("keyless-A", None), ("control-keyed-A", "V1PROBE-A")):
    c = make_clone(f"n01_{label}")
    probe = c / "ingest/zz_v1_probe.json"
    probe.write_text(json.dumps([row(A["title"], A["url"], a_sid)]), encoding="utf-8")
    rc1, _ = run(c, "merge_and_dedupe.py")
    r1 = {r["title"]: r for r in load(c, "data/incidents.json")["incidents"]}
    id_a = r1[A["title"]]["id"]
    probe.write_text(json.dumps([]), encoding="utf-8")
    rc2, out2 = run(c, "merge_and_dedupe.py")
    probe.write_text(json.dumps([row(B["title"], B["url"], B["sid"])]), encoding="utf-8")
    rc3, _ = run(c, "merge_and_dedupe.py")
    r2 = load(c, "data/incidents.json")["incidents"]
    by_id = {r["id"]: r for r in r2}
    id_b = next(r["id"] for r in r2 if r["title"] == B["title"])
    a_still = A["title"] in {r["title"] for r in r2}
    deps = load(c, "data/id_deprecations.json")["deprecations"]
    tomb_a = [d for d in deps if d["from"] == id_a]
    vrc, _ = run(c, "validate.py")
    warn = [ln.strip() for ln in out2.splitlines() if "[retention] WARNING" in ln]
    print(f"CLAIM N01 {label}: build1 rc={rc1} A={id_a}; build2 rc={rc2}; build3 rc={rc3} B={id_b}; A still live={a_still}"
          f"{' (' + by_id[id_a]['source_status'] + ')' if a_still else ''}; {id_a} now titled "
          f"{(by_id.get(id_a) or {}).get('title', '<not live>')[:45]!r}; tombstone for {id_a}={len(tomb_a)}; validate rc={vrc}; "
          f"retention warning={warn[:1]}")
