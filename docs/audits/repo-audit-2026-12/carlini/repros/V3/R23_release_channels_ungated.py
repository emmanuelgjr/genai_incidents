"""R23: release channels publish with no CI precondition; a missing HF token yields a green
run that published nothing; the wheel smoke test never installs the wheel.

Independent route:
 (a) YAML: for publish.yml, huggingface.yml, release-assets.yml list jobs with `needs:` and
     any step running pytest / validate / checking validate's status;
 (b) API: the `pypi` environment's protection rules and branch policy;
 (c) EXECUTE huggingface.yml's own "Build and push dataset" run-block (extracted from the
     YAML) under bash with HF_TOKEN="" and `python` replaced by a shell function that only
     echoes (no network, no export) -> exit code of the step as written;
 (d) MUTATION in a scratch clone (--clone=DIR): exclude src/genai_incidents/data/** from the
     wheel in pyproject.toml (patch text below), then run validate.yml's own smoke-step
     command (`python -m build --wheel`, --no-isolation to avoid network) and list the
     wheel: the smoke step's command succeeds on a wheel that carries no data.
     Patch applied (data edit to pyproject.toml in the scratch clone only):
       after the line `packages = ["src/genai_incidents"]` insert
       `exclude = ["src/genai_incidents/data/**"]`
     The clone is restored with `git checkout -- pyproject.toml` and `git clean -fdq dist build`.

Fire-proof (--fire): (c) on a corrected block that `exit 1`s on an empty token -> rc 1;
(d) on the UNMUTATED clone the wheel carries the data files (so the listing would show it).
"""
import json, os, re, subprocess, sys, zipfile, glob, shutil
import yaml

REPO = "emmanuelgjr/genai_incidents"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))
BASH = shutil.which("bash")


def arg(n):
    return next((a.split("=", 1)[1] for a in sys.argv if a.startswith(f"--{n}=")), None)


def hf_block():
    wf = yaml.safe_load(open(os.path.join(ROOT, ".github/workflows/huggingface.yml"), encoding="utf-8"))
    return [s for s in wf["jobs"]["publish"]["steps"] if s.get("name") == "Build and push dataset"][0]["run"]


def run_block(block, token):
    script = 'python(){ echo "STUB python $*"; }\n' + block
    env = dict(os.environ, HF_TOKEN=token, HF_REPO="")
    r = subprocess.run([BASH, "-c", script], capture_output=True, text=True, env=env)
    return r.returncode, (r.stdout + r.stderr).strip().replace("\n", " | ")


def wheel_listing(clone):
    subprocess.run(["git", "clean", "-fdq", "dist", "build"], cwd=clone)
    r = subprocess.run([sys.executable, "-m", "build", "--wheel", "--no-isolation"], cwd=clone,
                       capture_output=True, text=True)
    whl = glob.glob(os.path.join(clone, "dist", "*.whl"))
    data = [n for n in zipfile.ZipFile(whl[0]).namelist() if "/data/" in n] if whl else None
    return r.returncode, data


def main():
    if "--fire" in sys.argv:
        fixed = re.sub(r'(::warning::[^\n]*\n)', r'\1            exit 1\n', hf_block(), count=1)
        print("FIRE corrected HF block, empty token ->", run_block(fixed, ""))
        c = arg("clone")
        if c:
            print("FIRE unmutated wheel: build rc, data files ->", wheel_listing(c))
            subprocess.run(["git", "clean", "-fdq", "dist", "build"], cwd=c)
        return
    gate = {}
    for n in ("publish.yml", "huggingface.yml", "release-assets.yml"):
        wf = yaml.safe_load(open(os.path.join(ROOT, ".github/workflows", n), encoding="utf-8"))
        txt = json.dumps(wf)
        gate[n] = {"needs": [j for j, d in wf["jobs"].items() if "needs" in d],
                   "runs_tests_or_checks_validate": bool(re.search(r"pytest|validate\.yml|scripts/validate\.py", txt))}
    envs = json.loads(subprocess.run(["gh", "api", f"repos/{REPO}/environments"], capture_output=True, text=True,
                                     check=True).stdout)["environments"]
    pypi = [e for e in envs if e["name"] == "pypi"][0]
    rc, out = run_block(hf_block(), "")
    print("HF block with empty token:", rc, out)
    wheel = None
    c = arg("clone")
    if c:
        p = os.path.join(c, "pyproject.toml")
        src = open(p, encoding="utf-8").read()
        anchor = 'packages = ["src/genai_incidents"]\n'
        assert anchor in src
        open(p, "w", encoding="utf-8", newline="\n").write(src.replace(anchor, anchor + 'exclude = ["src/genai_incidents/data/**"]\n', 1))
        try:
            wheel = wheel_listing(c)
        finally:
            subprocess.run(["git", "checkout", "--", "pyproject.toml"], cwd=c)
            subprocess.run(["git", "clean", "-fdq", "dist", "build"], cwd=c)
        print("mutated wheel: smoke-command rc, data files in wheel ->", wheel)
    v = yaml.safe_load(open(os.path.join(ROOT, ".github/workflows/validate.yml"), encoding="utf-8"))
    smoke = [s["run"] for s in v["jobs"]["validate"]["steps"] if s.get("name") == "Build pip package (smoke)"][0]
    print(f"CLAIM R23 gating={gate} pypi_protection_rules={pypi['protection_rules']} "
          f"pypi_branch_policy={pypi['deployment_branch_policy']} hf_empty_token_step_rc={rc} "
          f"smoke_installs_wheel={'install dist' in smoke or '.whl' in smoke} "
          f"mutated_wheel_smoke_rc={wheel[0] if wheel else None} mutated_wheel_data_files={len(wheel[1]) if wheel else None}")


if __name__ == "__main__":
    main()
