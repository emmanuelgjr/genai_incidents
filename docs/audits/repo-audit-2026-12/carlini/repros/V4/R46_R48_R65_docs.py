"""R46 (DATASHEET 'other ~36%'), R48 (source_count counts ids, not distinct sources), R65 (TAXONOMIES examples).
Independent route: own counts on data; doc lines read by grep; distinct-family by V4's own prefix family function.
"""
import json, re
from collections import Counter
import _v4lib as v

I = v.load()
ST = [r for r in I if r.get("status") not in v.NOT_STANDING]
# ---- R46
for ln, t in v.grep_line(v.ROOT / "docs/DATASHEET.md", r"~36%"):
    print(f"doc: docs/DATASHEET.md:{ln}: {t.strip()}")
oth = [r for r in ST if r.get("attack_vector") == "other"]
v.claim("R46", f"standing other {len(oth)}/{len(ST)} = {100*len(oth)/len(ST):.1f}%; of them corpus=security {sum(1 for r in oth if r.get('corpus')=='security')}; "
        f"all rows {sum(1 for r in I if r.get('attack_vector')=='other')}/{len(I)}")
v.claim("R46-fire", f"claim would hold if share were within 31-41%; observed {100*len(oth)/len(ST):.1f}%; 'harm incidents' would need corpus=ai-harm, observed ai-harm {sum(1 for r in oth if r.get('corpus')=='ai-harm')}")

# ---- R48
def fam(s):
    s = str(s)
    for p in ("CVE-", "GHSA-", "OECD-", "AIID-", "AIAAIC", "AVID-", "HIAI-", "PROMPTFOO-", "ARXIV-", "RES-", "INC-", "LEGACY-", "VTR-", "ATLAS-", "EXT-", "GARAK-", "OWASP-", "REDTEAM-", "USENIX-", "CCS-", "NDSS-", "MAL-"):
        if s.startswith(p):
            return p.rstrip("-")
    return s.split("-")[0]
eq = sum(1 for r in I if int(r.get("source_count") or 0) == len(v.L(r, "source_ids")))
multi = [r for r in I if int(r.get("source_count") or 0) >= 2]
one_fam = [r for r in multi if len({fam(s) for s in v.L(r, "source_ids")}) == 1]
v.claim("R48", f"source_count == len(source_ids) on {eq}/{len(I)}; rows with count>=2: {len(multi)}, all ids from one family: {len(one_fam)}; "
        f"families {Counter(fam(v.L(r,'source_ids')[0]) for r in one_fam).most_common(4)}")
ex = sorted(one_fam, key=lambda r: -len(v.L(r, "source_ids")))[:2]
for r in ex:
    print(f"  e.g. {r['id']} source_count={r['source_count']} ids={v.L(r,'source_ids')[:5]}...")
for p, rx in (("docs/DATA_DICTIONARY.md", r"^\| `source_count`"), ("scripts/merge_and_dedupe.py", r"n_src = len\(entry.get\(\"source_ids\"\)|2\+ distinct sources")):
    for ln, t in v.grep_line(v.ROOT / p, rx):
        print(f"  doc/code: {p}:{ln}: {t.strip()[:120]}")
# fire-proof: a row whose ids come from 2 families must not be flagged
two = [r for r in multi if len({fam(s) for s in v.L(r, "source_ids")}) >= 2]
v.claim("R48-fire", f"multi-family rows with count>=2 = {len(two)} (not flagged); flagged+unflagged = {len(two)+len(one_fam)} == {len(multi)}")

# ---- R65
row = next(r for r in I if r["id"] == "INC-03210")
print(f"  INC-03210 title={row['title'][:70]!r}")
for f in ("owasp_llm", "owasp_asi", "nist_ai_rmf", "mitre_atlas", "maestro_layers"):
    print(f"    {f}={row.get(f)}")
doc = (v.ROOT / "docs/TAXONOMIES.md").read_text(encoding="utf-8")
listed = re.findall(r"^\| `(AML\.T\d{4})` \|", doc, re.M)
use = Counter(t.split(".")[0] + "." + t.split(".")[1] for r in ST for t in v.L(r, "mitre_atlas"))
top = use.most_common(12)
v.claim("R65", f"ShadowLeak table vs stored INC-03210: owasp_llm doc LLM01,LLM02,LLM03 vs stored {row.get('owasp_llm')}; "
        f"'used heavily' list {listed} with standing use {[(t, use.get(t,0)) for t in listed]}")
print("    measured top techniques (parent level, standing):", top)
vm = json.loads((v.ROOT / "mappings/veris.json").read_text(encoding="utf-8"))["attack_vector_to_veris"]
vocab = Counter(r.get("attack_vector") for r in ST)
unm = [(a, n) for a, n in vocab.items() if not vm.get(a)]
v.claim("R65", f"VERIS unmapped vectors in data: {unm}; TAXONOMIES:255 names only algorithmic-bias, adversarial-input, other")
