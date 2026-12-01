"""(b) Declared field lists versus the keys the payloads actually carry.
Sources of declaration: docs/DATA_DICTIONARY.md field tables (sections 'Identity & provenance' .. 'Licensing', the
first backticked cell of each row), schema/incident.schema.json properties, and, per channel, what each channel's
docs say it carries. Payload keys: union of keys over data/incidents.json rows, the Release incidents.min.json rows,
the HF jsonl rows.
Fire-proof: the same diff run with one schema property removed from the declared set reports exactly that one key."""
import re
from _h2lib import REPO, ASSETS, SCRATCH, jload
import json

dd = (REPO / "docs/DATA_DICTIONARY.md").read_text(encoding="utf-8")
body = dd.split("## Identity & provenance", 1)[1].split("## Source freshness", 1)[0]
dd_fields = set(re.findall(r"^\| `([a-z_][a-z0-9_]*)`", body, flags=re.M))
schema = set(jload(REPO / "schema/incident.schema.json")["properties"])
rows = jload(REPO / "data/incidents.json")["incidents"]
data_keys = {k for r in rows for k in r}
mn = jload(ASSETS / "incidents.min.json")["incidents"]
min_keys = {k for r in mn for k in r}
hf = [json.loads(l) for l in (SCRATCH / "h2-hf/incidents.jsonl").read_text(encoding="utf-8").split("\n") if l.strip()]
hf_keys = {k for r in hf for k in r}


def diff(declared, actual):
    return sorted(declared - actual), sorted(actual - declared)


print(f"CLAIM H08 dd_fields={len(dd_fields)} schema_props={len(schema)} data_keys={len(data_keys)} "
      f"min_keys={len(min_keys)} hf_keys={len(hf_keys)}")
a, b = diff(dd_fields, schema)
print(f"CLAIM H08 DATA_DICTIONARY_vs_schema documented_not_in_schema={a} schema_not_documented={b}")
a, b = diff(schema, data_keys)
print(f"CLAIM H08 schema_vs_data declared_never_present={a} present_not_declared={b}")
a, b = diff(dd_fields, data_keys)
print(f"CLAIM H08 DATA_DICTIONARY_vs_data documented_never_present={a} present_not_documented={b}")
print(f"CLAIM H08 hf_vs_data in_hf_not_data={sorted(hf_keys - data_keys)} in_data_not_hf={sorted(data_keys - hf_keys)}")
print(f"CLAIM H08 min_keys={sorted(min_keys)}")
never = sorted(k for k in schema if not any(k in r for r in rows))
print(f"CLAIM H08 schema_props_on_zero_rows={never}")
d2 = set(dd_fields)
x = sorted(dd_fields & schema)[0]
d2.discard(x)
print(f"CLAIM H08 FIRE removed={x} reported={diff(d2, schema)[1]}")
