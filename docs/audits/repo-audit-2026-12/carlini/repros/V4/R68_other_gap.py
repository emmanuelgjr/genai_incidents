"""R68: attack_vector=other -- vocabulary gap vs missed label. Register: 4,560 'other'; ~10% true misses (6/62, [A]).
NB the register's 6/62 is a share of ALL sampled rows, not of 'other' rows. V4 samples 20 rows FROM the 'other'
population and judges each: MISS (an existing vocabulary value clearly applies) or GAP (no value fits).
"""
from collections import Counter
import _v4lib as v

I = v.load()
vocab = sorted({r.get("attack_vector") for r in I} - {"other"})
oth = [r for r in I if r.get("attack_vector") == "other"]
v.claim("R68", f"attack_vector=other rows {len(oth)}/{len(I)}; by class {Counter(v.src_class(r) for r in oth).most_common(5)}")
print("  vocabulary:", vocab)
S = v.sample(oth, 20, "R68")
v.show(S, ("corpus",))
try:
    from R68_judgements import J
except ImportError:
    J = {}
if J:
    assert set(J) == {r["id"] for r in S}
    miss = sum(1 for x in J.values() if x[0] == "MISS")
    v.claim("R68-sample", f"MISS (existing value applies) {v.fmt_rate(miss, len(J))} of 'other' rows -> est {round(len(oth)*miss/len(J))} rows; seed={v.SEED}:R68")
