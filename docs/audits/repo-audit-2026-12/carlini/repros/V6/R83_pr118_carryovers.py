"""R83: #118 review carry-overs A1 and A6.

  R83-A1 Is there a dated update in the D155 audit naming AIID-443/947/994 (the
         ransom-by-description rows)? Route: scan every docs/audits file whose
         name mentions d155 for the three ids as whole tokens and for a dated
         update heading/line after 2026-11-29. Fire-proof: the same scan on the
         #118 review (which does name them) must find them.
  R83-A6 Run the REAL aiid_change_report.render_md on a synthetic diff with 153
         attack_vector changes. Defect if the rendered table (which main() writes
         to BOTH --out-md and --out-full-md) lists fewer than 153 rows.
         Fire-proof: 149 changes -> all 149 listed, no "more" line.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v6harness as H  # noqa: E402

ROOT = H.ROOT
IDS = ("443", "947", "994")


def find_ids(text: str) -> list[str]:
    return [i for i in IDS if re.search(rf"AIID-{i}\b|\b{i}\b(?=[,\s)])", text)]


d155 = sorted(p for p in (ROOT / "docs/audits").glob("*") if "d155" in p.name.lower() and p.is_file())
found = {p.name: find_ids(p.read_text(encoding="utf-8")) for p in d155}
dated = {p.name: bool(re.search(r"2026-1[12]-(29|30)|2026-12-\d\d", p.read_text(encoding="utf-8"))) for p in d155}
ctrl = find_ids((ROOT / "docs/audits/refresh-pr-118-review-2026-11-29.md").read_text(encoding="utf-8"))
H.claim("R83-A1", f"D155 audit files={[p.name for p in d155]} ids_named={found} dated_update_after_2026-11-29={dated}; "
                  f"fire-proof #118 review names {ctrl}")

m = H.load("aiid_change_report", name="v6_acr")


def rendered_rows(n: int) -> tuple[int, bool]:
    d = {"new_rows_total": 0, "new_aiid_rows": 0, "new_ids": [], "removed_ids": [], "changed_rows": n,
         "changed_rows_also_oecd": 0, "field_counts": {"attack_vector": n},
         "listed": {f: [] for f in m.LISTED_FIELDS}}
    d["listed"]["attack_vector"] = [{"id": f"INC-{i:05d}", "before": "rce", "after": "other", "also_oecd": False}
                                    for i in range(n)]
    md = m.render_md(d)
    return len(re.findall(r"^\| INC-\d{5} \|", md, re.M)), "more (full diff" in md


r153, more153 = rendered_rows(153)
r149, more149 = rendered_rows(149)
H.claim("R83-A6", f"153 changes -> {r153} rows rendered (truncation line={more153}); same md feeds --out-md AND "
                  f"--out-full-md; fire-proof 149 -> {r149} rendered (truncation line={more149})")
