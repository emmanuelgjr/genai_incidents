"""H3-A1 (class a): OECD KEYWORD_TO_OWASP bare substring "supply chain" -> LLM04 + ASI04 (+ attack_vector supply-chain),
cascading to AML.T0010 via fill_taxonomy. It fires on PHYSICAL / geopolitical supply chains (chip smuggling, RAM
shortages, delivery trucks, drone production). Attribution: in the OECD map, "supply chain" is the ONLY keyword that
emits LLM04 or ASI04 (checked from the committed table below), so ASI04 in the committed ingest output
ingest/oecd_aim_full_incidents.json is an exact firing signature. The deciding narrative is ephemeral (E21), so
judgements use the committed title + reference titles only.
"""
import ast
import _h3lib as h

ln, table = h.literal("ingest_oecd_aim.py", "KEYWORD_TO_OWASP")
emit = [(kw, l, a, av) for kw, l, a, av in table if "LLM04" in l or "ASI04" in a]
src = (h.ROOT / "scripts/ingest_oecd_aim.py").read_text(encoding="utf-8")
fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "map_taxonomy")
uses_substring = "if kw in text:" in ast.get_source_segment(src, fn)
rule_ln = next(i for i, t in h.grep_line("ingest_oecd_aim.py", r'^\("supply chain"'))
print(f"code: scripts/ingest_oecd_aim.py:{rule_ln} (table starts :{ln}); emitters of LLM04/ASI04 in the table: {emit}; "
      f"map_taxonomy uses bare `kw in text`: {uses_substring}; word boundary: no")

o = h.J("ingest/oecd_aim_full_incidents.json")
fired = [r for r in o if "ASI04" in r["owasp_asi"]]
S = h.by_source_id(h.shipped())
ship = {x["id"]: x for r in fired for x in S.get(r["source_id"], [])}
h.claim("H3-A1", f"rule fires on {len(fired)} of {len(o)} OECD ingest rows; shipped rows {len(ship)}: LLM04 "
        f"{sum('LLM04' in x['owasp_llm'] for x in ship.values())}, ASI04 {sum('ASI04' in x['owasp_asi'] for x in ship.values())}, "
        f"AML.T0010 {sum('AML.T0010' in x['mitre_atlas'] for x in ship.values())}, attack_vector=supply-chain "
        f"{sum(x['attack_vector'] == 'supply-chain' for x in ship.values())}")
SW = ["software", "package", "npm", "pypi", "dependency", "library", "repository", "github", "plugin", "extension", "sdk", "update"]
def txt(x):
    return (x["title"] + " " + " ".join(r.get("title", "") for r in x["references"][1:])).lower()
nosw = [x for x in ship.values() if not any(w in txt(x) for w in SW)]
print(f"  shipped rows with no software-supply-chain word ({SW}) in committed title/ref titles: {len(nosw)}/{len(ship)}")

# H3 judgements (seed 20261201:A1). Question: is "AI supply-chain compromise" (LLM04 / ASI04 / AML.T0010) right?
JD = {
    "INC-14316": ("W", "AI cyber tools as a global risk / insurance; no software or model supply chain"),
    "INC-01115": ("W", "hard-coded Gemini API keys in Android apps; key exposure, not a supply-chain compromise"),
    "INC-00780": ("W", "China espionage / semiconductor talent poaching in Taiwan; geopolitical supply chain"),
    "INC-02027": ("W", "smuggling of Nvidia chips to China; physical goods supply chain"),
    "INC-00626": ("W", "Mythos finds macOS vulnerabilities; no supply chain"),
    "INC-07124": ("W", "WeRide driverless-vehicle testing; no supply chain"),
    "INC-07741": ("W", "AI-driven RAM shortage; hardware market supply"),
    "INC-01966": ("W", "Ukrainian drone production expanding in Europe; manufacturing supply chain"),
    "INC-14222": ("W", "Mythos cyber risk for Indian enterprises; no supply chain"),
    "INC-07115": ("W", "Walmart driverless delivery trucks; logistics supply chain"),
}
picked = [x["id"] for x in h.sample(list(ship.values()), 10, "A1")]
assert sorted(picked) == sorted(JD), (picked, sorted(JD))
for i in picked:
    print(f"    {i} title={ship[i]['title'][:90]!r}")
h.judge_report("H3-A1", JD, len(ship))

# fire-proof: the committed loop on the committed table, positive and control strings.
def mt(text):
    llm, asi, av = set(), set(), "other"
    for kw, l, a, v in table:
        if kw in text:
            llm.update(l); asi.update(a)
            if av == "other" and v != "other":
                av = v
    return sorted(llm), sorted(asi), av
h.claim("H3-A1-fire", f"'us probes nvidia chip smuggling amid supply chain concerns' -> {mt('us probes nvidia chip smuggling amid supply chain concerns')}; "
        f"control 'us probes nvidia chip smuggling' -> {mt('us probes nvidia chip smuggling')}")
