"""(a) data/*.json and the build manifests against the repo's OWN schema/, run with jsonschema directly
(not validate.py). Two passes: as validate.py runs it (no FormatChecker) and as the schema declares it
(FormatChecker: 'format: uri' and 'format: date' are assertions the schema makes).
Fire-proof: a control row with valid URLs and ISO dates is clean in both passes; a planted
'not a uri' URL is flagged only by the format pass."""
import copy, collections
import jsonschema
from _h2lib import REPO, ASSETS, jload

FC = jsonschema.Draft202012Validator.FORMAT_CHECKER
assert "uri" in FC.checkers, "rfc3987 not installed: the uri format would be silently unchecked"


def run(schema, inst, fmt):
    v = jsonschema.Draft202012Validator(schema, format_checker=FC if fmt else None)
    return list(v.iter_errors(inst))


inc_schema = jload(REPO / "schema/incident.schema.json")
rows = jload(REPO / "data/incidents.json")["incidents"]
plain_bad = sum(1 for r in rows if run(inc_schema, r, False))
bad_rows = 0
kinds = collections.Counter()
examples = []
for r in rows:
    errs = run(inc_schema, r, True)
    if errs:
        bad_rows += 1
        for e in errs:
            k = (e.validator, ".".join("[]" if isinstance(p, int) else str(p) for p in e.absolute_path))
            kinds[k] += 1
            if len(examples) < 4:
                examples.append((r["id"], k, ascii(e.instance)[:90]))
print(f"CLAIM H01 incidents.json rows={len(rows)} invalid_as_validate_py_runs={plain_bad} "
      f"invalid_with_schema_formats={bad_rows} error_kinds={dict(kinds)}")
for ex in examples:
    print("  example", ex)

mn = jload(ASSETS / "incidents.min.json")
mrows = mn["incidents"] if isinstance(mn, dict) else mn
mbad = sum(1 for r in mrows if run(inc_schema, r, True))
print(f"CLAIM H01 release incidents.min.json rows={len(mrows)} invalid_with_schema_formats={mbad}")

for name, sch in [("data/id_deprecations.json", "id_deprecations"),
                  ("data/source_freshness.json", "source_freshness")]:
    s = jload(REPO / f"schema/{sch}.schema.json")
    inst = jload(REPO / name)
    print(f"CLAIM H01 {name} errors_plain={len(run(s, inst, False))} errors_formats={len(run(s, inst, True))}")
bm = jload(REPO / "schema/build_manifest.schema.json")
for p in [ASSETS / "build_manifest.json", ASSETS / "misp/build_manifest.json", ASSETS / "taxii/build_manifest.json"]:
    print(f"CLAIM H01 {p.relative_to(ASSETS).as_posix()} errors={len(run(bm, jload(p), True))}")

ctrl = copy.deepcopy(next(r for r in rows if not run(inc_schema, r, True)))
assert not run(inc_schema, ctrl, False) and not run(inc_schema, ctrl, True)
ctrl["references"] = [{"url": "not a uri", "type": "news"}]
print(f"CLAIM H01 FIRE control_clean=True planted_bad_uri plain={len(run(inc_schema, ctrl, False))} "
      f"formats={len(run(inc_schema, ctrl, True))}")
