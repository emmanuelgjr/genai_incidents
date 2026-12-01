r"""N03 (V5, new): committed files that copy upstream records but match no dep5 stanza
(beyond R51's src/ data files).
Route: own DEP-5 matcher (last match wins, '*' crosses '/') over `git ls-files`; reports
unlabelled files under tests/fixtures/ (upstream CVE/AVID/OSV/arXiv/ledger records) and under
src/ (shipped in the wheel). Cross-check: `reuse lint` (if installed) lists the same paths as
lacking licensing information. Fire-proof: tests/test_validate.py must resolve to MIT
(matched by '*.py').
"""
import re, fnmatch, subprocess, pathlib, shutil
ROOT = pathlib.Path(__file__).resolve().parents[6]
dep5 = (ROOT/".reuse/dep5").read_text(encoding="utf-8")
st = []
for b in re.split(r"\n\s*\n", dep5):
    f = re.search(r"^Files:\s*(.+(?:\n[ \t]+.+)*)", b, re.M); l = re.search(r"^License:\s*(.+)", b, re.M)
    if f and l: st.append((f.group(1).split(), l.group(1).strip()))
def lab(p):
    r = None
    for pats, lic in st:
        if any(fnmatch.fnmatchcase(p, x) for x in pats): r = lic
    return r
files = [f for f in subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True).stdout.split("\n") if f]
print(f"  fire-proof tests/test_validate.py -> {lab('tests/test_validate.py')}")
fx = [f for f in files if f.startswith("tests/fixtures/") and lab(f) is None]
src = [f for f in files if f.startswith("src/") and lab(f) is None]
kinds = {}
for f in fx: kinds[f.split("/")[2] if f.count("/") > 2 else "(top)"] = kinds.get(f.split("/")[2] if f.count("/") > 2 else "(top)", 0) + 1
print(f"  unlabelled fixtures by dir: {kinds}")
print(f"  unlabelled src/ (wheel) files: {src}")
if shutil.which("reuse"):
    out = subprocess.run(["reuse", "--root", str(ROOT), "lint"], capture_output=True, text=True).stdout.replace("\\", "/")
    print(f"  reuse lint agrees on fixtures: {sum(1 for f in fx if f in out)}/{len(fx)}; on src: {sum(1 for f in src if f in out)}/{len(src)}; compliant: {'Congratulations' in out}")
print(f"CLAIM N03 unlabelled_fixtures={len(fx)} unlabelled_src={len(src)}")
