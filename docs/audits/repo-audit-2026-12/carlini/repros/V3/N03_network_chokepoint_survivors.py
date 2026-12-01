"""N03: tests/test_network_chokepoint.py (enforcer of record for invariant 5, "all HTTP(S)
fetching goes through ingest/common.py") matches call targets in a fixed
NETWORK_CALL_TARGETS set resolved through IMPORT bindings only. Measured result: its AST
enforcer (test_no_network_fetch_calls_outside_the_chokepoint) misses urllib3,
urllib.request.OpenerDirector().open, an assignment alias of urlopen, aiohttp,
socket.socket().connect and `curl` via subprocess. The first three are caught only
INCIDENTALLY by the literal-grep inventory test (the probe text contains "urllib"); aiohttp,
socket.socket().connect and subprocess curl survive the whole file. (socket.create_connection
IS in the target set, so socket.socket().connect is the same egress by another spelling.)

Independent route: plant one probe file per case as NEW files under scripts/ in a scratch
clone (--clone=DIR); the probes are never executed (the test only parses them). Run the
test file with each probe present; restore by deleting the probe. Current-tree check:
grep scripts/ and ingest/ (excluding the chokepoint module, which is never opened) for
those libraries, so the finding is "guard gap", not "violation present".
Fire-proof: a probe using `requests.get(u)` (an enumerated target) must make the test FAIL.
"""
import os, subprocess, sys

PROBES = {
    "urllib3": "import urllib3\n\n\ndef f(u):\n    return urllib3.PoolManager().request('GET', u)\n",
    "aiohttp": "import aiohttp\n\n\nasync def f(u):\n    async with aiohttp.ClientSession() as s:\n        return await s.get(u)\n",
    "opener_director": "import urllib.request\n\n\ndef f(u):\n    o = urllib.request.OpenerDirector()\n    o.add_handler(urllib.request.HTTPSHandler())\n    return o.open(u)\n",
    "assign_alias": "import urllib.request\n\nfetch = urllib.request.urlopen\n\n\ndef f(u):\n    return fetch(u)\n",
    "socket_connect": "import socket\n\n\ndef f(h):\n    s = socket.socket()\n    s.connect((h, 443))\n    return s\n",
    "curl_subprocess": "import subprocess\n\n\ndef f(u):\n    return subprocess.run(['curl', '-s', u], capture_output=True).stdout\n",
    "FIRE_requests_get": "import requests\n\n\ndef f(u):\n    return requests.get(u)\n",
}


def main():
    c = next(a.split("=", 1)[1] for a in sys.argv if a.startswith("--clone="))
    res = {}
    for name, body in PROBES.items():
        p = os.path.join(c, "scripts", f"zz_v3_probe_{name}.py")
        open(p, "w", encoding="utf-8", newline="\n").write(body)
        try:
            r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                                "-rf", "tests/test_network_chokepoint.py"], cwd=c, capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            failed = [l.split("::")[-1].split(" ")[0] for l in r.stdout.splitlines() if l.startswith("FAILED")]
            res[name] = (r.returncode, r.stdout.strip().splitlines()[-1] + f" failed={failed}")
        finally:
            os.remove(p)
    for k, v in res.items():
        print(f"{k:18} rc={v[0]} {v[1]}  -> {'CAUGHT' if v[0] else 'SURVIVED'}")
    print("clone porcelain:", subprocess.run(["git", "status", "--porcelain"], cwd=c, capture_output=True,
                                             text=True).stdout.strip() or "clean")
    print("CLAIM N03 " + " ".join(f"{k}={'CAUGHT' if v[0] else 'SURVIVED'}" for k, v in res.items()))


if __name__ == "__main__":
    main()
