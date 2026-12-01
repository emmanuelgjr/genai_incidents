"""H4 L1: the GHSA path of scripts/ingest_cve_nvd_expanded.py copies GitHub's
deprecated GraphQL `cvss { score vectorString }` field (query :627, copy
:823-825). This repro:

  1. censuses ingest rows with cvss_score == 0 and a C:N/I:N/A:N v3 vector, and
     the shipped rows that carry such a vector;
  2. fetches the upstream records ANONYMOUSLY from raw.githubusercontent.com
     (github/advisory-database GHSA JSON, CVEProject/cvelistV5 CVE JSON) and
     compares the true score/severity to the shipped severity and vector;
  3. computes the CVSS 3.1 base score of the shipped vector (hand-coded from the
     FIRST v3.1 spec) to show what the shipped vector itself asserts.

Fetched bytes are saved under upstream/ in this directory as evidence. Pass
--refetch to ignore them and fetch again (a judge rerun should, to avoid
re-reading the hunter's bytes). At most 40 GETs. No exec/eval, python -B.
"""
from __future__ import annotations

import json
import math
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
UP = HERE / "upstream"
REFETCH = "--refetch" in sys.argv
GETS = 0
OUT: list[str] = []


def p(s: str) -> None:
    OUT.append(s)
    print(s, flush=True)


def get(url: str, cache_name: str):
    global GETS
    f = UP / cache_name
    if f.exists() and not REFETCH:
        b = f.read_bytes()
        return None if b == b"404" else json.loads(b.decode("utf-8"))
    if GETS >= 40:
        raise SystemExit("GET budget exhausted")
    GETS += 1
    req = urllib.request.Request(url, headers={"User-Agent": "audit-script"})
    UP.mkdir(exist_ok=True)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            b = r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            f.write_bytes(b"404")
            return None
        raise
    f.write_bytes(b)
    return json.loads(b.decode("utf-8"))


# --- CVSS 3.1 base score, FIRST spec section 7.1 ---------------------------
W = {"AV": {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.2}, "AC": {"L": 0.77, "H": 0.44},
     "UI": {"N": 0.85, "R": 0.62}, "CIA": {"H": 0.56, "L": 0.22, "N": 0.0}}


def roundup(x: float) -> float:
    i = int(round(x * 100000))
    return i / 100000.0 if i % 10000 == 0 else (math.floor(i / 10000) + 1) / 10.0


def cvss31(vec: str) -> float:
    m = dict(kv.split(":") for kv in vec.split("/")[1:])
    s = m["S"]
    pr = {"N": 0.85, "L": 0.62 if s == "U" else 0.68, "H": 0.27 if s == "U" else 0.5}[m["PR"]]
    iss = 1 - (1 - W["CIA"][m["C"]]) * (1 - W["CIA"][m["I"]]) * (1 - W["CIA"][m["A"]])
    imp = 6.42 * iss if s == "U" else 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15
    ex = 8.22 * W["AV"][m["AV"]] * W["AC"][m["AC"]] * pr * W["UI"][m["UI"]]
    if imp <= 0:
        return 0.0
    return roundup(min(imp + ex, 10)) if s == "U" else roundup(min(1.08 * (imp + ex), 10))


def band(score: float) -> str:
    return ("None" if score == 0 else "Low" if score < 4 else "Medium" if score < 7
            else "High" if score < 9 else "Critical")


def cve_url(cve: str) -> str:
    y, n = cve.split("-")[1], int(cve.split("-")[2])
    return f"https://raw.githubusercontent.com/CVEProject/cvelistV5/main/cves/{y}/{n // 1000}xxx/{cve}.json"


def cve_metrics(rec) -> list[str]:
    out = []
    if not rec:
        return out
    conts = [("cna", rec.get("containers", {}).get("cna", {}))] + [
        ("adp:" + (a.get("providerMetadata", {}).get("shortName") or "?"), a)
        for a in rec.get("containers", {}).get("adp", []) or []]
    for who, c in conts:
        for m in c.get("metrics", []) or []:
            for k in ("cvssV4_0", "cvssV3_1", "cvssV3_0"):
                if k in m:
                    out.append(f"{who}/{k} {m[k].get('baseScore')} {m[k].get('baseSeverity')} {m[k].get('vectorString')}")
    return out


