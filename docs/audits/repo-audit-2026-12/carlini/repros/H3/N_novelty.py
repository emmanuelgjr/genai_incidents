"""H3 novelty grep: for each H3 finding, the distinctive strings searched in REGISTER.md, 01-09 and JUDGE-round1.md
(and, for completeness, the round-1 verifier reports V1-V6). A finding is new if no hit names the same rule site AND
population; hits are printed so a reader can judge overlaps, not just counts.
"""
import re
from pathlib import Path
import _h3lib as h

A = h.ROOT / "docs/audits/repo-audit-2026-12"
FILES = [A / "REGISTER.md"] + sorted(A.glob("0[1-9]-*.md")) + [A / "carlini/JUDGE-round1.md"] + sorted((A / "carlini").glob("V[1-6]-round1.md"))
TERMS = {
    "H3-A1 OECD 'supply chain'": [r"oecd[^\n]{0,120}supply[ -]chain|supply[ -]chain[^\n]{0,120}oecd", r"chip smuggl", r'\("supply chain"'],
    "H3-A2 AIID tool.*abuse / poisoning|backdoor": [r"tool\.\*", r"T0053", r"poisoning\|backdoor", r"murder-suicide"],
    "H3-A3 OECD 'poisoning' / 'adversarial'": [r'"poisoning"', r'"adversarial"', r"food poison|drug poison|mushroom", r"ASI06[^\n]{0,80}oecd|oecd[^\n]{0,80}ASI06"],
    "H3-A4 merge _ATTACK_VECTOR_RULES on CVE": [r"_ATTACK_VECTOR_RULES", r"classify_attack_vector", r"impersonat[^\n]{0,80}(cve|deepfake)|deepfake[^\n]{0,80}impersonat", r"— Deepfake|Phishing \(CVE"],
    "H3-A5 CVE model+poison -> T0018": [r"T0018", r'"model" in d', r"cache poison"],
    "H3-A6 ATLAS severity 'rce' substring": [r"ingest_external\.py:15[0-9]", r"CS0007|GPT-2 Model Replication", r"atlas[^\n]{0,80}severity|severity[^\n]{0,80}atlas"],
    "H3-B1 severity vs own cvss_vector": [r"cvss_vector[^\n]{0,80}(no|without|missing)[^\n]{0,20}score|vector[- ]only|own vector"],
    "H3-C1 AVID curated vs avid-db": [r"avid-db[^\n]{0,120}(compar|copy|verbatim)|text-compare the 109", r"AVID-2022-R0001|AVID-2026-R0040"],
    "H3-D1 SOURCE_LICENSES 1,504 / lines 188-209": [r"1,504", r"188.209"],
}
for fid, pats in TERMS.items():
    hits = []
    for f in FILES:
        for i, ln in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            for p in pats:
                if re.search(p, ln, re.I):
                    hits.append(f"{f.name}:{i} [{p}] {ln.strip()[:150]}")
    h.claim("NOVELTY", f"{fid}: {len(hits)} hit line(s)")
    for x in hits[:12]:
        print("    " + x)
