"""R29: no Windows CI; platform-dependent tests are validated on one side only.

Independent route: (1) collect every `runs-on` value (job-level and matrix-expanded) from
the YAML; (2) find tests whose skip condition depends on the platform/bash by scanning the
test sources' skip/skipif sites for bash/os/platform/sys.platform/shutil.which conditions
(AST, not grep of a list someone gave me); (3) cross-check with the API: the OS label of
every job in the last validate run.

Fire-proof (--fire): the runs-on collector on an in-memory matrix with windows-latest
reports a non-ubuntu runner.
"""
import ast, glob, json, os, re, subprocess, sys
import yaml

REPO = "emmanuelgjr/genai_incidents"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))


def runners(wfs):
    out = []
    for n, wf in wfs.items():
        for jn, j in wf["jobs"].items():
            ro = j.get("runs-on")
            if isinstance(ro, str) and "matrix." in ro:
                key = re.search(r"matrix\.(\w+)", ro).group(1)
                out += [(n, jn, v) for v in j["strategy"]["matrix"][key]]
            else:
                out.append((n, jn, ro))
    return out


def platform_skips():
    hits = []
    pat = re.compile(r"bash|sys\.platform|os\.name|platform\.|which\(|sendmsg|win32|Windows", re.I)
    for p in sorted(glob.glob(os.path.join(ROOT, "tests", "*.py"))):
        src = open(p, encoding="utf-8").read()
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                f = ast.unparse(node.func)
                if f.endswith(("skipif", "skip")) and "pytest" in f:
                    seg = ast.get_source_segment(src, node) or ""
                    # include the enclosing `if` condition for imperative skips
                    if pat.search(seg):
                        hits.append(f"{os.path.relpath(p, ROOT)}:{node.lineno}")
        for m in re.finditer(r"^\s*if (.+):\s*\n\s*pytest\.skip\(", src, re.M):
            if pat.search(m.group(1)):
                hits.append(f"{os.path.relpath(p, ROOT)}:{src[:m.start()].count(chr(10)) + 2}")
    return sorted(set(hits))


def main():
    wfs = {os.path.basename(p): yaml.safe_load(open(p, encoding="utf-8"))
           for p in sorted(glob.glob(os.path.join(ROOT, ".github/workflows/*.yml")))}
    if "--fire" in sys.argv:
        fake = {"x.yml": {"jobs": {"t": {"runs-on": "${{ matrix.os }}",
                                         "strategy": {"matrix": {"os": ["ubuntu-latest", "windows-latest"]}}}}}}
        print("FIRE ->", [r for r in runners(fake) if r[2] != "ubuntu-latest"])
        return
    rs = runners(wfs)
    non_ubuntu = [r for r in rs if r[2] != "ubuntu-latest"]
    sk = platform_skips()
    run = json.loads(subprocess.run(["gh", "run", "list", "-R", REPO, "--workflow", "validate.yml", "--limit", "1",
                                     "--status", "success", "--json", "databaseId"], capture_output=True, text=True,
                                    check=True).stdout)[0]["databaseId"]
    jobs = json.loads(subprocess.run(["gh", "api", f"repos/{REPO}/actions/runs/{run}/jobs"], capture_output=True,
                                     text=True, check=True).stdout)["jobs"]
    print("platform-conditional skip sites:", sk)
    print(f"validate run {run} job labels:", [(j["name"], j["labels"]) for j in jobs])
    print(f"CLAIM R29 jobs={len(rs)} non_ubuntu_runners={len(non_ubuntu)} platform_conditional_skip_sites={len(sk)}")


if __name__ == "__main__":
    main()
