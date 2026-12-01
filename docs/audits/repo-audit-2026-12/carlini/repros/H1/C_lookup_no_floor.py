"""H1 class (c): R79d variants. A well-formed but SHORT (1-row) lookup/snapshot
input that the merge consumes with set-only semantics (flags/fields derived
from the input each build, never carried forward, no floor).

Usage: python -B C_lookup_no_floor.py <mode>
  modes: control rej capec atlas trans cwevec i88 fresh cur attach

Each mode: fresh scratch clone -> shorten ONE input to 1 row (envelope kept
well-formed) -> full `make build` sequence (parse, merge, render,
render-docs-stats, validate, lint_atlas_ids) -> per-row per-field delta vs
HEAD's data/incidents.json.

control: rewrites every input touched by the other modes with IDENTICAL
content (re-serialised); must report 0 changed rows (harness fire-proof:
the delta is not produced by re-serialisation or by the build itself).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _h1lib as L  # noqa: E402

FILES = {
    "rej": "ingest/cve_rejections.json",
    "capec": "mappings/cwe_capec.json",
    "atlas": "mappings/mitre_atlas.json",
    "trans": "mappings/atlas_id_translations.json",
    "cwevec": "mappings/cwe_attack_vector.json",
    "i88": "data/issue88_remediation.json",
    "fresh": "data/source_freshness.json",
    "cur": "data/curation_overrides.json",
    "attach": "ingest/wave13_hackingincidents.attach.json",
}
# the field whose population each mode is expected to move
WATCH = {
    "rej": "status", "capec": "capec_ids", "atlas": "mitre_atlas_tactics",
    "trans": "mitre_atlas", "cwevec": "attack_vector", "i88": "id",
    "fresh": "source_freshness", "cur": "quality_tier", "attach": "references",
}


def first1(d: dict) -> dict:
    k = next(iter(d))
    return {k: d[k]}


def mutate(clone: Path, mode: str) -> str:
    if mode == "control":
        for rel in FILES.values():
            L.dump(clone, rel, L.load(clone, rel))
        return "all inputs re-serialised unchanged"
    rel = FILES[mode]
    d = L.load(clone, rel)
    if mode == "rej":
        d["states"] = first1(d["states"]); d["count"] = 1
    elif mode == "capec":
        d["cwe_to_capec"] = first1(d["cwe_to_capec"])
    elif mode == "atlas":
        d["techniques"] = first1(d["techniques"])
    elif mode == "trans":
        d["translations"] = first1(d["translations"])
    elif mode == "cwevec":
        d["cwe_to_vector"] = first1(d["cwe_to_vector"])
    elif mode == "i88":
        d["exclude"] = first1(d["exclude"])
        d["exclude_suppress_source_ids"] = d["exclude_suppress_source_ids"][:1]
    elif mode == "fresh":
        d["sources"] = first1(d["sources"])
        d["coverage"]["tracked"] = sorted(d["sources"])
    elif mode == "cur":
        d["overrides"] = first1(d["overrides"])
    elif mode == "attach":
        d["attachments"] = d["attachments"][:1]
    L.dump(clone, rel, d)
    return f"{rel} shortened to 1 row"


def main() -> None:
    mode = sys.argv[1]
    clone = L.make_clone(f"c-{mode}")
    what = mutate(clone, mode)
    b = L.make_build(clone)
    rcs = " ".join(f"{k}={b[k]}" for k in ("parse", "merge", "render", "docs_stats", "validate", "lint_atlas") if k in b)
    if b.get("merge") != 0:
        tail = b["merge_log"].strip().splitlines()[-3:]
        print(f"CLAIM H1-C-{mode} merge_failed {rcs} :: {' | '.join(tail)[:400]}")
        return
    ch, f, ob, oa, B, A = L.corpus_delta(clone)
    w = WATCH.get(mode)
    extra = ""
    if w and w != "id":
        nb = sum(1 for r in B.values() if r.get(w))
        na = sum(1 for r in A.values() if r.get(w))
        extra = f" rows_with_{w}: {nb}->{na}"
    if mode == "rej":
        extra += (f" retracted: {sum(1 for r in B.values() if r.get('status') == 'retracted')}"
                  f"->{sum(1 for r in A.values() if r.get('status') == 'retracted')}")
    if mode == "cwevec":
        extra += (f" attack_vector=other: {sum(1 for r in B.values() if r.get('attack_vector') == 'other')}"
                  f"->{sum(1 for r in A.values() if r.get('attack_vector') == 'other')}")
    top = ", ".join(f"{k} {v}" for k, v in f.most_common(8))
    print(f"CLAIM H1-C-{mode} {what}; {rcs}; changed_rows={len(ch)} ids_lost={len(ob)} "
          f"ids_new={len(oa)}{extra}; fields[{top}]; sample={ch[:4]} new={oa[:4]}")
    for k in ("validate", "lint_atlas"):
        if b.get(k):
            tail = [ln for ln in b[k + "_log"].splitlines() if ln.strip()][-4:]
            print(f"  {k}_tail: {' | '.join(tail)[:500]}")


if __name__ == "__main__":
    main()
