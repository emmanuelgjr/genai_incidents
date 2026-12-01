"""H4 novelty grep: REGISTER.md, 01-09, carlini JUDGE-round1/2, H1/H3 round 2,
V1-V6 round 1. Regex terms per finding, case-insensitive. A fire term that is
known to exist (R07's "84 rows") proves the grep can hit. Output: N.out.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
AUD = HERE.parents[2]  # docs/audits/repo-audit-2026-12
FILES = [AUD / "REGISTER.md"] + sorted(AUD.glob("0[1-9]-*.md")) + sorted((AUD / "carlini").glob("*.md"))
FILES = [f for f in FILES if f.name != "H4-round3.md"]
TERMS = {
    "FIRE (must hit)": r"84 rows have `cvss_vector` without",
    "L1 placeholder / all-None vector": r"C:N/I:N/A:N|all-None|placeholder vector",
    "L1 deprecated GraphQL cvss field": r"cvssSeverities|cvss \{ score|deprecated .{0,20}cvss",
    "L1 GHSA vs CNA authority": r"GHSA.{0,40}CNA|CNA.{0,40}GHSA",
    "L1 falsy 0.0 score drop": r"falsy|raw\.get\(.cvss_score.\)",
    "L2 capec not restamped": r"capec.{0,80}(updated|restamp|last_seen)|(updated|restamp).{0,80}capec",
    "L2 confidence/source_count/source_ids not content": r"(confidence|source_count|source_ids|source_status).{0,60}(not a content|_CONTENT_FIELDS|bump)",
    "L2 purl not restamped": r"purl.{0,80}(updated|content)",
    "L2 generated stale on non-content change": r"generated.{0,80}(stale|unchanged|does not move)",
    "L2 6g / after history stamping": r"after history stamping|step 6g|_apply_history",
}


def main() -> None:
    out = [f"files searched: {len(FILES)}"]
    for name, pat in TERMS.items():
        rx = re.compile(pat, re.I)
        hits = []
        for f in FILES:
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                if rx.search(line):
                    m = rx.search(line)
                    hits.append(f"{f.name}:{n} ...{line[max(0, m.start()-60):m.end()+60]}...")
        out.append(f"[{name}] hits={len(hits)}")
        out.extend("   " + h for h in hits[:8])
    (HERE / "N.out").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
