"""R02 repro (verifier V2): STIX objects present in v2.13.0 and absent in v2.14.0, with no `revoked` tombstone.

Independent route: the auditor diffed bundles by STIX `id`. Here the removed incident set is derived TWICE:
(1) from the PUBLISHED Release bundles, keyed by `x_incident_id` (not by STIX id);
(2) from the DATA at the two git tags (rows standing at v2.13.0 that no longer stand at HEAD), with no exporter
involved. The two must agree. Attack-pattern withdrawals are derived from the pinned mapping files at each tag.

Usage: python -I R02_feed_withdrawals.py <v213 stix.json> <v214 stix.json> <repo root> [release-notes path]
Fire input (no-defect): pass the same bundle twice -> removed=0 everywhere; or a v2.14.0 bundle that carries a
`revoked: true` SDO for every removed id -> `revoked_tombstones` equals the removed count.
"""
import collections
import json
import subprocess
import sys


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)["objects"]


def git_json(root, ref, path):
    out = subprocess.run(["git", "-C", root, "show", f"{ref}:{path}"], capture_output=True, check=True).stdout
    return json.loads(out.decode("utf-8"))


def main():
    b13, b14, root = sys.argv[1], sys.argv[2], sys.argv[3]
    notes = sys.argv[4] if len(sys.argv) > 4 else None
    o13, o14 = load(b13), load(b14)
    ids13 = {o["id"]: o for o in o13}
    ids14 = {o["id"]: o for o in o14}
    removed = [ids13[i] for i in ids13.keys() - ids14.keys()]
    by_type = collections.Counter(o["type"] for o in removed)
    print(f"CLAIM R02 removed_by_type {dict(sorted(by_type.items()))}")
    inc13 = {o["x_incident_id"] for o in o13 if o["type"] == "x-genai-incident"}
    inc14 = {o["x_incident_id"] for o in o14 if o["type"] == "x-genai-incident"}
    bundle_removed = inc13 - inc14
    print(f"CLAIM R02 incident_ids_removed_from_published_bundle {len(bundle_removed)} {sorted(bundle_removed)}")
    revoked = [o for o in o14 if o.get("revoked") is True]
    print(f"CLAIM R02 revoked_tombstones_in_v214 {len(revoked)}")

    # Data route: no exporter code involved.
    not_standing = {"retracted", "unverified"}
    d13 = git_json(root, "v2.13.0", "data/incidents.json")["incidents"]
    d14 = git_json(root, "HEAD", "data/incidents.json")["incidents"]
    stand13 = {r["id"] for r in d13 if r.get("status") not in not_standing}
    st14 = {r["id"]: r.get("status") for r in d14}
    data_removed = {i for i in stand13 if st14.get(i) in not_standing or i not in st14}
    print(f"CLAIM R02 data_route_standing_at_v213_not_at_head {len(data_removed)} "
          f"statuses={dict(collections.Counter(st14.get(i) for i in data_removed))}")
    print(f"CLAIM R02 bundle_set_equals_data_set {bundle_removed == data_removed}")

    # Technique withdrawals from the pins at each tag (no bundle involved).
    a13 = {o["external_references"][0]["external_id"] for o in o13 if o["type"] == "attack-pattern"}
    a14 = {o["external_references"][0]["external_id"] for o in o14 if o["type"] == "attack-pattern"}
    gone = sorted(a13 - a14)
    print(f"CLAIM R02 attack_patterns_removed {len(gone)} {gone} added {sorted(a14 - a13)}")
    hit = sum(1 for o in o13 if o["type"] == "x-genai-incident" and set(o.get("x_mitre_atlas") or []) & set(gone))
    print(f"CLAIM R02 v213_incident_sdos_referencing_removed_technique {hit}")

    if notes:
        txt = open(notes, encoding="utf-8").read()
        print("CLAIM R02 notes_disclose_unverified_omitted_from_stix "
              f"{'omitted from the site and from' in txt and 'STIX, TAXII, MISP' in txt}")
        print(f"CLAIM R02 notes_mention_revoked {'revoked' in txt.lower()} notes_mention_1967 {'1,967' in txt or '1967' in txt}")


if __name__ == "__main__":
    main()
