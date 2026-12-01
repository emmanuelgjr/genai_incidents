"""R21: no CI check rejects exec/eval/compile/__import__ in build-path scripts.

Independent route:
 (1) AST-scan scripts/*.py and src/**/*.py for CALLS whose callee is the bare builtin name
     exec / eval / compile / __import__ (attribute calls such as re.compile are not counted)
     -> current state;
 (2) look for any guard: ruff/bandit/flake8 config or invocation in pyproject/Makefile/
     workflows, and any test whose source mentions both an AST walk and exec/eval;
 (3) MUTATION in a scratch clone (--clone=DIR). Patch text, inserted immediately before
     `    # 9) Write outputs` in scripts/merge_and_dedupe.py (a no-op, behaviour unchanged):
         _audit_probe = eval("0")
     Because the probe changes no output, only a test that reads SOURCE could catch it, so
     the repro runs every test file that parses or reads script sources (selected by
     scanning tests/ for ast.parse / *.py globs / read_text of .py files), plus
     validate.py and the merge step.
Fire-proof: scanner (1) on the mutated clone reports the planted call (it sees eval), and
reports 0 on the clean tree.
"""
import ast, glob, os, re, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))
BANNED = {"exec", "eval", "compile", "__import__"}
ANCHOR = "    # 9) Write outputs\n"


def scan(tree):
    files = glob.glob(os.path.join(tree, "scripts", "*.py")) + glob.glob(os.path.join(tree, "src", "**", "*.py"), recursive=True)
    hits = []
    for p in files:
        t = ast.parse(open(p, encoding="utf-8").read())
        for n in ast.walk(t):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in BANNED:
                hits.append(f"{os.path.relpath(p, tree)}:{n.lineno}:{n.func.id}")
    return hits, len(files)


def guards():
    g = []
    for f in ("pyproject.toml", "Makefile", "setup.cfg", "ruff.toml", ".ruff.toml", ".pre-commit-config.yaml"):
        p = os.path.join(ROOT, f)
        if os.path.exists(p) and re.search(r"ruff|bandit|flake8|S102|S307", open(p, encoding="utf-8").read()):
            g.append(f)
    for p in glob.glob(os.path.join(ROOT, ".github/workflows/*.yml")):
        if re.search(r"\bruff\b|\bbandit\b|flake8", open(p, encoding="utf-8").read()):
            g.append(os.path.basename(p))
    for p in glob.glob(os.path.join(ROOT, "tests/*.py")):
        s = open(p, encoding="utf-8").read()
        if "ast." in s and re.search(r"['\"](exec|eval)['\"]", s):
            g.append(os.path.relpath(p, ROOT))
    return g


def source_reading_tests(tree):
    pat = re.compile(r'ast\.parse|glob\("\*\.py"\)|scripts/\*\.py|rglob\("\*\.py"\)|\.py"\)\.read_text|SCRIPTS.*glob')
    return sorted(os.path.relpath(p, tree).replace("\\", "/") for p in glob.glob(os.path.join(tree, "tests/*.py"))
                  if pat.search(open(p, encoding="utf-8").read()))


def main():
    hits, n = scan(ROOT)
    g = guards()
    print(f"banned calls in {n} build-path files:", hits, "| guards found:", g)
    clone = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--clone=")), None)
    res = {}
    if clone:
        print("FIRE scanner on clean clone ->", scan(clone)[0])
        mp = os.path.join(clone, "scripts/merge_and_dedupe.py")
        src = open(mp, encoding="utf-8").read()
        assert src.count(ANCHOR) == 1
        open(mp, "w", encoding="utf-8", newline="\n").write(src.replace(ANCHOR, '    _audit_probe = eval("0")\n' + ANCHOR))
        try:
            print("FIRE scanner on mutated clone ->", scan(clone)[0])
            tests = source_reading_tests(clone)
            print("source-reading tests:", tests)
            r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"] + tests, cwd=clone,
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            res["source_tests"] = (r.returncode, r.stdout.strip().splitlines()[-1])
            env = dict(os.environ, GENAI_OVERRIDE_BASELINE="HEAD")
            r = subprocess.run([sys.executable, "scripts/merge_and_dedupe.py"], cwd=clone, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", env=env)
            res["merge"] = (r.returncode, "")
            res["porcelain_after_merge"] = (0, subprocess.run(["git", "status", "--porcelain", "data"], cwd=clone,
                                                              capture_output=True, text=True).stdout.strip() or "clean")
        finally:
            subprocess.run(["git", "checkout", "--", "."], cwd=clone)
        for k, v in res.items():
            print(k, v)
    print(f"CLAIM R21 banned_calls_now={len(hits)} guards={len(g)} "
          + " ".join(f"{k}={v[0] if k != 'porcelain_after_merge' else v[1]}" for k, v in res.items()))


if __name__ == "__main__":
    main()
