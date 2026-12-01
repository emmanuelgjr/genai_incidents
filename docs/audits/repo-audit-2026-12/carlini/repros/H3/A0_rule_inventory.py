"""H3-A0: mechanical inventory of every keyword / substring / regex rule in scripts/ingest_*.py and
scripts/merge_and_dedupe.py (plus scripts/scrape_aiid.py, whose TAXONOMY_RULES and severity_for are imported by
ingest_aiid_snapshot.py). Found by AST walk, not by reading: (1) `"lit" in X` comparisons, (2) `any(k in X for k in
<literal>)` generators, (3) re.search/re.match/re.compile/re.findall with a constant pattern, (4) module-level rule
tables (list/tuple of tuples whose first element is a string). Each rule gets a label-vs-scope class, a boundary flag,
and, for label rules with a committed signal, a firing count on the committed text of that ingester's output.

Committed signals (the narratives are NOT committed for AIID and OECD, so those counts are FLOORS):
  scrape_aiid / ingest_aiid_snapshot -> ingest/aiid_full.json title + description (description is a template)
  ingest_oecd_aim -> ingest/oecd_aim_full_incidents.json title + reference titles, "Classified attack vector" stripped
  ingest_cve_nvd_expanded (+ avid, cvelistv5 reuse) -> ingest/cve_nvd_expanded.json description
  ingest_aiaaic_sheet -> ingest/aiaaic_sheet_incidents.json title + aiaaic_ethical_tags
  ingest_external ATLAS severity -> ingest/atlas_full.json description
  merge_and_dedupe _ATTACK_VECTOR_RULES -> shipped title + description of rows whose shipped vector is that rule's vector
"""
import ast
import re
from collections import Counter
import _h3lib as h

SCRIPTS = sorted(p.name for p in (h.ROOT / "scripts").glob("ingest_*.py")) + ["merge_and_dedupe.py", "scrape_aiid.py"]
BS = chr(92)  # backslash built numerically (escape sequences collapse in this tool chain)
WB = BS + "b"

def _alts(p):
    out, depth, cur = [], 0, ""
    for ch in p:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "|" and depth == 0:
            out.append(cur); cur = ""
        else:
            cur += ch
    return out + [cur]

def bounded(p):
    """'all' if every top-level alternative is anchored by a word boundary or lookaround, 'some' or 'none' otherwise."""
    marks = [WB in a or "(?<" in a or "(?!" in a or "(?=" in a or a.startswith("^") for a in _alts(p)]
    return "all" if all(marks) else ("some" if any(marks) else "none")

class _B:  # keep the old call sites working: BOUND.search(p) -> truthy only when every alternative is bounded
    @staticmethod
    def search(p):
        return bounded(p) == "all"
BOUND = _B()

def strs(node):
    try:
        v = ast.literal_eval(node)
    except Exception:
        return None
    if isinstance(v, str):
        return [v]
    if isinstance(v, (list, tuple)) and all(isinstance(x, str) for x in v):
        return list(v)
    return None

inv = []  # (script, line, kind, payload)
for s in SCRIPTS:
    src = (h.ROOT / "scripts" / s).read_text(encoding="utf-8")
    tree = ast.parse(src)
    for n in ast.walk(tree):
        if isinstance(n, ast.Compare) and len(n.ops) == 1 and isinstance(n.ops[0], ast.In) and isinstance(n.left, ast.Constant) and isinstance(n.left.value, str):
            inv.append((s, n.lineno, "substr", n.left.value))
        elif isinstance(n, ast.GeneratorExp) and isinstance(n.elt, ast.Compare) and isinstance(n.elt.ops[0], ast.In):
            lit = strs(n.generators[0].iter)
            if lit:
                inv.append((s, n.lineno, "substr-list", lit))
            elif isinstance(n.generators[0].iter, ast.Name):
                inv.append((s, n.lineno, "substr-list-ref", n.generators[0].iter.id))
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id == "re" \
                and n.func.attr in ("search", "match", "compile", "findall", "fullmatch") and n.args and isinstance(n.args[0], ast.Constant):
            inv.append((s, n.lineno, "regex", n.args[0].value))
    for n in tree.body:
        tgt = n.targets[0].id if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) else (n.target.id if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) else None)
        if not tgt:
            continue
        try:
            v = ast.literal_eval(n.value)
        except Exception:
            try:
                v = ast.literal_eval(n.value.func.value).split() if isinstance(n.value, ast.Call) else None
            except Exception:
                v = None
        if isinstance(v, (list, tuple)) and v and isinstance(v[0], (tuple, list)) and v[0] and isinstance(v[0][0], str):
            inv.append((s, n.lineno, "table", (tgt, len(v))))
        elif isinstance(v, (list, tuple)) and len(v) > 3 and all(isinstance(x, str) for x in v) and re.search(r"KEYWORD|TOKEN|TERMS", tgt):
            inv.append((s, n.lineno, "keyword-list", (tgt, len(v))))

