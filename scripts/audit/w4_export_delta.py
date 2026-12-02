"""W4 field-level delta (working agreement 2): STIX bundle, TAXII collection and
MISP feed of a BASE build against a NEW build, per object and per field.

    python scripts/audit/w4_export_delta.py <base_dir> <new_dir>

Each dir holds ``incidents.stix.json``, ``taxii2/`` and ``misp/`` (copies of the
build outputs). Prints markdown. Independent of the exporters: it only reads the
two output trees, so it cannot agree with a bug by sharing code with it.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def walk_paths(o, prefix=""):
    """Yield (path, value) for every leaf, with list indexes collapsed to []."""
    if isinstance(o, dict):
        if not o:
            yield prefix, o
        for k, v in o.items():
            yield from walk_paths(v, f"{prefix}.{k}" if prefix else k)
    elif isinstance(o, list):
        if not o:
            yield prefix, o
        for v in o:
            yield from walk_paths(v, prefix + "[]")
    else:
        yield prefix, o


def stix_delta(base: dict, new: dict, out: list[str]) -> None:
    b = {o["id"]: o for o in base["objects"]}
    n = {o["id"]: o for o in new["objects"]}
    out.append("### STIX bundle (`data/incidents.stix.json`)\n")
    types = sorted({o["type"] for o in list(b.values()) + list(n.values())})
    out.append("| object type | base | new | added | removed | revoked in new | common |")
    out.append("|---|---:|---:|---:|---:|---:|---:|")
    for t in types:
        bi = {i for i, o in b.items() if o["type"] == t}
        ni = {i for i, o in n.items() if o["type"] == t}
        rev = sum(1 for i in ni if n[i].get("revoked"))
        out.append(f"| {t} | {len(bi)} | {len(ni)} | {len(ni - bi)} | {len(bi - ni)} | {rev} | {len(bi & ni)} |")
    out.append(f"| **all** | {len(b)} | {len(n)} | {len(set(n) - set(b))} | {len(set(b) - set(n))} | "
               f"{sum(1 for o in n.values() if o.get('revoked'))} | {len(set(b) & set(n))} |\n")

    added = set(n) - set(b)
    out.append(f"Ids added: {len(added)}; of which `revoked: true` tombstones: "
               f"{sum(1 for i in added if n[i].get('revoked'))}; live (not revoked): "
               f"{sum(1 for i in added if not n[i].get('revoked'))}. Ids removed: {len(set(b) - set(n))}.\n")

    # per-field change census on common ids
    changed = collections.Counter()      # field -> objects where it changed
    detail = collections.defaultdict(collections.Counter)
    for i in set(b) & set(n):
        ob, on = b[i], n[i]
        tb = {}
        tn = {}
        for p, v in walk_paths(ob):
            tb.setdefault(p, []).append(json.dumps(v, sort_keys=True))
        for p, v in walk_paths(on):
            tn.setdefault(p, []).append(json.dumps(v, sort_keys=True))
        for p in set(tb) | set(tn):
            if tb.get(p) != tn.get(p):
                kind = ("removed" if p not in tn else "added" if p not in tb else "value changed")
                changed[(ob["type"], p)] += 1
                detail[(ob["type"], p)][kind] += 1
    out.append("Field-level changes on objects present in both builds (objects in which the path "
               "differs; list indexes collapsed):\n")
    out.append("| type | field path | objects changed | how |")
    out.append("|---|---|---:|---|")
    for (t, p), c in sorted(changed.items(), key=lambda kv: (kv[0][0], -kv[1], kv[0][1])):
        how = ", ".join(f"{k} {v}" for k, v in detail[(t, p)].items())
        out.append(f"| {t} | `{p}` | {c} | {how} |")
    out.append("")

    # modified moves: exactly +1 ms?
    dm = collections.Counter()
    for i in set(b) & set(n):
        mb, mn = b[i].get("modified"), n[i].get("modified")
        if mb != mn:
            dm[(mn[:-4] == mb[:-4], int(mn[-4:-1]) - int(mb[-4:-1]))] += 1
    out.append("`modified` moves on common objects: " + ", ".join(
        f"{c} with same date and ms delta {d}" if same else f"{c} with a different date (ms delta {d})"
        for (same, d), c in dm.most_common()) + ".\n")

    # the remaining keys that differ, other than the declared families
    rev = [o for o in n.values() if o.get("revoked")]
    stale = [o for o in rev if o["id"] in b]
    out.append(f"Revoked objects whose id also exists un-revoked in the base build (must be 0): {len(stale)}.\n")
    ap = [o for o in n.values() if o["type"] == "attack-pattern" and not o.get("revoked")]
    urls = {o["external_references"][0]["url"] for o in ap}
    out.append(f"Live attack-patterns: {len(ap)}, distinct ATLAS URLs: {len(urls)} "
               f"(base: {len({o['external_references'][0]['url'] for o in b.values() if o['type'] == 'attack-pattern'})}).\n")
    xs = collections.Counter(o["x_status"] for o in n.values() if "x_status" in o)
    out.append(f"`x_status` values on new incident SDOs: {dict(xs)}.\n")


def misp_delta(base: Path, new: Path, out: list[str]) -> None:
    out.append("### MISP feed (`misp/`)\n")
    bm, nm = load(base / "manifest.json"), load(new / "manifest.json")
    out.append(f"Events: base {len(bm)}, new {len(nm)}; event uuids identical: {set(bm) == set(nm)}.\n")
    attr_b = attr_n = 0
    ts = collections.Counter()
    tagdiff = collections.Counter()
    attrdiff = collections.Counter()
    for ev in bm:
        eb, en = load(base / f"{ev}.json")["Event"], load(new / f"{ev}.json")["Event"]
        ab = {a["uuid"]: a for a in eb["Attribute"]}
        an = {a["uuid"]: a for a in en["Attribute"]}
        attr_b += len(ab)
        attr_n += len(an)
        attrdiff["attributes added"] += len(set(an) - set(ab))
        attrdiff["attributes removed"] += len(set(ab) - set(an))
        ts[int(en["timestamp"]) - int(eb["timestamp"])] += 1
        for k in set(eb) | set(en):
            if k not in ("Attribute", "timestamp") and eb.get(k) != en.get(k):
                attrdiff[f"event field {k} changed"] += 1
        for u in set(ab) & set(an):
            x, y = ab[u], an[u]
            for k in set(x) | set(y):
                if k != "Tag" and x.get(k) != y.get(k):
                    attrdiff[f"attribute field {k} changed"] += 1
            tb = {t["name"] for t in x["Tag"]}
            tn = {t["name"] for t in y["Tag"]}
            for t in tn - tb:
                tagdiff["+ " + (t.split("=")[0])] += 1
            for t in tb - tn:
                tagdiff["- " + (t.split("=")[0])] += 1
    out.append(f"Attributes: base {attr_b}, new {attr_n}. Event `timestamp` delta (seconds) -> events: {dict(ts)}.\n")
    out.append("Changes: " + (", ".join(f"{k}: {v}" for k, v in attrdiff.items() if v) or "none") + ".\n")
    out.append("Attribute tag changes (tag predicate -> attributes): "
               + (", ".join(f"`{k}`: {v}" for k, v in tagdiff.items()) or "none") + ".\n")
    hb, hn = (base / "hashes.csv").read_text(encoding="utf-8"), (new / "hashes.csv").read_text(encoding="utf-8")
    out.append(f"`hashes.csv` identical: {hb == hn}.\n")


def taxii_delta(base: Path, new: Path, out: list[str]) -> None:
    out.append("### TAXII collection (`taxii2/`)\n")
    files = sorted(p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file())
    nfiles = sorted(p.relative_to(new).as_posix() for p in new.rglob("*") if p.is_file())
    out.append(f"Files: base {len(files)}, new {len(nfiles)}; same file set: {files == nfiles}.\n")
    out.append("| file | status |")
    out.append("|---|---|")
    for f in nfiles:
        if f.endswith(("SHA256SUMS", "build_manifest.json")):
            continue
        bt = (base / f).read_bytes() if (base / f).exists() else None
        nt = (new / f).read_bytes()
        out.append(f"| `{f}` | {'identical' if bt == nt else 'changed' if bt is not None else 'new'} |")
    out.append("")
    ob = [o for p in base.rglob("objects.json") for o in load(p)["objects"]]
    on = [o for p in new.rglob("objects.json") for o in load(p)["objects"]]
    mb = [o for p in base.rglob("manifest.json") for o in load(p)["objects"]]
    mn = [o for p in new.rglob("manifest.json") for o in load(p)["objects"]]
    out.append(f"Collection objects: base {len(ob)}, new {len(on)}. Manifest records: base {len(mb)}, new {len(mn)}; "
               f"manifest ids == object ids in new: {sorted(o['id'] for o in mn) == sorted(o['id'] for o in on)}; "
               f"revoked objects listed in the new manifest: "
               f"{len({o['id'] for o in on if o.get('revoked')} & {m['id'] for m in mn})}.\n")
    # the objects.json content equals the STIX bundle
    sb = {o["id"]: o for o in load(new.parent / "incidents.stix.json")["objects"]} if (new.parent / "incidents.stix.json").exists() else None
    if sb is not None:
        out.append(f"objects.json objects == bundle objects (new): {sb == {o['id']: o for o in on}}.\n")
    ra, rb = (base / "README.md").read_text(encoding="utf-8"), (new / "README.md").read_text(encoding="utf-8")
    import difflib
    out.append("README.md diff (new vs base):\n\n```diff")
    out.extend(l.rstrip("\n") for l in difflib.unified_diff(ra.splitlines(), rb.splitlines(), "base", "new", lineterm="", n=0))
    out.append("```\n")


def main() -> None:
    base, new = Path(sys.argv[1]), Path(sys.argv[2])
    out: list[str] = []
    stix_delta(load(base / "incidents.stix.json"), load(new / "incidents.stix.json"), out)
    taxii_delta(base / "taxii2", new / "taxii2", out)
    misp_delta(base / "misp", new / "misp", out)
    print("\n".join(out))


if __name__ == "__main__":
    main()
