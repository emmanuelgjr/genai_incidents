"""W6 / audit R32: score the three candidate LLM07 -> ATLAS cells on the WS2-T1 benchmark.

Sets ``merge_and_dedupe.LLM_TO_ATLAS["LLM07"]`` and ``parse_existing.LLM_TO_ATLAS["LLM07"]``
to each option IN PROCESS (no file is written) and runs ``benchmark_atlas.run()``:

  pre_R32      the cell as it was at 8baac707: merge [AML.T0058], legacy [AML.T0058, AML.T0048.001]
  remove       merge [], legacy [AML.T0048.001]                       (chosen)
  T0048.002    merge [AML.T0048.002], legacy [AML.T0048.002, AML.T0048.001]

The three GATED systems withhold every ATLAS field and read only OWASP/vector inputs, which
R32 does not change, so the figures are the same at the base commit and at the R32 head.
Read-only; deterministic; no network; no model call.

    python scripts/audit/w6_r32_benchmark_options.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import benchmark_atlas as b  # noqa: E402
import merge_and_dedupe as mad  # noqa: E402
import parse_existing as pe  # noqa: E402

OPTIONS = {
    "pre_R32": (["AML.T0058"], ["AML.T0058", "AML.T0048.001"]),
    "remove": ([], ["AML.T0048.001"]),
    "T0048.002": (["AML.T0048.002"], ["AML.T0048.002", "AML.T0048.001"]),
}


def main() -> int:
    saved = (list(mad.LLM_TO_ATLAS.get("LLM07", [])), list(pe.LLM_TO_ATLAS.get("LLM07", [])))
    baseline = b._load_json(b.BASELINE_PATH)
    print("| option | system | exact micro F1 | exact macro F1 | parent micro F1 | parent macro F1 | gate |")
    print("|---|---|---|---|---|---|---|")
    try:
        for name, (m, p) in OPTIONS.items():
            mad.LLM_TO_ATLAS["LLM07"], pe.LLM_TO_ATLAS["LLM07"] = list(m), list(p)
            res = b.run()
            g = b.gated_metrics(res)
            gate = "ok" if not b.check_gate(res, baseline) else "FAIL"
            for s in b.GATED:
                print(f"| {name} | {s} | {g[s]['exact']['micro_f1']:.4f} | {g[s]['exact']['macro_f1']:.4f} "
                      f"| {g[s]['parent']['micro_f1']:.4f} | {g[s]['parent']['macro_f1']:.4f} | {gate} |")
            for c in res["cells"]:
                if c["key"] == "LLM07" and c["table"].endswith("LLM_TO_ATLAS") and c["emitted"] != "AML.T0048.001":
                    print(f"|   cell | {c['table']} {c['emitted']}->{c['target']} | fires pub {c['fires_pub']} "
                          f"hits exact {c['hits_exact_pub']} | fires text {c.get('fires_text', '-')} "
                          f"hits exact {c.get('hits_exact_text', '-')} | parent hits pub {c['hits_parent_pub']} | |")
    finally:
        mad.LLM_TO_ATLAS["LLM07"], pe.LLM_TO_ATLAS["LLM07"] = saved
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
