"""(a)+(b) The v2.14.0 static TAXII 2.1 tree against the TAXII 2.1 resource definitions (OASIS TAXII 2.1 CS01,
sections 4.1 discovery, 4.2 api-root, 5.1/5.2 collections/collection, 5.3 manifest, 3.7 envelope), checked as
required-key/type rules written here from the spec, plus cross-resource agreement:
  - manifest ids == envelope object ids; manifest.version == object.modified (README promises this);
  - manifest.media_type is one the collection declares;
  - envelope objects == STIX Release bundle objects (so R04's validator count carries over or does not);
  - date_added: TAXII 2.1 defines it as the time the object was added to the collection.
Fire-proof: each rule is run on a deliberately broken copy (dropped required key, version != modified)."""
import collections, copy, hashlib, json
from _h2lib import ASSETS, jload

T = ASSETS / "taxii"
CID = "05bbe2e9-68d9-5f6a-9649-bec972f4addf"
disc = jload(T / "discovery.json")
root = jload(T / "api/root.json")
cols = jload(T / "api/collections.json")
col = jload(T / f"api/collections/{CID}.json")
man = jload(T / f"api/collections/{CID}/manifest.json")
env = jload(T / f"api/collections/{CID}/objects.json")

REQ = {
    "discovery": (["title"], {"title": str, "description": str, "contact": str, "default": str, "api_roots": list}),
    "api-root": (["title", "versions", "max_content_length"], {"title": str, "versions": list, "max_content_length": int}),
    "collection": (["id", "title", "can_read", "can_write"], {"id": str, "title": str, "can_read": bool, "can_write": bool, "media_types": list}),
    "manifest-record": (["id", "date_added", "version"], {"id": str, "date_added": str, "version": str, "media_type": str}),
}


def check(kind, obj):
    req, types = REQ[kind]
    errs = [f"missing:{k}" for k in req if k not in obj]
    errs += [f"type:{k}" for k, t in types.items() if k in obj and not isinstance(obj[k], t)]
    return errs


def tree_errors(disc, root, cols, col, man):
    e = collections.Counter()
    for x in check("discovery", disc): e["discovery " + x] += 1
    for x in check("api-root", root): e["api-root " + x] += 1
    for c in cols.get("collections", []):
        for x in check("collection", c): e["collections[] " + x] += 1
    for x in check("collection", col): e["collection " + x] += 1
    if "application/taxii+json;version=2.1" not in root.get("versions", []): e["api-root versions lacks taxii 2.1"] += 1
    for r in man["objects"]:
        for x in check("manifest-record", r): e["manifest " + x] += 1
        if r.get("media_type") and r["media_type"] not in col.get("media_types", []): e["manifest media_type not declared"] += 1
    return e


errs = tree_errors(disc, root, cols, col, man)
print(f"CLAIM H03 taxii_resource_rule_errors={sum(errs.values())} {dict(errs)}")

objs = {o["id"]: o for o in env["objects"]}
mids = [r["id"] for r in man["objects"]]
ver_mis = sum(1 for r in man["objects"] if r["id"] in objs and r["version"] != objs[r["id"]].get("modified"))
print(f"CLAIM H03 envelope_objects={len(objs)} manifest_records={len(mids)} manifest_dupes={len(mids)-len(set(mids))} "
      f"in_manifest_not_envelope={len(set(mids)-set(objs))} in_envelope_not_manifest={len(set(objs)-set(mids))} "
      f"version_ne_modified={ver_mis}")

# date_added semantics
da = collections.Counter(r["date_added"] for r in man["objects"])
by_type_da = collections.defaultdict(collections.Counter)
created_eq = collections.Counter()
for r in man["objects"]:
    o = objs.get(r["id"], {})
    by_type_da[o.get("type")][r["date_added"]] += 1
    created_eq[(o.get("type"), r["date_added"] == o.get("created"))] += 1
print(f"CLAIM H03 date_added distinct={len(da)} top={da.most_common(3)} date_added_eq_created={dict(created_eq)}")
for t, c in by_type_da.items():
    print(f"  {t}: distinct_date_added={len(c)} top={c.most_common(2)}")

bundle = jload(ASSETS / "incidents.stix.json")
canon = lambda o: hashlib.sha256(json.dumps(o, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
b = {o["id"]: canon(o) for o in bundle["objects"]}
e2 = {i: canon(o) for i, o in objs.items()}
print(f"CLAIM H03 envelope_vs_release_bundle same_ids={set(b)==set(e2)} differing_objects={sum(1 for i in e2 if b.get(i)!=e2[i])}")

# Fire-proof
d2, m2 = copy.deepcopy(disc), copy.deepcopy(man)
del d2["title"]
m2["objects"][0]["version"] = "1999-01-01T00:00:00.000Z"
del m2["objects"][1]["date_added"]
fe = tree_errors(d2, root, cols, col, m2)
fv = sum(1 for r in m2["objects"] if r["id"] in objs and r["version"] != objs[r["id"]].get("modified"))
print(f"CLAIM H03 FIRE broken_copy_rule_errors={dict(fe)} version_ne_modified={fv}")
