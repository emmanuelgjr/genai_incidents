r"""N04 (V5, new): SOURCE_LICENSES §1.9 says the hackingincidents raw download "is never stored in
the repository"; is a blob of the raw download's stated size served from this repository?
Route: extract the claim and the stated raw byte size from §1.9; take commit 80217d42's file
list from the read-only GitHub API (names/sizes only), find ingest/snapshots/hackingincidents/
incidents.json there, and request that blob's size via `gh api .../git/blobs/<sha> --jq .size`
(content discarded, never printed). Compare with the stripped snapshot at HEAD.
Fire-proof: the HEAD snapshot's blob must NOT equal the stated raw size (else the comparison
cannot discriminate raw from stripped).
"""
import re, json, subprocess, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[6]
sl = (ROOT/"docs/SOURCE_LICENSES.md").read_text(encoding="utf-8"); s = sl[sl.index("### 1.9 "):]; s = s[:s.index("\n### ", 5)]
claim = bool(re.search(r"raw download is never stored in the repository", s))
size = int(re.search(r"298 rows, ([\d,]+) bytes", s).group(1).replace(",", ""))
url = subprocess.run(["git", "-C", str(ROOT), "remote", "get-url", "origin"], capture_output=True, text=True).stdout.strip()
slug = re.search(r"github\.com[:/](.+?)(?:\.git)?$", url).group(1)
files = json.loads(subprocess.run(["gh", "api", f"repos/{slug}/commits/80217d42", "--jq", "[.files[]|{filename,sha}]"], capture_output=True, text=True).stdout)
sha = next(f["sha"] for f in files if f["filename"] == "ingest/snapshots/hackingincidents/incidents.json")
served = int(subprocess.run(["gh", "api", f"repos/{slug}/git/blobs/{sha}", "--jq", ".size"], capture_output=True, text=True).stdout.strip() or -1)
headsize = (ROOT/"ingest/snapshots/hackingincidents/incidents.json").stat().st_size
print(f"  claim present: {claim}; stated raw size: {size}; HEAD stripped snapshot size: {headsize} (fire-proof differs: {headsize != size})")
print(f"CLAIM N04 blob_in_80217d42_served_size={served} equals_stated_raw_size={served == size}")
