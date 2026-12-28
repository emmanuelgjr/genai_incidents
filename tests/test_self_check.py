"""scripts/self_check.py aggregates guards and fails if any one fails (or cannot run)."""
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import self_check as sc  # noqa: E402

OK = [sys.executable, "-c", "pass"]
BAD = [sys.executable, "-c", "import sys; print('boom'); sys.exit(1)"]


def test_all_green_returns_zero_and_any_red_returns_one():
    out = io.StringIO()
    assert sc.run_all([("a", OK), ("b", OK)], out=out) == 0
    out = io.StringIO()
    assert sc.run_all([("a", OK), ("b", BAD), ("c", OK)], out=out) == 1
    assert "FAIL b" in out.getvalue() and "boom" in out.getvalue() and "FAILED: b" in out.getvalue()


def test_unrunnable_step_counts_as_failure(tmp_path):
    out = io.StringIO()
    assert sc.run_all([("a", ["definitely-not-a-binary-xyz"])], out=out) == 1


def test_plan_names_every_guard():
    names = " ".join(n for n, _ in sc.steps("origin/main", True, False))
    for want in ("text hygiene", "link hygiene", "stats drift", "slim projection", "field delta", "schema", "doc-guard", "export verify"):
        assert want in names
    assert all(Path(sc.ROOT / t).is_file() for t in sc.DOC_GUARD_TESTS)
