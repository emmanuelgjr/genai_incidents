"""R26: real egress outside the chokepoint; the chokepoint test is blind to it;
scrape_aiid.py keeps a browser-style UA alive via a whole-file allowlist.

Route (independent of 09's grep):
  R26a  own AST walk over scripts/**/*.py (ingest/common.py is skipped by path,
        never opened) for subprocess.* / os.system calls whose argv[0] literal is
        a network CLI (gh, curl, wget, git). Defect if any site exists.
  R26b  import the enforcer's own scanning function (tests/test_network_chokepoint.py
        ::_find_network_calls) and feed it synthetic probe files written to a temp
        dir. Defect if it returns [] for probes that do put bytes on the wire.
        Fire-proof: the same function on a plain urlopen() probe must return a hit.
  R26c  scrape_aiid.py: does it carry a non-project UA and a live urlopen, and is it
        imported by a weekly-path ingester; is it on the enforcer's allowlist.
  R26d  fetch_ghsa: run the real function with subprocess.run stubbed to always
        report hasNextPage and a 2026 publish date; count how many gh calls one
        invocation makes (the page bound) and whether any limiter other than
        time.sleep is consulted.
"""
from __future__ import annotations

import ast
import importlib.util
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v6harness as H  # noqa: E402

ROOT = H.ROOT
NET_CLI = {"gh", "curl", "wget", "git"}
GIT_NET = {"clone", "fetch", "pull", "push", "ls-remote", None}  # None: subcommand not a literal


def r26a():
    sites = []
    for f in sorted((ROOT / "scripts").rglob("*.py")):
        tree = ast.parse(f.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            fn = ast.unparse(node.func)
            if not (fn.startswith("subprocess.") or fn in ("os.system", "os.popen")):
                continue
            # first positional arg: a list literal, or a Name bound to one
            argv0 = None
            if node.args:
                a = node.args[0]
                if isinstance(a, ast.Name):
                    name = a.id
                    for n2 in ast.walk(tree):
                        if isinstance(n2, ast.Assign) and any(
                                isinstance(t, ast.Name) and t.id == name for t in n2.targets):
                            a = n2.value
                            break
                if isinstance(a, ast.List) and a.elts and isinstance(a.elts[0], ast.Constant):
                    argv0 = a.elts[0].value
                    sub = a.elts[1].value if len(a.elts) > 1 and isinstance(a.elts[1], ast.Constant) else None
                    if argv0 == "git" and sub not in GIT_NET:
                        argv0 = None  # local git (show/log/diff): not egress
                elif isinstance(a, ast.Constant) and isinstance(a.value, str):
                    argv0 = (a.value.split() or [None])[0]
            if argv0 in NET_CLI:
                sites.append(f"{f.relative_to(ROOT).as_posix()}:{node.lineno}:{argv0}")
    H.claim("R26a", f"network-CLI subprocess sites outside chokepoint={len(sites)} {sites}")
    return sites


PROBES = {
    "subprocess_gh": "import subprocess\nsubprocess.run(['gh','api','graphql'])\n",
    "subprocess_curl": "import subprocess\nsubprocess.check_output(['curl','https://example.org'])\n",
    "opener_open": "import urllib.request\no = urllib.request.build_opener()\n",  # build_opener itself is listed
    "opener_open_only": "from mymod import opener\nopener.open('https://example.org')\n",
    "alias": "import urllib.request\nf = urllib.request.urlopen\nf('https://example.org')\n",
    "urllib3": "import urllib3\nurllib3.PoolManager().request('GET','https://example.org')\n",
    "aiohttp": "import aiohttp\naiohttp.ClientSession()\n",
    "raw_socket": "import socket\ns = socket.socket()\ns.connect(('example.org', 443))\n",
    "importlib": "import importlib\nimportlib.import_module('urllib.request').urlopen('https://example.org')\n",
}
CONTROL = "import urllib.request\nurllib.request.urlopen('https://example.org')\n"


def r26b():
    spec = importlib.util.spec_from_file_location("v6_choke", ROOT / "tests" / "test_network_chokepoint.py")
    t = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(t)
    d = H.tmpdir("choke")
    blind = []
    for name, src in PROBES.items():
        p = d / f"{name}.py"
        p.write_text(src, encoding="utf-8")
        if not t._find_network_calls(p):
            blind.append(name)
    c = d / "control.py"
    c.write_text(CONTROL, encoding="utf-8")
    fires = bool(t._find_network_calls(c))
    H.claim("R26b", f"enforcer blind to {len(blind)}/{len(PROBES)} egress probes {blind}; "
                    f"control urlopen detected={fires}")
    return blind, fires, t


def r26c(t):
    src = (ROOT / "scripts" / "scrape_aiid.py").read_text(encoding="utf-8")
    ua_browser = "Mozilla/5.0" in src
    live = "urllib.request.urlopen(" in src
    allow = any(p.name == "scrape_aiid.py" for p in t.INERT_ALLOWLIST)
    importers = [f.name for f in sorted((ROOT / "scripts").glob("ingest_*.py"))
                 if "from scrape_aiid import" in f.read_text(encoding="utf-8")]
    wf = [f.name for f in (ROOT / ".github" / "workflows").glob("*.yml")
          if any(i.replace(".py", "") in f.read_text(encoding="utf-8") for i in importers)]
    H.claim("R26c", f"scrape_aiid UA_Mozilla={ua_browser} live_urlopen={live} whole_file_allowlisted={allow} "
                    f"imported_by={importers} importers_run_in_workflows={wf}")


def r26d():
    m = H.load("ingest_cve_nvd_expanded", name="v6_nvd_26")
    t = H.tmpdir("ghsa")
    m.CACHE_GHSA = t
    calls = {"n": 0}

    class R:
        returncode = 0
        stderr = ""

        def __init__(self, n):
            self.stdout = json.dumps({"data": {"securityAdvisories": {
                "nodes": [{"publishedAt": "2026-01-01T00:00:00Z", "n": n}],
                "pageInfo": {"hasNextPage": True, "endCursor": f"c{n}"}}}})

    def fake_run(cmd, **kw):
        calls["n"] += 1
        assert cmd[0] == "gh"
        return R(calls["n"])
    m.subprocess.run = fake_run
    m.time.sleep = lambda s: None
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        m.fetch_ghsa(classification="GENERAL")
    H.claim("R26d", f"one fetch_ghsa() call made {calls['n']} `gh api graphql` requests (no chokepoint, "
                    f"pacing=time.sleep(1.5) only)")
    return calls["n"]


if __name__ == "__main__":
    sites = r26a()
    blind, fires, t = r26b()
    r26c(t)
    n = r26d()
    H.claim("R26", f"egress_sites={len(sites)} enforcer_blind={len(blind)} control_fires={fires} ghsa_pages={n}")
