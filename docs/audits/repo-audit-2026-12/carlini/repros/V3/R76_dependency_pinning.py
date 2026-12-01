"""R76: dependency pinning and Dependabot coverage.

Independent route: (1) parse .github/dependabot.yml and list ecosystems covered; enumerate
the manifests that exist in the tree (requirements*.txt, pyproject.toml, package.json,
Gemfile) and which ecosystem each would need; (2) tokenise every `pip install` in every
workflow `run:` block and classify each requirement as exact-pinned (==), hashed, a
range, or bare (unpinned); (3) look for any hash lock (`--hash=` / `--require-hashes`).

Fire-proof (--fire): the classifier on `pip install foo==1.2 --require-hashes` must say
pinned+hashed, and the coverage check with an in-memory dependabot config listing pip,
npm and bundler must report 0 uncovered manifests.
"""
import os, re, sys, glob, subprocess
import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))
ECO = {"requirements.txt": "pip", "pyproject.toml": "pip", "package.json": "npm", "Gemfile": "bundler"}


def classify(cmd):
    toks = cmd.split()
    i = toks.index("install")
    out = []
    skip = False
    for t in toks[i + 1:]:
        if skip:
            skip = False
            continue
        if t in ("-r", "--requirement", "-c"):
            skip = True
            out.append(("<file>", "file"))
            continue
        if t.startswith("-"):
            continue
        t = t.strip('"\'')
        kind = "pinned" if "==" in t else ("range" if re.search(r"[<>~]", t) else "bare")
        out.append((t, kind))
    return out, "--require-hashes" in cmd or "--hash=" in cmd


def uncovered(dep):
    covered = {u["package-ecosystem"] for u in dep.get("updates", [])}
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    need = {}
    for f in files:
        b = os.path.basename(f)
        if b in ECO and not f.startswith(("tests/fixtures", "docs/archive")):
            need.setdefault(ECO[b], []).append(f)
    return covered, {e: fs for e, fs in need.items() if e not in covered}


def main():
    if "--fire" in sys.argv:
        print("FIRE classify:", classify("pip install foo==1.2 --require-hashes"))
        cov, unc = uncovered({"updates": [{"package-ecosystem": e} for e in ("github-actions", "pip", "npm", "bundler")]})
        print("FIRE full dependabot config uncovered ->", unc, "(expected {})")
        return
    dep = yaml.safe_load(open(os.path.join(ROOT, ".github/dependabot.yml"), encoding="utf-8"))
    cov, unc = uncovered(dep)
    print("dependabot ecosystems:", sorted(cov), "uncovered manifests:", unc)
    bare, hashed_any = [], False
    for p in sorted(glob.glob(os.path.join(ROOT, ".github/workflows/*.yml"))):
        wf = yaml.safe_load(open(p, encoding="utf-8"))
        for jn, job in wf["jobs"].items():
            for s in job.get("steps", []):
                for line in str(s.get("run", "")).splitlines():
                    if re.search(r"\bpip install\b", line):
                        reqs, h = classify(line.strip())
                        hashed_any |= h
                        for t, k in reqs:
                            if k == "bare":
                                bare.append(f"{os.path.basename(p)}:{jn}:{t}")
    lock = [f for f in subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
            if re.search(r"(requirements.*\.lock|poetry\.lock|uv\.lock|pdm\.lock|constraints.*\.txt)$", f)]
    print("bare (unpinned) pip installs:", bare)
    import json, collections
    al = json.loads(subprocess.run(["gh", "api", "repos/emmanuelgjr/genai_incidents/dependabot/alerts?per_page=100"],
                                   capture_output=True, text=True, encoding="utf-8").stdout or "[]")
    print("dependabot alerts by state:", dict(collections.Counter(a["state"] for a in al)),
          "high:", dict(collections.Counter(a["state"] for a in al if a["security_advisory"]["severity"] == "high")))
    print(f"CLAIM R76 dependabot_ecosystems={sorted(cov)} uncovered_ecosystems={sorted(unc)} "
          f"unpinned_workflow_pip_installs={len(bare)} {sorted(set(b.split(':')[-1] for b in bare))} "
          f"hash_install_anywhere={hashed_any} python_lockfiles={lock}")


if __name__ == "__main__":
    main()
