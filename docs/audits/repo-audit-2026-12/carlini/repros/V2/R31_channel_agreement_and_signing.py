"""R31 repro (verifier V2): the Release, the wheel, Pages and HF are built independently and nothing compares or
signs them.

Two halves, two routes:
 (1) Mechanism (code route): scan .github/workflows for any step that signs/attests an artifact or compares a
     digest across channels; report --clobber on asset upload. Query the GitHub attestation API for the published
     SHA256SUMS digest (read-only `gh api`).
 (2) Today's state (measurement route): compare the PUBLISHED channels directly -- Release incidents.min.json vs the
     PyPI wheel's packaged copy (bytes), Release STIX vs Pages STIX (bytes), Release taxii2.zip SHA256SUMS vs Pages
     taxii2/SHA256SUMS (lines), the four build_manifest.json copies (commit/version/counts), and the HF rows vs the
     Release min.json (id set and the shared fields per id).

Usage: python -I R31_channel_agreement_and_signing.py <repo root> <dl dir>
   dl dir layout: v214/ (release assets), taxii/ (release taxii2.zip extracted), pages/data, pages/taxii2,
                  hf/ (incidents.jsonl, build_manifest.json), wheel/*.whl
Fire input: half (1) reports `signing_steps>0` / `cross_channel_compare_steps>0` on a workflow set that has them
(the selftest line feeds it a synthetic workflow text); half (2) reports differences on any differing pair, e.g. the
build_manifest `commit`, which differs between Release and Pages by design.
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile

root, dl = sys.argv[1], sys.argv[2]
SIGN = re.compile(r"cosign|attest-build-provenance|actions/attest|sigstore|minisign|gpg --(detach-)?sign")
CMP = re.compile(r"(pypi|huggingface|hf_hub|releases/download).*(sha256|digest|build_manifest)", re.I)


def scan(text):
    return len(SIGN.findall(text)), len(CMP.findall(text)), len(re.findall(r"--clobber", text))


print(f"CLAIM R31 selftest synthetic_wf={scan('uses: actions/attest-build-provenance@v1')} empty={scan('run: echo')}")
tot = [0, 0, 0]
for f in glob.glob(os.path.join(root, ".github", "workflows", "*.yml")):
    for k, v in enumerate(scan(open(f, encoding="utf-8").read())):
        tot[k] += v
print(f"CLAIM R31 workflows signing_steps={tot[0]} cross_channel_compare_steps={tot[1]} clobber_uploads={tot[2]}")

sums_digest = hashlib.sha256(open(os.path.join(dl, "v214", "SHA256SUMS"), "rb").read()).hexdigest()
r = subprocess.run(["gh", "api", f"repos/emmanuelgjr/genai_incidents/attestations/sha256:{sums_digest}"],
                   capture_output=True, text=True)
att = "none (HTTP 404)" if "404" in (r.stdout + r.stderr) else (r.stdout[:80] or r.stderr[:80])
print(f"CLAIM R31 github_attestation_for_release_SHA256SUMS {att}")


def h(b):
    return hashlib.sha256(b).hexdigest()[:16]


rel_min = open(os.path.join(dl, "v214", "incidents.min.json"), "rb").read()
whl = glob.glob(os.path.join(dl, "wheel", "*.whl"))[0]
with zipfile.ZipFile(whl) as z:
    whl_min = z.read("genai_incidents/data/incidents.min.json")
    whl_bm = json.loads(z.read("genai_incidents/data/build_manifest.json"))
print(f"CLAIM R31 min.json release={h(rel_min)} wheel={h(whl_min)} equal={rel_min == whl_min}")
a = open(os.path.join(dl, "v214", "incidents.stix.json"), "rb").read()
b = open(os.path.join(dl, "pages", "data", "incidents.stix.json"), "rb").read()
print(f"CLAIM R31 stix release={h(a)} pages={h(b)} equal={a == b}")


def sums(p):
    return {ln.split()[-1].lstrip("*"): ln.split()[0] for ln in open(p, encoding="utf-8") if ln.strip()}


s1, s2 = sums(os.path.join(dl, "taxii", "SHA256SUMS")), sums(os.path.join(dl, "pages", "taxii2", "SHA256SUMS"))
print(f"CLAIM R31 taxii_sums_lines_differing {sorted(k for k in s1.keys() | s2.keys() if s1.get(k) != s2.get(k))}")

bms = {"release": json.load(open(os.path.join(dl, "v214", "build_manifest.json"), encoding="utf-8")),
       "pages": json.load(open(os.path.join(dl, "pages", "data", "build_manifest.json"), encoding="utf-8")),
       "hf": json.load(open(os.path.join(dl, "hf", "build_manifest.json"), encoding="utf-8")),
       "wheel": whl_bm}
for k in sorted(set().union(*bms.values())):
    vals = {c: json.dumps(m.get(k), sort_keys=True)[:24] for c, m in bms.items()}
    if len(set(vals.values())) > 1:
        print(f"CLAIM R31 build_manifest_differs {k} {vals}")

# HF vs the dataset at the release tag (the min.json is a slim derivative: truncated descriptions, filled
# cve_ids, so it is not the right comparand for HF's full rows). HF null-fills keys a row lacks (D182/D183).
tag_rows = json.loads(subprocess.run(["git", "-C", root, "show", "v2.14.0:data/incidents.json"],
                                     capture_output=True, check=True).stdout.decode("utf-8"))["incidents"]
rel = {r["id"]: r for r in tag_rows if r.get("status") not in ("retracted", "unverified")}
hf = {}
with open(os.path.join(dl, "hf", "incidents.jsonl"), encoding="utf-8") as fh:
    for line in fh:
        r = json.loads(line)
        hf[r["id"]] = r
mism = nonnull_fill = cmp_ = 0
for i in rel.keys() & hf.keys():
    for k in rel[i].keys() | hf[i].keys():
        if k in rel[i]:
            cmp_ += 1
            mism += hf[i].get(k, "<absent>") != rel[i][k]
        elif hf[i][k] is not None:
            nonnull_fill += 1
print(f"CLAIM R31 hf_vs_tag_data ids_equal={rel.keys() == hf.keys()} n={len(hf)} values_compared={cmp_} "
      f"mismatches={mism} non_null_fill_values={nonnull_fill}")
