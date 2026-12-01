"""H3-A5 (class a): ingest_cve_nvd_expanded.map_owasp_and_atlas (reused by ingest_avid and ingest_cvelistv5):
    if "model" in d and ("poison" in d or "backdoor" in d): atlas.append("AML.T0018")
Three bare substrings, no boundary, co-occurring anywhere in the advisory text. "model" matches "threat model",
Juju's "controller model", "data model"; "poison"/"backdoor" match cache poisoning, poisoned CI pipelines, container
backdoors. N2 (J4) covers the neighbouring `dataset` rule at :298; this rule (:300-301) is not in R32-R42/N1-N3/02.
Attribution: rows counted only when the committed ingest description itself satisfies the condition AND the ingest row
carries T0018 (19 nvd_expanded rows carry T0018 without the trigger in their committed description; they are
EXCLUDED as unattributed, not counted).
"""
import re
import _h3lib as h

for i, t in h.grep_line("ingest_cve_nvd_expanded.py", r'"model" in d and'):
    print(f"code: scripts/ingest_cve_nvd_expanded.py:{i}: {t}")
print("code: reuse:", h.grep_line("ingest_avid.py", r"import infer_attack_vector, map_owasp_and_atlas"), h.grep_line("ingest_cvelistv5.py", r"import infer_attack_vector, map_owasp_and_atlas"))
def trig(d):
    d = d.lower()
    return "model" in d and ("poison" in d or "backdoor" in d)
rows, unattrib = [], 0
for f in ["cve_nvd_expanded.json", "wave12_cvelistv5.json", "wave12_avid.json"]:
    for r in h.J("ingest/" + f):
        if "AML.T0018" in (r.get("mitre_atlas") or []):
            if trig(r["description"]):
                rows.append(r)
            else:
                unattrib += 1
S = h.by_source_id(h.shipped())
ship = {x["id"]: (r, x) for r in rows for x in S.get(r["source_id"], [])}
h.claim("H3-A5", f"rule-attributed ingest rows {len(rows)} (unattributed T0018 rows excluded: {unattrib}); shipped rows {len(ship)}, "
        f"carrying AML.T0018 {sum('AML.T0018' in x['mitre_atlas'] for _, x in ship.values())}")
pick = h.sample([x for _, x in ship.values()], 10, "A5")
for x in pick:
    d = ship[x["id"]][0]["description"]
    m = re.search(r"(?i)poison|backdoor", d); mm = re.search(r"(?i)model", d)
    print(f"    {x['id']} {x['title'][:60]!r} | trigger: ...{re.sub(r'[ \t\r\n]+', ' ', d[max(0, m.start()-50): m.start()+40])}... | model: ...{re.sub(r'[ \t\r\n]+', ' ', d[max(0, mm.start()-25): mm.start()+20])}...")
# Question: is AML.T0018 (Manipulate AI Model, formerly "Backdoor ML Model") right for this advisory?
JD = {
    "INC-15799": ("B", "Keras HDF5 shape-bomb DoS delivered in a malicious model file; a malicious model, but a DoS, not a model backdoor"),
    "INC-08786": ("W", "PHPUnit argument injection; 'Poisoned Pipeline Execution' (CI) + 'Threat Model' heading"),
    "INC-08971": ("W", "Juju controller-log read; 'poison binaries' + Juju's 'controller model' (an infrastructure term)"),
    "INC-09959": ("B", "Picklescan detection bypass; enables poisoned model files, close to T0018"),
    "INC-04279": ("B", "EmbedAI data poisoning of the app's language model; poisoning, T0020 fits better, T0018 arguable"),
    "INC-16984": ("B", "ModelScope unsafe YAML in model configs; malicious model repository, close"),
    "INC-16226": ("W", "transformers config policy bypass; 'backdoor deployment' means host persistence, not a model backdoor"),
    "INC-13466": ("W", "vLLM Docker build runs code as root and can 'backdoor every container image'; no model manipulated"),
    "INC-08970": ("W", "Juju resource-cache poisoning; 'model uuid' is a Juju infrastructure term"),
    "INC-02474": ("B", "Cursor prompt injection; text says a malicious model or backdoor might trigger it; arguable"),
}
assert sorted(JD) == sorted(x["id"] for x in pick), sorted(x["id"] for x in pick)
h.judge_report("H3-A5", JD, len(ship))
h.claim("H3-A5-fire", f"rule on 'cache poisoning in the threat model section': {trig('cache poisoning in the threat model section')}; "
        f"control 'cache poisoning in the threat section': {trig('cache poisoning in the threat section')}")
