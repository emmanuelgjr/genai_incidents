"""N1 (new): an unreadable committed ingest file silently disables the
accretion / yield guards, and the writers that would produce such a file
write in place (no temp file + rename).

  N1a OECD: committed oecd_aim_full_incidents.json is a truncated copy of a
      1000-row file (what a killed in-place write leaves). A run that parses 20
      good pages. Defect: written file has 20 rows (the 1000 prior rows are gone,
      breaking "the OECD corpus only ever grows") and the process exits 0.
      Control: the same 1000 rows, intact -> 1020 written.
  N1b AIAAIC: committed aiaaic_sheet_incidents.json truncated (1000 rows before
      the cut); the sheet now yields 5 rows. Defect: 5 rows written, rc 0 (the
      0.9 yield floor compared against committed=0). Control: intact committed
      file -> YieldCollapseError, rc 1, file untouched.
      (Header/row parsing helpers are stubbed; run()'s committed-file read,
      check_yield() and the write are the real code.)
  N1c In-place writes: AST count of ingest_*.py writes to their output path via
      Path.write_text with no os.replace/rename anywhere in the file.
"""
from __future__ import annotations

import ast
import contextlib
import io
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v6harness as H  # noqa: E402

ROOT = H.ROOT
MODE = sys.argv[1] if len(sys.argv) > 1 else "defect"


def truncated(rows):
    full = json.dumps(rows, indent=2)
    return full if MODE == "control" else full[: len(full) // 2]


def n1a():
    m = H.load("ingest_oecd_aim", name="v6_n1_oecd")
    t = H.tmpdir("n1oecd")
    m.INGEST, m.CACHE, m.PROBE_STATE_PATH = t, t / "c", t / "p.json"
    os.environ["OECD_AIM_PROBE_SAMPLE_SIZE"] = "0"
    os.environ["OECD_AIM_LIMIT"] = "0"
    prior = [{"source_id": f"OECD-AIM-2024-01-01-{i:04x}", "title": f"row {i}"} for i in range(1000)]
    (t / "oecd_aim_full_incidents.json").write_text(truncated(prior), encoding="utf-8")
    urls = [f"https://oecd.ai/en/incidents/2026-01-{i:02d}-abcd" for i in range(1, 21)]
    m.load_sitemap = lambda: list(urls)

    def page(u):
        i = int(u.split("-")[-2])
        body = {"id": f"2026-01-{i:02d}-abcd", "title": f"Prompt injection jailbreak of LLM chatbot {i}",
                "summary": "A prompt injection attack against a large language model chatbot.", "date": "2026-01-01"}
        return f'<script id="ng-state">{json.dumps({"k": {"b": body}})}</script>'
    m.fetch_page = page
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        rc = m.main() or 0
    n = len(json.loads((t / "oecd_aim_full_incidents.json").read_text(encoding="utf-8")))
    defect = n < 1000 and rc == 0
    H.claim("N1a", f"mode={MODE} OECD prior=1000 (committed file {'truncated' if MODE != 'control' else 'intact'}) "
                   f"+ 20 fresh -> written={n} rc={rc} -> {'DEFECT prior rows silently dropped' if defect else 'no-defect'}")
    return defect


def n1b():
    a = H.load("ingest_aiaaic_sheet", name="v6_n1_aiaaic")
    t = H.tmpdir("n1aiaaic")
    a.OUT_PATH = t / "aiaaic_sheet_incidents.json"
    prior = [{"source_id": f"AIAAIC{i:04d}"} for i in range(1000)]
    a.OUT_PATH.write_text(truncated(prior), encoding="utf-8")
    before = a.OUT_PATH.read_bytes()
    body = "AIAAIC ID,Headline\n,\n" + "".join(f"AIAAIC9{i:03d},h{i}\n" for i in range(5))
    a.download_csv = lambda: (body, True)
    a.build_column_map = lambda hdr: {"id": 0, "headline": 1}
    a.check_headline_system_sanity = lambda rows, col: None
    a.normalize_row = lambda row, col: {"source_id": row[0]} if row and row[0] else None
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        rc = a.main()
    after = a.OUT_PATH.read_bytes()
    try:
        n = len(json.loads(after))
    except ValueError:
        n = "unparseable(untouched)" if after == before else "unparseable"
    defect = rc == 0 and isinstance(n, int) and n < 900
    H.claim("N1b", f"mode={MODE} AIAAIC committed 1000 rows ({'truncated' if MODE != 'control' else 'intact'}) "
                   f"-> sheet yields 5 -> rc={rc} written={n} -> {'DEFECT yield floor bypassed' if defect else 'no-defect'}")
    return defect


def n1c():
    inplace = []
    for f in sorted((ROOT / "scripts").glob("ingest_*.py")):
        src = f.read_text(encoding="utf-8")
        tree = ast.parse(src)
        writes = [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Call)
                  and isinstance(n.func, ast.Attribute) and n.func.attr in ("write_text", "write_bytes")]
        atomic = "os.replace(" in src or ".replace(" in src and "tmp" in src.lower() or ".rename(" in src
        if writes and not atomic:
            inplace.append(f"{f.name}({len(writes)})")
    H.claim("N1c", f"ingest_*.py writing outputs in place with no temp+rename anywhere in the file: "
                   f"{len(inplace)} {inplace}")


if __name__ == "__main__":
    r = [n1a(), n1b()]
    if MODE == "defect":
        n1c()
    H.claim("N1", f"mode={MODE} defects={sum(r)}/2")
