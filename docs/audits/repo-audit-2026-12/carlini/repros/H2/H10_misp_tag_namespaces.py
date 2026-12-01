"""(b) variant of R82/F10 (8 veris values outside MISP's veris taxonomy): every machinetag NAMESPACE the v2.14.0
MISP feed emits, checked against MISP's own taxonomy registry (misp-taxonomies MANIFEST.json, fetched from
GitHub main) and, for ATLAS, against MISP's ATLAS galaxy (misp-galaxy clusters/mitre-atlas-attack-pattern.json).
A namespace absent from the registry is a local tag on every MISP instance: it is not selectable from a taxonomy,
has no colour/exclusivity, and does not link to the ATLAS galaxy clusters MISP already ships.
Inputs: $H2_SCRATCH/h2-misptax/{MANIFEST.json, tlp.json, atlas-galaxy.json}, $H2_SCRATCH/h2-assets/misp/*.json.
Fire-proof: 'tlp' (registered) and 'veris' (registered) are reported as registered; tlp:clear is in tlp's values."""
import collections, re
from _h2lib import ASSETS, SCRATCH, jload

T = SCRATCH / "h2-misptax"
registered = {t["name"] for t in jload(T / "MANIFEST.json")["taxonomies"]}
tlp = jload(T / "tlp.json")
tlp_vals = {p["value"] for p in tlp["predicates"]}
galaxy_ids = {v.get("meta", {}).get("external_id") for v in jload(T / "atlas-galaxy.json")["values"]}

uses = collections.Counter()
atlas_vals = collections.Counter()
for p in (ASSETS / "misp").glob("*.json"):
    if p.name in ("manifest.json", "build_manifest.json"):
        continue
    ev = jload(p)["Event"]
    tags = [t["name"] for t in ev.get("Tag", [])] + [t["name"] for a in ev["Attribute"] for t in a.get("Tag", [])]
    for name in tags:
        ns = name.split(":", 1)[0] if ":" in name else "(no namespace)"
        uses[ns] += 1
        m = re.match(r'mitre-atlas:technique="([^"]+)"', name)
        if m:
            atlas_vals[m.group(1)] += 1
report = {ns: (n, ns in registered) for ns, n in uses.most_common()}
print(f"CLAIM H10 registry_taxonomies={len(registered)} namespaces_in_feed={report}")
unreg = {ns: n for ns, (n, ok) in report.items() if not ok}
print(f"CLAIM H10 unregistered_namespaces={unreg} unregistered_tag_uses={sum(unreg.values())} of {sum(uses.values())}")
in_gal = sum(n for v, n in atlas_vals.items() if v in galaxy_ids)
print(f"CLAIM H10 mitre-atlas:technique distinct={len(atlas_vals)} uses={sum(atlas_vals.values())} "
      f"values_present_in_MISP_ATLAS_galaxy={sum(1 for v in atlas_vals if v in galaxy_ids)}/{len(atlas_vals)} "
      f"(uses {in_gal}) -- emitted as a tag namespace, not as misp-galaxy:mitre-atlas-attack-pattern")
print(f"CLAIM H10 FIRE tlp_registered={'tlp' in registered} veris_registered={'veris' in registered} "
      f"tlp_clear_value={'clear' in tlp_vals} bogus_registered={'h2-bogus' in registered}")
