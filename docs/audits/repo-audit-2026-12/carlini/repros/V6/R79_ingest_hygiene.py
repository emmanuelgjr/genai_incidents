"""R79: ingest hygiene (09 I9-10..I9-13), one sub-claim per line.

  R79a NVD sort ties: count rows sharing (year, date) in the committed
       cve_nvd_expanded.json; then run the REAL main() twice with the same two
       tied records fed in opposite API order. Defect if output order differs.
       Fire-proof: two records with different dates -> order identical both runs.
  R79b CRLF: run the REAL ingest_cisa_kev.main() (fetch stubbed) on this OS and
       look for b"\\r\\n" in the bytes written. Fire-proof: the REAL
       ingest_cve_rejections.write() (newline="\\n") on the same OS -> no CRLF.
  R79c AIAAIC ratchet: REAL check_yield() applied run after run, each run 9% below
       the last committed count. Defect if a cumulative >25% loss is accepted.
       Fire-proof: a single 11% drop raises YieldCollapseError.
  R79d KEV: committed 1,400 CVEs; feed now has 1 CVE and no catalogVersion.
       Defect if the file is overwritten (1 row, catalogVersion "").
       Fire-proof: 0 CVEs -> SystemExit and file untouched.
  R79e errors="replace": REAL ingest_aiid_snapshot.parse_csv_bytes on invalid
       UTF-8. Defect if it returns U+FFFD instead of raising. Fire-proof: valid
       UTF-8 -> no U+FFFD.
  R79f redirect-host robots: needs ingest/common.py -> UNVERIFIABLE (not run).
  R79g tar member size: REAL extract_members on a bz2 tar whose incidents.csv is
       32 MiB. Defect if it is returned whole and the function never consults
       member.size. Fire-proof: the AST check finds `.size` when present (probe).
"""
from __future__ import annotations

import ast
import collections
import contextlib
import io
import json
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v6harness as H  # noqa: E402

ROOT = H.ROOT
q = contextlib.redirect_stdout(io.StringIO())


def r79a():
    rows = json.loads((ROOT / "ingest/cve_nvd_expanded.json").read_text(encoding="utf-8"))
    c = collections.Counter((r.get("year") or 0, r.get("date") or "") for r in rows)
    top = c.most_common(1)[0]
    tied_rows = sum(n for n in c.values() if n > 1)

    def run(order, dates):
        m = H.load("ingest_cve_nvd_expanded", name="v6_nvd_79")
        t = H.tmpdir("nvd79")
        m.OUT_FILE = t / "o.json"
        m.NVD_KEYWORDS = ["k"]
        ids = ["CVE-2022-0001", "CVE-2022-0002"]
        m.fetch_nvd_keyword = lambda kw: [{"cve": {"id": ids[i]}} for i in order]
        m.nvd_to_record = lambda v: {"source_id": v["cve"]["id"], "year": 2022,
                                     "date": dates[v["cve"]["id"]], "references": [], "tags": []}
        m.fetch_ghsa = lambda **k: []
        m.fetch_osv = lambda: []
        with contextlib.redirect_stdout(io.StringIO()):
            m.main()
        return [r["source_id"] for r in json.loads(m.OUT_FILE.read_text(encoding="utf-8"))]
    tie = {"CVE-2022-0001": "2022-05", "CVE-2022-0002": "2022-05"}
    a, b = run([0, 1], tie), run([1, 0], tie)
    dist = {"CVE-2022-0001": "2022-05", "CVE-2022-0002": "2022-06"}
    fa, fb = run([0, 1], dist), run([1, 0], dist)
    H.claim("R79a", f"committed largest (year,date) tie={top[0]}x{top[1]}; rows in any tie={tied_rows}/{len(rows)}; "
                    f"same input, API order flipped -> output {'DIFFERS' if a != b else 'same'} ({a} vs {b}); "
                    f"fire-proof distinct dates -> {'same' if fa == fb else 'DIFFERS'}")


def r79b():
    k = H.load("ingest_cisa_kev", name="v6_kev_b")
    t = H.tmpdir("kevb")
    k.INGEST, k.OUT_FILE = t, t / "cisa_kev.json"
    k.fetch_once = lambda url, **kw: (json.dumps({"catalogVersion": "x", "vulnerabilities": [
        {"cveID": "CVE-2024-1", "dateAdded": "2024-01-01"}]}).encode(), {})
    with q:
        k.main()
    kev_crlf = b"\r\n" in k.OUT_FILE.read_bytes()
    r = H.load("ingest_cve_rejections", name="v6_rej_b")
    r.OUT_FILE = t / "rej.json"
    r.write({"CVE-1": {"state": "PUBLISHED"}}, "2026-01-01")
    rej_crlf = b"\r\n" in r.OUT_FILE.read_bytes()
    H.claim("R79b", f"platform={sys.platform} kev write_text has CRLF={kev_crlf}; "
                    f"fire-proof cve_rejections (newline='\\n') has CRLF={rej_crlf}")