by = Counter((s, k) for s, _, k, _ in inv)
h.claim("H3-A0", f"{len(inv)} rule sites across {len(SCRIPTS)} scripts; by kind: " + ", ".join(f"{s}:{k}={n}" for (s, k), n in sorted(by.items())))
for s, ln, k, p in sorted(inv, key=lambda x: (x[0], x[1])):
    if k in ("regex",):
        b = "boundary=" + bounded(p)
        print(f"  {s}:{ln} {k} {b} {p[:90]!r}")
    elif k in ("substr", "substr-list"):
        print(f"  {s}:{ln} {k} UNBOUNDED {p if isinstance(p, str) else p[:14]}")
    else:
        print(f"  {s}:{ln} {k} {p}")

# --- firing counts for the label-assigning tables, on committed text -------------------------------------------
def oecd_txt(r):
    t = r["title"] + " " + " ".join(x.get("title", "") for x in r["references"][1:])
    return re.sub(r"Classified attack vector: [a-z-]+\.", "", t).lower()

print("\nfiring counts (committed signal; FLOOR where the narrative is ephemeral):")
_, KT = h.literal("ingest_oecd_aim.py", "KEYWORD_TO_OWASP")
O = h.J("ingest/oecd_aim_full_incidents.json")
OT = [oecd_txt(r) for r in O]
for kw, l, a, av in KT:
    n = sum(1 for t in OT if kw in t)
    nb = sum(1 for t in OT if re.search(WB + re.escape(kw), t))
    print(f"  oecd KEYWORD_TO_OWASP {kw!r:24} -> {l}{a}{av}: fires {n} (starting at a word start {nb}; rows where it fires ONLY inside another word {n - nb})")
_, TR = h.literal("scrape_aiid.py", "TAXONOMY_RULES")
A = h.J("ingest/aiid_full.json")
AT = [(r["title"] + " " + r["description"]).lower() for r in A]
for p, l, a, m, av in TR:
    n = sum(1 for t in AT if re.search(p, t))
    print(f"  aiid TAXONOMY_RULES {p[:50]!r:52} boundary={bounded(p)}: fires on committed title {n}")
_, AP = h.literal("ingest_cve_nvd_expanded.py", "ATTACK_VECTOR_PATTERNS")
C = h.J("ingest/cve_nvd_expanded.json")
CD = [r["description"].lower() for r in C]
for vec, pats in AP:
    for p in pats:
        print(f"  cve ATTACK_VECTOR_PATTERNS {vec:18} {p!r:32} boundary={bounded(p)}: fires {sum(1 for d in CD if re.search(p, d))}")
for kw in ["credential", "api key", "secret", "token leak", "training data", "data poisoning", "dataset"]:
    print(f"  cve map_owasp_and_atlas {kw!r}: fires {sum(1 for d in CD if kw in d)}  (R34/N1/N2 territory for secret/credential/dataset)")
print(f"  cve map_owasp_and_atlas 'model' AND ('poison' OR 'backdoor'): fires {sum(1 for d in CD if 'model' in d and ('poison' in d or 'backdoor' in d))}")
_, VR = h.literal("merge_and_dedupe.py", "_ATTACK_VECTOR_RULES")
I = h.shipped()
for p, v in VR:
    rows = [r for r in I if r["attack_vector"] == v and re.search(p, (r["title"] + " " + r["description"]).lower(), re.I)]
    print(f"  merge _ATTACK_VECTOR_RULES -> {v:22} {p[:44]!r:46} boundary={bounded(p)}: shipped rows with this vector whose text matches {len(rows)}")
for name in ("_SECURITY_KEYWORDS_FOR_CORPUS", "_AI_HARM_KEYWORDS"):
    _, kws = h.literal("merge_and_dedupe.py", name)
    print(f"  merge {name}: {len(kws)} bare substrings (corpus; R40 territory)")
