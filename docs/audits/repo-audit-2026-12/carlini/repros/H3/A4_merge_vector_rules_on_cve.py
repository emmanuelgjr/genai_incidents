"""H3-A4 (class a): merge_and_dedupe.py `_ATTACK_VECTOR_RULES` (via classify_attack_vector, step 4b and normalize_entry)
runs over title+description of every row whose ingest vector is missing/"other". Its harm-oriented substrings fire on
CVE advisory prose: `impersonat` -> deepfake ("an attacker can impersonate any user"), `phishing` -> phishing,
`backdoor` -> model-poisoning. On 7,890 CVE/GHSA/MAL-only rows this yields deepfake-vector vulnerabilities.
Attribution route: a row counts only if (1) EVERY ingest copy of every source_id carries attack_vector other/missing
(so the vector did not come from an ingester), and (2) replaying the committed rule list, in order, on the shipped
title+description returns exactly the shipped vector; the matched term is printed. classify_attack_vector is not
imported (merge_and_dedupe imports an ingester that pulls in the guarded helper); its 6-line loop is replayed on the
committed table, and the loop's text is checked below. Not in R32-R42, R66-R69, J4 N1-N3 or 02 (no mention of
_ATTACK_VECTOR_RULES or classify_attack_vector in REGISTER/01-09/JUDGE-round1).
"""
import ast
import glob
import json
import re
from collections import Counter, defaultdict
import _h3lib as h

ln, rules = h.literal("merge_and_dedupe.py", "_ATTACK_VECTOR_RULES")
src = (h.ROOT / "scripts/merge_and_dedupe.py").read_text(encoding="utf-8")
fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "classify_attack_vector")
seg = ast.get_source_segment(src, fn)
assert "for pattern, vec in _ATTACK_VECTOR_RULES:" in seg and "re.search(pattern, lower, re.I)" in seg and "return vec" in seg
for i, t in h.grep_line("merge_and_dedupe.py", r'^\(r"impersonat|^\(r"phishing|^\(r"data poisoning\|backdoor'):
    print(f"code: scripts/merge_and_dedupe.py:{i}: {t}")
print(f"code: _ATTACK_VECTOR_RULES at :{ln}; classify_attack_vector at :{fn.lineno}; callers", h.grep_line("merge_and_dedupe.py", r"classified = classify_attack_vector|vec = classify_attack_vector"))

def cls(text):
    lower = text.lower()
    for p, v in rules:
        m = re.search(p, lower, re.I)
        if m:
            return v, m
    return None, None

raw = defaultdict(set)
for f in glob.glob(str(h.ROOT / "ingest" / "*.json")):
    if f.endswith("provenance.json"):
        continue
    try:
        x = json.load(open(f, encoding="utf-8"))
    except Exception:
        continue
    x = x.get("incidents") if isinstance(x, dict) else x
    for r in x or []:
        if isinstance(r, dict) and r.get("source_id"):
            raw[r["source_id"]].add(r.get("attack_vector") or "other")

I = h.shipped()
cv = [r for r in I if r["source_ids"] and all(s.startswith(("CVE-", "GHSA-", "MAL-")) for s in r["source_ids"])]
att = defaultdict(list)
for r in cv:
    rv = set().union(*[raw.get(s, set()) for s in r["source_ids"]]) or {"other"}
    if rv != {"other"}:
        continue
    v, m = cls(r["title"] + " " + r["description"])
    if v and v == r["attack_vector"]:
        att[(v, m.group(0).lower())].append((r, m))
tally = Counter({k: len(v) for k, v in att.items() if k[0] in ("deepfake", "phishing", "model-poisoning")})
h.claim("H3-A4", f"on {len(cv)} CVE/GHSA/MAL-only rows, merge-rule-attributed harm vectors: " + ", ".join(f"{v} via '{t}' {n}" for (v, t), n in tally.most_common()))
dfk = [r for r, m in att[("deepfake", "impersonat")]]
EMD = chr(0x2014)  # em dash, built numerically
for _v in ("Deepfake", "Phishing", "Model Poisoning"):
    _hits = [(r["id"], r["title"]) for r in cv if (" " + EMD + " " + _v + " (") in r["title"]]
    print(f"  CVE titles rewritten as <product> - {_v} (CVE..): {_hits}")

def ctx(r, m):
    t = (r["title"] + " " + r["description"])
    i = m.start()
    return re.sub(r"\s+", " ", t[max(0, i - 60): i + 60])
