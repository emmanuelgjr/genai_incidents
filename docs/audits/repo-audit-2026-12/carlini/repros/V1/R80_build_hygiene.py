"""R80: build-path hygiene bundle (01 B10, B11, B12, B13, B15; gate-notes "35 rows
without updated").

Independent routes:
  B10 unit: _apply_history with a synthetic prev_ts where the row's two keys map
      to different `added` dates; compare with min(added).
  B11 count references to _load_prev_timestamps / reads of `old_id` in main() via
      the AST (not grep), and the version literal.
  B12 unit: normalize_url on case/port/userinfo/percent inputs.
  B13 Makefile: .NOTPARALLEL present? and does `build:` list merge as a prereq of
      siblings (order only by listing)?
  B15 scratch clone: make a removal-only build (append an `out-of-scope` record
      for one retained row to id_deprecations.json, which removes it via
      load_retained_priors and touches no other row) and compare `generated`
      and the row count before/after. Control: a build with no change keeps
      `generated` (expected) -- printed alongside.
  35 rows: count rows lacking `updated` in data/incidents.json and the min file.
"""
from __future__ import annotations

import ast
import json
import sys

from _v1lib import REPO, head_json, load, make_clone, run

sys.path.insert(0, str(REPO / "scripts"))
import merge_and_dedupe as m  # noqa: E402

# B10
e = {"cve_ids": ["CVE-2025-0002"], "source_ids": ["AAA-1"], "title": "t"}
prev_ts = {"CVE-2025-0002": ("2026-05-01", "2026-05-01", {}), "AAA-1": ("2025-01-01", "2025-01-01", {})}
m._apply_history(e, prev_ts)
print(f"CLAIM R80/B10 merged row keys with added 2026-05-01 (CVE key) and 2025-01-01 (source key): "
      f"added={e['added']} (min would be 2025-01-01)")

# B11
src = (REPO / "scripts/merge_and_dedupe.py").read_text(encoding="utf-8")
tree = ast.parse(src)
calls = [n for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == "_load_prev_timestamps"]
mainf = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
stores = [n.lineno for n in ast.walk(mainf) if isinstance(n, ast.Name) and n.id == "old_id" and isinstance(n.ctx, ast.Store)]
loads = [n.lineno for n in ast.walk(mainf) if isinstance(n, ast.Name) and n.id == "old_id" and isinstance(n.ctx, ast.Load)]
ver = [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Constant) and n.value == "2.14.0"]
print(f"CLAIM R80/B11 _load_prev_timestamps name uses (excluding def)={len(calls)}; old_id in main: "
      f"stores at {stores}, loads at {loads}; literal '2.14.0' at lines {ver}")

# B12
cases = ["https://Example.com/Path/A", "https://example.com:443/path/a", "https://user@example.com/x",
         "https://example.com/p%7Ea", "https://example.com/p~a", "ftp://example.com/x", "HTTPS://WWW.example.com/x"]
print("CLAIM R80/B12 normalize_url: " + "; ".join(f"{c} -> {m.normalize_url(c)}" for c in cases))

# B13
mk = (REPO / "Makefile").read_text(encoding="utf-8")
print(f"CLAIM R80/B13 Makefile .NOTPARALLEL present={'.NOTPARALLEL' in mk}; build line="
      f"{next(ln for ln in mk.splitlines() if ln.startswith('build:'))!r}")

# 35 rows
rows = load(REPO, "data/incidents.json")["incidents"]
print(f"CLAIM R80 rows without `updated` in data/incidents.json={sum(1 for r in rows if not r.get('updated'))} "
      f"of {len(rows)}")

# B15
if "--no-build" not in sys.argv:
    c = make_clone("r80_gen")
    head = head_json(c, "data/incidents.json")
    victim = next(r["id"] for r in head["incidents"] if r.get("source_status") == "retained")
    p = c / "data/id_deprecations.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc["deprecations"].append({"from": victim, "into": None, "reason": "out-of-scope", "date": "2026-11-30"})
    p.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    rc, out = run(c, "merge_and_dedupe.py")
    after = load(c, "data/incidents.json")
    gone = {r["id"] for r in head["incidents"]} - {r["id"] for r in after["incidents"]}
    import subprocess
    today = subprocess.run([sys.executable, "-c", "import datetime;print(datetime.datetime.now(datetime.timezone.utc).date())"],
                           capture_output=True, text=True).stdout.strip()
    bumped = sum(1 for r in after["incidents"] if r.get("updated") == today)
    print(f"CLAIM R80/B15 removal-only build: rc={rc} rows {len(head['incidents'])} -> {len(after['incidents'])} "
          f"(removed {sorted(gone)}); rows with updated=today={bumped}; generated {head['generated']} -> "
          f"{after['generated']} (build date {today})")
