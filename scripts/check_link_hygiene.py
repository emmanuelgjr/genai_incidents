#!/usr/bin/env python3
"""Offline live-doc relative-link and heading-anchor hygiene checker.

Sweeps every LIVE doc named by ``scripts/check_live_docs.py::live_files`` and
checks every relative Markdown link (inline ``[label](target)`` /
``![alt](target)`` and reference-style ``[id]: target``):

  * External URI schemes (``http:``, ``https:``, ``mailto:``, etc.) are skipped.
  * Relative targets must stay inside the repository root (no path escape) and
    resolve to an existing file or directory.
  * Same-file ``#anchor`` links and ``path/to/file.md#anchor`` fragments must
    match a GitHub-style heading slug or HTML ``id=`` / ``name=`` anchor in the
    target Markdown document.
  * Fenced code blocks (backtick or tilde) and inline code spans are ignored so
    illustrative examples do not trigger false positives.

Offline and read-only: no network calls, no model calls, no writes.

Run: python scripts/check_link_hygiene.py [--root DIR]
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_live_docs as cld  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

_FENCE_RE = re.compile(r"(^|\n)([ \t]*)(`{3,}|~{3,})[^\n]*\n.*?\n\2\3[ \t]*(?=\n|$)", re.S)
_INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
_INLINE_LINK_RE = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)")
_REF_DEF_RE = re.compile(r"^[ \t]{0,3}\[[^\]]+\]:[ \t]*<?([^>\s]+)>?", re.M)
_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
_HEADING_RE = re.compile(r"^#{1,6}[ \t]+(.+?)[ \t]*#*$", re.M)
_HTML_ANCHOR_RE = re.compile(r"""\b(?:id|name)=["']([^"']+)["']""", re.I)


def strip_code(text: str) -> str:
    """Remove fenced code blocks and inline code spans."""
    no_fences = _FENCE_RE.sub(r"\1", text)
    return _INLINE_CODE_RE.sub("", no_fences)


def github_slug(heading: str) -> str:
    """Compute the GitHub-compatible Markdown heading anchor slug."""
    s = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", heading)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = s.strip().lower()
    out: list[str] = []
    for ch in s:
        if ch in (" ", "-"):
            out.append("-")
        elif ch == "_" or unicodedata.category(ch)[0] in ("L", "N"):
            out.append(ch)
    return "".join(out)


def collect_anchors(md_text: str) -> set[str]:
    """Return every valid lowercase anchor (GitHub heading slugs + HTML ids)."""
    text = _FENCE_RE.sub(r"\1", md_text)
    anchors: set[str] = set()
    counts: Counter[str] = Counter()
    for m in _HEADING_RE.finditer(text):
        base = github_slug(m.group(1))
        if not base:
            continue
        n = counts[base]
        counts[base] += 1
        anchors.add(base if n == 0 else f"{base}-{n}")
    for m in _HTML_ANCHOR_RE.finditer(text):
        anchors.add(m.group(1).strip().lower())
    return anchors


def extract_link_targets(text: str) -> list[str]:
    """Return all raw link targets from Markdown text outside code blocks/spans."""
    cleaned = strip_code(text)
    targets = [m.group(1).strip() for m in _INLINE_LINK_RE.finditer(cleaned)]
    targets.extend(m.group(1).strip() for m in _REF_DEF_RE.finditer(cleaned))
    return targets


def check(root: Path = ROOT) -> list[str]:
    """Return error strings for every broken relative link or anchor in live docs."""
    root_resolved = root.resolve()
    anchor_cache: dict[Path, set[str]] = {}
    errors: list[str] = []

    def anchors_for(path: Path) -> set[str]:
        if path not in anchor_cache:
            anchor_cache[path] = collect_anchors(path.read_text(encoding="utf-8", errors="replace"))
        return anchor_cache[path]

    for rel, _is_notes in cld.live_files(root):
        src = root / rel
        if not src.is_file():
            continue
        text = src.read_text(encoding="utf-8")
        for raw_target in extract_link_targets(text):
            if not raw_target or _SCHEME_RE.match(raw_target):
                continue
            path_part, has_frag, frag = raw_target.partition("#")
            path_part = unquote(path_part.split("?", 1)[0])
            frag = unquote(frag).strip().lower()

            if path_part:
                resolved = (src.parent / path_part).resolve()
                try:
                    resolved.relative_to(root_resolved)
                except ValueError:
                    errors.append(f"{rel}: relative link {raw_target!r} escapes repository root")
                    continue
                if not resolved.exists():
                    errors.append(f"{rel}: broken relative link {raw_target!r} (target does not exist)")
                    continue
                target_file = resolved
            else:
                target_file = src.resolve()

            if has_frag and frag and target_file.is_file() and target_file.suffix.lower() == ".md":
                if frag not in anchors_for(target_file):
                    errors.append(f"{rel}: broken anchor {raw_target!r} (no heading/id #{frag!r} in "
                                  f"{target_file.relative_to(root_resolved).as_posix()})")

    return errors


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Check relative links and heading anchors across live docs.")
    ap.add_argument("--root", type=Path, default=ROOT)
    args = ap.parse_args(argv)
    errors = check(args.root)
    if errors:
        print("::error::live-doc link hygiene:")
        for err in errors:
            print(f"  - {err}")
        return 1
    n = len(cld.live_files(args.root))
    print(f"[link-hygiene] clean: {n} live surfaces checked; all relative links and anchors resolve")
    return 0


if __name__ == "__main__":
    sys.exit(main())
