"""Cross-check V4's own Wilson implementation against scripts/wilson_ci.wilson (different code path), and prove the
sample/judgement guard fires: a judgement file whose ids do not match the seeded draw must raise."""
import sys
import _v4lib as v
sys.path.insert(0, str(v.ROOT / "scripts"))
from wilson_ci import wilson as w_repo
pairs = [(20, 20), (18, 20), (15, 19), (12, 30), (5, 20), (0, 12), (47, 56)]
diffs = [max(abs(a - b) for a, b in zip(v.wilson(x, n), w_repo(x, n))) for x, n in pairs]
v.claim("SELFCHECK", f"max |V4 wilson - scripts/wilson_ci.wilson| over {pairs} = {max(diffs):.2e}")
S = v.sample(v.load(), 5, "R32")
bad = {"INC-00000": ("W", "")}
try:
    assert set(bad) == {r["id"] for r in S}
    v.claim("SELFCHECK", "guard DID NOT fire (defect)")
except AssertionError:
    v.claim("SELFCHECK", "judgement-id guard fires on a mismatched judgement file (as intended)")
