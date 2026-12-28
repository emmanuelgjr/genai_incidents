"""Offline relative-link and heading-anchor hygiene checks for live docs.

Each test names the input that makes the check fail (CLAUDE.md agreement 6).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_link_hygiene as lh  # noqa: E402


def _make_repo(tmp_path: Path, files: dict[str, str]) -> Path:
    (tmp_path / "docs").mkdir(exist_ok=True)
    (tmp_path / "CHANGELOG.md").write_text("## [Unreleased]\n\n## [2.15.0] — 2026-12-24\n", encoding="utf-8")
    for rel, body in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
    return tmp_path


def test_real_repo_live_docs_link_hygiene_is_clean():
    assert lh.check(ROOT) == []


def test_broken_relative_file_link_fails(tmp_path):
    # input: a live README linking to a nonexistent local file
    repo = _make_repo(tmp_path, {
        "README.md": "See [missing](docs/NO_SUCH_FILE.md).\n",
    })
    errs = lh.check(repo)
    assert any("docs/NO_SUCH_FILE.md" in e and "does not exist" in e for e in errs)


def test_broken_subdir_relative_link_fails(tmp_path):
    # input: a live doc inside docs/ linking to a missing sibling file
    repo = _make_repo(tmp_path, {
        "docs/GUIDE.md": "# Guide\n\nSee [other](MISSING.md).\n",
    })
    errs = lh.check(repo)
    assert any("docs/GUIDE.md" in e and "MISSING.md" in e for e in errs)


def test_path_escape_outside_repo_root_fails(tmp_path):
    # input: relative traversal escaping above repo root
    repo = _make_repo(tmp_path, {
        "README.md": "See [outside](../../etc/passwd).\n",
    })
    errs = lh.check(repo)
    assert any("escapes repository root" in e for e in errs)


def test_broken_same_file_and_cross_file_anchors_fail(tmp_path):
    # input: valid file targets with non-existent #heading anchors
    repo = _make_repo(tmp_path, {
        "README.md": "# Title\n\n[self](#no-such-heading) and [cross](docs/REF.md#missing-anchor)\n",
        "docs/REF.md": "# Reference\n\n## Actual Heading\n",
    })
    errs = lh.check(repo)
    assert any("#no-such-heading" in e for e in errs)
    assert any("docs/REF.md#missing-anchor" in e for e in errs)


def test_valid_relative_links_anchors_code_blocks_and_external_urls_pass(tmp_path):
    repo = _make_repo(tmp_path, {
        "README.md": (
            "# Main\n\n"
            "## \U0001f680 Quick Start\n\n"
            "## Notes\n\n"
            "## Notes\n\n"
            '<a id="custom-id"></a>\n\n'
            "[qs](#-quick-start)\n"
            "[dup](#notes-1)\n"
            "[html](#custom-id)\n"
            "[doc](docs/REF.md#actual-heading)\n"
            "[ref-link][r1]\n"
            "[ext](https://example.invalid/not-checked)\n"
            "[mail](mailto:test@example.invalid)\n\n"
            "Inline code `[fake](does/not/exist.md)` is ignored.\n\n"
            "```markdown\n"
            "[fenced](also/missing.md#bad)\n"
            "```\n\n"
            "[r1]: docs/REF.md\n"
        ),
        "docs/REF.md": "# Reference\n\n## Actual Heading\n",
    })
    assert lh.check(repo) == []
