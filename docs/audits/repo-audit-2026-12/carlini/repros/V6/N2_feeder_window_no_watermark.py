"""N2 (new): the NVD "recently rejected" feeder queries a fixed trailing window
(auto-refresh.yml passes --nvd-modified-days 10 on a weekly schedule) with no
watermark of the last successful feeder run. One failed week (which R16b shows
is green) loses that week's rejections from the fast path for good; they wait
for the ~7.6-week rotation.

Route: run the REAL nvd_recently_rejected() twice, with the module clock pinned
(run 1 = day 0, NVD down; run 2 = day 7, NVD up) and fetch_once replaced by an
emulated NVD that honours lastModStartDate/lastModEndDate. A corpus CVE was
rejected (lastModified) on day -4, i.e. inside run 1's window only.
Defect: run 2 does not return it. Also checks the script reads no persisted
feeder watermark (no state path other than the snapshot/log is opened).
Fire-proof: the same emulation with the CVE modified on day 3 -> run 2 finds it.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v6harness as H  # noqa: E402

m = H.load("ingest_cve_rejections", name="v6_n2")
DAY0 = datetime(2026, 11, 1, 4, 0, tzinfo=timezone.utc)
CVE = "CVE-2025-12345"
wf = (H.ROOT / ".github/workflows/auto-refresh.yml").read_text(encoding="utf-8")
days = int(re.search(r"ingest_cve_rejections\.py --nvd-modified-days (\d+)", wf).group(1))
cron = re.findall(r"cron:\s*['\"]([^'\"]+)['\"]", wf)


def emulate(mod_day: float, up: bool):
    modified = DAY0 + timedelta(days=mod_day)

    def fetch(url, **kw):
        if not up:
            raise H.HTTPErr(503, "NVD down")
        q = dict(p.split("=", 1) for p in url.split("?", 1)[1].split("&"))
        s = datetime.strptime(unquote(q["lastModStartDate"]), "%Y-%m-%dT%H:%M:%S.000").replace(tzinfo=timezone.utc)
        e = datetime.strptime(unquote(q["lastModEndDate"]), "%Y-%m-%dT%H:%M:%S.000").replace(tzinfo=timezone.utc)
        vulns = [{"cve": {"id": CVE, "vulnStatus": "Rejected"}}] if s <= modified <= e else []
        return json.dumps({"resultsPerPage": 2000, "totalResults": len(vulns), "vulnerabilities": vulns}).encode(), {}
    return fetch


def at(day: int):
    class D(datetime):
        @classmethod
        def now(cls, tz=None):
            return DAY0 + timedelta(days=day)
    return D


def scenario(mod_day: float):
    m.datetime = at(0)
    m.fetch_once = emulate(mod_day, up=False)
    try:
        r1 = m.nvd_recently_rejected(days, {CVE})
    except OSError:
        r1 = "FAILED"
    m.datetime = at(7)
    m.fetch_once = emulate(mod_day, up=True)
    r2 = m.nvd_recently_rejected(days, {CVE})
    return r1, r2


r1, r2 = scenario(-4)
f1, f2 = scenario(3)
src = (H.ROOT / "scripts/ingest_cve_rejections.py").read_text(encoding="utf-8")
watermark = bool(re.search(r"feeder.*(last_success|watermark|since)", src, re.I))
H.claim("N2", f"workflow --nvd-modified-days={days} cron={cron}; rejection on day -4: run1(day0)={r1} "
              f"run2(day7)={sorted(r2) if r2 else 'NOT FOUND'}; persisted feeder watermark in script={watermark}; "
              f"fire-proof rejection on day 3 -> run2={sorted(f2) if f2 else 'NOT FOUND'}")
