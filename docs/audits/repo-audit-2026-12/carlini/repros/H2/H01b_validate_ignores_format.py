"""(a) H01 follow-up: the REAL scripts/validate.py (as CI runs it) accepts values that violate the format assertions of
the repo's own schema. In a scratch clone, one standing row gets
   added = "2026-02-30"      (schema: "format": "date", and NO pattern on added/updated)
   updated = "yesterday"
   references[0].url = "not a uri"   (schema: "format": "uri")
then validate.py runs and the exporters that consume those fields run on the mutated row.
Usage: python H01b_validate_ignores_format.py --clone <scratch clone> [--control]
--control leaves the row untouched (validate rc 0, exporters fine), so any difference is the mutation's.
Restores the clone with `git checkout -- .`."""
import argparse, json, os, pathlib, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument("--clone", required=True)
ap.add_argument("--control", action="store_true")
ap.add_argument("--soft", action="store_true", help="leave added valid; only updated=yesterday and the bad URL")
a = ap.parse_args()
C = pathlib.Path(a.clone)
PY = sys.executable


def run(args):
    r = subprocess.run(args, cwd=C, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    return r.returncode, r.stdout + r.stderr


assert run(["git", "status", "--porcelain"])[1].strip() == ""
p = C / "data/incidents.json"
d = json.loads(p.read_text(encoding="utf-8"))
row = next(r for r in d["incidents"] if not r.get("status") and r.get("references"))
rid = row["id"]
if not a.control:
    if not a.soft:
        row["added"] = "2026-02-30"
    row["updated"] = "yesterday"
    row["references"][0]["url"] = "not a uri"
p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
try:
    rc, out = run([PY, "-B", "scripts/validate.py"])
    summary = [l for l in out.splitlines() if "entries valid" in l]
    # downstream: what the STIX exporter makes of the row (in-process, on the mutated file)
    probe = ("import sys, json; sys.path.insert(0, 'scripts'); import export_stix as s; "
             "rows = json.load(open('data/incidents.json', encoding='utf-8'))['incidents']; "
             f"r = [x for x in rows if x['id'] == '{rid}']; b = s.build_bundle(r); "
             "o = [x for x in b['objects'] if x['type'] == 'x-genai-incident'][0]; "
             "print('STIX created=', o.get('created'), 'modified=', o.get('modified'))")
    src, sout = run([PY, "-B", "-c", probe])
    trc, tout = run([PY, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_export_modified.py",
                     "tests/test_validate.py", "tests/test_export_stix.py", "tests/test_hf_load_dataset.py",
                     "tests/test_export_huggingface.py"])
    tsum = [l for l in tout.splitlines() if " passed" in l or " failed" in l]
    tfail = [l for l in tout.splitlines() if l.startswith("FAILED")]
finally:
    run(["git", "checkout", "--", "."])
    clean = run(["git", "status", "--porcelain"])[1].strip() == ""
print(f"CLAIM H01b control={a.control} soft={a.soft} row={rid} validate_rc={rc} {summary} "
      f"stix_probe_rc={src} {sout.strip().splitlines()[-1][:160] if sout.strip() else ''} clone_clean={clean}")
print(f"CLAIM H01b control={a.control} soft={a.soft} export_tests rc={trc} {tsum[-1] if tsum else tout[-200:]} failed={[f[:150] for f in tfail]}")
