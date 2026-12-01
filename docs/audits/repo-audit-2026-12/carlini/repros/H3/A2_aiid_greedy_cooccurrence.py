"""H3-A2 (class a): scrape_aiid TAXONOMY_RULES (reused by ingest_aiid_snapshot.py) greedy co-occurrence rules.
`tool.*misuse|tool.*abuse|plugin.*compromise` -> LLM03 + ASI02 + AML.T0053 + attack_vector tool-abuse, and
`poisoning|backdoor` -> LLM05 + ASI06 + AML.T0020 + AML.T0018 + model-poisoning. With no word boundary and `.*`
spanning the whole title+narrative, "tool" and "abuse" need only co-occur anywhere ("screening TOOL for child
ABUSE cases"), and "poisoning" fires on drug poisoning or a malware "backdoor".
Attribution: in TAXONOMY_RULES, AML.T0053 is emitted ONLY by the tool rule and AML.T0020 ONLY by the
poisoning|backdoor rule (checked below from the committed table), so those codes in the committed ingest output
ingest/aiid_full.json are exact firing signatures. The deciding AIID narrative is not committed; judgements use the
committed title. Not in 02 §4's scrape_aiid list (hallucinat, ransom, copilot, deepfake|impersonat, election, fgsm).
"""
import re
import _h3lib as h

ln, rules = h.literal("scrape_aiid.py", "TAXONOMY_RULES")
tool = [r for r in rules if "AML.T0053" in r[3]]
pois = [r for r in rules if "AML.T0020" in r[3]]
print(f"code: scripts/scrape_aiid.py TAXONOMY_RULES at :{ln}; T0053 emitters {[(r[0], r[4]) for r in tool]}; T0020 emitters {[(r[0], r[4]) for r in pois]}")
for i, t in h.grep_line("scrape_aiid.py", r'r"tool\.\*misuse|r"poisoning\|backdoor"'):
    print(f"code: scripts/scrape_aiid.py:{i}: {t}")
print("code: ingest_aiid_snapshot.py imports:", h.grep_line("ingest_aiid_snapshot.py", r"^TAXONOMY_RULES,$|map_taxonomy"))

A = h.J("ingest/aiid_full.json")
S = h.by_source_id(h.shipped())
def shipped_for(rows):
    return {x["id"]: (r, x) for r in rows for x in S.get(r["source_id"], [])}

T = [r for r in A if "AML.T0053" in r["mitre_atlas"]]
ST = shipped_for(T)
h.claim("H3-A2a", f"tool rule fires on {len(T)} of {len(A)} AIID ingest rows; shipped rows {len(ST)}: T0053 "
        f"{sum('AML.T0053' in x['mitre_atlas'] for _, x in ST.values())}, ASI02 {sum('ASI02' in x['owasp_asi'] for _, x in ST.values())}, "
        f"LLM03 {sum('LLM03' in x['owasp_llm'] for _, x in ST.values())}, attack_vector=tool-abuse {sum(x['attack_vector']=='tool-abuse' for _, x in ST.values())}")
# Population is 10 (<= sample size), so every firing row is judged. Question: is "agent tool misuse" (ASI02/T0053/tool-abuse) right?
JA = {
    "AIID-238": ("W", "Oregon screening tool for child-abuse cases, racial bias; 'tool' + 'child abuse'"),
    "AIID-486": ("B", "AI video tool used by people to make propaganda; human misuse of a product, not agent tool misuse"),
    "AIID-502": ("W", "Pennsylvania family-screening tool, discriminatory effects; child-welfare screening"),
    "AIID-734": ("W", "LLMs repeat Russian disinformation; no tool misuse"),
    "AIID-774": ("B", "influence operations using OpenAI tools; human misuse of a product"),
    "AIID-1203": ("W", "man charged for AI-generated child sexual abuse material; 'tool' + 'abuse material'"),
    "AIID-1210": ("OK", "malicious Nx npm packages weaponize AI coding agents; agent tools abused"),
    "AIID-1352": ("W", "teen sells deepfake images of schoolmates; no tool misuse in the ASI02 sense"),
    "AIID-1792": ("W", "employee uploads patient data to an unapproved AI tool; data-governance breach"),
    "AIID-1823": ("W", "research used patient data in AI tools without authorisation; data-governance breach"),
}
assert sorted(JA) == sorted(r["source_id"] for r in T), sorted(r["source_id"] for r in T)
for sid in sorted(JA, key=lambda s: int(s.split("-")[1])):
    r = next(r for r in T if r["source_id"] == sid)
    print(f"    {sid} -> {[x['id'] for x in S.get(sid, [])]} title={r['title'][:90]!r}")
h.judge_report("H3-A2a", JA, len(T))

P = [r for r in A if "AML.T0020" in r["mitre_atlas"]]
SP = shipped_for(P)
h.claim("H3-A2b", f"poisoning|backdoor rule fires on {len(P)} AIID ingest rows; shipped rows {len(SP)}: T0020 "
        f"{sum('AML.T0020' in x['mitre_atlas'] for _, x in SP.values())}, ASI06 {sum('ASI06' in x['owasp_asi'] for _, x in SP.values())}, "
        f"LLM05 {sum('LLM05' in x['owasp_llm'] for _, x in SP.values())}, model-poisoning vector {sum(x['attack_vector']=='model-poisoning' for _, x in SP.values())}; "
        f"severities {[x['severity'] for _, x in SP.values()]}")
JP = {
    "AIID-1204": ("W", "ChatGPT reinforced delusions before a murder-suicide; no data or model poisoning"),
    "AIID-1399": ("W", "woman used ChatGPT to assess lethal drug mixtures; drug poisoning, not model poisoning"),
    "AIID-1680": ("B", "Cline issue-triage workflow exploited to publish an unauthorised release; title names no model or training-data poisoning, trigger term not in title; uncertain, so B"),
    "AIID-1794": ("W", "espionage group used AI agents to breach systems; 'backdoor' is malware, not a model backdoor"),
}
assert sorted(JP) == sorted(r["source_id"] for r in P), sorted(r["source_id"] for r in P)
for sid in sorted(JP):
    r = next(r for r in P if r["source_id"] == sid)
    print(f"    {sid} -> {[x['id'] for x in S.get(sid, [])]} title={r['title'][:90]!r}")
h.judge_report("H3-A2b", JP, len(P))

# fire-proof: the committed regexes on positive and control strings (same re.search call map_taxonomy makes).
t_re, p_re = tool[0][0], pois[0][0]
pos = "oregon's screening tool for child abuse cases discontinued"
ctl = "oregon's screening tool for child welfare cases discontinued"
h.claim("H3-A2-fire", f"tool rule on {pos!r}: {bool(re.search(t_re, pos))}; control {ctl!r}: {bool(re.search(t_re, ctl))}; "
        f"poisoning rule on 'woman plans fatal drug poisonings': {bool(re.search(p_re, 'woman plans fatal drug poisonings'))}; "
        f"control 'woman plans fatal drug overdoses': {bool(re.search(p_re, 'woman plans fatal drug overdoses'))}")
