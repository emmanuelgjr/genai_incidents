"""(c) variant at the data layer: text whose UTF-8 bytes were decoded as Latin-1/cp1252 ("decode collapse"),
leaving C1 control characters (U+0080-U+009F) and Latin-1 debris in published string values.
Detector (independent of any repo code): a string s is mojibake iff it holds a char in U+0080-U+00FF and
s re-encoded as latin-1 (or cp1252) is VALID UTF-8 that decodes to a different string. Legit Latin-1 text
("cafe" with e-acute -> b'caf\\xe9') is not valid UTF-8, so it is never flagged.
Scans data/incidents.json (every string at every path) and the published channels: HF jsonl, STIX bundle,
MISP events.
Fire-proof: 'caf\\u00e9', 'na\\u00efve', 'Z\\u00fcrich' are NOT flagged; '\\u4e24'.encode().decode('latin-1')
IS flagged and repairs to the original."""
import collections, json, re
from _h2lib import REPO, ASSETS, SCRATCH, jload

HI = re.compile("[\u0080-ÿ]")
C1 = re.compile("[\u0080-\u009f]")


def repair(s):
    if not HI.search(s):
        return None
    for enc in ("latin-1", "cp1252"):
        try:
            fixed = s.encode(enc).decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
        if fixed != s:
            return fixed
    return None


def walk(v, path=""):
    if isinstance(v, str):
        yield path, v
    elif isinstance(v, list):
        for x in v:
            yield from walk(x, path + "[]")
    elif isinstance(v, dict):
        for k, x in v.items():
            yield from walk(x, path + "." + k)


def scan(objs, idkey):
    paths, ids, n, c1 = collections.Counter(), set(), 0, 0
    ex = []
    for o in objs:
        for p, s in walk(o):
            f = repair(s)
            if f is not None:
                n += 1
                paths[p] += 1
                ids.add(idkey(o))
                c1 += len(C1.findall(s))
                if len(ex) < 3:
                    ex.append((idkey(o), p, ascii(s[:40]), "->", ascii(f[:20])))
    return n, len(ids), c1, dict(paths), ex


rows = jload(REPO / "data/incidents.json")["incidents"]
n, k, c1, paths, ex = scan(rows, lambda r: r["id"])
standing = {r["id"] for r in rows if r.get("status") not in ("retracted", "unverified")}
hit_ids = {r["id"] for r in rows for p, s in walk(r) if repair(s) is not None}
print(f"CLAIM H05 data/incidents.json mojibake_strings={n} rows={k} standing_rows={len(hit_ids & standing)} "
      f"c1_chars_in_them={c1} by_path={paths}")
for e in ex:
    print("  ", e)
src = collections.Counter(next(iter(r.get("source_ids") or ["?"])).split("-")[0] for r in rows if r["id"] in hit_ids)
print(f"CLAIM H05 source_prefix_of_affected_rows={dict(src)}")

hf = [json.loads(l) for l in (SCRATCH / "h2-hf/incidents.jsonl").read_text(encoding="utf-8").split("\n") if l.strip()]
n, k, c1, paths, _ = scan(hf, lambda r: r["id"])
print(f"CLAIM H05 HF incidents.jsonl mojibake_strings={n} rows={k} c1_chars={c1} by_path={paths}")
st = jload(ASSETS / "incidents.stix.json")["objects"]
n, k, c1, paths, _ = scan(st, lambda o: o["id"])
print(f"CLAIM H05 STIX bundle mojibake_strings={n} objects={k} c1_chars={c1} by_path={paths}")
mev = [jload(p) for p in (ASSETS / "misp").glob("*.json") if p.name not in ("manifest.json", "build_manifest.json")]
n, k, c1, paths, _ = scan([a for e in mev for a in e["Event"]["Attribute"]], lambda a: a["uuid"])
print(f"CLAIM H05 MISP attributes mojibake_strings={n} attributes={k} c1_chars={c1} by_path={paths}")

# Fire-proof
neg = ["café", "naïve", "Zürich", "plain ascii", "两元"]
pos = "两元钱".encode("utf-8").decode("latin-1")
print(f"CLAIM H05 FIRE legit_flagged={[s for s in neg if repair(s) is not None]} planted_flagged={repair(pos) is not None} "
      f"repairs_to_original={repair(pos) == '两元钱'}")
