"""R35: quality_tier is claimed to identify human/assisted review; it does not.
R36: bulk OECD AIM rows are 'reviewed'/'high' because the 'OECD-' prefix matches before the bulk rule.
Independent route: run the REAL _classify_quality_tier on each row's source_ids (no override applied) and
compare with the stored tier; join the override file by source_id; read the doc lines that make the claim.
"""
import json, re, sys
from collections import Counter
import _v4lib as v

sys.path.insert(0, str(v.ROOT / "scripts"))
import merge_and_dedupe as m

I = v.load()
ST = [r for r in I if r.get("status") not in v.NOT_STANDING]
ov = json.loads((v.ROOT / "data/curation_overrides.json").read_text(encoding="utf-8"))["overrides"]
LABELS = {"attack_vector", "severity", "owasp_llm", "owasp_asi", "mitre_atlas", "mitre_atlas_tactics",
          "nist_ai_rmf", "corpus", "owasp_dsgai", "maestro_layers"}
qt_ov = {k: o for k, o in ov.items() if "quality_tier" in o}
qt_ov_label = [k for k, o in qt_ov.items() if LABELS & set(o)]

# ---- R35
rev = [r for r in ST if r.get("quality_tier") == "reviewed"]
by_rule = [r for r in rev if m._classify_quality_tier({"source_ids": v.L(r, "source_ids"), "cvss_score": r.get("cvss_score"),
                                                       "mitigations": r.get("mitigations")}) == "reviewed"]
touched = [r for r in rev if any(s in ov for s in v.L(r, "source_ids"))]
v.claim("R35", f"standing={len(ST)}; reviewed={len(rev)}; reviewed by source-id rule alone={len(by_rule)}; "
        f"reviewed rows with ANY override key={len(touched)}; overrides setting quality_tier={len(qt_ov)}, of which touch a label field={len(qt_ov_label)}")
print("  rule-reviewed rows by class:", Counter(v.src_class(r) for r in by_rule).most_common())
for p, rx in (("README.md", r"human/assisted-reviewed"), ("docs/DATASHEET.md", r"human/assisted|human review"),
              ("scripts/export_huggingface.py", r"maintainer-reviewed|without individual review"), ("docs/DATA_DICTIONARY.md", r"^\| `quality_tier`")):
    for ln, t in v.grep_line(v.ROOT / p, rx):
        print(f"  doc: {p}:{ln}: {t.strip()[:150]}")
# fire-proof: a row class where quality_tier DOES reflect a human decision -> rows matched by a quality_tier override
hum = [r for r in ST if any(s in qt_ov for s in v.L(r, "source_ids"))]
v.claim("R35-fire", f"rows matched by a quality_tier override (the class where the claim holds) = {len(hum)}; "
        f"share of 'reviewed'+'curated' standing rows that are such = {len(hum)}/{sum(1 for r in ST if r.get('quality_tier') in ('reviewed','curated'))}")

# ---- R36
for ln, t in v.grep_line(v.ROOT / "scripts/merge_and_dedupe.py", r'"OECD-",|"OECD-AIM-", "CVE-"|auto``\s+—|OECD AIM, promptfoo'):
    print(f"  code: scripts/merge_and_dedupe.py:{ln}: {t.strip()}")
oecd_ids = [r for r in I if any(s.startswith("OECD-AIM-") for s in v.L(r, "source_ids"))]
single_oecd = [r for r in I if v.L(r, "source_ids") and all(s.startswith("OECD-") for s in v.L(r, "source_ids"))]
v.claim("R36", f"rows with an OECD-AIM- source id={len(oecd_ids)}, reviewed={sum(1 for r in oecd_ids if r.get('quality_tier')=='reviewed')}; "
        f"OECD-only rows={len(single_oecd)}, reviewed&high={sum(1 for r in single_oecd if r.get('quality_tier')=='reviewed' and r.get('confidence')=='high')}, "
        f"of which single-id={sum(1 for r in single_oecd if len(v.L(r,'source_ids'))==1 and r.get('quality_tier')=='reviewed' and r.get('confidence')=='high')}")
print("  OECD-only tiers:", Counter(r.get("quality_tier") for r in single_oecd), Counter(r.get("confidence") for r in single_oecd))
a = m._classify_quality_tier({"source_ids": ["OECD-AIM-12345"]})
b = m._classify_quality_tier({"source_ids": ["AIAAIC1234"]})
c = m._classify_quality_tier({"source_ids": ["PROMPTFOO-x"]})
v.claim("R36-fire", f"_classify_quality_tier(OECD-AIM-12345)={a} (docstring says auto); controls AIAAIC1234={b}, PROMPTFOO-x={c}; "
        f"_derive_confidence(reviewed,1 src)={m._derive_confidence({'quality_tier': a, 'source_ids': ['OECD-AIM-1']})}")
# mutation in memory: drop "OECD-" from the curated tuple by evaluating the same body with the prefix removed is
# not possible without editing; instead show the bulk branch WOULD classify it auto when reached:
print("  bulk branch reachability: 'OECD-AIM-12345'.startswith('OECD-')=", "OECD-AIM-12345".startswith("OECD-"),
      "-> curated-prefix branch returns before the bulk test")
