"""R28: partial NVD/GHSA/OSV results are cached as complete; the committed
cve_nvd_expanded.json has no row floor.

Route: call the REAL fetch_nvd_keyword / fetch_ghsa / fetch_osv / main of
scripts/ingest_cve_nvd_expanded.py with the transport stubbed (http_get,
subprocess.run, http_post_json), caches and OUT_FILE redirected to a temp dir.

  R28a NVD: page 1 of 3 returns 2000 items, page 2 fails after retries
       (RuntimeError, what http_get raises). Defect: a cache file exists holding
       fewer items than totalResults, and a second call is served from it
       without touching the transport.
  R28b GHSA: page 1 ok (hasNextPage), page 2 `gh` exits 1. Same test.
  R28c OSV: 1 of the targets fails. Same test.
  R28d main(): committed file holds 500 rows; this run yields 3 rows.
       Defect: file overwritten with 3 rows and the process exits 0.

argv[1] == "control": transport always succeeds / run yields 500 rows; every
sub-check must report no-defect.
"""
from __future__ import annotations

import contextlib
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v6harness as H  # noqa: E402

MODE = sys.argv[1] if len(sys.argv) > 1 else "defect"
m = H.load("ingest_cve_nvd_expanded", name="v6_nvd_28")
T = H.tmpdir("nvd28")
m.CACHE_NVD, m.CACHE_GHSA, m.CACHE_OSV = T / "nvd", T / "ghsa", T / "osv"
for d in (m.CACHE_NVD, m.CACHE_GHSA, m.CACHE_OSV):
    d.mkdir()
m.OUT_FILE = T / "cve_nvd_expanded.json"
m.time.sleep = lambda s: None
quiet = contextlib.redirect_stdout(io.StringIO())


class Boom(Exception):
    pass


def forbid(*a, **k):
    raise Boom("transport touched on second call")


def r28a():
    calls = {"n": 0}

    def http_get(url, headers=None, min_interval=None, **k):
        calls["n"] += 1
        if calls["n"] == 2 and MODE == "defect":
            raise RuntimeError("GET failed after 4 attempts: HTTP Error 503")
        return {"totalResults": 6000, "vulnerabilities": [{"cve": {"id": f"CVE-2024-{calls['n']}{i:04d}"}}
                                                           for i in range(2000)]}
    m.http_get = http_get
    with quiet:
        first = m.fetch_nvd_keyword("prompt injection")
    cache = m.CACHE_NVD / f"{m.slugify('prompt injection')}.json"
    m.http_get = forbid
    with contextlib.redirect_stdout(io.StringIO()):
        second = m.fetch_nvd_keyword("prompt injection")  # served from cache, no transport
    defect = cache.exists() and len(second) < 6000
    H.claim("R28a", f"nvd totalResults=6000 first={len(first)} cached={len(second)} "
                    f"-> {'DEFECT partial cached as complete' if defect else 'no-defect'}")
    return defect


def r28b():
    calls = {"n": 0}

    class R:
        def __init__(self, n, ok):
            self.returncode = 0 if ok else 1
            self.stderr = "" if ok else "HTTP 502 Bad Gateway"
            self.stdout = json.dumps({"data": {"securityAdvisories": {
                "nodes": [{"publishedAt": "2026-01-01T00:00:00Z", "ghsaId": f"GHSA-{n}"}],
                "pageInfo": {"hasNextPage": n < 3, "endCursor": f"c{n}"}}}}) if ok else ""

    def run(cmd, **k):
        calls["n"] += 1
        return R(calls["n"], not (MODE == "defect" and calls["n"] == 2))
    orig = m.subprocess.run
    m.subprocess.run = run
    with quiet:
        m.fetch_ghsa(classification="GENERAL")
    m.subprocess.run = forbid
    with contextlib.redirect_stdout(io.StringIO()):
        second = m.fetch_ghsa(classification="GENERAL")
    m.subprocess.run = orig
    defect = len(second) < 3
    H.claim("R28b", f"ghsa pages_available=3 cached={len(second)} "
                    f"-> {'DEFECT partial cached as complete' if defect else 'no-defect'}")
    return defect


def r28c():
    targets = list(m.OSV_TARGETS)
    bad = targets[1]

    def post(url, payload, **k):
        pkg = payload["package"]
        if MODE == "defect" and (pkg["name"], pkg["ecosystem"]) == bad:
            raise RuntimeError("POST failed: 503")
        return {"vulns": [{"id": f"OSV-{pkg['ecosystem']}-{pkg['name']}"}]}
    m.http_post_json = post
    with quiet:
        m.fetch_osv()
    m.http_post_json = forbid
    with contextlib.redirect_stdout(io.StringIO()):
        second = m.fetch_osv()
    defect = len(second) < len(targets)
    H.claim("R28c", f"osv targets={len(targets)} cached={len(second)} "
                    f"-> {'DEFECT partial cached as complete' if defect else 'no-defect'}")
    return defect


def r28d():
    def rec(i):
        return {"source_id": f"CVE-2025-{i:05d}", "year": 2025, "date": "2025-01", "references": [], "tags": []}
    committed = [rec(i) for i in range(500)]
    m.OUT_FILE.write_text(json.dumps(committed), encoding="utf-8")
    n_fresh = 3 if MODE == "defect" else 500
    m.NVD_KEYWORDS = ["k"]
    m.fetch_nvd_keyword = lambda kw: [{"cve": {"id": f"CVE-2025-{i:05d}"}} for i in range(n_fresh)]
    m.nvd_to_record = lambda v: rec(int(v["cve"]["id"].split("-")[-1]))
    m.fetch_ghsa = lambda **k: []
    m.fetch_osv = lambda: []
    rc = 0
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            r = m.main()
        rc = 0 if r is None else r
    except SystemExit as e:
        rc = e.code or 0
    after = len(json.loads(m.OUT_FILE.read_text(encoding="utf-8")))
    defect = after < 0.95 * len(committed) and rc == 0
    H.claim("R28d", f"committed=500 fresh={n_fresh} written={after} rc={rc} "
                    f"-> {'DEFECT no row floor, exit 0' if defect else 'no-defect'}")
    return defect


if __name__ == "__main__":
    res = [r28a(), r28b(), r28c(), r28d()]
    H.claim("R28", f"mode={MODE} defects={sum(res)}/4")
