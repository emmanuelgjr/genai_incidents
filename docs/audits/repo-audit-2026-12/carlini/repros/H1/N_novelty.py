"""H1 novelty check: grep REGISTER.md, 01-09 and carlini/JUDGE-round1.md (plus the
round-1 verifier reports) for the distinguishing vocabulary of each H1 finding.
Prints, per finding, every hit (file:line, 160 chars) so a reader can see whether
an earlier item already covers it. Read-only.
FIRE: a term known to be covered (R79d's "1-row KEV") must hit.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
AUD = Path(__file__).resolve().parents[3]  # .../repo-audit-2026-12
FILES = sorted(AUD.glob("0*.md")) + [AUD / "REGISTER.md", AUD / "carlini" / "JUDGE-round1.md"] + \
    sorted((AUD / "carlini").glob("V*-round1.md"))

TERMS = {
    "FIRE(R79d)": r"1-row KEV",
    "H1-C/D cwe_attack_vector": r"cwe_attack_vector|cwe.vector|CWE_VECTOR|vector_from_cwes|load_cwe_vector_map|:1289",
    "H1-C attach.json short": r"attach\.json|reference attachment|_apply_reference_attachments|D161",
    "H1-C/D cve_rejections short/absent": r"cve_rejections\.json.*(absent|missing|delet|short|1-row|floor)|rejected = None|rej_path",
    "H1-C/D capec well-formed/keydrift": r"cwe_to_capec|capec.*(well-formed|key|rename|short)",
    "H1-D envelope key drift": r"key drift|renamed key|top-level key|envelope key|\.get\(\"(vulnerabilities|overrides|states|cwe_to_capec)\"",
    "H1-B mitigation order": r"mitigation.*(order|sort|alphab)|(order|sort|alphab).*mitigation",
    "H1-B tag order": r"tags?.*(unsorted|order|alphab)|(unsorted|order).*\btags\b",
    "H1-E mojibake": r"mojibake|latin-?1|cp1252|gbk|double.encod",
    "H1-E OpenVINO/INC-12565": r"OpenVINO|INC-12565",
}


def main() -> None:
    texts = {p: p.read_text(encoding="utf-8").splitlines() for p in FILES if p.exists()}
    print(f"CLAIM H1-N files_searched={len(texts)}")
    for name, pat in TERMS.items():
        rx = re.compile(pat, re.I)
        hits = [(p.name, i + 1, ln.strip()[:160]) for p, lines in texts.items()
                for i, ln in enumerate(lines) if rx.search(ln)]
        print(f"CLAIM H1-N {name}: hits={len(hits)}")
        for h in hits[:6]:
            print(f"   {h[0]}:{h[1]} {h[2]}")


if __name__ == "__main__":
    main()
