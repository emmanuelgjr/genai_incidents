r"""R57 (V5): how long since each upstream's terms were last read, per SOURCE_LICENSES.
Independent route: split docs/SOURCE_LICENSES.md by '### ' section, take each section's
'| Date-checked |' cell, extract every ISO date in it, take the MAX (most recent read), and
compute age in days against the HEAD commit date (33302858). Retired/not-ingested sections
are listed but flagged. Also looks for any scheduled re-read cadence on the live surfaces
(SOURCE_LICENSES / PROGRESS 'quarterly' + 're-read'). Fire-proof: a synthetic section with
Date-checked = HEAD date must compute age 0 (asserted).
"""
import re, pathlib, subprocess, datetime
ROOT = pathlib.Path(__file__).resolve().parents[6]
t = (ROOT/"docs/SOURCE_LICENSES.md").read_text(encoding="utf-8")
head = datetime.date.fromisoformat(subprocess.run(["git", "-C", str(ROOT), "show", "-s", "--format=%cs", "33302858"], capture_output=True, text=True).stdout.strip())
def age(cell):
    ds = [datetime.date.fromisoformat(x) for x in re.findall(r"20\d\d-\d\d-\d\d", cell)]
    return (max(ds), (head - max(ds)).days) if ds else (None, None)
assert age(f"| Date-checked | {head.isoformat()} |")[1] == 0
rows = []
for sec in re.split(r"\n(?=### )", t):
    h = sec.splitlines()[0]
    if not h.startswith("### "): continue
    m = re.search(r"^\| Date-checked \|(.*)$", sec, re.M)
    if not m: continue
    d, a = age(m.group(1))
    flag = "retired/not-ingested" if re.search(r"RETIRED|retired|NOT INGESTED", h) else ""
    rows.append((a if a is not None else -1, h[4:70], d, flag))
for a, h, d, f in sorted(rows, reverse=True): print(f"  {a:4d}d  last={d}  {h} {f}")
named = {"1.1": "AIAAIC", "1.2a": "AIID snap", "1.5": "OECD", "2.1": "KEV", "2.2": "NVD", "2.3": "GHSA", "2.4": "OSV"}
sel = [(a, h) for a, h, d, f in rows if any(h.startswith(k + " ") for k in named)]
cad = bool(re.search(r"quarterly", t, re.I))
print(f"  'quarterly' cadence text in SOURCE_LICENSES: {cad}")
print(f"CLAIM R57 register-named sources age_days min={min(a for a,_ in sel)} max={max(a for a,_ in sel)} (n={len(sel)}); sections>90d={sum(1 for a,_,_,f in rows if a>90 and not f)}/{sum(1 for r in rows if not r[3])} active")
