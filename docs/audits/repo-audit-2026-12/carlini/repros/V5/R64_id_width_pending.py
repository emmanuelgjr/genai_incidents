r"""R64 (V5): live surfaces say the ID-width decision is pending; the board says E4 -> D13.
Independent route: grep README and docs/ID_POLICY.md for 'pending' wording about the width
decision, and extract from PROGRESS.md the decision row for E4 (the board, as testimony) plus
D13's date. Also check ID_POLICY for any dated 'Update' / 'decided' header that would supersede
the DRAFT status (agreement 4 shape). Fire-proof: the same pending-regex on the D13 row text
must not match (it says DECIDED).
"""
import re, pathlib, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parents[6]
def rd(p): return (ROOT/p).read_text(encoding="utf-8")
PEND = r"(?i)(width decision still pending|decision pending \(E4\)|DRAFT\s+.\s+decision pending)"
r = [i+1 for i, l in enumerate(rd("README.md").splitlines()) if re.search(PEND, l)]
idp = rd("docs/ID_POLICY.md"); ip = [i+1 for i, l in enumerate(idp.splitlines()) if re.search(PEND, l)]
sup = bool(re.search(r"\bD13\b|E4 (?:was |is )?(?:decided|resolved)", idp))
prog = rd("PROGRESS.md")
e4 = re.search(r"^\| E4 \|[^\n]*", prog, re.M).group(0); d13 = re.search(r"^\| D13 \|[^\n]*", prog, re.M).group(0)
print(f"  board E4 row: {e4[:140]}")
print(f"  fire-proof: pending regex on D13 row -> {bool(re.search(PEND, d13))}")
print(f"  ID_POLICY mentions D13 anywhere: {sup}")
print(f"CLAIM R64 README_pending_lines={r} ID_POLICY_pending_lines={ip} board_says_decided={'DECIDED' in e4}")
