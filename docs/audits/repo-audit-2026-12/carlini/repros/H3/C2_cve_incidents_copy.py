"""H3-C2 (class c, NO VARIANT at threshold): the hand-curated ingest/cve_incidents.json descriptions (R53's 42/43
unmarked curated CVE rows) compared with the CVE record text upstream, CVEProject/cvelistV5 on GitHub (raw JSON,
anonymous fetch, scratch cache), by J5's route (difflib blocks >= 20 chars, coverage >= 0.80).
"""
import difflib
import json
import os
import urllib.request
from collections import Counter
import _h3lib as h

CACHE = "C:/Users/emman/AppData/Local/Temp/claude/e05d0f5ce3dc99fe/5322e17f-1c5b-48a2-a789-90c5ee179498/scratchpad/h3-cvelist"

def rec(cve):
    f = os.path.join(CACHE, cve + ".json")
    if not os.path.exists(f):
        y, n = cve.split("-")[1], cve.split("-")[2]
        url = f"https://raw.githubusercontent.com/CVEProject/cvelistV5/main/cves/{y}/{n[:-3]}xxx/{cve}.json"
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "audit-script"}), timeout=30).read()
        except Exception:
            return None
        os.makedirs(CACHE, exist_ok=True)
        open(f, "wb").write(data)
    return json.load(open(f, encoding="utf-8"))

def text(r):
    out = []
    cont = r.get("containers") or {}
    for c in [cont.get("cna") or {}] + list(cont.get("adp") or []):
        out += [d.get("value", "") for d in c.get("descriptions") or []]
    return " ".join(out)

def cov(a, b):
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return sum(m.size for m in sm.get_matching_blocks() if m.size >= 20) / max(1, len(a))

C = h.J("ingest/cve_incidents.json")
S = h.by_source_id(h.shipped())
shipped = [(r, [x for x in S.get(r["source_id"], []) if x["description"] == r["description"]]) for r in C]
shipped = [(r, xs) for r, xs in shipped if xs]
res, nf = [], []
for r, xs in shipped:
    cid = r.get("cve_id") or r["source_id"]
    u = rec(cid) if cid.startswith("CVE-") else None
    if u is None:
        nf.append(cid); continue
    res.append((r, xs, cov(r["description"], text(u))))
b = Counter("ge0.80" if c >= 0.8 else "0.50-0.80" if c >= 0.5 else "0.30-0.50" if c >= 0.3 else "lt0.30" for *_, c in res)
h.claim("H3-C2", f"curated cve_incidents rows shipping their curated description: {len(shipped)}; compared with cvelistV5 {len(res)} "
        f"(not found {nf}); bands {dict(b)}; max coverage {max(c for *_, c in res):.2f}")
for r, xs, c in sorted(res, key=lambda t: -t[2])[:5]:
    print(f"    {r['source_id']} -> {xs[0]['id']} cov={c:.2f}")
# fire-proof: the CNA text itself scores 1.00 against its record; a shuffled pairing scores low.
r0, xs0, _ = res[0]; t0 = text(rec(r0.get("cve_id") or r0["source_id"]))
t1 = text(rec(res[1][0].get("cve_id") or res[1][0]["source_id"]))
h.claim("H3-C2-fire", f"positive control: CNA text of {r0['source_id']} vs its own record cov={cov(t0, t0):.2f} (identity), its first 200 chars with articles dropped cov="
        f"{cov(' '.join(w for w in t0[:200].split() if w.lower() not in ('the','a','an')), t0):.2f}; negative control vs another record cov={cov(r0['description'], t1):.2f}")