def main() -> None:
    exp = json.loads((REPO / "ingest/cve_nvd_expanded.json").read_text(encoding="utf-8"))
    ghsa_path = [r for r in exp if r.get("ghsa_id")]
    zero = [r for r in exp if r.get("cvss_score") == 0]
    zero_vec = [r for r in zero if r.get("cvss_vector")]
    allN = [r for r in exp if (r.get("cvss_vector") or "").endswith("/C:N/I:N/A:N")]
    p(f"CLAIM H4-L1-census ingest/cve_nvd_expanded.json rows={len(exp)} with_ghsa_id={len(ghsa_path)}; "
      f"cvss_score==0: {len(zero)} (of which ghsa_id set: {sum(1 for r in zero if r.get('ghsa_id'))}); "
      f"score==0 AND a vector: {len(zero_vec)}, all C:N/I:N/A:N: {sum(1 for r in zero_vec if r['cvss_vector'].endswith('C:N/I:N/A:N'))}; "
      f"all-None-impact vectors overall: {len(allN)} ({sum(1 for r in allN if r.get('ghsa_id'))} GHSA path)")
    nz = [r for r in ghsa_path if (r.get("cvss_score") or 0) > 0]
    nz_allN = [r for r in nz if (r.get("cvss_vector") or "").endswith("C:N/I:N/A:N")]
    p(f"  control: GHSA-path rows with score>0: {len(nz)}, of which all-None-impact vector: {len(nz_allN)}")
    inc = json.loads((REPO / "data/incidents.json").read_text(encoding="utf-8"))["incidents"]
    ship_allN = [r for r in inc if (r.get("cvss_vector") or "").endswith("/C:N/I:N/A:N")]
    p(f"CLAIM H4-L1-shipped rows with an all-None-impact vector: {len(ship_allN)}; with a cvss_score: "
      f"{sum(1 for r in ship_allN if r.get('cvss_score') is not None)}; shipped severities "
      f"{sorted({r['severity'] for r in ship_allN})}")

    # population: every GHSA-path placeholder (score 0 + all-None vector) plus the
    # two non-GHSA all-None rows as controls (a genuine 0.0 should stay 0.0).
    pop = [r for r in zero_vec if r.get("ghsa_id") and r["cvss_vector"].endswith("C:N/I:N/A:N")]
    ctrls = [r for r in allN if not r.get("ghsa_id")]
    by_key = {}
    for r in inc:
        for k in (r.get("source_ids") or []) + (r.get("cve_ids") or []):
            by_key.setdefault(k, r)
    wrong = {"under": 0, "over": 0, "right": 0, "unknown": 0}
    rows_out = []
    for r in pop + ctrls:
        key = r.get("cve_id") or r.get("ghsa_id") or r.get("source_id")
        s = by_key.get(key) or by_key.get(r.get("ghsa_id") or "")
        ghsa = None
        if r.get("ghsa_id"):
            gid = r["ghsa_id"]
            y, m = r["date"][:4], r["date"][5:7]
            ghsa = get(f"https://raw.githubusercontent.com/github/advisory-database/main/advisories/"
                       f"github-reviewed/{y}/{m}/{gid}/{gid}.json", f"{gid}.json")
        cve = get(cve_url(r["cve_id"]), f"{r['cve_id']}.json") if r.get("cve_id") else None
        gsev = [f"{x.get('type')} {x.get('score')}" for x in (ghsa or {}).get("severity", []) or []]
        gds = ((ghsa or {}).get("database_specific") or {}).get("severity")
        cm = cve_metrics(cve)
        # true severity: CNA metric first (v4 > v3.1 > v3.0), else any ADP, else GHSA label
        true_sev = None
        for line in cm:
            if line.startswith("cna/"):
                true_sev = line.split()[2].title(); break
        if true_sev is None and cm:
            true_sev = cm[0].split()[2].title()
        if true_sev is None and gds:
            true_sev = {"MODERATE": "Medium"}.get(gds, gds.title())
        ship_sev = s["severity"] if s else None
        ship_vec = s.get("cvss_vector") if s else None
        order = ["None", "Low", "Medium", "High", "Critical"]
        if ship_sev and true_sev in order:
            d = order.index(ship_sev) - order.index(true_sev)
            verdict = "right" if d == 0 else ("under" if d < 0 else "over")
        else:
            verdict = "unknown"
        if r in pop:
            wrong[verdict] += 1
        tag = "POP " if r in pop else "CTRL"
        rows_out.append(r)
        p(f"{tag} {s['id'] if s else '-'} {key} ghsa={r.get('ghsa_id')} ingest(score={r.get('cvss_score')} sev={r.get('severity')} "
          f"vec={r['cvss_vector']}) shipped(sev={ship_sev} score={s.get('cvss_score') if s else None} "
          f"vec={ship_vec} vec_base={cvss31(ship_vec) if ship_vec and ship_vec.startswith('CVSS:3') else None})")
        p(f"      GHSA record: found={ghsa is not None} severity[]={gsev} database_specific.severity={gds}")
        p(f"      cvelistV5: found={cve is not None} metrics={cm}")
        p(f"      -> true={true_sev} shipped={ship_sev} : {verdict}")
    p(f"CLAIM H4-L1-upstream population={len(pop)} GHSA-path placeholder rows: shipped severity "
      f"right={wrong['right']} under={wrong['under']} over={wrong['over']} unknown={wrong['unknown']}; "
      f"GETs this run={GETS}")
    (HERE / "L1.out").write_text("\n".join(OUT) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