pick = h.sample(dfk, 10, "A4d")
mm = {r["id"]: m for r, m in att[("deepfake", "impersonat")]}
for r in pick:
    print(f"    {r['id']} {r['title'][:70]!r} ...{ctx(r, mm[r['id']])}...")
# Question: is attack_vector "deepfake" (synthetic media / voice or face cloning) right for this advisory?
JD = {
    "INC-11525": ("W", "passport-wsfed-saml2 SAML signature bypass; identity spoofing, no synthetic media"),
    "INC-10720": ("W", "sigstore timestamp validation; signature impersonation"),
    "INC-10940": ("W", "AWS web-identity token written to logs; credential exposure"),
    "INC-10072": ("W", "KubeVirt pod impersonation DoS; Kubernetes identity"),
    "INC-11060": ("W", "SimpleSAMLphp signature-validation bypass; user impersonation"),
    "INC-08960": ("W", "Directus open redirect; redirect to sites impersonating services"),
    "INC-16590": ("W", "n8n JWT credential exposure; service-account impersonation"),
    "INC-08643": ("W", "Harvester registration client MITM; impersonated remote service"),
    "INC-10681": ("W", "Sentry SAML SSO improper authentication; user impersonation"),
    "INC-16542": ("W", "RMCP OAuth resource-metadata validation; token capture and impersonation"),
}
assert sorted(JD) == sorted(r["id"] for r in pick), sorted(r["id"] for r in pick)
h.judge_report("H3-A4d", JD, len(dfk))

ph = [r for r, m in att[("phishing", "phishing")]]
pm = {r["id"]: m for r, m in att[("phishing", "phishing")]}
pp = h.sample(ph, 10, "A4p")
for r in pp:
    print(f"    {r['id']} {r['title'][:70]!r} ...{ctx(r, pm[r['id']])}...")
# Question: is attack_vector "phishing" the advisory's vector, or a consequence named in its impact text?
JP = {
    "INC-10840": ("B", "Glassfish parameter handling enabling redirect to a malicious site; phishing is the stated use, the vocabulary has no open-redirect value"),
    "INC-10514": ("W", "Pimcore HTML injection; the vector is injection (nearest vocabulary value xss), phishing is a consequence"),
    "INC-09549": ("W", "TYPO3 broken access control in the redirects module; vector is access control (auth-bypass)"),
    "INC-08907": ("B", "Vikunja HTML injection into notification emails producing phishing links; consequence-led but close"),
    "INC-02314": ("B", "stable-diffusion-webui open redirect; phishing is the stated use"),
    "INC-15397": ("B", "lunary email injection used for phishing; consequence-led but close"),
    "INC-03214": ("W", "SillyTavern DNS rebinding (CWE-346/940); phishing is one listed consequence, and the title was rewritten to '— Phishing'"),
    "INC-09978": ("W", "Libredesk HTML-tag neutralisation flaw; injection vector, phishing one of three consequences"),
    "INC-10593": ("W", "Froxlor HTML injection; injection vector"),
    "INC-09254": ("W", "Firefly III API exposes all users' information; info-disclosure, phishing is a downstream use"),
}
assert sorted(JP) == sorted(r["id"] for r in pp), sorted(r["id"] for r in pp)
h.judge_report("H3-A4p", JP, len(ph))

bd = [r for r, m in att[("model-poisoning", "backdoor")]]
for r in bd:
    print(f"    {r['id']} {r['title'][:70]!r} ...{ctx(r, dict((x['id'], m) for x, m in att[('model-poisoning', 'backdoor')])[r['id']])}...")
JB = {
    "INC-09446": ("W", "Gogs read-only user can update repository content; 'backdoor' as a consequence, no model"),
    "INC-12540": ("W", "Filebrowser CSRF; 'backdoor' as a consequence, no model"),
}
assert sorted(JB) == sorted(r["id"] for r in bd), sorted(r["id"] for r in bd)
h.judge_report("H3-A4b", JB, len(bd))

# fire-proof: the replayed committed rules on a positive and a control advisory sentence.
pos = "SAML signature bypass allows an attacker to impersonate any user"
ctl = "SAML signature bypass allows an attacker to log in as any user"
h.claim("H3-A4-fire", f"{pos!r} -> {cls(pos)[0]}; control {ctl!r} -> {cls(ctl)[0]}")
