"""One-off relabel of the committed OECD AIM ingest file (audit R37, ruling D214).

The OECD ingest matched the letters `rce` anywhere, so words like "source",
"force" and "enforcement" set attack vector `rce`, LLM10, ASI05 and at least High
severity. The rule is fixed in ingest_oecd_aim.py; this applies the fix to rows
already committed. OECD data is frozen (D114), and the page text that decided each
label was never kept, so the evidence here is the row's own codes plus its title
and article titles.

Touched rows carry both LLM10 and ASI05. ASI05 comes only from the `rce` and
"ransomware" rules, and the "ransomware" rule does not set LLM10, so ASI05 without
LLM10 is a real "ransomware" match and the row is left alone. For a touched row:
  - LLM10 stays only on a code-execution, "self-harm" or "suicide" title term;
  - ASI05 stays only on a code-execution or "ransomware" title term;
  - vector `rce` stays only if ASI05 does. Otherwise use the vector of a later rule
    the row's own codes prove matched (LLM04 supply-chain, LLM05 model-poisoning,
    LLM02 model-extraction), else the vector the titles support, else `other`;
  - Critical is unchanged (its rule runs first and never looked at `rce`). High
    stays only if the titles, or an ASI02 code ("exfil"), support it;
  - `description` is rebuilt, because its template names the vector.

No network, no model call, no id, title, date or reference change. Run once, by hand:

    python scripts/relabel_oecd_rce.py [--record docs/audits/....json]
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from ingest_oecd_aim import (  # noqa: E402
    RCE_RE,
    build_description,
    map_taxonomy,
    reclassify_attack_vector_from_narrative,
    severity_for,
)

TARGET = ROOT / "ingest" / "oecd_aim_full_incidents.json"
LABEL_FIELDS = ("attack_vector", "severity", "owasp_llm", "owasp_asi", "description")
_CODE_PROVES_VECTOR = (("LLM04", "supply-chain"), ("LLM05", "model-poisoning"), ("LLM02", "model-extraction"))


def title_text(row: dict) -> str:
    """The row's title and article titles, lower-cased. references[0] is the OECD page itself."""
    return " . ".join([row["title"]] + [r.get("title") or "" for r in row["references"][1:]]).lower()


def relabel_row(row: dict) -> dict:
    llm, asi = row["owasp_llm"], row["owasp_asi"]
    if "LLM10" not in llm or "ASI05" not in asi:
        return row
    out = copy.deepcopy(row)
    text = title_text(row)
    code = bool(RCE_RE.search(text))
    if not (code or "self-harm" in text or "suicide" in text):
        out["owasp_llm"] = [c for c in llm if c != "LLM10"]
    keep_asi05 = code or "ransomware" in text
    if not keep_asi05:
        out["owasp_asi"] = [c for c in asi if c != "ASI05"]
        if row["attack_vector"] == "rce":
            vector = next((v for c, v in _CODE_PROVES_VECTOR if c in llm), None) or map_taxonomy(text)[2]
            for source in (row["title"], text):
                vector = reclassify_attack_vector_from_narrative(vector, source, "")
            out["attack_vector"] = vector
    if row["severity"] == "High" and "ASI02" not in asi:
        out["severity"] = "Medium" if severity_for(text) == "Medium" else "High"
    out["description"] = build_description(
        row["source_id"], row["date"], row["references"][0]["url"], row["affected"], out["attack_vector"]
    )
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", type=Path)
    args = ap.parse_args(argv)
    before_bytes = TARGET.read_bytes()
    before = json.loads(before_bytes)
    after = [relabel_row(r) for r in before]
    after_bytes = (json.dumps(after, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    TARGET.write_bytes(after_bytes)
    rows = [
        {"source_id": b["source_id"], **{f: [b[f], a[f]] for f in LABEL_FIELDS[:4] if a[f] != b[f]}}
        for b, a in zip(before, after) if a != b
    ]
    base, result = (hashlib.sha256(x).hexdigest() for x in (before_bytes, after_bytes))
    print(f"[relabel-oecd-rce] {len(rows)} of {len(before)} rows changed\n  base   {base}\n  result {result}")
    if args.record:
        doc = {"ruling": "D214", "base_sha256": base, "result_sha256": result, "changed_rows": rows}
        args.record.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
