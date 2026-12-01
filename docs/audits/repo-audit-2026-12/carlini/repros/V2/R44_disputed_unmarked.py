"""R44 repro (verifier V2): the `status: disputed` rows carry no marker in STIX, TAXII or MISP (HF does).

Independent route: the disputed id set comes from the RELEASE ASSET incidents.min.json. Each channel is then read
from its own published copy (Release STIX bundle, Release taxii2.zip objects.json, Release misp-feed.zip events,
HF incidents.jsonl) and searched for ANY trace of the status on that id: a key or value containing "disput" or
"status", or a STIX `confidence` property.

Usage: python -I R44_disputed_unmarked.py <release incidents.min.json> <stix bundle> <taxii objects.json>
                                          <misp dir> <hf incidents.jsonl>
Fire input (no-defect): an SDO/attribute that carries x_status/confidence/a status tag -> marked>0. The selftest line
runs the detector on a synthetic marked SDO and an unmarked one.
"""
import glob
import json
import os
import sys

minj, stix, taxii, misp_dir, hf = sys.argv[1:6]
disputed = {r["id"] for r in json.load(open(minj, encoding="utf-8"))["incidents"] if r.get("status") == "disputed"}


def marked(obj):
    """A MACHINE-READABLE marker: a status/confidence key anywhere, or a label/tag value naming the status.
    Free text (description, name, comment) is excluded: an upstream CVE description that says "** DISPUTED **"
    is not a marker a consumer can filter on. Free-text mentions are counted separately."""
    def walk(n, key=None):
        if isinstance(n, dict):
            for k, v in n.items():
                if k in ("x_status", "status", "confidence") or walk(v, k):
                    return True
            return False
        if isinstance(n, list):
            return any(walk(v, key) for v in n)
        return key in ("labels", "tags", "name_tag") and "disput" in str(n).lower()
    return walk(obj)


def free_text(obj):
    return any("disput" in str(obj.get(k, "")).lower() for k in ("description", "name", "comment"))


print(f"CLAIM R44 selftest marked_sdo={marked({'x_status': 'disputed'})} marked_tag={marked({'tags': ['s=\\"disputed\\"']})} "
      f"unmarked_sdo={marked({'name': 'x', 'description': 'DISPUTED upstream'})}")
print(f"CLAIM R44 disputed_rows_in_release_asset={len(disputed)}")

for label, path in (("stix", stix), ("taxii", taxii)):
    objs = json.load(open(path, encoding="utf-8"))["objects"]
    sdos = [o for o in objs if o.get("x_incident_id") in disputed]
    print(f"CLAIM R44 {label} disputed_present={len(sdos)} machine_marked={sum(marked(o) for o in sdos)} "
          f"free_text_mentions_disput={sum(free_text(o) for o in sdos)}")

present, mk = set(), 0
for f in glob.glob(os.path.join(misp_dir, "*.json")):
    ev = json.load(open(f, encoding="utf-8")).get("Event")
    if not ev:
        continue
    for a in ev["Attribute"]:
        ids = [t["name"].split('"')[1] for t in a.get("Tag", []) if t["name"].startswith("genai-incidents:incident-id=")]
        if ids and ids[0] in disputed:
            present.add(ids[0])
            mk += marked({"tags": [t["name"] for t in a.get("Tag", [])]})
print(f"CLAIM R44 misp disputed_present={len(present)} marked_attributes={mk}")

n = m = 0
with open(hf, encoding="utf-8") as fh:
    for line in fh:
        r = json.loads(line)
        if r.get("id") in disputed:
            n += 1
            m += r.get("status") == "disputed"
print(f"CLAIM R44 hf disputed_present={n} carries_status={m}")
