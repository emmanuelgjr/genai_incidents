"""R14: the refresh / atlas-refresh / cve-enrich "hard gate" runs pytest on a shallow,
dirty checkout and tests skip silently.

Independent route:
 (1) parse the three workflows: for the job that runs pytest, read the checkout step's
     fetch-depth (absent => 1, i.e. shallow) and whether the pytest command prints skip
     reasons (-r containing s, or -ra);
 (2) read the pytest summary lines from the API logs of refresh run 46264449111 and of the
     validate run for 33302858 (46443020615), and compare;
 (3) make my own `git clone --depth 1` of the worktree and run the history-dependent test
     files with -rs, so the skip IDENTITIES are measured, not inferred.

Fire-proof: run step (3) on a full-history clone (--full-dir) -> the same files report 0
skips. Usage:
  python R14_refresh_gate_shallow_skips.py --shallow-dir=<new dir> [--full-dir=<full clone>]
"""
import json, subprocess, sys, os, re, shutil
import yaml

REPO = "emmanuelgjr/genai_incidents"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))
FILES = ["tests/test_release_label.py", "tests/test_precision_audit.py", "tests/test_resolve_id_status.py"]


def arg(name):
    return next((a.split("=", 1)[1] for a in sys.argv if a.startswith(f"--{name}=")), None)


def static():
    out = {}
    for wf_name in ("auto-refresh.yml", "atlas-refresh.yml", "cve-enrich.yml", "validate.yml"):
        wf = yaml.safe_load(open(os.path.join(ROOT, ".github/workflows", wf_name), encoding="utf-8"))
        for jname, job in wf["jobs"].items():
            steps = job.get("steps", [])
            py = [s["run"] for s in steps if "run" in s and re.search(r"^\s*pytest\b", s["run"], re.M)]
            if not py:
                continue
            co = [s for s in steps if str(s.get("uses", "")).startswith("actions/checkout")]
            depth = (co[0].get("with") or {}).get("fetch-depth", 1) if co else None
            shows_skips = bool(re.search(r"-r[a-zA-Z]*[as]", py[0]))
            out[f"{wf_name}:{jname}"] = {"fetch_depth": depth, "pytest": py[0].strip(), "prints_skips": shows_skips}
    return out


def log_summary(run_id):
    log = subprocess.run(["gh", "run", "view", str(run_id), "-R", REPO, "--log"], capture_output=True,
                         text=True, encoding="utf-8", errors="replace").stdout
    return sorted(set(m.group(0) for m in re.finditer(r"\d+ passed[^\n]*?in [\d.]+s", log)))


def run_pytest(d):
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-rs", "-p", "no:cacheprovider"] + FILES,
                       cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace")
    skips = [l for l in r.stdout.splitlines() if l.startswith("SKIPPED")]
    tail = [l for l in r.stdout.splitlines() if " passed" in l or " skipped" in l][-1:]
    return skips, tail


def main():
    st = static()
    for k, v in st.items():
        print(k, v)
    shallow_gates = [k for k, v in st.items() if v["fetch_depth"] != 0 and not k.startswith("validate")]
    silent = [k for k, v in st.items() if not v["prints_skips"]]
    print("refresh run 46264449111:", log_summary(46264449111))
    print("validate run 46443020615 (33302858):", log_summary(46443020615))
    sd = arg("shallow-dir")
    nskip = None
    if sd:
        if not os.path.exists(sd):
            subprocess.run(["git", "clone", "-q", "--depth", "1", "file:///" + ROOT.replace("\\", "/"), sd], check=True)
        depth = subprocess.run(["git", "rev-list", "--count", "HEAD"], cwd=sd, capture_output=True, text=True).stdout.strip()
        skips, tail = run_pytest(sd)
        nskip = len(skips)
        print(f"shallow clone commits={depth}:", tail)
        for s in skips:
            print("  ", s[:200])
        # 6th skip: the refresh job runs pytest AFTER rebuilding, so data/incidents.json is
        # dirty there by construction. Data edit in the SCRATCH clone only: append one newline,
        # run the corpus-flip tests with -rs, then restore with git checkout.
        p = os.path.join(sd, "data", "incidents.json")
        with open(p, "ab") as f:
            f.write(b"\n")
        try:
            r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-rs", "-p", "no:cacheprovider",
                                "tests/test_check_corpus_flips.py"], cwd=sd, capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            dirty = [l for l in r.stdout.splitlines() if l.startswith("SKIPPED")]
            print("dirty-tree run:", dirty, r.stdout.strip().splitlines()[-1])
            nskip += len(dirty)
        finally:
            subprocess.run(["git", "checkout", "--", "data/incidents.json"], cwd=sd, check=True)
    fd = arg("full-dir")
    if fd:
        skips, tail = run_pytest(fd)
        print(f"FIRE full-history clone {fd}: skips={len(skips)}", tail)
    print(f"CLAIM R14 shallow_pytest_gates={len(shallow_gates)} {shallow_gates} gates_without_skip_report={len(silent)} "
          f"history_skips_in_depth1_clone={nskip}")


if __name__ == "__main__":
    main()
