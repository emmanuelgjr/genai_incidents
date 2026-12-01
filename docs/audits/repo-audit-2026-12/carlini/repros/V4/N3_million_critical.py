"""NEW N3 (V4 hunt): severity_for() in scrape_aiid.py (reused by ingest_aiid_snapshot.py) makes a row Critical on
the bare substrings "millions" / "billion" / "$1m" -- a scale word, not a harm level. The OECD heuristic does the
same with "billions" (ingest_oecd_aim.py:927 list). Only titles are committed for AIID, so this counts title hits
only (a floor). Rows are judged against the minimal rubric of 02 §2.1 (Critical = death, serious physical harm or
mass-scale compromise).
"""
import re, sys
import _v4lib as v

for p, rx in (("scripts/scrape_aiid.py", r'"millions", "billion"'), ("scripts/ingest_oecd_aim.py", r'"billions", "national security"')):
    for ln, t in v.grep_line(v.ROOT / p, rx):
        print(f"code: {p}:{ln}: {t.strip()}")
I = v.load()
DEATH = re.compile(r"death|dead|die[sd]?\b|dying|kill|fatal|suicid|murder|lethal|ransom|injur|crash", re.I)
SCALE = re.compile(r"millions|billion|\$1m", re.I)
hits = {}
for cls in ("aiid", "oecd"):
    rs = [r for r in I if v.src_class(r) == cls and r.get("severity") == "Critical" and SCALE.search(r.get("title", "")) and not DEATH.search(r.get("title", ""))]
    hits[cls] = rs
    v.claim("N3", f"{cls}: Critical rows whose title has a scale word and no death/injury/ransom term = {len(rs)}")
    v.show(rs, ("severity",))
sys.path.insert(0, str(v.ROOT / "scripts"))
import scrape_aiid as s
v.claim("N3-fire", f"severity_for('chatbot gives wrong answers to millions of users')={s.severity_for({'title':'chatbot gives wrong answers to millions of users','description':''})}; "
        f"control ('chatbot gives wrong answers to many users')={s.severity_for({'title':'chatbot gives wrong answers to many users','description':''})}")
try:
    from N3_judgements import J
except ImportError:
    J = {}
if J:
    allr = hits["aiid"] + hits["oecd"]
    assert set(J) == {r["id"] for r in allr}
    w = sum(1 for x in J.values() if x[0] == "W")
    v.claim("N3-census", f"Critical wrong (rubric) {v.fmt_rate(w, len(J))} -- full census of the title-hit set, not a sample")
