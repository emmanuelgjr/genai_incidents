r"""R59 (V5): outreach record contradictions and lapsed clocks.
Independent route: (1) within SOURCE_LICENSES §1.5 (OECD), test whether one cell says the
outreach is "drafted, not sent"/"remains drafted, not sent" while another says "SENT";
(2) docs/outreach/README.md table: is there any row for the hackingincidents ledger;
(3) for every row with a send date, look for a recorded reply/outcome word in the row
(reply|replied|response|answered|no reply); compute days since send vs HEAD date.
Fire-proof: the contradiction test applied to §1.9 (no outreach) must report no contradiction.
"""
import re, pathlib, subprocess, datetime
ROOT = pathlib.Path(__file__).resolve().parents[6]
sl = (ROOT/"docs/SOURCE_LICENSES.md").read_text(encoding="utf-8")
def sec(h):
    s = sl[sl.index(h):]; return s[:s.index("\n### ", 5)]
def contra(s):
    a = re.findall(r"[^|]*(?:remains|is)?\s*\*?\*?drafted, not sent[^|]*", s)
    b = re.findall(r"SENT 20\d\d-\d\d-\d\d", s)
    return bool(a and b), len(a), b
c15 = contra(sec("### 1.5 ")); c19 = contra(sec("### 1.9 "))
print(f"  §1.5 OECD: drafted-not-sent phrases={c15[1]} SENT stamps={c15[2]} -> contradiction={c15[0]}; control §1.9 -> {c19[0]}")
ob = (ROOT/"docs/outreach/README.md").read_text(encoding="utf-8")
rows = [l for l in ob.splitlines() if l.startswith("| `")]
print(f"  outreach README rows={len(rows)}; ledger/hackingincidents row: {any(re.search('hackingincidents|miessler|ledger', l, re.I) for l in rows)}")
head = datetime.date.fromisoformat(subprocess.run(["git", "-C", str(ROOT), "show", "-s", "--format=%cs", "33302858"], capture_output=True, text=True).stdout.strip())
lapsed = []
for l in rows:
    f = re.match(r"\| `([^`]+)`", l).group(1)
    m = re.search(r"\*\*(20\d\d-\d\d-\d\d)\*\*", l)
    rep = bool(re.search(r"repl(y|ied)|response received|answered|no reply", l, re.I))
    if m:
        d = (head - datetime.date.fromisoformat(m.group(1))).days
        print(f"  {f}: sent {m.group(1)} ({d}d) reply/outcome recorded in row: {rep}")
        if not rep: lapsed.append(f)
has_reply_col = "Reply" in rows[0] if rows else False
hdr = [l for l in ob.splitlines() if l.startswith("| File")]
print(f"  table header: {hdr[0] if hdr else None}")
print(f"CLAIM R59 oecd_contradiction={c15[0]} ledger_row={any(re.search('hackingincidents|ledger', l, re.I) for l in rows)} sent_rows_without_reply_recorded={len(lapsed)}")
