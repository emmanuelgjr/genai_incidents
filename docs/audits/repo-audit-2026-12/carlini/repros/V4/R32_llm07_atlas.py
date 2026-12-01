"""R32: LLM07 (Misinformation) -> AML.T0058 -> AML.T0115.001 'Publish Poisoned Models'.
Independent route: (1) pull LLM_TO_ATLAS by ast + the translation json, (2) count on data by own query,
(3) exercise the REAL fill_taxonomy on synthetic entries (fire-proof), (4) seeded sample of 20 judged by V4.
"""
import json, re, sys
from collections import Counter
import _v4lib as v

MD = v.ROOT / "scripts" / "merge_and_dedupe.py"
tab, line = v.literal_assign(MD, "LLM_TO_ATLAS")
tr = json.loads((v.ROOT / "mappings" / "atlas_id_translations.json").read_text(encoding="utf-8"))["translations"]
print(f"code: merge_and_dedupe.py:{line} LLM_TO_ATLAS['LLM07']={tab['LLM07']} ; translation {tab['LLM07'][0]} -> {tr[tab['LLM07'][0]]['to']}")
for p, rx in (("scripts/scrape_aiid.py", r"hallucinat.*T0058"), ("scripts/ingest_external.py", r'"AML.T0058": \["LLM07"\]')):
    for ln, t in v.grep_line(v.ROOT / p, rx):
        print(f"emitter: {p}:{ln}: {t.strip()}")

I = v.load()
T = "AML.T0115.001"
hit = [r for r in I if T in v.L(r, "mitre_atlas")]
with07 = [r for r in hit if "LLM07" in v.L(r, "owasp_llm")]
deep = [r for r in I if r.get("attack_vector") == "deepfake"]
deep_hit = [r for r in deep if T in v.L(r, "mitre_atlas")]
POIS = re.compile(r"poison|backdoor|malicious model|pickle|trojan", re.I)
pois = [r for r in hit if POIS.search(r.get("title", ""))]
st = [r for r in hit if r.get("status") not in v.NOT_STANDING]
v.claim("R32", f"rows_with_T0115.001={len(hit)} (standing {len(st)}); of_which_LLM07={len(with07)}; deepfake {len(deep_hit)}/{len(deep)}; poison-term-in-title={len(pois)}")
print("  by class:", Counter(v.src_class(r) for r in hit).most_common())
print("  attack_vector:", Counter(r.get("attack_vector") for r in hit).most_common(8))

# fire-proof: the real function, on synthetic inputs
sys.path.insert(0, str(v.ROOT / "scripts"))
import merge_and_dedupe as m  # import has no write side effects (module-level loads of mappings only)
a = m.fill_taxonomy({"owasp_llm": ["LLM07"], "owasp_asi": []})["mitre_atlas"]
b = m.fill_taxonomy({"owasp_llm": ["LLM01"], "owasp_asi": []})["mitre_atlas"]
saved = m.LLM_TO_ATLAS.pop("LLM07")
c = m.fill_taxonomy({"owasp_llm": ["LLM07"], "owasp_asi": []})["mitre_atlas"]
m.LLM_TO_ATLAS["LLM07"] = saved
v.claim("R32-fire", f"fill_taxonomy(LLM07)={a}; control LLM01={b}; LLM07 with cell removed (in-memory)={c}")

S = v.sample(hit, 20, "R32")
v.show(S, ("attack_vector", "owasp_llm"))
# V4 judgement: does 'Publish Poisoned Models' (adversary publishes a poisoned model artifact) apply? W=wrong, OK=applies
J = {}  # filled below after reading the sample
try:
    from R32_judgements import J  # noqa
except ImportError:
    pass
if J:
    assert set(J) == {r["id"] for r in S}, "sample drifted from judged ids"
    w = sum(1 for x in J.values() if x[0] == "W")
    v.claim("R32-sample", f"wrong {v.fmt_rate(w, len(J))} seed={v.SEED}:R32")
