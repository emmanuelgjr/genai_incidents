"""H4 L2: fields written AFTER the `updated` restamp (merge_and_dedupe.py step 5
`_apply_history` -> step 6g) change without moving `updated`/`last_seen`.

Real builds (parse_existing + merge_and_dedupe) in h4-* scratch clones.
Each scenario mutates one INPUT of one post-restamp field, plus a same-clone
CONTROL that mutates an input of a content field (which must restamp).

Outputs: L2.out (this directory). No network, no exec/eval, python -B.
"""
from __future__ import annotations

import copy
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _h4lib as L  # noqa: E402

OUT: list[str] = []


def p(s: str) -> None:
    OUT.append(s)
    print(s, flush=True)


def summarize(tag: str, c: Path, ids: list[str] | None, watch: list[str]) -> dict:
    """For rows in `ids` (or every changed row when None): per-row changed
    fields and whether `updated` moved."""
    b, a = L.per_row(c)
    rows = ids if ids is not None else sorted(i for i in b if i in a and L.changed_fields(b[i], a[i]))
    fc: Counter = Counter()
    moved = still = 0
    detail = []
    for i in rows:
        if i not in a or i not in b:
            detail.append(f"{i}: missing before={i in b} after={i in a}")
            continue
        ch = L.changed_fields(b[i], a[i])
        fc.update(ch)
        content_ch = [k for k in ch if k in watch]
        if content_ch:
            if "updated" in ch:
                moved += 1
            else:
                still += 1
        detail.append(f"{i}: changed={ch} updated {b[i].get('updated')} -> {a[i].get('updated')}")
    allch = sorted(i for i in b if i in a and L.changed_fields(b[i], a[i]))
    p(f"  [{tag}] rows_examined={len(rows)} rows_changed_in_build={len(allch)} "
      f"only_before={len(set(b)-set(a))} only_after={len(set(a)-set(b))}")
    p(f"  [{tag}] field counter over examined rows: {dict(sorted(fc.items()))}")
    p(f"  [{tag}] rows where a watched field moved: updated moved on {moved}, did NOT move on {still}")
    for d in detail[:6]:
        p(f"    {d}")
    return {"moved": moved, "still": still, "fc": fc, "rows": rows, "allch": allch}


def head_rows():
    base = L.REPO
    d = json.loads((base / "data/incidents.json").read_text(encoding="utf-8"))["incidents"]
    return {r["id"]: r for r in d}


_ROWCOUNT: Counter = Counter()


def ingest_text_counts(key: str) -> int:
    """Number of raw rows, across every ingest/*.json (except the CVE-state and
    KEV snapshots), that carry `key` as any identifier or anywhere in their text."""
    if not _ROWCOUNT:
        for f in sorted((L.REPO / "ingest").glob("*.json")):
            if f.name in ("cve_rejections.json", "cisa_kev.json"):
                continue
            d = json.loads(f.read_text(encoding="utf-8"))
            rows = d if isinstance(d, list) else next(
                (d[k] for k in ("incidents", "records", "entries") if isinstance(d, dict) and isinstance(d.get(k), list)), [])
            for r in rows:
                s = json.dumps(r, ensure_ascii=False)
                for tok in set(re.findall(r"(?:CVE-\d{4}-\d+|GHSA(?:-[0-9a-z]{4}){3})", s)):
                    _ROWCOUNT[tok] += 1
        _ROWCOUNT["__built__"] = 1
    return _ROWCOUNT.get(key, 0)


