"""R85: small operational leftovers.

  R85a HEAD the published Pages copy of NOTICE-DATA and report its Content-Type.
       Defect if it is not text/* (a browser downloads instead of displaying).
       Fire-proof: HEAD a published .json on the same site -> application/json,
       proving the probe reports the real header rather than a constant.
  R85b Does the stray C:/c directory (D169 gate) still exist? Existence check only;
       nothing is opened, listed recursively, or deleted.

Network: two public HEAD requests to GitHub Pages, generic User-Agent, no other headers.
"""
from __future__ import annotations

import os
import sys
import urllib.request

BASE = "https://emmanuelgjr.github.io/genai_incidents/"


def head(path: str) -> tuple[int, str]:
    req = urllib.request.Request(BASE + path, method="HEAD", headers={"User-Agent": "python-urllib"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.headers.get("Content-Type", "")


st, ct = head("NOTICE-DATA")
cst, cct = head("taxii2/discovery.json")
print(f"CLAIM R85a NOTICE-DATA HTTP {st} Content-Type={ct!r} -> "
      f"{'no-defect' if ct.startswith('text/') else 'DEFECT not text/*'}; "
      f"fire-proof taxii2/discovery.json HTTP {cst} Content-Type={cct!r}")
p = "C:/c"
print(f"CLAIM R85b {p} exists={os.path.isdir(p)} (platform={sys.platform})")
