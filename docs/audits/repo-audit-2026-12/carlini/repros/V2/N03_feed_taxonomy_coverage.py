"""N03 repro (verifier V2, new): STIX and MISP declare pinned versions for taxonomies whose codes they do not carry.

The STIX `identity.x_taxonomy_versions` is documented (export_stix.py docstring) as the versions "that the x_*
mapping properties refer to", and every MISP event carries `genai-incidents:taxonomy-<name>` tags, including
owasp-dsgai, maestro and nist-ai-rmf. This measures, per taxonomy field, how many standing rows carry a non-empty
mapping (from data at the release tag) and how many of those rows carry it in each PUBLISHED channel (Release STIX
bundle, Release MISP feed, HF jsonl).

Usage: python -I N03_feed_taxonomy_coverage.py <repo root> <stix bundle> <misp dir> <hf incidents.jsonl>
Fire input (no-defect): a channel that carries the field -> carried == rows. HF is the in-data control (it carries
every field); the selftest line shows the MISP tag matcher finding a synthetic nist-ai-rmf tag.
"""
import glob
import json
import os
import subprocess
import sys

root, stix, misp_dir, hf = sys.argv[1:5]
rows = json.loads(subprocess.run(["git", "-C", root, "show", "v2.14.0:data/incidents.json"],
                                 capture_output=True, check=True).stdout.decode("utf-8"))["incidents"]
rows = [r for r in rows if r.get("status") not in ("retracted", "unverified")]
# field -> (STIX property, MISP tag prefix, pinned taxonomy key)
FIELDS = {"owasp_llm": ("x_owasp_llm", "genai-incidents:owasp-llm=", "owasp_llm"),
          "owasp_asi": ("x_owasp_asi", "genai-incidents:owasp-asi=", "owasp_asi"),
          "mitre_atlas": ("x_mitre_atlas", "mitre-atlas:technique=", "atlas"),
          "nist_ai_rmf": ("x_nist_ai_rmf", "genai-incidents:nist-ai-rmf=", "nist_ai_rmf"),
          "owasp_dsgai": ("x_owasp_dsgai", "genai-incidents:owasp-dsgai=", "owasp_dsgai"),
          "maestro_layers": ("x_maestro_layers", "genai-incidents:maestro", "maestro"),
          "capec_ids": ("x_capec_ids", "genai-incidents:capec", "capec")}
has = {f: {r["id"] for r in rows if r.get(f)} for f in FIELDS}

objs = json.load(open(stix, encoding="utf-8"))["objects"]
ident = next(o for o in objs if o["type"] == "identity")["x_taxonomy_versions"]
sdo = {o["x_incident_id"]: o for o in objs if o["type"] == "x-genai-incident"}


def misp_has(tags, prefix):
    return any(t.startswith(prefix) for t in tags)


print(f"CLAIM N03 selftest misp_match={misp_has(['genai-incidents:nist-ai-rmf=\"GOVERN-1.1\"'], 'genai-incidents:nist-ai-rmf=')}")
misp_tags = {}
event_tax = set()
for f in glob.glob(os.path.join(misp_dir, "*.json")):
    ev = json.load(open(f, encoding="utf-8")).get("Event")
    if not ev:
        continue
    event_tax |= {t["name"].split("=")[0] for t in ev.get("Tag", []) if "taxonomy-" in t["name"]}
    for a in ev["Attribute"]:
        names = [t["name"] for t in a.get("Tag", [])]
        iid = next((n.split('"')[1] for n in names if n.startswith("genai-incidents:incident-id=")), None)
        if iid:
            misp_tags.setdefault(iid, set()).update(names)
hfrows = {}
with open(hf, encoding="utf-8") as fh:
    for line in fh:
        r = json.loads(line)
        hfrows[r["id"]] = r

for f, (sp, mp, tk) in FIELDS.items():
    ids = has[f]
    st = sum(1 for i in ids if sdo.get(i, {}).get(sp))
    mi = sum(1 for i in ids if misp_has(misp_tags.get(i, ()), mp))
    h = sum(1 for i in ids if hfrows.get(i, {}).get(f))
    print(f"CLAIM N03 {f} rows={len(ids)} stix={st} misp={mi} hf={h} "
          f"stix_identity_pins={tk in ident} misp_event_pins={'genai-incidents:taxonomy-' + tk.replace('_', '-') in event_tax}")
