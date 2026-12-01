"""R66: mis-applied substring rules in scrape_aiid (reused by ingest_aiid_snapshot.py:104-108):
'fatal' matches 'non-fatal'; 'ransom' matches ransom-demand voice scams -> rce + ASI05/ASI10 + Critical;
bare 'election'; 'dead' (deadline); 'pgd'/'fgsm' without boundaries.
Independent route: own title regexes over data; the REAL severity_for()/map_taxonomy() on controls.
"""
import re, sys
from collections import Counter
import _v4lib as v

for ln, t in v.grep_line(v.ROOT / "scripts/scrape_aiid.py", r'\(r"ransom"|\(r"election"|fgsm\|pgd|"killed", "dead", "fatal"'):
    print(f"code: scripts/scrape_aiid.py:{ln}: {t.strip()[:120]}")
I = v.load()
nf = [r for r in I if re.search(r"non[\s-]?fatal", r.get("title", ""), re.I)]
v.claim("R66", f"'non-fatal' titles {len(nf)}: " + ", ".join(f"{r['id']}={r.get('severity')}[{v.src_class(r)}]" for r in nf))
vs = [r for r in I if v.src_class(r) == "aiid" and r.get("attack_vector") == "rce" and re.search(r"voice|kidnap|scam|clone", r.get("title", ""), re.I)]
v.claim("R66", f"AIID rce rows whose title is a voice/kidnap/scam story {len(vs)}: " + ", ".join(f"{r['id']} sev={r.get('severity')} asi={r.get('owasp_asi')}" for r in vs))
for r in vs:
    print(f"    {r['id']} {r['title'][:100]!r}")
el = [r for r in I if re.search(r"election", r.get("title", ""), re.I)]
v.claim("R66", f"'election' titles {len(el)}; carry LLM07 {sum(1 for r in el if 'LLM07' in v.L(r,'owasp_llm'))}; vectors {Counter(r.get('attack_vector') for r in el).most_common(4)}")
pg = [r for r in I if re.search(r"pgd|fgsm", (r.get("title", "") + " " + r.get("description", "")), re.I)]
print("  pgd/fgsm rows:", [(r["id"], r.get("attack_vector"), v.src_class(r)) for r in pg])
dl = [r for r in I if v.src_class(r) == "aiid" and re.search(r"dead(line|lock|pan)", r.get("title", ""), re.I)]
print("  AIID dead-as-substring titles:", [(r["id"], r.get("severity")) for r in dl])

sys.path.insert(0, str(v.ROOT / "scripts"))
import scrape_aiid as s
c = lambda t: s.severity_for({"title": t, "description": ""})
tx = lambda t: s.map_taxonomy({"title": t, "description": ""})
v.claim("R66-fire", f"severity_for('tesla in non-fatal collision')={c('tesla in non-fatal collision')}; control ('tesla in minor collision')={c('tesla in minor collision')}; "
        f"('chatbot missed deadline')={c('chatbot missed deadline')}; map_taxonomy('scammers demand ransom using cloned voice')={tx('scammers demand ransom using cloned voice')}; "
        f"('election officials adopt ai translation') llm={tx('election officials adopt ai translation')['owasp_llm']}; ('upgd firmware')av={tx('upgd firmware')['attack_vector']}")
