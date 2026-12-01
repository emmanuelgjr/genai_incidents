"""R69: D165 label rules for AI-as-weapon rows (hackingincidents.ai, HIAI-*). Register figures are [A, board].
Independent route: own query on data + what the seed table does to a data-exfiltration row.
"""
import sys
from collections import Counter
import _v4lib as v

I = v.load()
H = [r for r in I if any(str(s).startswith("HIAI-") for s in v.L(r, "source_ids"))]
only = [r for r in H if all(str(s).startswith("HIAI-") for s in v.L(r, "source_ids"))]
nocode = [r for r in H if not (v.L(r, "owasp_llm") or v.L(r, "owasp_asi") or v.L(r, "mitre_atlas"))]
v.claim("R69", f"rows with an HIAI- id {len(H)} (HIAI-only {len(only)}); severity {dict(Counter(r.get('severity') for r in H))}; "
        f"no OWASP/ASI/ATLAS code {len(nocode)}; attack_vector other {sum(1 for r in H if r.get('attack_vector')=='other')}; "
        f"vectors {Counter(r.get('attack_vector') for r in H).most_common(6)}")
dx = [r for r in H if r.get("attack_vector") == "data-exfiltration"]
v.claim("R69", f"HIAI data-exfiltration rows {len(dx)}: labels {Counter((tuple(v.L(r,'owasp_llm')), tuple(v.L(r,'mitre_atlas'))) for r in dx).most_common(3)}")
v.show(dx[:4], ("owasp_llm", "mitre_atlas"))
sys.path.insert(0, str(v.ROOT / "scripts"))
import merge_and_dedupe as m
e = {"attack_vector": "data-exfiltration"}
m.seed_frameworks_from_vector(e)
m.fill_taxonomy(e)
v.claim("R69-fire", f"seed+fill for a codeless data-exfiltration row -> llm={e.get('owasp_llm')} atlas={e.get('mitre_atlas')}; "
        f"control (vector=other) -> {(lambda x: (m.seed_frameworks_from_vector(x), m.fill_taxonomy(x), x.get('owasp_llm'), x.get('mitre_atlas'))[2:])({'attack_vector':'other'})}")
