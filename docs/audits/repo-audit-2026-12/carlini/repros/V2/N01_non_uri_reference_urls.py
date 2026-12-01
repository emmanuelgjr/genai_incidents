"""N01 repro (verifier V2, new): reference URLs exported as STIX `external_references[].url` are not URIs
(raw non-ASCII IRIs and embedded whitespace; U+FFFD is also counted and was 0 at 33302858).

Route: scans the published STIX bundle's external_references urls with RFC 3986 character rules (no validator
library), and separately scans data/incidents.json `references[].url` on standing rows, so the defect is located
in the data (not introduced by the exporter). The reference stix2-validator's count of "is not a 'uri'" errors on
the full bundle is reported by R04_stix_validity.py and should be of the same order.

Usage: python -I N01_non_uri_reference_urls.py <bundle.json> <data/incidents.json>
Fire input (no-defect): urls that are all ASCII with no whitespace (percent-encoded IRIs) -> every count 0.
Self-test below runs on a synthetic control and prints its result first.
"""
import json
import re
import sys

ALLOWED = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:[A-Za-z0-9\-._~:/?#\[\]@!$&'()*+,;=%]*$")


def classify(u):
    out = set()
    if "�" in u:
        out.add("U+FFFD")
    if any(ord(c) > 127 for c in u):
        out.add("non_ascii")
    if any(c.isspace() for c in u):
        out.add("whitespace")
    if not ALLOWED.match(u):
        out.add("not_rfc3986")
    return out


def tally(urls):
    c = {"U+FFFD": 0, "non_ascii": 0, "whitespace": 0, "not_rfc3986": 0}
    for u in urls:
        for k in classify(u):
            c[k] += 1
    return c


ctrl_bad = ["https://x.de/a/massen�berwachung.html", "https://x.de/a b"]
ctrl_good = ["https://x.de/a/massen%C3%BCberwachung.html", "https://x.de/a%20b"]
print(f"CLAIM N01 selftest bad={tally(ctrl_bad)} good={tally(ctrl_good)}")

with open(sys.argv[1], encoding="utf-8") as f:
    objs = json.load(f)["objects"]
burls = [r["url"] for o in objs for r in o.get("external_references", []) if "url" in r]
bad_objs = {o["x_incident_id"] for o in objs if o["type"] == "x-genai-incident"
            and any(classify(r["url"]) for r in o["external_references"] if "url" in r)}
print(f"CLAIM N01 bundle_urls={len(burls)} {tally(burls)} incident_sdos_affected={len(bad_objs)}")

with open(sys.argv[2], encoding="utf-8") as f:
    rows = json.load(f)["incidents"]
stand = [r for r in rows if r.get("status") not in ("retracted", "unverified")]
durls = [(r["id"], ref["url"]) for r in stand for ref in (r.get("references") or []) if ref.get("url")]
t = tally([u for _, u in durls])
fffd = sorted({i for i, u in durls if "�" in u})
print(f"CLAIM N01 data_standing_ref_urls={len(durls)} {t} rows_with_U+FFFD={len(fffd)} first={fffd[:10]}")
for i, u in [(i, u) for i, u in durls if "�" in u][:3]:
    print(f"CLAIM N01 example {i} {ascii(u)}")
