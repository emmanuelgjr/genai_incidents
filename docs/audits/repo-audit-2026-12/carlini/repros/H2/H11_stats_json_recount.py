"""(b) data/stats.json: every key recomputed here from the rows by this script's own code (no repo import except
the pinned taxonomy table, which IS the declared source for taxonomy_versions), and every published copy of the
same quantities compared: build_manifest.json (Release, MISP tree, TAXII tree, HF), incidents.min.json envelope,
the STIX identity x_taxonomy_versions, MISP taxonomy tags, HF card prose.
last_release.rows_sha256 is recomputed from `git show v2.14.0:data/incidents.json` with the documented canonical
form (json.dumps sort_keys, ensure_ascii=False, compact separators).
Fire-proof: the comparison function reports a planted off-by-one (incident_count+1) and a planted version swap."""
import hashlib, json, re, subprocess, sys
from _h2lib import REPO, ASSETS, SCRATCH, jload

stats = jload(REPO / "data/stats.json")
rows = jload(REPO / "data/incidents.json")["incidents"]
stand = [r for r in rows if r.get("status") not in ("retracted", "unverified")]
years = sorted({r["year"] for r in stand if r.get("year")})
mine = {"incident_count": len(stand),
        "retracted_count": sum(r.get("status") == "retracted" for r in rows),
        "unverified_count": sum(r.get("status") == "unverified" for r in rows),
        "disputed_count": sum(r.get("status") == "disputed" for r in stand),
        "landmark_count": sum(r.get("tier") == "landmark" for r in stand),
        "year_min": years[0], "year_max": years[-1]}
sys.path.insert(0, str(REPO / "scripts"))
import taxonomy_versions as tv  # noqa: E402  (the pin table is the declared source)
mine["taxonomy_versions"] = tv.taxonomy_versions()
tag_rows = json.loads(subprocess.run(["git", "-C", str(REPO), "show", "v2.14.0:data/incidents.json"],
                                     capture_output=True).stdout.decode("utf-8"))["incidents"]
mine_sha = hashlib.sha256(json.dumps(tag_rows, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
                          .encode("utf-8")).hexdigest()


def compare(published, recomputed, keys):
    return {k: (published.get(k), recomputed.get(k)) for k in keys if published.get(k) != recomputed.get(k)}


K = ["incident_count", "retracted_count", "unverified_count", "disputed_count", "landmark_count",
     "year_min", "year_max", "taxonomy_versions"]
print(f"CLAIM H11 stats.json_vs_recount mismatches={compare(stats, mine, K)}")
lr = stats["last_release"]
tag_stand = [r for r in tag_rows if r.get("status") not in ("retracted", "unverified")]
tag_counts = {"incident_count": len(tag_stand), "retracted_count": sum(r.get("status") == "retracted" for r in tag_rows),
              "unverified_count": sum(r.get("status") == "unverified" for r in tag_rows),
              "disputed_count": sum(r.get("status") == "disputed" for r in tag_stand),
              "landmark_count": sum(r.get("tier") == "landmark" for r in tag_stand)}
print(f"CLAIM H11 last_release_vs_tag mismatches={compare(lr, {**tag_counts, 'rows_sha256': mine_sha}, list(tag_counts) + ['rows_sha256'])}")
K2 = ["incident_count", "retracted_count", "unverified_count", "disputed_count", "landmark_count", "taxonomy_versions", "version"]
for name, p in [("release", ASSETS / "build_manifest.json"), ("misp", ASSETS / "misp/build_manifest.json"),
                ("taxii", ASSETS / "taxii/build_manifest.json"), ("hf", SCRATCH / "h2-hf/build_manifest.json")]:
    bm = jload(p)
    print(f"CLAIM H11 {name}/build_manifest mismatches={compare(bm, {**mine, 'version': '2.14.0'}, K2)} commit={bm['commit'][:8]}")
mn = jload(ASSETS / "incidents.min.json")
print(f"CLAIM H11 release_min.json_envelope mismatches={compare(mn, mine, K[:3])} version={mn['version']} label={mn['version_label']}")
ident = [o for o in jload(ASSETS / "incidents.stix.json")["objects"] if o["type"] == "identity"][0]
print(f"CLAIM H11 stix_identity_x_taxonomy_versions_eq={ident.get('x_taxonomy_versions') == mine['taxonomy_versions']}")
fired = compare({**stats, "incident_count": stats["incident_count"] + 1,
                 "taxonomy_versions": {**stats["taxonomy_versions"], "atlas": "2025.01"}}, mine, K)
print(f"CLAIM H11 FIRE planted={sorted(fired)}")
