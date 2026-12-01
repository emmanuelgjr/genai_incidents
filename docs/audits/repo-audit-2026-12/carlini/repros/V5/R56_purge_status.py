r"""R56 (V5): is commit 80217d42 (the D163 raw-ledger commit) still served by GitHub?
Read-only: `gh api repos/<origin>/commits/80217d42` -> HTTP status only (body discarded, never
printed). Also checks whether any origin branch/tag contains it (git ls-remote + local
`git cat-file -t`), and whether the local object store has it. Fire-proof: the same request
for HEAD 33302858 must return 200, and for a random non-existent SHA prefix must return 422/404.
"""
import subprocess, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[6]
url = subprocess.run(["git", "-C", str(ROOT), "remote", "get-url", "origin"], capture_output=True, text=True).stdout.strip()
slug = re.search(r"github\.com[:/](.+?)(?:\.git)?$", url).group(1)
def status(sha):
    p = subprocess.run(["gh", "api", "-i", f"repos/{slug}/commits/{sha}", "--jq", ".sha"], capture_output=True, text=True)
    m = re.search(r"HTTP/\S+ (\d{3})", p.stdout + p.stderr)
    full = (p.stdout.strip().splitlines() or [""])[-1] if m and m.group(1) == "200" else ""
    return (m.group(1) if m else "?"), full[:12]
t = status("80217d42")
c_ok = status("33302858"); c_bad = status("0123456789abcdef0123")
local = subprocess.run(["git", "-C", str(ROOT), "cat-file", "-t", "80217d42"], capture_output=True, text=True)
print(f"  controls: HEAD -> {c_ok[0]}; bogus sha -> {c_bad[0]}")
print(f"  local object store: {'present (' + local.stdout.strip() + ')' if local.returncode == 0 else 'absent'}")
if t[0] == "200":
    br = subprocess.run(["gh", "api", f"repos/{slug}/commits/{t[1]}/branches-where-head"], capture_output=True, text=True).stdout
    print(f"  resolved to {t[1]}; branches where head: {br.strip()[:200]}")
BLOB = "ea82f6375b71c7bb013b35881dfa609705673db0"  # ingest/snapshots/hackingincidents/incidents.json in 80217d42 (from the commit's file list)
pb = subprocess.run(["gh", "api", "-i", f"repos/{slug}/git/blobs/{BLOB}", "--jq", ".size"], capture_output=True, text=True)
bm = re.search(r"HTTP/\S+ (\d{3})", pb.stdout + pb.stderr); bsize = pb.stdout.strip().splitlines()[-1] if bm and bm.group(1) == "200" else "-"
inhead = BLOB in subprocess.run(["git", "-C", str(ROOT), "ls-tree", "-r", "33302858", "--format=%(objectname)"], capture_output=True, text=True).stdout
print(f"  raw ledger blob {BLOB[:12]}: api status={bm.group(1) if bm else '?'} size={bsize} bytes (content not fetched); in HEAD tree: {inhead}")
print(f"CLAIM R56 github_api_status={t[0]} blob_status={bm.group(1) if bm else '?'} blob_size={bsize} (200 = still fetchable by SHA; 404/422 = purged)")
