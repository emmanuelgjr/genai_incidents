"""One-off relabel of the committed OECD AIM ingest file (audit R37, ruling D214).

The OECD ingest matched the letters `rce` anywhere, so words like "source",
"force" and "enforcement" set attack vector `rce`, LLM10, ASI05 and at least High
severity. The rule is fixed in ingest_oecd_aim.py; this applies the fix to rows
already committed. OECD data is frozen (D114), so nothing is fetched.

Evidence for each row:
  - its title, article titles, and OECD's summary. The summary was removed from the
    file on 2026-07-30 (E21), so it is read from git history at SUMMARY_COMMIT. Only
    labels derived from it are written, never the text. The longer "evidences" text the
    ingest also read was never committed, so a label it alone supported can be lost;
  - its codes, which prove some matches: ASI05 without LLM10 is the "ransomware" rule;
    Medium with LLM10 and ASI05 is the "remote code execution" rule, since any `rce`
    substring forced at least High.

Touched rows carry both LLM10 and ASI05. For each:
  - LLM10 stays on code execution, "self-harm" or "suicide";
  - ASI05 stays on code execution or "ransomware", and vector `rce` stays with it.
    Otherwise use the vector of a later rule the codes prove (LLM04 supply-chain, LLM05
    model-poisoning, LLM02 model-extraction), else what the ingest's own rules give for
    the evidence, else `other`;
  - Critical is unchanged (its rule runs first and never looked at `rce`). High stays if
    the evidence supports it, or an ASI02 ("exfil") or ASI03 ("data leak", "data
    breach") code does;
  - `description` is rebuilt, because its template names the vector.

No network, no model call, no id, title, date or reference change. Needs git history.
Run once, by hand:

    python scripts/relabel_oecd_rce.py [--record docs/audits/....json]
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import subprocess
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

SUMMARY_COMMIT = "fe732a14"  # last version of the file with OECD's summary in `description`
TARGET = ROOT / "ingest" / "oecd_aim_full_incidents.json"
LABEL_FIELDS = ("attack_vector", "severity", "owasp_llm", "owasp_asi", "description")
_CODE_PROVES_VECTOR = (("LLM04", "supply-chain"), ("LLM05", "model-poisoning"), ("LLM02", "model-extraction"))


# Words that trip a keyword rule but mean something else: the weapon "suicide drone", and
# "dos" ("of the", "two") in Portuguese and Spanish names. "DoS" and "DOS" still count.
_NOT_EVIDENCE = re.compile(r"\b[Ss]uicide[\s-]+(?=(?:[Dd]rone|[Aa]ttack|[Bb]omb))|\b[Dd]os\b")


def load_summaries() -> dict[str, str]:
    """source_id -> OECD's summary, from git history. Used as evidence only, never written."""
    shown = subprocess.run(
        ["git", "show", f"{SUMMARY_COMMIT}:ingest/{TARGET.name}"], cwd=ROOT, capture_output=True, check=True
    )
    return {r["source_id"]: r["description"] for r in json.loads(shown.stdout)}


def relabel_row(row: dict, summary: str) -> dict:
    llm, asi = row["owasp_llm"], row["owasp_asi"]
    if "LLM10" not in llm or "ASI05" not in asi:
        return row
    out = copy.deepcopy(row)
    # references[0] is the OECD page itself
    title, summary, *articles = (
        _NOT_EVIDENCE.sub("", t) for t in (row["title"], summary, *(r.get("title") or "" for r in row["references"][1:]))
    )
    text = " . ".join([title, summary, *articles]).lower()
    code = bool(RCE_RE.search(text)) or row["severity"] == "Medium"
    if not (code or "self-harm" in text or "suicide" in text):
        out["owasp_llm"] = [c for c in llm if c != "LLM10"]
    if not (code or "ransomware" in text):
        out["owasp_asi"] = [c for c in asi if c != "ASI05"]
        if row["attack_vector"] == "rce":
            vector = next((v for c, v in _CODE_PROVES_VECTOR if c in llm), None) or map_taxonomy(text)[2]
            # Title and summary only, as the ingest does: article titles are multilingual
            # and "dos" is a common word in Portuguese and Spanish.
            out["attack_vector"] = reclassify_attack_vector_from_narrative(vector, title, summary)
    if row["severity"] == "High" and not {"ASI02", "ASI03"} & set(asi) and severity_for(text) == "Medium":
        out["severity"] = "Medium"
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
    summaries = load_summaries()
    after = [relabel_row(r, summaries[r["source_id"]]) for r in before]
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
