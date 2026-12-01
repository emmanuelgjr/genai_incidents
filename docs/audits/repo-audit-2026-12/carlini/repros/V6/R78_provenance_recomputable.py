"""R78: provenance is incomplete and mostly not recomputable; no output sha256 anywhere.

Route (key-name independent, unlike 09's per-file read): collect EVERY 64-hex
string in every committed *.provenance.json, hash every committed blob under
ingest/ (git HEAD bytes via `git cat-file`, ingest/common.py excluded by path and
never read), and report which provenance hashes match a committed blob.
  - a provenance hash that matches the blob of the OUTPUT it describes = output sha256 recorded
  - one that matches some other committed blob = verifiable raw/snapshot hash
  - one that matches nothing = an unretained-archive claim (not re-verifiable)
Also lists ingest/*.json outputs that have no provenance file at all.

Fire-proof: the matcher is run on a synthetic provenance dict holding the real
sha256 of ingest/cisa_kev.json; it must report a match (proves a recorded output
hash would be found if one existed).
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v6harness as H  # noqa: E402

ROOT = H.ROOT
HEX = re.compile(r"\b[0-9a-f]{64}\b")
EXCLUDE = {"ingest/common.py"}


def git(*a) -> bytes:
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, check=True).stdout


files = [p for p in git("ls-files", "ingest").decode().splitlines() if p not in EXCLUDE]
blob_hash = {}
for p in files:
    blob_hash[hashlib.sha256(git("show", f"HEAD:{p}")).hexdigest()] = p

provs = [p for p in files if p.endswith(".provenance.json")]
SIDE = {"ingest/cisa_kev.json", "ingest/cve_rejections.json"}
outputs = [p for p in files if p.endswith(".json") and p.count("/") == 1 and not p.endswith(".provenance.json")]

out_hash_recorded, verifiable, unretained = [], [], []
for pv in provs:
    text = git("show", f"HEAD:{pv}").decode("utf-8")
    for h in sorted(set(HEX.findall(text))):
        hit = blob_hash.get(h)
        if hit is None:
            unretained.append(f"{pv}:{h[:8]}")
        elif hit.endswith(".json") and hit.count("/") == 1:
            out_hash_recorded.append(f"{pv}->{hit}")
        else:
            verifiable.append(f"{pv}->{hit}")


def stem_has_prov(o: str) -> bool:
    stem = Path(o).stem
    return any(Path(pv).name.startswith(stem + ".") for pv in provs)


no_prov = [o for o in outputs if not stem_has_prov(o)]
H.claim("R78a", f"provenance files={len(provs)}; output-sha256 recorded={len(out_hash_recorded)} {out_hash_recorded}")
H.claim("R78b", f"verifiable raw/snapshot hashes={len(verifiable)} {verifiable}")
H.claim("R78c", f"unretained-archive hashes (cannot re-verify)={len(unretained)} {unretained}")
H.claim("R78d", f"ingest/*.json outputs with no provenance file={len(no_prov)}/{len(outputs)} {no_prov}")

kev = hashlib.sha256(git("show", "HEAD:ingest/cisa_kev.json")).hexdigest()
synthetic = json.dumps({"output_sha256": kev})
fp = [blob_hash.get(h) for h in HEX.findall(synthetic)]
H.claim("R78-fireproof", f"synthetic provenance with the real cisa_kev.json sha256 matched -> {fp}")
