"""H4 L1b: isolate R07's "84 rows with cvss_vector but no cvss_score" by cause.

Two independent routes:
  Route 1 (attribution): for each of the shipped rows, find every raw input row
    (legacy_consolidated from a scratch `parse_existing` run + every
    ingest/*.json) that shares an id with it, and classify by what the copy
    carrying the shipped vector says about the score.
  Route 2 (causal, real builds in h4-* scratch clones): patch ONE mechanism at a
    time in merge_and_dedupe.py and count how many of the shipped rows gain a
    cvss_score:
      P-falsy : normalize_entry keeps a 0.0 score (`is not None` instead of truthiness)
      P-merge : merge_into carries cvss_score together with an absorbed cvss_vector
    Control: the unpatched build (h4-base) reproduces 84 exactly.

Output: L1b.out. No network, no exec/eval, python -B.
"""
from __future__ import annotations

import json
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


def vec_noscore(rows):
    return {r["id"] for r in rows if r.get("cvss_vector") and r.get("cvss_score") is None}


def raw_keys(r: dict) -> set[str]:
    ks = set()
    for k in ("source_id", "cve_id", "ghsa_id", "id"):
        v = r.get(k)
        if isinstance(v, str) and v:
            ks.add(v)
    for k in ("source_ids", "cve_ids", "aliases"):
        for v in r.get(k) or []:
            if isinstance(v, str):
                ks.add(v)
    return ks


def load_rows(path: Path):
    d = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(d, dict):
        for k in ("incidents", "records", "entries", "rows"):
            if isinstance(d.get(k), list):
                return d[k]
        return []
    return d if isinstance(d, list) else []


def main() -> None:
    base = L.SCRATCH / "h4-base"
    if not (base / "data/legacy_consolidated.json").exists():
        base = L.clone("base")
        rc, _ = L.run_merge(base)
        p(f"  rebuilt h4-base rc={rc}")
    inc = L.head(base, "data/incidents.json")["incidents"]
    built = L.load(base, "data/incidents.json")["incidents"]
    target = vec_noscore(inc)
    p(f"CLAIM H4-L1b-control HEAD vector-without-score rows={len(target)}; unpatched scratch rebuild gives "
      f"{len(vec_noscore(built))} (same set: {vec_noscore(built) == target})")

    # ---- Route 1: attribution ---------------------------------------------
    raws = []  # (file, row)
    for r in load_rows(base / "data/legacy_consolidated.json"):
        raws.append(("legacy_consolidated", r))
    for f in sorted((base / "ingest").glob("*.json")):
        if f.name in ("cve_rejections.json", "cisa_kev.json") or f.name.endswith((".provenance.json", ".attach.json")):
            continue
        for r in load_rows(f):
            if isinstance(r, dict):
                raws.append((f.name, r))
    idx: dict[str, list] = {}
    for fn, r in raws:
        for k in raw_keys(r):
            idx.setdefault(k, []).append((fn, r))
    cats = Counter()
    files = Counter()
    by_row = {}
    for e in inc:
        if e["id"] not in target:
            continue
        V = e["cvss_vector"]
        contrib = {}
        for k in (e.get("source_ids") or []) + (e.get("cve_ids") or []):
            for fn, r in idx.get(k, []):
                contrib[id(r)] = (fn, r)
        contrib = list(contrib.values())
        vc = [(fn, r) for fn, r in contrib if r.get("cvss_vector") == V]
        def sc(r):
            v = r.get("cvss_score")
            return None if v is None else float(v)
        other_scored = any((sc(r) or 0) > 0 for _, r in contrib)
        if e.get("source_status") == "retained":
            c = "retained-prior (carried verbatim)"
        elif any(sc(r) == 0.0 for _, r in vc):
            c = "A vector copy has score 0.0 (dropped as falsy)"
        elif any((sc(r) or 0) > 0 for _, r in vc):
            c = "B vector copy has score>0 but is not the merge target (merge_into takes vector, not score)"
        elif vc:
            c = "C vector copy carries NO score (source path never parses one)"
        else:
            c = "D no input copy carries the shipped vector"
        cats[c] += 1
        if c.startswith("C"):
            files.update({fn for fn, _ in vc})
            if other_scored:
                cats["C' ...and another copy has score>0 (merge_into drop also applies)"] += 1
        by_row[e["id"]] = c[0]
    p("CLAIM H4-L1b-route1 " + "; ".join(f"{k}: {v}" for k, v in sorted(cats.items())))
    p(f"  route1 C-class source files of the vector copy: {dict(files)}")

    # ---- Route 2: causal patches -------------------------------------------
    patches = {
        "falsy": ('    if raw.get("cvss_score"):\n        try:\n            entry["cvss_score"] = float(raw["cvss_score"])',
                  '    if raw.get("cvss_score") is not None:\n        try:\n            entry["cvss_score"] = float(raw["cvss_score"])'),
        "merge": ('    for key in ("cvss_vector", "aiid_id", "disclosure_date", "impact"):\n'
                  '        if not target.get(key) and src.get(key):\n            target[key] = src[key]\n',
                  '    for key in ("cvss_vector", "aiid_id", "disclosure_date", "impact"):\n'
                  '        if not target.get(key) and src.get(key):\n            target[key] = src[key]\n'
                  '    if (target.get("cvss_score") is None and src.get("cvss_score") is not None\n'
                  '            and target.get("cvss_vector") == src.get("cvss_vector")):\n'
                  '        target["cvss_score"] = src["cvss_score"]\n'),
    }
    for name, (old, new) in patches.items():
        c = L.clone(f"l1b-{name}")
        src = (c / "scripts/merge_and_dedupe.py").read_text(encoding="utf-8")
        assert src.count(old) == 1, name
        (c / "scripts/merge_and_dedupe.py").write_text(src.replace(old, new), encoding="utf-8")
        rc, _ = L.run_merge(c)
        after = {r["id"]: r for r in L.load(c, "data/incidents.json")["incidents"]}
        gained = sorted(i for i in target if i in after and after[i].get("cvss_score") is not None)
        zero = sum(1 for i in gained if after[i]["cvss_score"] == 0.0)
        still = len(target) - len(gained)
        xt = Counter(by_row[i] for i in gained)
        p(f"CLAIM H4-L1b-route2-{name} rc={rc}: of {len(target)} rows, {len(gained)} gain a cvss_score "
          f"({zero} of them 0.0), {still} still vector-only; gained rows by route-1 class {dict(xt)}; "
          f"corpus vector-without-score after patch = {len(vec_noscore(after.values()))}")
    (L.HERE / "L1b.out").write_text("\n".join(OUT) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
