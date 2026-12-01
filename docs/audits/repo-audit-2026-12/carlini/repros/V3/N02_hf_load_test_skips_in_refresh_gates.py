"""N02: the D182 Hugging Face load test (tests/test_hf_load_dataset.py) skips SILENTLY in
every pytest gate except validate.yml. It imports `datasets` via pytest.importorskip unless
REQUIRE_DATASETS=1; only validate.yml installs `datasets` and sets that variable. The
auto-refresh, atlas-refresh and cve-enrich "hard gates" (and huggingface.yml, which pushes
to the Hub, runs no test at all) do neither, so the check that a new data shape still loads
through load_dataset cannot fail in the jobs that create new data shapes. (At refresh run
46264449111 the test did not exist yet; the next refresh run's skip count will rise by 3.)

Independent route: (1) YAML: for every job that runs pytest, does it install `datasets`
and set REQUIRE_DATASETS=1? (2) execute the test file in an environment shaped like the
refresh job (no `datasets` installed, no REQUIRE_DATASETS) with -rs and count skips.
Fire-proof: the same run with REQUIRE_DATASETS=1 must FAIL (ImportError), proving the
guard is real where it is required, and that the skip is the only thing hiding it.
Precondition: `datasets` is NOT importable in the interpreter used (checked and printed).
"""
import glob, importlib.util, os, re, subprocess, sys
import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))


def run(env_extra):
    env = {k: v for k, v in os.environ.items() if k != "REQUIRE_DATASETS"}
    env.update(env_extra)
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-rs", "-p", "no:cacheprovider",
                        "tests/test_hf_load_dataset.py"], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=env)
    lines = r.stdout.strip().splitlines()
    return r.returncode, [l for l in lines if l.startswith("SKIPPED")], lines[-1] if lines else ""


def main():
    have = importlib.util.find_spec("datasets") is not None
    print("datasets importable here:", have)
    gates = {}
    for p in sorted(glob.glob(os.path.join(ROOT, ".github/workflows/*.yml"))):
        wf = yaml.safe_load(open(p, encoding="utf-8"))
        for jn, j in wf["jobs"].items():
            steps = j.get("steps", [])
            if not any(re.search(r"^\s*pytest\b", str(s.get("run", "")), re.M) for s in steps):
                continue
            txt = str(steps)
            gates[f"{os.path.basename(p)}:{jn}"] = {"installs_datasets": "datasets" in txt and "pip install" in txt,
                                                     "REQUIRE_DATASETS": "REQUIRE_DATASETS" in txt}
    print("pytest gates:", gates)
    rc, sk, tail = run({})
    print("refresh-shaped env:", rc, tail, sk)
    frc, _, ftail = run({"REQUIRE_DATASETS": "1"})
    print("FIRE REQUIRE_DATASETS=1:", frc, ftail)
    blind = [g for g, v in gates.items() if not v["REQUIRE_DATASETS"]]
    print(f"CLAIM N02 pytest_gates={len(gates)} gates_where_hf_load_test_can_skip={blind} "
          f"skips_in_refresh_shaped_env={sum(int(re.search(r'\[(\d+)\]', s).group(1)) for s in sk) if not have else 'n/a(datasets installed)'} required_mode_rc={frc}")


if __name__ == "__main__":
    main()
