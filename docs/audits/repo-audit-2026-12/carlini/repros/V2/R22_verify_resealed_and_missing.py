"""R22 repro (verifier V2): export verification cannot detect (M21) a bundle whose content was changed and whose
sums were regenerated, or (M20) a missing served tree.

Independent route: auditor 05 removed the first SDO and deleted BOTH taxii2 and misp. This uses different
mutations: (a) CONTENT tamper with the object count unchanged -- flip `x_severity` on one incident SDO and drop
one `exploits` relationship while adding none (counts move by one relationship), in the TAXII objects.json and the
docs/data bundle, then reseal with gen_data_integrity.py; (b) delete ONE tree (docs/misp only). Each mutation is
applied to a fresh copy of a built scratch tree and scripts/verify_data_integrity.py is run on it.

MUTATES ITS ARGUMENT: pass only a scratch clone that has been built (pages.yml order) and that contains a file
named SCRATCH_CLONE at its root; the script refuses otherwise. It copies that tree per case and never touches it.

Usage: python -I R22_verify_resealed_and_missing.py <built scratch clone> <work dir>
Fire input (no-defect / the gate firing): case `unsealed` (tamper WITHOUT resealing) must return rc 1; the
baseline must return rc 0. If verify detected re-sealed tampering, case `resealed` would return rc 1.
"""
import json
import os
import shutil
import subprocess
import sys

src, work = sys.argv[1], sys.argv[2]
if not os.path.exists(os.path.join(src, "SCRATCH_CLONE")):
    sys.exit("refusing: no SCRATCH_CLONE marker in " + src)


def fresh(name):
    dst = os.path.join(work, name)
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".git"))
    return dst


ENV = dict(os.environ, GITHUB_SHA="0" * 40, SOURCE_DATE_EPOCH="1760000000")  # the copies have no .git


def run(cwd, *args):
    r = subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", env=ENV)
    return r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1][:160]


def tamper(path):
    with open(path, encoding="utf-8") as f:
        b = json.load(f)
    objs = b["objects"]
    inc = next(o for o in objs if o["type"] == "x-genai-incident" and o.get("x_severity") == "Low")
    inc["x_severity"] = "Critical"
    k = next(n for n, o in enumerate(objs) if o["type"] == "relationship" and o["relationship_type"] == "exploits")
    del objs[k]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(b, indent=2, ensure_ascii=False) + "\n")
    return inc["x_incident_id"]


STIX = os.path.join("docs", "data", "incidents.stix.json")
TAXII = None
for dp, _, fs in os.walk(os.path.join(src, "docs", "taxii2")):
    if "objects.json" in fs:
        TAXII = os.path.relpath(os.path.join(dp, "objects.json"), src)

d = fresh("baseline")
print(f"CLAIM R22 baseline rc={run(d, 'scripts/verify_data_integrity.py')}")

d = fresh("unsealed")
iid = tamper(os.path.join(d, STIX))
print(f"CLAIM R22 control_tamper_without_reseal incident={iid} rc={run(d, 'scripts/verify_data_integrity.py')}")

d = fresh("resealed")
tamper(os.path.join(d, STIX))
tamper(os.path.join(d, TAXII))
print(f"CLAIM R22 reseal gen rc={run(d, 'scripts/gen_data_integrity.py')[0]}")
print(f"CLAIM R22 M21-variant severity_flip+relationship_drop_resealed rc={run(d, 'scripts/verify_data_integrity.py')}")

d = fresh("misp_missing")
shutil.rmtree(os.path.join(d, "docs", "misp"))
print(f"CLAIM R22 M20-variant docs_misp_absent rc={run(d, 'scripts/verify_data_integrity.py')}")
