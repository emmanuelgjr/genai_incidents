"""(a)+(b) The live Hugging Face card (README.md YAML + prose) against the live incidents.jsonl and
build_manifest.json, both fetched from the Hub (sha-checked against the Hub's own SHA256SUMS).
Checks every declared quantity the card states that a row-level recount can test:
  features: declared names == row keys; declared dtype vs value shape (date32 only on all-ISO fields, and
  every all-ISO field is date32, as the card's 'Dates' section promises); splits.num_examples == lines;
  prose: '15,999 records', '22 of the rows ... disputed', dsgai 'well under 1%', pinned versions == manifest.
Fire-proof: the same checks on a mutated in-memory copy (one key dropped, one date made partial) fire."""
import collections, copy, json, re
import yaml
from _h2lib import SCRATCH

H = SCRATCH / "h2-hf"
card = (H / "README.md").read_text(encoding="utf-8")
front = yaml.safe_load(card.split("---")[1])
prose = card.split("---", 2)[2]
rows = [json.loads(l) for l in (H / "incidents.jsonl").read_text(encoding="utf-8").split(chr(10)) if l.strip()]  # not splitlines(): 38 U+0085 inside values
bm = json.loads((H / "build_manifest.json").read_text(encoding="utf-8"))
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def audit(front, rows):
    out = {}
    feats = front["dataset_info"]["features"]
    declared = {f["name"]: f for f in feats}
    keys = collections.Counter(k for r in rows for k in r)
    out["declared_not_in_rows"] = sorted(set(declared) - set(keys))
    out["row_keys_not_declared"] = sorted(set(keys) - set(declared))
    out["rows_missing_some_key"] = sum(1 for r in rows if set(r) != set(declared))
    date_mis = []
    for name, f in declared.items():
        vals = [r.get(name) for r in rows if r.get(name) is not None]
        if not vals:
            continue  # an all-null column says nothing about the date rule
        all_iso = bool(vals) and all(isinstance(v, str) and ISO.match(v) for v in vals)
        is_d32 = f.get("dtype") == "date32"
        if all_iso != is_d32:
            date_mis.append((name, "all_iso" if all_iso else "not_all_iso", f.get("dtype")))
    out["date32_rule_violations"] = date_mis
    out["num_examples"] = front["dataset_info"]["splits"][0]["num_examples"]
    out["lines"] = len(rows)
    return out


a = audit(front, rows)
print(f"CLAIM H04 features declared={len(front['dataset_info']['features'])} {a}")
m = re.search(r"\*\*([\d,]+) records\*\*", prose)
disputed = sum(1 for r in rows if r.get("status") == "disputed")
m2 = re.search(r"(\d+) of the rows above carry `status: disputed`", prose)
dsgai = sum(1 for r in rows if r.get("owasp_dsgai"))
pins = dict(re.findall(r"(\w+) (unversioned|[\d.]+)(?:,|\n)", prose.split("Pinned taxonomy versions for this release:")[1].split("\n")[0] + "\n"))
pins = {k: (None if v == "unversioned" else v) for k, v in pins.items()}
print(f"CLAIM H04 prose records={m.group(1)} rows={len(rows)} manifest_incident_count={bm['incident_count']}; "
      f"disputed prose={m2.group(1)} rows={disputed} manifest={bm['disputed_count']}; "
      f"dsgai_rows={dsgai} ({100*dsgai/len(rows):.2f}%); pins_prose_eq_manifest={pins == bm['taxonomy_versions']} "
      f"prose={pins} manifest={bm['taxonomy_versions']}")
st = collections.Counter(r.get("status") for r in rows)
print(f"CLAIM H04 status_values_in_export={dict(st)} landmark_rows={sum(1 for r in rows if r.get('tier')=='landmark')} manifest_landmark={bm['landmark_count']}")

# Fire-proof
f2, r2 = copy.deepcopy(front), copy.deepcopy(rows[:50])
del r2[0]["added"]
r2[1]["updated"] = "2026-11"
print(f"CLAIM H04 FIRE mutated={ {k: v for k, v in audit(f2, r2).items() if k in ('rows_missing_some_key', 'date32_rule_violations')} }")