def main() -> None:
    rows = head_rows()
    capmap = json.loads((L.REPO / "mappings/cwe_capec.json").read_text(encoding="utf-8"))["cwe_to_capec"]

    # ---- deterministic target selection --------------------------------
    cwe_rows = Counter(c for r in rows.values() for c in (r.get("cwe_ids") or []))
    cands = sorted((cwe_rows[k], k) for k, v in capmap.items() if len(v) >= 2 and 5 <= cwe_rows.get(k, 0) <= 60)
    capec_cwe = cands[0][1]
    exp = json.loads((L.REPO / "ingest/cve_nvd_expanded.json").read_text(encoding="utf-8"))
    exp_by_sid = {r.get("source_id"): i for i, r in enumerate(exp)}
    picks = []
    for iid in sorted(rows):
        r = rows[iid]
        cv = r.get("cve_ids") or []
        if (len(cv) == 1 and r.get("source_ids") == cv and r.get("quality_tier") == "auto"
                and r.get("confidence") == "medium" and not r.get("status")
                and r.get("source_status") == "active" and "oecd-aim" not in (r.get("tags") or [])
                and capec_cwe not in (r.get("cwe_ids") or []) and cv[0] in exp_by_sid
                and ingest_text_counts(cv[0]) == 1):
            picks.append(iid)
        if len(picks) == 4:
            break
    A, B, C, D = picks
    p(f"targets: capec CWE={capec_cwe} (on {cwe_rows[capec_cwe]} rows, map {capmap[capec_cwe]}); "
      f"dup={A} dup-control={B} drop={C} drop+reject={D}")

    # ---- S0 control: unmutated rebuild ----------------------------------
    c0 = L.clone("l2-s0")
    rc, _ = L.run_merge(c0)
    s0 = summarize("S0 no-mutation", c0, None, ["updated"])
    p(f"CLAIM H4-L2-S0 control_rebuild rc={rc} rows_changed={len(s0['allch'])}")

    # ---- S1 capec_ids (mapping input) + cwe->vector control ---------------
    c1 = L.clone("l2-s1")
    cm = L.load(c1, "mappings/cwe_capec.json")
    dropped = cm["cwe_to_capec"][capec_cwe].pop()
    L.save(c1, "mappings/cwe_capec.json", cm)
    cv = L.load(c1, "mappings/cwe_attack_vector.json")
    cv["cwe_to_vector"]["CWE-1333"] = "rce"  # control: content field via a mapping
    L.save(c1, "mappings/cwe_attack_vector.json", cv)
    rc, _ = L.run_merge(c1)
    b, a = L.per_row(c1)
    cap_rows = sorted(i for i in b if i in a and b[i].get("capec_ids") != a[i].get("capec_ids"))
    vec_rows = sorted(i for i in b if i in a and b[i].get("attack_vector") != a[i].get("attack_vector"))
    s1 = summarize("S1 capec", c1, cap_rows, ["capec_ids"])
    s1c = summarize("S1 control attack_vector", c1, vec_rows, ["attack_vector"])
    p(f"CLAIM H4-L2-capec rc={rc} dropped={dropped} from {capec_cwe}: capec_ids changed on {len(cap_rows)} rows, "
      f"updated moved on {s1['moved']}, not on {s1['still']}; last_seen moved on "
      f"{sum(1 for i in cap_rows if b[i].get('last_seen') != a[i].get('last_seen'))}")
    p(f"CLAIM H4-L2-capec-control attack_vector changed on {len(vec_rows)} rows, updated moved on "
      f"{s1c['moved']}, not on {s1c['still']}")
    gen_b = L.head(c1, "data/incidents.json").get("generated")
    gen_a = L.load(c1, "data/incidents.json").get("generated")
    p(f"  [S1] generated {gen_b} -> {gen_a} (control also changed rows, so generated may move here)")

    # ---- S1b capec-only clone: does `generated` move? ---------------------
    c1b = L.clone("l2-s1b")
    cm = L.load(c1b, "mappings/cwe_capec.json")
    cm["cwe_to_capec"][capec_cwe].pop()
    L.save(c1b, "mappings/cwe_capec.json", cm)
    rc, _ = L.run_merge(c1b)
    b, a = L.per_row(c1b)
    allch = sorted(i for i in b if i in a and L.changed_fields(b[i], a[i]))
    fields = Counter(k for i in allch for k in L.changed_fields(b[i], a[i]))
    gb = L.head(c1b, "data/incidents.json").get("generated")
    ga = L.load(c1b, "data/incidents.json").get("generated")
    p(f"CLAIM H4-L2-capec-generated rc={rc} rows_changed={len(allch)} fields={dict(fields)} "
      f"generated {gb} -> {ga}")

    # ---- S2 source_ids/source_count/confidence, source_status, retained status, freshness
    c2 = L.clone("l2-s2")
    e2 = L.load(c2, "ingest/cve_nvd_expanded.json")
    idx = {r.get("source_id"): i for i, r in enumerate(e2)}
    cveA = rows[A]["cve_ids"][0]; cveB = rows[B]["cve_ids"][0]
    cveC = rows[C]["cve_ids"][0]; cveD = rows[D]["cve_ids"][0]
    dupA = copy.deepcopy(e2[idx[cveA]]); dupA["source_id"] = "GHSA-h4h4-0000-000a"; dupA["ghsa_id"] = "GHSA-h4h4-0000-000a"
    dupB = copy.deepcopy(e2[idx[cveB]]); dupB["source_id"] = "GHSA-h4h4-0000-000b"; dupB["ghsa_id"] = "GHSA-h4h4-0000-000b"
    dupB["references"] = list(dupB.get("references") or []) + [
        {"title": "h4 control", "url": "https://example.org/h4-control-ref", "type": "reference"}]
    e2 = [r for r in e2 if r.get("source_id") not in (cveC, cveD)] + [dupA, dupB]
    L.save(c2, "ingest/cve_nvd_expanded.json", e2)
    rj = L.load(c2, "ingest/cve_rejections.json")
    rj["states"][cveD] = {"state": "REJECTED", "v": 2, "checked": "2026-11-29"}
    L.save(c2, "ingest/cve_rejections.json", rj)
    fr = L.load(c2, "data/source_freshness.json")
    fr["sources"]["oecd_aim"]["status"] = "stale"
    L.save(c2, "data/source_freshness.json", fr)
    rc, log = L.run_merge(c2)
    p(f"  [S2] merge rc={rc}; retention line: "
      + " | ".join(l for l in log.splitlines() if "[retention]" in l or "cve-rejections" in l))
    b, a = L.per_row(c2)
    for tag, iid in (("dup", A), ("dup-control(+ref)", B), ("drop->retained", C), ("drop+REJECTED", D)):
        ch = L.changed_fields(b[iid], a[iid]) if iid in a else ["<missing>"]
        p(f"CLAIM H4-L2-{tag} {iid} changed={ch} updated {b[iid].get('updated')} -> {a.get(iid, {}).get('updated')} "
          + "; ".join(f"{k}: {b[iid].get(k)!r}->{a.get(iid, {}).get(k)!r}"
                      for k in ("source_ids", "source_count", "confidence", "source_status", "status", "rejected_cve_ids")
                      if k in ch))
    fr_rows = sorted(i for i in b if i in a and b[i].get("source_freshness") != a[i].get("source_freshness"))
    sf = summarize("S2 source_freshness", c2, fr_rows, ["source_freshness"])
    p(f"CLAIM H4-L2-freshness source_freshness changed on {len(fr_rows)} rows, updated moved on {sf['moved']}, not on {sf['still']}")

    # ---- S3 purl (code-only input) + affected control ----------------------
    c3 = L.clone("l2-s3")
    eco_rows = Counter()
    for r in rows.values():
        for u in r.get("purl") or []:
            eco_rows[u.split("/")[0]] += 1
    p(f"  [S3] purl ecosystems on HEAD rows: {dict(eco_rows)}")
    src = (c3 / "scripts/merge_and_dedupe.py").read_text(encoding="utf-8")
    old = '"swift": "swift", "pub": "pub", "erlang": "hex",'
    assert src.count(old) == 1
    (c3 / "scripts/merge_and_dedupe.py").write_text(src.replace(old, '"swift": "swift", "pub": "pub",'), encoding="utf-8")
    # control: change `affected` (content) on one pip row in the expanded ingest
    e3 = L.load(c3, "ingest/cve_nvd_expanded.json")
    ctrl_sid = None
    for r in e3:
        aff = r.get("affected") or ""
        sid = r.get("source_id")
        if aff.startswith("pip/") and "," not in aff and ingest_text_counts(sid) == 1:
            hit = [i for i, x in rows.items() if x.get("source_ids") == [sid]]
            if hit:
                r["affected"] = aff + "-h4ctl"
                ctrl_sid, ctrl_id = sid, hit[0]
                break
    L.save(c3, "ingest/cve_nvd_expanded.json", e3)
    rc, _ = L.run_merge(c3)
    b, a = L.per_row(c3)
    hex_rows = sorted(i for i in b if i in a and b[i].get("purl") != a[i].get("purl") and i != ctrl_id)
    s3 = summarize("S3 purl", c3, hex_rows, ["purl"])
    p(f"CLAIM H4-L2-purl rc={rc} purl changed on {len(hex_rows)} rows (erlang->hex removed from code map), "
      f"updated moved on {s3['moved']}, not on {s3['still']}")
    ch = L.changed_fields(b[ctrl_id], a[ctrl_id])
    p(f"CLAIM H4-L2-purl-control {ctrl_id} ({ctrl_sid}) affected edited: changed={ch} "
      f"updated {b[ctrl_id].get('updated')} -> {a[ctrl_id].get('updated')}")

    L.write_out("L2.out", OUT)


if __name__ == "__main__":
    main()
