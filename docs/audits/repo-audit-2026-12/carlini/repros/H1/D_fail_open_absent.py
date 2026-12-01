"""H1 class (d): fail-open on ABSENT or WRONG-ENVELOPE input, beyond R08/B1/B2/R06.

R08 (01 B1) measured JSONDecodeError (truncation). Its proposed fix is a helper
that raises on JSONDecodeError, with "absent may stay {} only where documented".
This repro measures the two triggers that fix would not see:
  absent:  the file is deleted (each loader below documents/implements absent -> {})
  keydrift: the file parses but its top-level row key is renamed

Usage: python -B D_fail_open_absent.py <mode>
  modes: control rej_absent capec_absent cwevec_absent capec_keydrift kev_keydrift
Each mode: fresh scratch clone -> mutate -> full make-build sequence -> per-row delta.
control: deletes nothing and renames nothing (re-serialises the same files): 0 rows.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _h1lib as L  # noqa: E402

TARGET = {
    "rej_absent": "ingest/cve_rejections.json",
    "capec_absent": "mappings/cwe_capec.json",
    "cwevec_absent": "mappings/cwe_attack_vector.json",
    "capec_keydrift": "mappings/cwe_capec.json",
    "kev_keydrift": "ingest/cisa_kev.json",
}
RENAME = {"capec_keydrift": ("cwe_to_capec", "cwe_to_capec_v2"),
          "kev_keydrift": ("vulnerabilities", "vulns")}


def main() -> None:
    mode = sys.argv[1]
    clone = L.make_clone(f"d-{mode}")
    if mode == "control":
        for rel in set(TARGET.values()):
            L.dump(clone, rel, L.load(clone, rel))
        what = "inputs re-serialised unchanged"
    elif mode.endswith("_absent"):
        p = clone / TARGET[mode]
        L._assert_scratch(p)
        p.unlink()
        what = f"{TARGET[mode]} deleted"
    else:
        old, new = RENAME[mode]
        d = L.load(clone, TARGET[mode])
        d[new] = d.pop(old)
        L.dump(clone, TARGET[mode], d)
        what = f"{TARGET[mode]} key {old!r} renamed {new!r} (valid JSON)"
    b = L.make_build(clone)
    rcs = " ".join(f"{k}={b[k]}" for k in ("parse", "merge", "render", "docs_stats", "validate", "lint_atlas") if k in b)
    if b.get("merge") != 0:
        print(f"CLAIM H1-D-{mode} {what}; merge_failed {rcs} :: {b['merge_log'].strip().splitlines()[-1][:300]}")
        return
    ch, f, ob, oa, B, A = L.corpus_delta(clone)
    def cnt(rows, pred):
        return sum(1 for r in rows.values() if pred(r))
    extra = (f" retracted {cnt(B, lambda r: r.get('status') == 'retracted')}->{cnt(A, lambda r: r.get('status') == 'retracted')};"
             f" capec_rows {cnt(B, lambda r: r.get('capec_ids'))}->{cnt(A, lambda r: r.get('capec_ids'))};"
             f" vector_other {cnt(B, lambda r: r.get('attack_vector') == 'other')}->{cnt(A, lambda r: r.get('attack_vector') == 'other')};"
             f" kev_rows {cnt(B, lambda r: r.get('exploited_in_wild'))}->{cnt(A, lambda r: r.get('exploited_in_wild'))}")
    top = ", ".join(f"{k} {v}" for k, v in f.most_common(6))
    print(f"CLAIM H1-D-{mode} {what}; {rcs}; changed_rows={len(ch)} ids_lost={len(ob)} ids_new={len(oa)};"
          f"{extra}; fields[{top}]")
    for k in ("validate", "lint_atlas"):
        if b.get(k):
            tail = [ln for ln in b[k + "_log"].splitlines() if ln.strip()][-3:]
            print(f"  {k}_tail: {' | '.join(tail)[:400]}")


if __name__ == "__main__":
    main()
