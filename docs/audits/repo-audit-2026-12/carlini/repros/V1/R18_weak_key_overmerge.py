"""R18: weak-key dedupe over-merges CVE-less rows (cve_disjoint vacuous on empty
cve_ids; fuzzy-title key truncates at 80 chars).

Independent route: my own synthetic pairs through dedupe_entries (normalize_entry
first, as main() does), each with a CONTROL that differs only in the property
under test:
  T1 title-prefix: two no-CVE rows whose normalised titles agree for 80 chars and
     then differ; control: they differ at char 60.  -> merged? / control merged?
  T2 same pair but each carrying a different CVE.     -> refused by cve_disjoint?
  T3 URL key: two no-CVE rows, different source families, sharing one round-up
     style digest URL (not registered as aggregate); control: same with the URL
     registered in AGGREGATE_URL_PATTERNS' shape (an OWASP round-up URL).
Corpus: count of surviving rows whose normalised title exceeds 80 chars, and
groups of surviving rows sharing an 80-char key.
"""
from __future__ import annotations

import sys
from collections import defaultdict

from _v1lib import REPO, load

sys.path.insert(0, str(REPO / "scripts"))
import merge_and_dedupe as m  # noqa: E402


def raw(sid, title, url, year=2025, cves=None):
    r = {"source_id": sid, "title": title, "year": year, "date": f"{year}-03-01",
         "description": "Synthetic V1 probe row describing an AI incident in enough words.",
         "references": [{"url": url, "title": "x"}]}
    if cves:
        r["cve_ids"] = cves
    return m.normalize_entry(r)


stem = "Researchers show that an enterprise LLM assistant integrated with workplace tools can be manipulated into "
a = stem + "leaking payroll records"
b = stem + "deleting calendar events"
print(f"[info] normalised lengths {len(m.title_key(a))}/{len(m.title_key(b))}; keys equal={m.title_key(a) == m.title_key(b)}")
s, _ = m.dedupe_entries([raw("V1-A", a, "https://a.example/1"), raw("V1-B", b, "https://b.example/2")])
a2 = "Short distinct " + a[15:]  # differs inside the first 80 chars
s_c, _ = m.dedupe_entries([raw("V1-A", a2, "https://a.example/1"), raw("V1-B", b, "https://b.example/2")])
print(f"CLAIM R18 T1 title-prefix (no CVE): {2}->{len(s)} rows; control (differ <80 chars): 2->{len(s_c)}")

s2, _ = m.dedupe_entries([raw("V1-A", a, "https://a.example/1", cves=["CVE-2025-0001"]),
                          raw("V1-B", b, "https://b.example/2", cves=["CVE-2025-0002"])])
print(f"CLAIM R18 T2 same pair with disjoint CVEs: 2->{len(s2)} rows (cve_disjoint guard)")

digest = "https://news.example.org/2025/03/this-week-in-ai-security"
s3, _ = m.dedupe_entries([raw("AIAAIC9001", "Chatbot leaks customer chats at retailer", digest),
                          raw("OECD-AIM-v1probe", "Hiring model rejects applicants by age", digest)])
og = "https://genai.owasp.org/2025/03/01/q1-exploit-round-up/"
s3c, _ = m.dedupe_entries([raw("AIAAIC9001", "Chatbot leaks customer chats at retailer", og),
                           raw("OECD-AIM-v1probe", "Hiring model rejects applicants by age", og)])
print(f"CLAIM R18 T3 shared unregistered digest URL, distinct titles, no CVE, two families: 2->{len(s3)}; "
      f"control (registered aggregate URL): 2->{len(s3c)}")

rows = load(REPO, "data/incidents.json")["incidents"]


def full_key(t):  # title_key without the [:80] cut
    import re
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", t.lower()).strip())


trunc = [r for r in rows if len(full_key(r["title"])) > 80]
raw80 = sum(1 for r in rows if len(r["title"]) > 80)
groups = defaultdict(list)
for r in rows:
    groups[m.title_key(r["title"])].append(r)
multi = {k: v for k, v in groups.items() if len(v) > 1}
by_trunc = {k: v for k, v in multi.items() if len({full_key(x["title"]) for x in v}) > 1}
nocve = {k: v for k, v in by_trunc.items() if sum(1 for x in v if not x.get("cve_ids")) >= 2}
print(f"CLAIM R18 corpus: rows={len(rows)} titles whose normalised form exceeds 80 chars (key is a prefix)="
      f"{len(trunc)} ({100*len(trunc)/len(rows):.1f}%) [raw title >80 chars={raw80}]; title_key groups >1 row="
      f"{len(multi)}; groups that collide ONLY because of the 80-char cut={len(by_trunc)}; of those with >=2 "
      f"no-CVE members={len(nocve)}")
for k, v in list(by_trunc.items())[:3]:
    print(f"   e.g. {[x['id'] for x in v]} cves={[len(x.get('cve_ids') or []) for x in v]}")
