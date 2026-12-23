"""D199 helper: seeded stratified sampler + per-CVE evidence dump for the #88 audit.

Read-only. Inputs: data/incidents.json and the committed ingest/*.json files.
No network, no writes except the --out evidence JSON (scratch). Run with python -I.
A dated record (working agreement 4): do not regenerate-and-overwrite the audit
from this; the hand verdicts live in the audit JSON.
"""
import json, random, sys, glob, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
SEED = 20261220
STRATA = {"3-4": (3, 4, 30), "5-9": (5, 9, 24), "2": (2, 2, 24)}

def load_rows():
    d = json.load(open(ROOT/"data/incidents.json", encoding="utf-8"))
    return d["incidents"] if isinstance(d, dict) else d

def cve_index():
    idx = {}
    for f in sorted(glob.glob(str(ROOT/"ingest/*.json"))):
        if "provenance" in f or "attach" in f: continue
        try: d = json.load(open(f, encoding="utf-8"))
        except Exception: continue
        if not isinstance(d, list): continue
        for r in d:
            if not isinstance(r, dict): continue
            ks = set()
            if r.get("cve_id"): ks.add(r["cve_id"])
            for c in r.get("cve_ids") or []: ks.add(c)
            if str(r.get("source_id","")).startswith("CVE-"): ks.add(r["source_id"])
            for k in ks:
                idx.setdefault(k, []).append((Path(f).name, r))
    return idx

def sample(rows, seed=SEED):
    rng = random.Random(seed)
    out = {}
    for name, (lo, hi, k) in STRATA.items():
        pop = sorted(r["id"] for r in rows if lo <= len({c for c in (r.get("cve_ids") or []) if c}) <= hi)
        out[name] = {"population": len(pop), "k": k, "ids": sorted(rng.sample(pop, k))}
    return out

def evidence(row, idx):
    cves = sorted({c for c in row.get("cve_ids") or [] if c})
    refs = row.get("references") or []
    ghsa = [r.get("title") for r in refs if str(r.get("title","")).startswith("GHSA")]
    ev = {"id": row["id"], "title": row["title"], "affected": row.get("affected"), "date": row.get("date"),
          "n_cve": len(cves), "cves": cves, "source_ids": row.get("source_ids"), "ghsa": ghsa,
          "desc": (row.get("description") or "")[:420], "per_cve": []}
    for c in cves:
        hits = idx.get(c, [])
        p = {"cve": c, "n_src": len(hits), "files": sorted({h[0] for h in hits})}
        if hits:
            r = hits[0][1]
            p.update(title=(r.get("title") or "")[:110], affected=(r.get("affected") or "")[:60],
                     date=r.get("date"), desc=(r.get("description") or "")[:900],
                     cwe=r.get("cwe_ids"))
        ev["per_cve"].append(p)
    return ev

if __name__ == "__main__":
    rows = load_rows(); idx = cve_index(); by = {r["id"]: r for r in rows}
    s = sample(rows)
    out = {"seed": SEED, "strata": s, "evidence": {i: evidence(by[i], idx) for v in s.values() for i in v["ids"]}}
    Path(sys.argv[1]).write_text(json.dumps(out, indent=1), encoding="utf-8")
    for k, v in s.items(): print(k, v["population"], v["k"])
