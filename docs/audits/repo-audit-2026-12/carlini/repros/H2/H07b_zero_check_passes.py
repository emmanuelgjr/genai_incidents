"""(d) Dynamic half of H07: reads the JSON lines written by _h2_assert_tracer.py during two full-suite runs
  $H2_SCRATCH/h2-trace-full.jsonl     (full-history clone: validate.yml's checkout shape, clean tree)
  $H2_SCRATCH/h2-trace-shallow.jsonl  (--depth 1 clone: the refresh/atlas/cve gates' checkout shape)
and the -rs skip reports $H2_SCRATCH/h2-pytest-{full,shallow}.txt.
Reports (1) tests that PASSED with 0 executed check lines (assert / pytest.raises / pytest.fail / raise in their own
module) in BOTH runs, (2) the skip identities per run. A zero-check pass is only a candidate: a test whose check is
'this call does not raise' legitimately executes no assert, so each candidate is classified by hand in H2-round2.md.
Fire-proof: the tracer's own control test (_h2_tracer_selftest, run separately) records 0 for an empty test and
>=1 for a test with one assert."""
import json, re
from _h2lib import SCRATCH


def load(name):
    return {r["nodeid"]: r for r in map(json.loads, (SCRATCH / name).read_text(encoding="utf-8").splitlines())}


full, shal = load("h2-trace-full.jsonl"), load("h2-trace-shallow.jsonl")
z = lambda d: {k for k, r in d.items() if r["outcome"] == "passed" and r["checks_hit"] == 0}
both = sorted(z(full) & z(shal))
print(f"CLAIM H07b traced full={len(full)} shallow={len(shal)} zero_check_passes full={len(z(full))} "
      f"shallow={len(z(shal))} both={len(both)} only_shallow={sorted(z(shal) - z(full))}")
for n in both:
    print("   ZERO", n)
for name in ("h2-pytest-full.txt", "h2-pytest-shallow.txt"):
    t = (SCRATCH / name).read_text(encoding="utf-8", errors="replace")
    sk = re.findall(r"^SKIPPED \[\d+\] (\S+?):(\d+): (.*)$", t, flags=re.M)
    summ = [l for l in t.splitlines() if re.search(r"\d+ passed", l)]
    print(f"CLAIM H07b {name} summary={summ[-1] if summ else '?'} skips={[(f.split('/')[-1], l, m[:60]) for f, l, m in sk]}")
