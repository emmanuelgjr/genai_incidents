"""R67: weak mapping-table cells. Checks (1) what the cells ACTUALLY say in code (ast), (2) the row counts quoted,
(3) the pinned names the verdicts rely on. The 'weak' verdicts are judgement; V4 gives its own per cell.
"""
import json
import _v4lib as v

MD = v.ROOT / "scripts/merge_and_dedupe.py"
A, la = v.literal_assign(MD, "ASI_TO_ATLAS")
N, ln_ = v.literal_assign(MD, "ASI_TO_NIST")
LN, ll = v.literal_assign(MD, "LLM_TO_NIST")
VO, lv = v.literal_assign(MD, "_VECTOR_TO_OWASP_LLM")
T = json.loads((v.ROOT / "mappings/mitre_atlas.json").read_text(encoding="utf-8"))["techniques"]
v.claim("R67", f"cells in code: ASI_TO_ATLAS[ASI06]={A['ASI06']} (:{la}); ASI_TO_ATLAS[ASI07]={A['ASI07']}; ASI_TO_NIST[ASI07]={N['ASI07']} (:{ln_}); "
        f"LLM_TO_NIST[LLM07]={LN['LLM07']} (:{ll}); _VECTOR_TO_OWASP_LLM[memory-poisoning]={VO['memory-poisoning']} (:{lv}); deepfake={VO['deepfake']}")
print("  pinned names:", {t: (T.get(t) or {}).get("name") for t in ("AML.T0066", "AML.T0080", "AML.T0080.000", "AML.T0053")})
I = v.load()
cnt = lambda lab, f: sum(1 for r in I if lab in v.L(r, f))
l07 = [r for r in I if "LLM07" in v.L(r, "owasp_llm")]
v.claim("R67", f"rows: ASI06 {cnt('ASI06','owasp_asi')}, ASI07 {cnt('ASI07','owasp_asi')}, LLM07 {len(l07)} (carry MEASURE-2.8 {sum(1 for r in l07 if 'MEASURE-2.8' in v.L(r,'nist_ai_rmf'))}), "
        f"attack_vector memory-poisoning {sum(1 for r in I if r.get('attack_vector')=='memory-poisoning')}")
asi06 = [r for r in I if "ASI06" in v.L(r, "owasp_asi")]
v.claim("R67-fire", f"ASI06 rows carrying T0066 {sum(1 for r in asi06 if 'AML.T0066' in v.L(r,'mitre_atlas'))}/{len(asi06)}, carrying T0080* {sum(1 for r in asi06 if any(t.startswith('AML.T0080') for t in v.L(r,'mitre_atlas')))}")
mp = [r for r in I if r.get("attack_vector") == "memory-poisoning"]
v.show(mp, ("owasp_llm", "owasp_asi"))
