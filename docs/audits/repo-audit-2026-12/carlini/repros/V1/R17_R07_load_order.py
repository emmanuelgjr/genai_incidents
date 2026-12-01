"""R17 (output depends on ingest filenames) and R07 (content_license marker lost
by merge_into) -- one experiment, independent of the auditor's two-file rename.

Route: copy every ingest source into a new directory under names that REVERSE
the glob sort order (attach/provenance/side files keep their names), then run
the clone's own main() against it twice: once with the real refresh gate, once
with the gate stubbed. Diff every row against HEAD per field. For R07, count
rows from each licensed source family that lose their content_license marker.

Also a unit probe of merge_into (my own inputs) and a committed-corpus census of
markers per source family.

Control / fire-proof: `--identity` copies the files under the SAME order (prefix
by ascending rank); it must reproduce HEAD with 0 changed rows. If the identity
run differs, the harness (not the build) is the cause and the result is void.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

from _v1lib import REPO, head_json, load, make_clone, row_diff

sys.path.insert(0, str(REPO / "scripts"))
import merge_and_dedupe as m  # noqa: E402

HERE = Path(__file__).resolve().parent

# --- unit probe of merge_into ------------------------------------------------
tgt = {"id": "", "source_ids": ["OECD-AIM-x"], "title": "t", "references": [], "severity": "Low"}
src = {"source_ids": ["AIAAIC9999"], "references": [],
       "content_license": {"license": "CC-BY-SA-4.0", "source": "aiaaic"},
       "cvss_score": 9.8, "cvss_vector": "CVSS:3.1/AV:N", "description_source": "aiaaic",
       "description_provenance": "original", "severity": "Low"}
m.merge_into(tgt, src)
print(f"CLAIM R07 unit merge_into: content_license={tgt.get('content_license')} "
      f"cvss_score={tgt.get('cvss_score')} cvss_vector={tgt.get('cvss_vector')} "
      f"description_source={tgt.get('description_source')}")


def fam(r):
    s = " ".join(r.get("source_ids") or [])
    return {"aiaaic": bool(re.search(r"\bAIAAIC", s)), "avid": bool(re.search(r"\bAVID-", s)),
            "hiai": bool(re.search(r"\bHIAI-", s))}


def census(rows, label):
    out = {}
    for f, lic in (("aiaaic", "aiaaic"), ("avid", "avid"), ("hiai", "hackingincidents")):
        pop = [r for r in rows if fam(r)[f]]
        marked = [r for r in pop if lic in str((r.get("content_license") or {})).lower()]
        out[f] = (len(marked), len(pop))
    cve = sum(1 for r in rows if "cve" in str((r.get("content_license") or {}).get("source", "")).lower()
              or "CVE-TOU" in str(r.get("content_license") or ""))
    print(f"CLAIM R07 census[{label}]: AIAAIC-sourced marked/total={out['aiaaic']} "
          f"AVID-sourced={out['avid']} HIAI-sourced={out['hiai']} CVE-TOU-marked rows={cve}")
    return out


head_rows = load(REPO, "data/incidents.json")["incidents"]
census(head_rows, "HEAD")
both = sum(1 for r in head_rows if r.get("cvss_vector") and not r.get("cvss_score"))
rev = sum(1 for r in head_rows if r.get("cvss_score") and not r.get("cvss_vector"))
print(f"CLAIM R07 HEAD cvss: vector-without-score={both} score-without-vector={rev}")


SWAPS = {
    "swap_cve": ("cve_incidents.json", "cve_nvd_expanded.json"),
    "swap_aiaaic": ("aiaaic_incidents.json", "aiaaic_sheet_incidents.json"),
    "swap_avid": ("avid_owasp_incidents.json", "wave12_avid.json"),
    "swap_atlas": ("atlas_full.json", "atlas_incidents.json"),
    "aiaaic_last": ("aiaaic_incidents.json", "wave13_hackingincidents.json"),
}


def perm_dir(c: Path, mode: str) -> Path:
    """identity: same order; reverse: whole order reversed; swap_*: exchange the
    positions of two named sources, everything else unchanged."""
    ing = c / "ingest"
    srcs = sorted(p for p in ing.glob("*.json") if not m._is_ingest_side_file(p))
    names = [p.name for p in srcs]
    order = list(names)
    if mode == "reverse":
        order = names[::-1]
    elif mode in SWAPS:
        a, b = SWAPS[mode]
        ia, ib = order.index(a), order.index(b)
        order[ia], order[ib] = order[ib], order[ia]
    pdir = c / f"ingest_{mode}"
    if pdir.exists():
        shutil.rmtree(pdir)
    pdir.mkdir()
    for rank, name in enumerate(order):
        shutil.copyfile(ing / name, pdir / f"{rank:02d}_{name}")
    for p in ing.glob("*.json"):
        if m._is_ingest_side_file(p):
            shutil.copyfile(p, pdir / p.name)
    return pdir


def child(c, pdir, stub):
    p = subprocess.run([sys.executable, "-B", str(HERE / "_perm_child.py"), str(c), str(pdir), "1" if stub else "0"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


modes = [a for a in sys.argv[1:] if not a.startswith("-")] or ["identity", "reverse", *SWAPS]
c = make_clone("r17")
for mode in modes:
    pdir = perm_dir(c, mode)
    subprocess.run(["git", "checkout", "-q", "--", "data"], cwd=c, check=True)  # scratch clone only
    rc_gate, out_gate = child(c, pdir, stub=False)
    first = [ln[:200] for ln in out_gate.splitlines() if "FATAL" in ln or "refused" in ln][:2]
    subprocess.run(["git", "checkout", "-q", "--", "data"], cwd=c, check=True)
    rc, out = child(c, pdir, stub=True)
    before = head_json(c, "data/incidents.json")["incidents"]
    after = load(c, "data/incidents.json")["incidents"]
    changed, fields, gone, new = row_diff(before, after)
    amap = {r["id"]: r for r in after}
    gated = [i for i in changed if any(s.startswith(("OECD-AIM-", "AIID-")) for s in amap[i].get("source_ids") or [])]
    print(f"CLAIM R17 {mode}: real-gate rc={rc_gate} {first!r}")
    print(f"CLAIM R17 {mode}: gate-stubbed rc={rc} rows_changed={len(changed)} ids_gone={len(gone)} "
          f"ids_new={len(new)} changed_rows_with_OECD/AIID_source={len(gated)} "
          f"non_gated={len(changed) - len(gated)} fields={dict(fields.most_common(12))}")
    print(f"CLAIM R17 {mode}: sample changed ids={changed[:8]}")
    census(after, mode)
