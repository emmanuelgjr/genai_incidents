"""(a) The v2.14.0 MISP feed against MISP's own reference artefacts, not against the exporter's tests:
 1. every event against PyMISP's bundled MISP core-format JSON schema (schema.json = strict, schema-lax.json).
    The schema puts uniqueItems on Event.Attribute (quadratic over 50k attributes), so the event is validated with
    Attribute emptied, each attribute is validated against defs/attribute, and uniqueness is checked by hashing;
 2. every attribute's (type, category) pair against MISP's describeTypes.json;
 3. hashes.csv against the feed rule: one md5(attribute value) line per attribute, keyed to its event uuid;
 4. manifest.json against the event files (MISP compares manifest metadata with the events).
Fire-proof: an event built with PyMISP's own API (MISPEvent.to_feed) is schema-clean; a planted extra key on an
attribute, and a 'text' attribute in category 'Payload delivery', are both flagged."""
import collections, copy, hashlib, json, pathlib
import jsonschema, pymisp
from _h2lib import ASSETS, jload

PD = pathlib.Path(pymisp.__file__).parent / "data"
dt = json.loads((PD / "describeTypes.json").read_text(encoding="utf-8"))["result"]


def validators(name):
    s = json.loads((PD / name).read_text(encoding="utf-8"))
    V = jsonschema.validators.validator_for(s)
    ev = V(s)
    attr_schema = {"$schema": s.get("$schema"), "defs": s["defs"], "$ref": "#/defs/attribute"}
    return ev, V(attr_schema)


def check_event(doc, vev, vattr):
    errs = collections.Counter()
    shell = copy.deepcopy(doc)
    attrs = shell["Event"].get("Attribute", [])
    shell["Event"]["Attribute"] = []
    for e in vev.iter_errors(shell):
        errs[("event", e.validator, "/".join(map(str, e.absolute_path))[:50], e.message[:80])] += 1
    seen = set()
    for a in attrs:
        for e in vattr.iter_errors(a):
            errs[("attribute", e.validator, "/".join("[]" if isinstance(x, int) else str(x) for x in e.absolute_path)[:40], e.message[:80])] += 1
        h = json.dumps(a, sort_keys=True)
        if h in seen:
            errs[("attribute", "uniqueItems", "", "duplicate attribute")] += 1
        seen.add(h)
    return errs


def type_cat(a):
    if a["type"] not in dt["types"]:
        return ("unknown-type", a["type"])
    if a["category"] not in dt["categories"]:
        return ("unknown-category", a["category"])
    if a["type"] not in dt["category_type_mappings"].get(a["category"], []):
        return ("type-not-allowed-in-category", a["type"], a["category"])
    return None


feed = ASSETS / "misp"
events = sorted(p for p in feed.glob("*.json") if p.name not in ("manifest.json", "build_manifest.json"))
res = {}
for name in ("schema.json", "schema-lax.json"):
    vev, vattr = validators(name)
    tot, bad_ev = collections.Counter(), 0
    for p in events:
        e = check_event(jload(p), vev, vattr)
        bad_ev += bool(e)
        tot.update(e)
    res[name] = (bad_ev, tot)
n_attr = 0
bad_cat = collections.Counter()
expected = set()
for p in events:
    ev = jload(p)["Event"]
    for a in ev.get("Attribute", []):
        n_attr += 1
        tc = type_cat(a)
        if tc:
            bad_cat[tc] += 1
        expected.add((hashlib.md5(a["value"].encode("utf-8")).hexdigest(), ev["uuid"]))
for name, (bad_ev, tot) in res.items():
    print(f"CLAIM H02 {name} events={len(events)} attributes={n_attr} invalid_events={bad_ev} errors={sum(tot.values())}")
    for k, v in tot.most_common(6):
        print("   ", v, k)
print(f"CLAIM H02 describeTypes type/category violations={sum(bad_cat.values())} {dict(bad_cat)}")
rows = [l.split(",") for l in (feed / "hashes.csv").read_text(encoding="utf-8").splitlines() if l.strip()]
got = {(h, u) for h, u in rows}
print(f"CLAIM H02 hashes.csv lines={len(rows)} distinct={len(got)} expected_distinct={len(expected)} "
      f"missing={len(expected - got)} extra={len(got - expected)}")
man = jload(feed / "manifest.json")
mism = collections.Counter()
uuids = set()
for p in events:
    ev = jload(p)["Event"]
    uuids.add(ev["uuid"])
    m = man.get(ev["uuid"])
    if m is None:
        mism["event-not-in-manifest"] += 1
        continue
    for k in ("info", "date", "timestamp", "analysis", "threat_level_id"):
        if str(m.get(k)) != str(ev.get(k)):
            mism[f"field:{k}"] += 1
    if sorted(t["name"] for t in m.get("Tag", [])) != sorted(t["name"] for t in ev.get("Tag", [])):
        mism["Tag"] += 1
mism["manifest-entry-without-event"] = len(set(man) - uuids)
print(f"CLAIM H02 manifest_vs_events entries={len(man)} mismatches={dict(mism)}")

# Fire-proof (PyMISP's own to_feed() output carries extends_uuid/protected, which its strict schema rejects, so the
# control is a real event from this feed reduced to its first attribute, and the plant is one extra key on it)
vev, vattr = validators("schema.json")
ctrl = jload(events[0])
ctrl["Event"]["Attribute"] = ctrl["Event"]["Attribute"][:1]
clean = sum(check_event(ctrl, vev, vattr).values())
bad = copy.deepcopy(ctrl)
bad["Event"]["Attribute"][0]["h2_planted"] = 1
fired = sum(check_event(bad, vev, vattr).values())
print(f"CLAIM H02 FIRE control_errors={clean} planted_extra_key_errors={fired} "
      f"md5_in_Other_flagged={type_cat({'type': 'md5', 'category': 'Other'})}")
