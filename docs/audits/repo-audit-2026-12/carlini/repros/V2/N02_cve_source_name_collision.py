"""N02 repro (verifier V2, new): incident SDO external_references copy a row reference's `type` into
`source_name`; rows whose reference type is "cve" therefore emit `source_name: "cve"` WITHOUT the `external_id`
that STIX 2.1 requires for that reserved source name (the CVE id is put in `description`). The reference
stix2-validator rejects these objects ("If the external reference is a CVE, 'source_name' must be 'cve' and
'external_id' must be in the CVE format").

Routes: (1) structural count on the published bundle (no validator); (2) the data rows whose references have
type "cve" (no exporter); (3) the reference validator on one affected SDO as published and as corrected
(external_id added), which is the fire-proof: corrected -> no CVE oneOf error.

Usage: <venv with stix2-validator>/python -I N02_cve_source_name_collision.py <bundle.json> <data/incidents.json>
Fire input (no-defect): refs with source_name "cve" all carrying external_id CVE-YYYY-NNNN -> bad_refs=0 and the
`corrected` validator line reports cve_oneof_errors=0.
"""
import copy
import json
import sys

from stix2validator import ValidationOptions, validate_instance

objs = json.load(open(sys.argv[1], encoding="utf-8"))["objects"]
bad_refs = 0
bad_sdos = []
for o in objs:
    if o["type"] != "x-genai-incident":
        continue
    n = sum(1 for r in o["external_references"] if r.get("source_name") == "cve" and "external_id" not in r)
    if n:
        bad_refs += n
        bad_sdos.append(o)
print(f"CLAIM N02 bundle bad_cve_refs={bad_refs} incident_sdos_affected={len(bad_sdos)}")

rows = json.load(open(sys.argv[2], encoding="utf-8"))["incidents"]
stand = [r for r in rows if r.get("status") not in ("retracted", "unverified")]
typed = [r["id"] for r in stand if any(ref.get("type") == "cve" and ref.get("url") for ref in r.get("references") or [])]
print(f"CLAIM N02 data standing_rows_with_reference_type_cve={len(typed)}")


def cve_errors(o):
    r = validate_instance(o, ValidationOptions(version="2.1"))
    return sum("If the external reference is a CVE" in str(e) for e in r.errors)


o = bad_sdos[0]
fixed = copy.deepcopy(o)
for r in fixed["external_references"]:
    if r.get("source_name") == "cve" and "external_id" not in r:
        r["external_id"] = r["description"]
print(f"CLAIM N02 validator {o['x_incident_id']} published cve_oneof_errors={cve_errors(o)} "
      f"corrected cve_oneof_errors={cve_errors(fixed)}")