def r79c():
    a = H.load("ingest_aiaaic_sheet", name="v6_aiaaic_c")
    committed, accepted = 1000, []
    try:
        for _ in range(4):
            new = int(committed * 0.91)
            a.check_yield(new, committed)
            accepted.append(new)
            committed = new
    except a.YieldCollapseError:
        pass
    try:
        a.check_yield(890, 1000)
        single = "accepted"
    except a.YieldCollapseError:
        single = "refused"
    H.claim("R79c", f"AIAAIC 9%/run drops accepted: 1000 -> {accepted} (cumulative "
                    f"{100 - (accepted[-1] / 10 if accepted else 100):.0f}% loss, no baseline); "
                    f"fire-proof single 11% drop {single}")


def r79d():
    k = H.load("ingest_cisa_kev", name="v6_kev_d")
    t = H.tmpdir("kevd")
    k.INGEST, k.OUT_FILE = t, t / "cisa_kev.json"
    committed = {"catalogVersion": "2026.11.29", "count": 1400,
                 "vulnerabilities": {f"CVE-2020-{i:05d}": {} for i in range(1400)}}
    k.OUT_FILE.write_text(json.dumps(committed), encoding="utf-8")
    k.fetch_once = lambda url, **kw: (json.dumps({"vulnerabilities": [
        {"cveID": "CVE-2024-1", "dateAdded": "2024-01-01"}]}).encode(), {})
    with q:
        k.main()
    after = json.loads(k.OUT_FILE.read_text(encoding="utf-8"))
    k.OUT_FILE.write_text(json.dumps(committed), encoding="utf-8")
    k.fetch_once = lambda url, **kw: (json.dumps({"catalogVersion": "z", "vulnerabilities": []}).encode(), {})
    try:
        with q:
            k.main()
        zero = "written"
    except SystemExit:
        zero = "refused"
    untouched = json.loads(k.OUT_FILE.read_text(encoding="utf-8"))["count"] == 1400
    H.claim("R79d", f"KEV committed=1400 -> written count={after['count']} catalogVersion={after['catalogVersion']!r}; "
                    f"fire-proof 0-row feed {zero}, file untouched={untouched}")


def r79e():
    s = H.load("ingest_aiid_snapshot", name="v6_aiid_e")
    bad = s.parse_csv_bytes(b"incident_id,title\n1,Chat\xffbot \xfe leak\n")
    good = s.parse_csv_bytes("incident_id,title\n1,Chatbot leak\n".encode())
    H.claim("R79e", f"invalid UTF-8 -> title={ascii(bad[0]['title'])} (U+FFFD present={chr(0xFFFD) in bad[0]['title']}, "
                    f"no exception); fire-proof valid -> U+FFFD present={chr(0xFFFD) in good[0]['title']}")


def r79g():
    s = H.load("ingest_aiid_snapshot", name="v6_aiid_g")
    size = 32 * 1024 * 1024
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:bz2") as tf:
        for name, data in (("mongodump_full_snapshot/incidents.csv", b"a" * size),
                           ("mongodump_full_snapshot/duplicates.csv", b"x\n"),
                           ("mongodump_full_snapshot/classifications_MIT.csv", b"x\n")):
            ti = tarfile.TarInfo(name)
            ti.size = len(data)
            tf.addfile(ti, io.BytesIO(data))
    out = s.extract_members(buf.getvalue())
    src = (ROOT / "scripts/ingest_aiid_snapshot.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef) and n.name == "extract_members")

    def uses_size(node):
        return any(isinstance(x, ast.Attribute) and x.attr == "size" for x in ast.walk(node))
    probe = ast.parse("def f(m):\n    if m.size > 10: raise ValueError\n")
    H.claim("R79g", f"compressed tar {len(buf.getvalue())} B -> incidents.csv returned {len(out['mongodump_full_snapshot/incidents.csv'])} B "
                    f"whole; extract_members consults member.size={uses_size(fn)}; fire-proof probe detected={uses_size(probe)}")


if __name__ == "__main__":
    r79a()
    r79b()
    r79c()
    r79d()
    r79e()
    H.claim("R79f", "redirect-host robots/limiter behaviour lives in ingest/common.py -> UNVERIFIABLE (not opened)")
    r79g()
