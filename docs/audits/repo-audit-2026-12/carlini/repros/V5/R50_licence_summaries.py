r"""R50 (V5): are the licence summaries incomplete relative to NOTICE-DATA?
Independent route: derive the notice SET from NOTICE-DATA itself (which notices it carries:
Apache-2.0, CVE Terms of Use, NVD, GitHub Advisory/GHSA), then test each human-facing
summary SECTION (sliced by heading) for each notice. Then test the 81 ledger-reference rows
in DATA for the D170 fact ("no row-level marker" vs "some carry another source's marker"), and
CITATION/.zenodo for AIRI/AI Risk Navigator and ledger mentions.
Fire-proof: the HF card string (export_huggingface.py licensing block) is expected to contain
all four notices -- a summary that IS complete must report 0 missing.
"""
import json, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[6]
def rd(p): return (ROOT/p).read_text(encoding="utf-8")
def section(text, start_rx, end_rx):
    m = re.search(start_rx, text, re.M); n = re.search(end_rx, text[m.end():], re.M)
    return text[m.start(): m.end() + (n.start() if n else len(text))]
NOTICES = {"Apache-2.0 (ATLAS/garak text)": r"Apache.{0,250}?garak|garak.{0,250}?Apache", "CVE ToU": r"CVE.{0,40}Terms of Use|Terms of Use.{0,40}CVE",
           "NVD": r"\bNVD\b", "GHSA": r"GitHub Advisory|GHSA"}
notice = rd("NOTICE-DATA")
print("  NOTICE-DATA carries:", {k: bool(re.search(v, notice, re.S)) for k, v in NOTICES.items()})
S = {"README Licensing": section(rd("README.md"), r"^## .*Licensing", r"^## "),
     "DATASHEET Distribution": section(rd("docs/DATASHEET.md"), r"^## Distribution & licence", r"^## "),
     "HF card (control)": section(rd("scripts/export_huggingface.py"), r"^## Licensing", r"^## ")}
miss = {}
for k, t in S.items():
    miss[k] = [n for n, rx in NOTICES.items() if not re.search(rx, t)]
    print(f"  {k}: missing {miss[k]}; says 'no row-level marker': {'no row-level marker' in t}")
J = json.loads(rd("data/incidents.json"))["incidents"]
led = [e for e in J if not any(s.startswith("HIAI-") for s in e["source_ids"])
       and any("hackingincidents.ai" in (r.get("url") or "") for r in e["references"])]
marked = sorted(e["id"] for e in led if e.get("content_license"))
print(f"  ledger-reference (non-HIAI) rows={len(led)}; with ANY content_license={len(marked)} {marked}")
for f in ("CITATION.cff", ".zenodo.json"):
    t = rd(f)
    print(f"  {f}: AIRI/Risk Navigator={bool(re.search(r'AI Risk Navigator|AIRI', t))} retired-word={'retired' in t.lower()} hackingincidents={'hackingincidents' in t} AIAAIC={'AIAAIC' in t} Apache={'Apache' in t}")
print(f"CLAIM R50 README_missing={miss['README Licensing']} DATASHEET_missing={miss['DATASHEET Distribution']} HFcard_missing={miss['HF card (control)']} ledger_rows={len(led)} marked={len(marked)}")
