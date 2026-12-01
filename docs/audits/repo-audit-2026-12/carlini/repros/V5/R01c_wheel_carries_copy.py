r"""R01 part (d) (V5): does the PUBLISHED v2.14.0 wheel carry the tracker-copied text?
Route: the wheel downloaded from PyPI (files.pythonhosted.org, path given as argv[1]); its
genai_incidents/data/incidents.min.json descriptions are length-capped, so a row counts as
carried if the wheel description (trailing ellipsis stripped) is a non-empty prefix of the
repo description that equals an OWASP-tracker Impact Summary cell.
Fire-proof: the same prefix test against a row whose repo description is NOT tracker-copied
must not be counted as tracker text (control: count of non-copied rows matching any tracker cell
prefix of >= 60 chars must be 0).
Usage: python R01c_wheel_carries_copy.py <path-to-genai_incidents-2.14.0-py3-none-any.whl>
"""
import json, re, sys, zipfile, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[6]
def norm(s): return re.sub(r"\s+", " ", s or "").strip()
def cells(p):
    o = set()
    for l in p.read_text(encoding="utf-8").splitlines():
        if l.startswith("|**"):
            x = [c.strip() for c in l.strip().strip("|").split("|")]
            if len(x) >= 3: o.add(norm(x[2]))
    return o
md = cells(ROOT/"legacy/ASI_Agentic_Exploits_Incidents.md") | cells(ROOT/"legacy/additional-exploits-incidents.md")
F = json.loads((ROOT/"data/incidents.json").read_text(encoding="utf-8"))["incidents"]
f = {e["id"]: norm(e["description"]) for e in F}
ids = [i for i, d in f.items() if d in md]
z = zipfile.ZipFile(sys.argv[1]); W = json.loads(z.read("genai_incidents/data/incidents.min.json"))
W = W["incidents"] if isinstance(W, dict) else W
w = {e["id"]: norm(e.get("description")).rstrip("…").rstrip(".").rstrip() for e in W}
carried = [i for i in ids if w.get(i) and f[i].startswith(w[i])]
whole = [i for i in carried if w[i].rstrip(".") == f[i].rstrip(".")]
pref = {c[:60] for c in md if len(c) >= 60}
ctl = sum(1 for i, d in w.items() if i not in ids and d[:60] in pref)
meta = next(n for n in z.namelist() if n.endswith("METADATA"))
ver = next(l for l in z.read(meta).decode().splitlines() if l.startswith("Version:"))
print(f"  wheel {ver}; control non-copied rows with a tracker 60-char prefix: {ctl}")
print(f"CLAIM R01 wheel_carries={len(carried)}/{len(ids)} (whole={len(whole)}, truncated-prefix={len(carried)-len(whole)})")
