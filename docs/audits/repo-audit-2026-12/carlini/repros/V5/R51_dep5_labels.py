r"""R51 (V5): which dep5 stanza (if any) labels each shipped file.
Independent route: own dep5 parser with DEP-5 semantics (patterns are root-anchored, '*'
matches any chars including '/', the LAST matching stanza wins), applied to `git ls-files`.
Reports: files with no stanza (count + the src/ data files), docs/ code files labelled CC-BY,
INCIDENTS.md label and whether its header carries an OWASP attribution line, README text
calling src/ MIT, pyproject license expression vs Apache-2.0 presence in the wheel's
license-files. Fire-proof: `LICENSE` must resolve to MIT and `ingest/atlas/ATLAS-x.yaml` to
Apache-2.0 under the same matcher (prints OK/FAIL).
"""
import re, fnmatch, subprocess, pathlib, tomllib
ROOT = pathlib.Path(__file__).resolve().parents[6]
dep5 = (ROOT/".reuse/dep5").read_text(encoding="utf-8")
stanzas = []
for block in re.split(r"\n\s*\n", dep5):
    f = re.search(r"^Files:\s*(.+(?:\n[ \t]+.+)*)", block, re.M)
    l = re.search(r"^License:\s*(.+)", block, re.M)
    if f and l: stanzas.append((f.group(1).split(), l.group(1).strip()))
def label(p):
    lab = None
    for pats, lic in stanzas:
        if any(fnmatch.fnmatchcase(p, pat) for pat in pats): lab = lic
    return lab
files = subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True).stdout.split("\n")
files = [f for f in files if f]
none = [f for f in files if label(f) is None]
print(f"  fire-proof: LICENSE->{label('LICENSE')} ({'OK' if label('LICENSE')=='MIT' else 'FAIL'}); ATLAS yaml->{label('ingest/atlas/ATLAS-x.yaml')} ({'OK' if label('ingest/atlas/ATLAS-x.yaml')=='Apache-2.0' else 'FAIL'})")
srcdata = [f for f in files if f.startswith("src/genai_incidents/data/")]
print(f"  src/genai_incidents/data files: {[(f, label(f)) for f in srcdata]}")
code = [f for f in files if f.startswith("docs/") and f.endswith((".js", ".html", ".css"))]
print(f"  docs code files: {len(code)}; labels={sorted(set(str(label(f)) for f in code))}; e.g. {[(f,label(f)) for f in code[:3]]}")
inc = (ROOT/"INCIDENTS.md").read_text(encoding="utf-8")[:3000]
print(f"  INCIDENTS.md label={label('INCIDENTS.md')}; header mentions CC BY-SA/OWASP attribution: {bool(re.search(r'BY-SA|attribution', inc, re.I))}")
rd = (ROOT/"README.md").read_text(encoding="utf-8")
print(f"  README src-as-MIT lines: {[i+1 for i,l in enumerate(rd.splitlines()) if 'src/' in l and 'MIT' in l]}")
pp = tomllib.loads((ROOT/"pyproject.toml").read_text(encoding="utf-8"))["project"]
print(f"  pyproject license={pp.get('license')!r} license-files={pp.get('license-files')}")
print(f"  files with no dep5 stanza: {len(none)} of {len(files)}; first: {none[:8]}")
print(f"CLAIM R51 unlabelled={len(none)} srcdata_unlabelled={sum(1 for f in srcdata if label(f) is None)}/{len(srcdata)} docs_code_ccby={sum(1 for f in code if label(f)=='CC-BY-4.0')}/{len(code)} spdx={pp.get('license')!r}")
