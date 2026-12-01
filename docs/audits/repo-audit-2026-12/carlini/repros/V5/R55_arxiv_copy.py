r"""R55 (V5): are the 123 hand-curated arXiv descriptions copied from the papers' abstracts?
Independent route: sample 30 of the shipped rows whose description equals a description in
ingest/arxiv_incidents.json (seed 20261130), fetch the abstracts from the public arXiv API
(export.arxiv.org/api/query, id_list batches of 10, 3.5 s between calls, generic UA, no
identifying headers; cached to the scratch dir given as argv[1]), and measure per row:
  c8   = fraction of the description's word 8-grams found in the abstract
  lcs  = longest run of consecutive description words found verbatim in the abstract
Thresholds: COPY if c8 >= 0.5; SPAN if lcs >= 12 words (a sentence-length verbatim span); else
OWN. Fire-proof (printed): each abstract vs itself -> c8 1.00; each description vs a DIFFERENT
row's abstract (rotated by one) -> expected ~0.
This measures the abstract only (the API does not serve full text); copying of body text is out
of reach of this method and is stated as such.
Usage: python R55_arxiv_copy.py <cache_dir>
"""
import json, re, sys, time, random, pathlib, urllib.request, xml.etree.ElementTree as ET
ROOT = pathlib.Path(__file__).resolve().parents[6]
cache = pathlib.Path(sys.argv[1]); cache.mkdir(parents=True, exist_ok=True)
def n(s): return re.sub(r"\s+", " ", s or "").strip()
def toks(s): return re.findall(r"\w+", s.lower())
def g8(t): return {tuple(t[i:i+8]) for i in range(len(t)-7)}
def lcs(a, b):
    bs = " " + " ".join(b) + " "; best = 0
    for i in range(len(a)):
        for j in range(i + best + 1, len(a) + 1):
            if " " + " ".join(a[i:j]) + " " in bs: best = j - i
            else: break
    return best
cur = json.loads((ROOT/"ingest/arxiv_incidents.json").read_text(encoding="utf-8"))
cd = {n(r["description"]): r["source_id"].replace("ARXIV-", "") for r in cur}
D = [e for e in json.loads((ROOT/"data/incidents.json").read_text(encoding="utf-8"))["incidents"] if e.get("status") != "retracted"]
rows = sorted([(e["id"], cd[n(e["description"])], e["description"]) for e in D if n(e["description"]) in cd])
nonarx = [r for r in rows if not re.fullmatch(r"[0-9]{4}[.][0-9]{4,5}", r[1])]
rows = [r for r in rows if r not in nonarx]
print(f"  shipped rows carrying a curated arXiv-file description: {len(rows)+len(nonarx)} (non-arXiv ids excluded: {len(nonarx)}); population sampled: {len(rows)}")
sample = random.Random(20261130).sample(rows, 30)
abs_ = {}
cf = cache / "abstracts.json"
if cf.exists(): abs_ = json.loads(cf.read_text(encoding="utf-8"))
need = [a for _, a, _ in sample if a not in abs_]
for i in range(0, len(need), 10):
    ids = ",".join(need[i:i+10])
    req = urllib.request.Request(f"https://export.arxiv.org/api/query?id_list={ids}&max_results=10",
                                 headers={"User-Agent": "research-script/1.0"})
    x = urllib.request.urlopen(req, timeout=60).read()
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for ent in ET.fromstring(x).findall("a:entry", ns):
        aid = re.sub(r"v\d+$", "", ent.find("a:id", ns).text.rsplit("/abs/", 1)[-1])
        abs_[aid] = n(ent.find("a:summary", ns).text)
    time.sleep(3.5)
cf.write_text(json.dumps(abs_, indent=1), encoding="utf-8")
res = []; missing = []
for k, (iid, aid, d) in enumerate(sample):
    if aid not in abs_: missing.append((iid, aid)); continue
    dt, at = toks(d), toks(abs_[aid]); g = g8(dt)
    c8 = len(g & g8(at)) / len(g) if g else 0.0
    L = lcs(dt, at)
    other = abs_.get(sample[(k + 1) % len(sample)][1], "")
    ctl = len(g & g8(toks(other))) / len(g) if g else 0.0
    selfc = len(g8(at) & g8(at)) / max(1, len(g8(at)))
    cls = "COPY" if c8 >= 0.5 else ("SPAN" if L >= 12 else "OWN")
    res.append((iid, aid, round(c8, 2), L, cls, round(ctl, 2), round(selfc, 2)))
for r in res: print("  ", r)
from collections import Counter
cnt = Counter(r[4] for r in res)
print(f"  fire-proof: self c8 min={min(r[6] for r in res)}; rotated-abstract control c8 max={max(r[5] for r in res)}; missing abstracts={missing}")
print(f"CLAIM R55 sampled={len(res)} COPY={cnt.get('COPY',0)} SPAN={cnt.get('SPAN',0)} OWN={cnt.get('OWN',0)} max_c8={max(r[2] for r in res)} max_lcs={max(r[3] for r in res)} seed=20261130")
