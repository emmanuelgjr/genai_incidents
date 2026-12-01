"""R12: no control-byte guard exists anywhere.

Independent route:
 (1) AST-scan every tests/*.py and scripts/*.py for string constants that encode a C0
     control-byte class (a regex/char set containing \\x00..\\x1f or \\x7f) and report where
     they are applied (the only legitimate hit should be ATLAS-name sanitising, which does
     not scan repository files);
 (2) scan every git-tracked text file NOW for raw bytes in [\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f\\x7f]
     (current-state measurement);
 (3) MUTATION in a scratch clone (--clone=DIR): insert one BEL byte, built numerically as
     bytes([7]), after the first line of README.md; run check_stats_drift.py, validate.py and
     every test file that reads README or the notices; record exit codes; restore.
Fire-proof: scanner (2) run on the mutated clone must report the planted byte (harness
sees it), and it reports 0 on the clean clone.
"""
import ast, glob, os, re, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))
CTRL = re.compile(rb"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
DOC_TESTS = ["tests/test_notice_distribution.py", "tests/test_latest_release_drift.py",
             "tests/test_render_markdown.py", "tests/test_schema_content_license.py", "tests/test_package.py"]


def ast_ctrl_classes():
    hits = []
    for p in sorted(glob.glob(os.path.join(ROOT, "tests", "*.py")) + glob.glob(os.path.join(ROOT, "scripts", "*.py"))):
        tree = ast.parse(open(p, encoding="utf-8").read())
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and len(n.value) < 300 \
                    and (re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", n.value)
                         or re.search(r"\\x0[0-8]|\\x1[0-9a-f]|\\x7f|\\u00[01][0-9a-f]", n.value)) and "[" in n.value:
                hits.append(f"{os.path.relpath(p, ROOT)}:{n.lineno}:{n.value!r}")
    return hits


def scan(tree_root):
    files = subprocess.run(["git", "ls-files", "-z"], cwd=tree_root, capture_output=True).stdout.split(b"\0")
    found = []
    for f in files:
        if not f:
            continue
        p = os.path.join(tree_root, f.decode())
        try:
            b = open(p, "rb").read()
        except OSError:
            continue
        if b"\x00" in b[:8000] and not f.endswith((b".json", b".md", b".txt")):
            continue  # binary
        for m in CTRL.finditer(b):
            found.append((f.decode(), m.start(), b[m.start()]))
    return found


def run(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout + r.stderr).strip().splitlines()
    return r.returncode, out[-1] if out else ""


def main():
    hits = ast_ctrl_classes()
    print("C0-class constants in tests/ and scripts/:", hits)
    now = scan(ROOT)
    print("control bytes in tracked text files now:", now[:10], "count", len(now))
    clone = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--clone=")), None)
    res = {}
    if clone:
        print("FIRE clean clone scan ->", len(scan(clone)))
        p = os.path.join(clone, "README.md")
        b = open(p, "rb").read()
        i = b.index(b"\n") + 1
        open(p, "wb").write(b[:i] + b"Planted" + bytes([7]) + b"byte\n" + b[i:])
        try:
            print("FIRE mutated clone scan ->", scan(clone)[:3])
            res["drift"] = run([sys.executable, "scripts/check_stats_drift.py"], clone)
            res["validate"] = run([sys.executable, "scripts/validate.py"], clone)
            res["doc_tests"] = run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"] + DOC_TESTS, clone)
            run([sys.executable, "scripts/render_docs_stats.py"], clone)
            res["rerender_keeps_byte"] = (bytes([7]) in open(p, "rb").read(), "")
        finally:
            subprocess.run(["git", "checkout", "--", "."], cwd=clone)
        for k, v in res.items():
            print(k, v)
    guards_rc = {k: v[0] for k, v in res.items()}
    print(f"CLAIM R12 ctrl_class_constants={len(hits)} repo_file_ctrl_byte_guards={len([h for h in hits if 'atlas_pin' not in h and 'test_atlas' not in h])} "
          f"ctrl_bytes_in_tracked_files_now={len(now)} BEL_in_README_guard_rcs={guards_rc}")


if __name__ == "__main__":
    main()
