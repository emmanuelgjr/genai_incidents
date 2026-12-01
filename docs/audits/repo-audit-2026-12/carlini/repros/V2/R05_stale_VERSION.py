"""R05 repro (verifier V2): the public genai_incidents.VERSION is stale ("2.0.0") and there is no __version__.

Independent route: the auditor imported the installed package. This opens the PUBLISHED WHEEL FILE as a zip (no
import), reads the VERSION literal from the packaged __init__.py, the wheel METADATA `Version:` and the bundled
build_manifest.json `version`; then walks every git tag v2.* and compares the VERSION literal with pyproject's
version, to show since when it has been stale.

Usage: python -I R05_stale_VERSION.py <wheel.whl> <repo root>
Fire input (no-defect): a wheel whose __init__ VERSION equals METADATA Version -> `agree=True`; the v2.0.0 tag is
the in-history control (it prints agree=True for v2.0.0).
"""
import json
import re
import subprocess
import sys
import zipfile

whl, root = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(whl) as z:
    names = z.namelist()
    init = z.read("genai_incidents/__init__.py").decode("utf-8")
    meta_name = next(n for n in names if n.endswith(".dist-info/METADATA"))
    meta = z.read(meta_name).decode("utf-8")
    bm = json.loads(z.read("genai_incidents/data/build_manifest.json").decode("utf-8"))
lit = re.search(r'^VERSION\s*=\s*"([^"]+)"', init, re.M)
mver = re.search(r"^Version:\s*(\S+)", meta, re.M).group(1)
has_dunder = re.search(r"^__version__\s*=", init, re.M) is not None
print(f"CLAIM R05 wheel VERSION={lit.group(1) if lit else None} METADATA={mver} build_manifest={bm.get('version')} "
      f"has___version__={has_dunder} agree={bool(lit) and lit.group(1) == mver}")

tags = subprocess.run(["git", "-C", root, "tag", "-l", "v2.*"], capture_output=True, text=True).stdout.split()
tags.sort(key=lambda t: tuple(int(x) for x in t[1:].split(".")))
stale = []
for t in tags:
    src = subprocess.run(["git", "-C", root, "show", f"{t}:src/genai_incidents/__init__.py"],
                         capture_output=True, text=True, encoding="utf-8").stdout
    pp = subprocess.run(["git", "-C", root, "show", f"{t}:pyproject.toml"],
                        capture_output=True, text=True, encoding="utf-8").stdout
    v = re.search(r'^VERSION\s*=\s*"([^"]+)"', src, re.M)
    p = re.search(r'^version\s*=\s*"([^"]+)"', pp, re.M)
    if v and p:
        ok = v.group(1) == p.group(1)
        if t == "v2.0.0":
            print(f"CLAIM R05 control {t} VERSION={v.group(1)} pyproject={p.group(1)} agree={ok}")
        if not ok:
            stale.append(t)
print(f"CLAIM R05 tags_with_stale_VERSION {len(stale)} of {len(tags)} first={stale[:1]} last={stale[-1:]}")
