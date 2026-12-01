"""R16: ingest "success" checks that cannot fail.

Route: run the REAL main() of ingest_oecd_aim.py and ingest_cve_rejections.py
in-process with every fetch replaced by an offline stub, all outputs redirected
into a temp dir. No auditor script is reused.

  R16a OECD: sitemap lists 20 incident pages, every page fetch fails.
       Defect if the process would exit 0 (what the workflow maps to
       outcome=success -> check_source_health sets last_success).
  R16b CVE sweep: NVD feeder raises, 1200 rotation checks succeed.
       Defect if rc == 0 (feeder dead, step green).
  R16c CVE sweep: a prior REJECTED record, cvelist now answers 404.
       Defect if the merge's own loader (_load_cve_rejections) no longer sees
       it as REJECTED after the run and rc == 0.

Modes (argv[1]): "defect" (default) runs the failure inputs; "control" runs the
correctly handled inputs (all pages parse / feeder ok + 20% rotation failures /
cvelist still says REJECTED), where each sub-check must report no-defect,
proving the detector is not constant.
"""
from __future__ import annotations

import io
import json
import os
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v6harness as H  # noqa: E402

MODE = sys.argv[1] if len(sys.argv) > 1 else "defect"


def run_main(fn, argv):
    old = sys.argv
    sys.argv = argv
    buf_o, buf_e = io.StringIO(), io.StringIO()
    try:
        with redirect_stdout(buf_o), redirect_stderr(buf_e):
            rc = fn()
    except SystemExit as e:  # pragma: no cover
        rc = e.code
    finally:
        sys.argv = old
    return (0 if rc is None else rc), buf_o.getvalue(), buf_e.getvalue()


def good_page(i: int) -> str:
    body = {"id": f"2026-01-{i:02d}-abcd", "title": f"Prompt injection jailbreak of LLM chatbot {i}",
            "summary": "A prompt injection attack against a large language model chatbot leaked data.",
            "date": "2026-01-01"}
    return f'<html><script id="ng-state" type="application/json">{json.dumps({"k": {"b": body}})}</script></html>'


# ---------------- R16a OECD ----------------
def r16a():
    m = H.load("ingest_oecd_aim")
    t = H.tmpdir("oecd")
    m.INGEST = t
    m.CACHE = t / "cache"
    m.PROBE_STATE_PATH = t / "probe.json"
    os.environ["OECD_AIM_PROBE_SAMPLE_SIZE"] = "0"
    os.environ["OECD_AIM_LIMIT"] = "0"
    existing = [{"source_id": "OECD-AIM-2025-01-01-0001", "title": "kept row"}]
    (t / "oecd_aim_full_incidents.json").write_text(json.dumps(existing), encoding="utf-8")
    urls = [f"https://oecd.ai/en/incidents/2026-01-{i:02d}-abcd" for i in range(1, 21)]
    m.load_sitemap = lambda: list(urls)
    if MODE == "defect":
        m.fetch_page = lambda u: None  # every page fetch failed (RuntimeError path)
    else:
        m.fetch_page = lambda u: good_page(int(u.split("-")[-2]))
    rc, out, _ = run_main(m.main, ["ingest_oecd_aim.py"])
    ok = next((ln for ln in out.splitlines() if ln.startswith("[aim] parsed:")), "")
    n_ok = int(ok.split("parsed: ")[1].split(" ok")[0]) if ok else -1
    written = (t / "oecd_aim_full_incidents.json").exists()
    defect = rc == 0 and n_ok == 0
    H.claim("R16a", f"oecd pages=20 ok={n_ok} rc={rc} file_written={written} "
                    f"-> {'DEFECT exit0-with-zero-ok (outcome=success)' if defect else 'no-defect'}")
    return defect


# ---------------- R16b/R16c CVE sweep ----------------
def cve_setup(tag):
    m = H.load("ingest_cve_rejections", name=f"v6_cve_{tag}")
    t = H.tmpdir(f"cve-{tag}")
    m.OUT_FILE = t / "cve_rejections.json"
    m.LOG_DIR = t / "log"
    return m, t


def published(cid):
    return {"cveMetadata": {"cveId": cid, "state": "PUBLISHED"}, "containers": {"cna": {}}}


def r16b():
    m, t = cve_setup("b")
    ids = [f"CVE-2024-{10000 + i}" for i in range(1200)]
    m.corpus_cve_ids = lambda: list(ids)
    calls = {"n": 0}

    if MODE == "defect":
        def feeder(days, corpus):
            raise H.HTTPErr(503, "NVD down")

        def cvelist(cid):
            return m.parse_cve_record(published(cid))
    else:
        def feeder(days, corpus):
            return set()

        def cvelist(cid):  # 20% of rotation fails -> must turn the step red
            calls["n"] += 1
            if calls["n"] % 5 == 0:
                raise H.HTTPErr(503)
            return m.parse_cve_record(published(cid))
    m.nvd_recently_rejected = feeder
    m.check_cvelist = cvelist
    rc, out, err = run_main(m.main, ["x", "--nvd-modified-days", "10", "--max-requests", "1200"])
    log = json.loads(next((t / "log").glob("*.json")).read_text(encoding="utf-8"))
    nf, att = len(log.get("failures") or {}), log.get("attempted")
    feeder_failed = "nvd-feeder" in (log.get("failures") or {})
    defect = feeder_failed and rc == 0
    H.claim("R16b", f"feeder_failed={feeder_failed} failures={nf}/{att} rc={rc} "
                    f"-> {'DEFECT feeder dead, step green' if defect else 'no-defect'}")
    return defect


def r16c():
    m, t = cve_setup("c")
    cid = "CVE-2023-29374"
    prior = {"fetched": "2026-11-01", "count": 1,
             "states": {cid: {"state": "REJECTED", "v": 2, "checked": "2026-10-01",
                              "date_rejected": "2024-01-01T00:00:00"}}}
    m.OUT_FILE.write_text(json.dumps(prior), encoding="utf-8")
    m.corpus_cve_ids = lambda: [cid]

    def fake_fetch(url, **kw):
        if "raw.githubusercontent.com" not in url:
            raise H.HTTPErr(503, "nvd cross-check not needed")
        if MODE == "defect":
            raise H.HTTPErr(404, "Not Found")  # path-scheme change / flaky 404
        doc = {"cveMetadata": {"cveId": cid, "state": "REJECTED", "dateRejected": "2024-01-01T00:00:00"}}
        return json.dumps(doc).encode(), {}
    m.fetch_once = fake_fetch  # check_cvelist itself runs unmodified
    rc, out, err = run_main(m.main, ["x"])
    after = json.loads(m.OUT_FILE.read_text(encoding="utf-8"))["states"][cid]["state"]
    mg = H.load("merge_and_dedupe", name="v6_merge_c")
    mg.CVE_REJECTIONS_PATH = m.OUT_FILE
    still_retracted = cid in mg._load_cve_rejections()
    defect = (not still_retracted) and rc == 0
    H.claim("R16c", f"prior=REJECTED after={after} merge_sees_rejected={still_retracted} rc={rc} "
                    f"-> {'DEFECT silent un-retraction' if defect else 'no-defect'}")
    return defect


if __name__ == "__main__":
    res = [r16a(), r16b(), r16c()]
    H.claim("R16", f"mode={MODE} defects={sum(res)}/3")
