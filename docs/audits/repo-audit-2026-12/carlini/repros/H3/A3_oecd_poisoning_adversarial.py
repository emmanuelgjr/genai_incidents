"""H3-A3 (class a): two more OECD KEYWORD_TO_OWASP bare substrings (ingest_oecd_aim.py, `kw in text`, no boundary):
  "poisoning"   -> LLM05 + ASI06 + attack_vector model-poisoning (fires on food / drug poisoning),
  "adversarial" -> attack_vector adversarial-input (fires on "adversarial arms race", "adversary" nations, ...).
Attribution: in the committed table, ASI06 is emitted ONLY by "poisoning", and adversarial-input ONLY by
"adversarial" (checked below), so they are exact firing signatures in ingest/oecd_aim_full_incidents.json.
The OECD `rce` substring (R37/N1) is the same mechanism; these two keywords are not in R37, 02 §4 or J4.
Judgements use committed title + reference titles (the narrative is ephemeral, E21).
"""
import re
import _h3lib as h

ln, table = h.literal("ingest_oecd_aim.py", "KEYWORD_TO_OWASP")
e6 = [t for t in table if "ASI06" in t[2]]
ea = [t for t in table if t[3] == "adversarial-input"]
lines = h.grep_line("ingest_oecd_aim.py", r'^\("(poisoning|adversarial)"')
print(f"code: KEYWORD_TO_OWASP at scripts/ingest_oecd_aim.py:{ln}; rules {lines}; ASI06 emitters {e6}; adversarial-input emitters {ea}; boundary: no")

o = h.J("ingest/oecd_aim_full_incidents.json")
S = h.by_source_id(h.shipped())
P = [r for r in o if "ASI06" in r["owasp_asi"]]
SP = {x["id"]: x for r in P for x in S.get(r["source_id"], [])}
h.claim("H3-A3p", f"'poisoning' fires on {len(P)} OECD ingest rows; shipped {len(SP)}: LLM05 {sum('LLM05' in x['owasp_llm'] for x in SP.values())}, "
        f"ASI06 {sum('ASI06' in x['owasp_asi'] for x in SP.values())}, model-poisoning vector {sum(x['attack_vector']=='model-poisoning' for x in SP.values())}")
JP = {
    "INC-02021": ("W", "US military adopts Grok amid safeguard controversy; no data or model poisoning in title/refs"),
    "INC-08115": ("W", "AI misidentifies a mushroom and a user is poisoned; food poisoning"),
    "INC-01790": ("W", "woman used ChatGPT to plan fatal drug poisonings; drug poisoning"),
    "INC-01096": ("B", "OpenClaw agent security risks, broad survey; poisoning possible, not shown"),
    "INC-00484": ("OK", "refs report GEO 'poisoning' of large models (投毒); data poisoning"),
    "INC-12985": ("B", "Miasma worm compromises GitHub repos; repository compromise, poisoning of agents unclear"),
    "INC-14301": ("W", "Tripadvisor AI summaries downplay hotel complaints; no poisoning"),
    "INC-14219": ("OK", "AI data poisoning via GEO; data poisoning"),
    "INC-00107": ("W", "chatbots give inaccurate medical advice; no data or model poisoning in title/refs"),
    "INC-13321": ("OK", "DuckDuckGo AI false story after Reddit data poisoning"),
}
picked = [x["id"] for x in h.sample(list(SP.values()), 10, "A3p")]
assert sorted(picked) == sorted(JP), picked
for i in picked:
    print(f"    {i} title={SP[i]['title'][:95]!r}")
h.judge_report("H3-A3p", JP, len(SP))

A = [r for r in o if r["attack_vector"] == "adversarial-input"]
SA = {x["id"]: (r, x) for r in A for x in S.get(r["source_id"], [])}
h.claim("H3-A3a", f"'adversarial' sets attack_vector on {len(A)} OECD ingest rows; shipped {len(SA)}, still adversarial-input "
        f"{sum(x['attack_vector']=='adversarial-input' for _, x in SA.values())}")
JA = {
    "OECD-AIM-2026-03-23-d03a": ("W", "AI underwater drones cause maritime harm; no adversarial input to a model"),
    "OECD-AIM-2020-02-07-7637": ("OK", "TextFooler adversarial text attacks on language models"),
    "OECD-AIM-2026-03-09-5413": ("W", "model decrypts a benchmark answer key; specification gaming, not an adversarial input"),
    "OECD-AIM-2026-07-13-b0aa": ("W", "'adversarial arms race' in healthcare commentary"),
    "OECD-AIM-2026-06-18-a1f9": ("W", "chip-security bill against diversion to China"),
    "OECD-AIM-2021-03-06-cc1b": ("OK", "CLIP fooled by handwritten labels; typographic adversarial attack"),
    "OECD-AIM-2021-05-12-0cc1": ("B", "autonomous-vehicle failures roundup; adversarial attacks possible, not shown"),
    "OECD-AIM-2026-05-04-f4a3": ("W", "frontier-model cyber and financial-system fears"),
    "OECD-AIM-2026-04-23-389f": ("W", "AI defence systems and military robots deployed"),
}
assert sorted(JA) == sorted(r["source_id"] for r in A), sorted(r["source_id"] for r in A)
for sid in JA:
    r, x = next(v for v in SA.values() if v[0]["source_id"] == sid)
    print(f"    {sid} -> {x['id']} title={x['title'][:90]!r}")
h.judge_report("H3-A3a", JA, len(A))

def mt(text):
    llm, asi, av = set(), set(), "other"
    for kw, l, a, v in table:
        if kw in text:
            llm.update(l); asi.update(a)
            if av == "other" and v != "other":
                av = v
    return sorted(llm), sorted(asi), av
h.claim("H3-A3-fire", f"'ai misidentifies mushroom, user suffers food poisoning' -> {mt('ai misidentifies mushroom, user suffers food poisoning')}; "
        f"control 'ai misidentifies mushroom, user falls ill' -> {mt('ai misidentifies mushroom, user falls ill')}; "
        f"'warns of adversarial arms race in healthcare' -> {mt('warns of adversarial arms race in healthcare')}; control 'warns of arms race in healthcare' -> {mt('warns of arms race in healthcare')}")
