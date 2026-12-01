"""H3-C1 (class c): hand-curated AVID descriptions (ingest/avid_owasp_incidents.json, no ingest script) compared with
the upstream avid-db records on GitHub, by J5's edit-tolerant route: difflib matching blocks of >= 20 characters,
coverage of the shipped description >= 0.80. SOURCE_LICENSES §6.1 says of these rows: "Not compared: whether the 109
rows copy AVID text or are original paraphrase ... unverified", and R53 lists the comparison as owed (D173, not
started). This is that comparison. Upstream: raw.githubusercontent.com/avidml/avid-db/main/{reports|vulnerabilities}/
<year>/<id>.json, fetched anonymously (generic User-Agent, no auth) into a scratch cache outside the repo; a cache miss
refetches. Facts only; no licence conclusion.
"""
import difflib
import hashlib
import json
import os
import random
import urllib.request
from collections import Counter
import _h3lib as h

CACHE = os.environ.get("H3_AVID_CACHE", "C:/Users/emman/AppData/Local/Temp/claude/e05d0f5ce3dc99fe/5322e17f-1c5b-48a2-a789-90c5ee179498/scratchpad/h3-avid/raw")

def upstream(aid):
    f = os.path.join(CACHE, aid + ".json")
    if not os.path.exists(f):
        kind = "reports" if "-R" in aid else "vulnerabilities"
        url = f"https://raw.githubusercontent.com/avidml/avid-db/main/{kind}/{aid.split('-')[1]}/{aid}.json"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "audit-script"})
            data = urllib.request.urlopen(req, timeout=30).read()
        except Exception:
            return None
        os.makedirs(CACHE, exist_ok=True)
        open(f, "wb").write(data)
    return json.load(open(f, encoding="utf-8"))

def strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v)

def cov(a, b):
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return sum(m.size for m in sm.get_matching_blocks() if m.size >= 20) / max(1, len(a))

A = [r for r in h.J("ingest/avid_owasp_incidents.json") if r["source_id"].startswith("AVID-")]
S = h.by_source_id(h.shipped())
rows, missing = [], []
for r in A:
    up = upstream(r["source_id"])
    if up is None:
        missing.append(r["source_id"]); continue
    u = " ".join(strings(up))
    ship = [x for x in S.get(r["source_id"], []) if x["description"] == r["description"]]
    rows.append((r, up, u, cov(r["description"], u), ship))
digest = hashlib.sha256(b"".join(open(os.path.join(CACHE, r["source_id"] + ".json"), "rb").read() for r, *_ in rows)).hexdigest()[:16]
print(f"  upstream records read {len(rows)}, not found upstream {missing}; sha256 over the fetched bytes (sorted as in the curated file) {digest}")
copies = [(r, up, c, ship) for r, up, u, c, ship in rows if c >= 0.80]
shipped_copies = [(r, up, c, ship) for r, up, c, ship in copies if ship]
classes = Counter((up.get("problemtype") or {}).get("classof") for r, up, c, ship in shipped_copies)
marked = sum(1 for r, up, c, ship in shipped_copies for x in ship if x.get("content_license"))
bands = Counter("ge0.95" if c >= 0.95 else "0.80-0.95" if c >= 0.80 else "0.50-0.80" if c >= 0.5 else "lt0.50" for r, up, u, c, ship in rows)
h.claim("H3-C1", f"{len(copies)} of {len(rows)} curated AVID descriptions are >= 0.80 char-level copies of their avid-db record; "
        f"{len(shipped_copies)} ship verbatim in data/incidents.json; content_license marked on {marked}; upstream classof {dict(classes)}; bands {dict(bands)}")
for r, up, c, ship in sorted(shipped_copies, key=lambda t: t[0]["source_id"]):
    print(f"    {r['source_id']} cov={c:.2f} -> {[x['id'] for x in ship]} classof={(up.get('problemtype') or {}).get('classof')!r} refs={[ (x.get('label') or '')[:36] for x in up.get('references', [])][:2]}")

# fire-proof 1 (negative control, form-b guard): pair each description with a DIFFERENT record's upstream text.
rnd = random.Random(f"{h.SEED}:C1")
ups = [u for *_, u, _c, _s in [(r, up, u, c, s) for r, up, u, c, s in rows]]
perm = ups[:]; rnd.shuffle(perm)
neg = sum(1 for (r, up, u, c, s), pu in zip(rows, perm) if pu is not u and cov(r["description"], pu) >= 0.80)
# fire-proof 2 (positive control): a copied description with its articles dropped must still score >= 0.80.
r0, up0, u0, c0, _ = max((t for t in rows if any(w in t[0]["description"].lower().split() for w in ("the", "a", "an"))), key=lambda t: t[3])
edited = " ".join(w for w in r0["description"].split() if w.lower() not in ("the", "a", "an"))
h.claim("H3-C1-fire", f"shuffled-pairing control: {neg}/{len(rows)} reach 0.80; positive control {r0['source_id']} cov={c0:.2f}, articles-dropped copy ({len(r0['description'])-len(edited)} chars removed) cov={cov(edited, u0):.2f}")

lic = None
try:
    req = urllib.request.Request("https://raw.githubusercontent.com/avidml/avid-db/main/LICENSE", headers={"User-Agent": "audit-script"})
    lic = urllib.request.urlopen(req, timeout=30).read().decode("utf-8").splitlines()[:3]
except Exception as e:
    lic = f"fetch failed: {e}"
h.claim("H3-C1-licence", f"avid-db LICENSE first lines: {lic}")
