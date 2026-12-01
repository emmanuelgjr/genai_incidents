r"""R01 part (b)+(c) (V5): provenance of legacy/ and whether any licence/attribution surface covers it.

(b) git: first commit that added each legacy file (git log --diff-filter=A).
    Upstream identity is established OUTSIDE this script (gh api, see V5-round1.md): the
    ASI md is byte-identical (sha256 below) to OWASP/www-project-top-10-for-large-language-
    model-applications initiatives/agent_security_initiative/.../ASI_Agentic_Exploits_Incidents.md,
    whose LICENSE.md reads "Creative Commons Attribution-ShareAlike 4.0".
(c) For each licence surface, count mentions of tracker-identifying strings; for the md-copied
    rows (exact description == an Impact Summary cell) count rows carrying a `content_license`
    object. Fire-proof: the same per-row test on AIAAIC-sourced rows must report coverage > 0
    (control that the field test can say "covered").
"""
import json, re, subprocess, hashlib, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[6]
def norm(s): return re.sub(r"\s+", " ", s).strip()
def cells(p):
    out = set()
    for l in p.read_text(encoding="utf-8").splitlines():
        if l.startswith("|**"):
            x = [c.strip() for c in l.strip().strip("|").split("|")]
            if len(x) >= 3: out.add(norm(x[2]))
    return out
for f in ("legacy/ASI_Agentic_Exploits_Incidents.md", "legacy/additional-exploits-incidents.md", "legacy/incidents.json"):
    a = subprocess.run(["git", "-C", str(ROOT), "log", "--diff-filter=A", "--format=%h %ad", "--date=short", "--", f],
                       capture_output=True, text=True).stdout.split()
    print(f"  added-in {f}: {a}  sha256={hashlib.sha256((ROOT/f).read_bytes()).hexdigest()[:16]}")
md = cells(ROOT/"legacy/ASI_Agentic_Exploits_Incidents.md") | cells(ROOT/"legacy/additional-exploits-incidents.md")
D = json.loads((ROOT/"data/incidents.json").read_text(encoding="utf-8"))["incidents"]
cop = [e for e in D if norm(e.get("description") or "") in md]
cov = [e for e in cop if e.get("content_license")]
ctl = [e for e in D if any(s.upper().startswith("AIAAIC") for s in e.get("source_ids") or [])]
ctl_cov = [e for e in ctl if e.get("content_license")]
terms = ["legacy/", "ASI Agentic", "Exploits & Incidents", "Agent Security Initiative", "agent_security_initiative", "additional-exploits", "LEGACY-INC"]
surf = ["NOTICE-DATA", "LICENSE-DATA", "docs/SOURCE_LICENSES.md", ".reuse/dep5", "docs/DATASHEET.md", "CITATION.cff", ".zenodo.json"]
hits = {}
for s in surf:
    t = (ROOT/s).read_text(encoding="utf-8")
    hits[s] = sum(t.count(x) for x in terms)
print(f"  surface mentions of tracker terms: {hits}")
dep5 = (ROOT/".reuse/dep5").read_text(encoding="utf-8")
print(f"  dep5 Files: lines matching legacy: {[l for l in dep5.splitlines() if l.startswith('Files:') and 'legacy' in l]}")
print(f"  control AIAAIC rows with content_license: {len(ctl_cov)}/{len(ctl)}")
print(f"CLAIM R01 md_copied_rows={len(cop)} with_content_license={len(cov)} licence_surface_mentions={sum(hits.values())}")
