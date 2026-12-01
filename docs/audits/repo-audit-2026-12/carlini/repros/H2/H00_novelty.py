"""Novelty grep for every H2 finding against REGISTER.md, 01-09, JUDGE-round1.md, V1..V6-round1.md, plus the other
round-2 hunter reports present on disk (H1, H3, ...; reported separately as 'round2'). Case-insensitive regex.
Fire term: 'U\\+FFFD' must hit (B7/R79e mention it), proving the grep can find things."""
import re
from _h2lib import REPO

A = REPO / "docs/audits/repo-audit-2026-12"
base = [A / "REGISTER.md"] + sorted(A.glob("0[1-9]-*.md")) + [A / "carlini/JUDGE-round1.md"] + sorted((A / "carlini").glob("V[1-6]-round1.md"))
r2 = [p for p in sorted((A / "carlini").glob("H*-round2.md")) if p.name != "H2-round2.md"]
TERMS = {
    "H01 schema format not enforced": r"format_?checker|format assertion|\"format\"|format: ?(uri|date)|formats? (are|is) not (checked|enforced)",
    "H01 added/updated no pattern": r"added.{0,40}(no pattern|format)|2026-02-30",
    "H09 slim per-entity fidelity": r"slim.{0,80}(swap|per-entity|value)|min\.json.{0,80}(swap|per-entity)|_slim_entry",
    "H09 wheel copy wrong values": r"wheel.{0,60}(swap|wrong value)",
    "H10 mitre-atlas namespace": r"mitre-atlas:|galaxy|unregistered|not a (misp )?taxonomy",
    "H05 mojibake": r"mojibake|cp1252|latin-1",
    "FIRE": r"U\+FFFD",
}
for name, pat in TERMS.items():
    rx = re.compile(pat, re.I)
    hits = [(p.name, i) for p in base for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1) if rx.search(l)]
    hits2 = [(p.name, i) for p in r2 for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1) if rx.search(l)]
    print(f"CLAIM H00 {name!r}: base_hits={len(hits)} {hits[:8]} round2_hits={len(hits2)} {hits2[:6]}")
