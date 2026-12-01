"""pytest plugin (loaded with -p _h2_assert_tracer from a scratch clone; never installed in the repo).
For every test that PASSES, records how many `assert` / `pytest.raises` lines of its own test module executed.
A passing test with 0 executed checks is a silent skip that pytest reports as PASSED.
Writes JSON lines to $H2_TRACE_OUT: {"nodeid", "outcome", "checks_hit"}."""
import ast, json, os, sys
import pytest

_CHECK_LINES = {}


def _check_lines(path):
    if path not in _CHECK_LINES:
        try:
            tree = ast.parse(open(path, encoding="utf-8").read())
        except Exception:
            _CHECK_LINES[path] = set()
            return _CHECK_LINES[path]
        s = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Assert):
                s.add(n.lineno)
            elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("raises", "fail"):
                s.add(n.lineno)
            elif isinstance(n, ast.Raise):
                s.add(n.lineno)
        _CHECK_LINES[path] = s
    return _CHECK_LINES[path]


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    path = os.path.normcase(str(item.fspath))
    lines = _check_lines(str(item.fspath))
    hit = set()

    def local(frame, event, arg):
        if event == "line" and frame.f_lineno in lines:
            hit.add(frame.f_lineno)
        return local

    def glob(frame, event, arg):
        if os.path.normcase(frame.f_code.co_filename) == path:
            return local
        return None

    old = sys.gettrace()
    sys.settrace(glob)
    try:
        outcome = yield
    finally:
        sys.settrace(old)
    item._h2_hits = len(hit)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    rep = (yield).get_result()
    if rep.when == "call":
        with open(os.environ["H2_TRACE_OUT"], "a", encoding="utf-8") as f:
            f.write(json.dumps({"nodeid": item.nodeid, "outcome": rep.outcome,
                                "checks_hit": getattr(item, "_h2_hits", None)}) + "\n")
