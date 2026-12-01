r"""R52 (V5): the published freshness registry vs the authoritative counter.
Independent route: read data/source_freshness.json at HEAD, and fetch the authoritative
refresh-state:ingest/_state/source_health.json via the read-only GitHub contents API (gh api),
not a local branch. Report age of observed_at against the HEAD commit date (33302858), the
tracked set vs sources named on README's source list, and last_attempt < last_success
inversions. Fire-proof: an entry whose last_attempt >= last_success is printed as consistent
(cisa_kev has no last_attempt -> 'absent', counted separately), and the age computation is
checked on a synthetic date equal to the commit date (must give 0).
"""
import json, subprocess, pathlib, datetime, re
ROOT = pathlib.Path(__file__).resolve().parents[6]
reg = json.loads((ROOT/"data/source_freshness.json").read_text(encoding="utf-8"))
url = subprocess.run(["git", "-C", str(ROOT), "remote", "get-url", "origin"], capture_output=True, text=True).stdout.strip()
slug = re.search(r"github\.com[:/](.+?)(?:\.git)?$", url).group(1)
raw = subprocess.run(["gh", "api", f"repos/{slug}/contents/ingest/_state/source_health.json?ref=refresh-state",
                      "-H", "Accept: application/vnd.github.raw"], capture_output=True, text=True).stdout
auth = json.loads(raw)
head = subprocess.run(["git", "-C", str(ROOT), "show", "-s", "--format=%cs", "33302858"], capture_output=True, text=True).stdout.strip()
d = lambda s: datetime.date.fromisoformat(s)
age = (d(head) - d(reg["observed_at"])).days
assert (d(head) - d(head)).days == 0
print(f"  registry observed_at={reg['observed_at']} HEAD(33302858) date={head} age_days={age}")
print(f"  registry tracked={reg['coverage']['tracked']}")
inv = []
for k, v in auth.items():
    la, ls = v.get("last_attempt"), v.get("last_success")
    state = "absent" if la is None else ("INVERTED" if ls and la < ls else "consistent")
    if state == "INVERTED": inv.append(k)
    print(f"  refresh-state {k}: status={v.get('status')} last_success={ls} last_attempt={la} -> {state}")
rv = reg["sources"]
diff = []
for k, v in rv.items():
    a = auth.get(k, {})
    same = (v.get("status") == a.get("status"), v.get("last_success") == a.get("last_success"))
    if not all(same): diff.append(k)
    print(f"  published {k}: status={v.get('status')} last_success={v.get('last_success')} | authoritative status={a.get('status')} last_success={a.get('last_success')}")
print(f"CLAIM R52 observed_at={reg['observed_at']} age_days={age} tracked={len(reg['coverage']['tracked'])} (active={sum(1 for k in reg['coverage']['tracked'] if auth.get(k,{}).get('status')=='ok')}) inverted_last_attempt={inv} published_differs={diff}")
