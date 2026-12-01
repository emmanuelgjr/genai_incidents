"""(d) Skips that pytest never reports. 05 sec 5 and V3 N02 inventoried every pytest.skip / skipif / importorskip / xfail
site. This hunts the form those greps cannot see: a test (or a helper it calls) that RETURNS before asserting, or
asserts only inside a conditional / loop that can be empty, so the test is reported PASSED while checking nothing.
Static pass (ast, never executed): for every test_* function in tests/*.py, list
  (1) `return` statements reached before the function's first assert (early-exit sites), with the guard text;
  (2) functions whose ONLY asserts sit inside `for` loops (vacuous if the iterable is empty).
The dynamic half (does the guard fire in CI?) is H07b, which runs the flagged tests with a tracer.
Fire-proof: an in-memory test 'def test_x():\\n if not os.path.exists(p): return\\n assert 1' is flagged (1);
'def test_y():\\n assert 1' is not."""
import ast, pathlib
from _h2lib import REPO


def first_assert_line(fn):
    ls = [n.lineno for n in ast.walk(fn) if isinstance(n, ast.Assert)
          or (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "raises")]
    return min(ls) if ls else None


def scan(src, name):
    tree = ast.parse(src)
    lines = src.splitlines()
    early, loop_only = [], []
    for fn in [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]:
        fa = first_assert_line(fn)
        for node in ast.walk(fn):
            if isinstance(node, ast.If):
                for st in node.body:
                    if isinstance(st, ast.Return) and (fa is None or st.lineno < fa):
                        early.append((name, fn.name, node.lineno, lines[node.lineno - 1].strip()[:110]))
        asserts = [n for n in ast.walk(fn) if isinstance(n, ast.Assert)]
        if asserts:
            in_loop = set()
            for lp in [n for n in ast.walk(fn) if isinstance(n, (ast.For, ast.While))]:
                for a in ast.walk(lp):
                    if isinstance(a, ast.Assert):
                        in_loop.add(id(a))
            if all(id(a) in in_loop for a in asserts):
                loop_only.append((name, fn.name, fn.lineno))
    return early, loop_only


E, L = [], []
for p in sorted((REPO / "tests").glob("test_*.py")):
    e, l = scan(p.read_text(encoding="utf-8"), p.name)
    E += e
    L += l
print(f"CLAIM H07 early_return_before_first_assert={len(E)} assert_only_in_loops={len(L)}")
for x in E:
    print("  EARLY", x)
for x in L:
    print("  LOOP ", x)
fe, _ = scan("import os\ndef test_x():\n    if not os.path.exists('p'):\n        return\n    assert 1\n", "ctrl")
fn_, _ = scan("def test_y():\n    assert 1\n", "ctrl")
print(f"CLAIM H07 FIRE flagged_guarded={len(fe)} flagged_plain={len(fn_)}")
