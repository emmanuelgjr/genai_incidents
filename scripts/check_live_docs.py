#!/usr/bin/env python3
"""Live-doc sweep (W2 / audit R11): totals and release-tense prose on EVERY live surface.

``check_stats_drift`` sweeps five files for unmarked totals and ``test_notice_distribution``
sweeps six for stale "next release" prose; the audit (05 M11/M13b/M34/M35) showed a stale
count in DATA_DICTIONARY or SOURCE_LICENSES, or a count typed without a thousands
separator, passes both. This module sweeps every LIVE doc:

  README.md, CONTRIBUTING.md, SECURITY.md, INCLUSION.md, NOTICE-DATA, .reuse/dep5,
  every top-level docs/*.md, and the latest released notes (docs/releases/v<top CHANGELOG>.md).

EXEMPT by design (working agreement 4: dated records are never rewritten to be current):
docs/audits/**, docs/specs/**, docs/outreach/**, docs/board-archive/**, docs/archive/**, older
docs/releases/*.md, CHANGELOG.md, CORRECTIONS.md, PROGRESS.md, MASTER_IMPROVEMENT_PLAN.md, and the
generated INCIDENTS.md / docs/incidents/** (their numbers are per-row data, not totals).

Three finding kinds, outside any ``<!-- stats:KEY -->`` marker span:
  group   a thousands-grouped number literal (``15,999``)
  bare    a 5+-digit number WITHOUT separators followed by incidents/rows/entries/records
          (``16123 incidents``; ``NUMBER_LITERAL_RE`` cannot see it)
  phrase  release-tense prose: "next release", "upcoming release", "will ship in", "will land in", "not yet in a PyPI release", "DRAFT", "+main"
          (the latest release notes are checked for all of these EXCEPT "+main": they legitimately
          discuss version labels). Matching runs on whitespace-collapsed text (a phrase split by a
          line wrap, indentation or a blockquote ``>`` is still found) and on the text INCLUDING
          stats-marker spans, EXCEPT a span whose value equals what render_docs_stats renders from
          data/stats.json (``stats:version`` is ``2.14.0+main`` between cuts, D132): a phrase
          hand-typed or stale inside a span is still found. Only number kinds (group/bare) ignore
          marker spans.

Existing occurrences are pinned in ``tests/baselines/live_docs_baseline.json`` as
{file: {kind:token: count}}. The check fails when any (file, kind, token) count RISES or appears
new -- so swapping a stale number for another one fails too -- and when a pinned count FALLS
(shrink the baseline: a violation was fixed). The baseline is the follow-up list for the docs
wave; nothing here rewrites prose.

Run: python scripts/check_live_docs.py [--root DIR] [--print-baseline]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stats_docs_lib import FORMATTERS, MARKER_RE, NUMBER_LITERAL_RE, strip_marked_spans  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BASELINE = Path("tests") / "baselines" / "live_docs_baseline.json"

TOP_LEVEL_LIVE = ["README.md", "CONTRIBUTING.md", "SECURITY.md", "INCLUSION.md", "NOTICE-DATA", ".reuse/dep5"]

BARE_RE = re.compile(r"(?<![\w.,/-])(\d{5,})\+?(?=(?:\s+[A-Za-z-]+){0,2}\s+(?:incidents|rows|entries|records)\b)", re.I)
_TENSE = r"next release|upcoming release|not yet in a PyPI release|will ship in|will land in|\b(?-i:DRAFT)\b"
PHRASE_RE = re.compile(_TENSE + r"|\+main", re.I)
NOTES_PHRASE_RE = re.compile(_TENSE, re.I)
CHANGELOG_TOP_RE = re.compile(r"^##\s+\[(\d+\.\d+\.\d+)\]\s*[—–-]+\s*\d{4}-\d{2}-\d{2}", re.M)


def latest_notes(root: Path) -> str | None:
    cl = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    m = CHANGELOG_TOP_RE.search(cl)
    if not m:
        return None
    rel = f"docs/releases/v{m.group(1)}.md"
    return rel if (root / rel).is_file() else None


def live_files(root: Path = ROOT) -> list[tuple[str, bool]]:
    """(relative path, is_release_notes)."""
    out = [(f, False) for f in TOP_LEVEL_LIVE if (root / f).is_file()]
    out += [(p.relative_to(root).as_posix(), False) for p in sorted((root / "docs").glob("*.md"))]
    notes = latest_notes(root)
    if notes:
        out.append((notes, True))
    return out


def _blank_rendered_spans(text: str, stats: dict | None) -> str:
    """Blank the value of every marker span whose value EQUALS what render_docs_stats would write
    from ``stats`` (D132: ``stats:version`` is legitimately ``2.14.0+main`` between cuts). A span
    holding anything else -- a hand-typed phrase, a stale value -- keeps its text and is scanned.
    With ``stats`` None nothing is exempt (strict)."""
    if stats is None:
        return text

    def _sub(m):
        fmt = FORMATTERS.get(m.group("key"))
        try:
            rendered = fmt(stats) if fmt else None
        except (KeyError, TypeError):
            rendered = None
        return "" if rendered is not None and rendered == m.group("value") else m.group(0)

    return MARKER_RE.sub(_sub, text)


def findings_for_text(text: str, is_notes: bool = False, stats: dict | None = None) -> Counter:
    """Counter of 'kind:token' over the text outside stats markers. ``stats`` (data/stats.json)
    exempts spans holding exactly their rendered value from the phrase scan."""
    stripped = strip_marked_spans(text)
    c: Counter = Counter()
    phrase_re = NOTES_PHRASE_RE if is_notes else PHRASE_RE
    for line in stripped.split("\n"):
        if not is_notes:
            for m in NUMBER_LITERAL_RE.finditer(line):
                c[f"group:{m.group(0)}"] += 1
        for m in BARE_RE.finditer(line):
            c[f"bare:{m.group(1)}"] += 1
    for m in phrase_re.finditer(_collapse(_blank_rendered_spans(text, stats))):
        c[f"phrase:{m.group(0) if m.group(0) == 'DRAFT' else m.group(0).lower()}"] += 1
    return c


NL_SENTINEL = chr(10)


def _collapse(text: str) -> str:
    """Whitespace-collapsed text for phrase matching: drop leading blockquote markers, then fold
    every whitespace run (including single line breaks) to one space, so a wrapped phrase still
    matches. A blank line is a paragraph boundary and is kept as a newline: a phrase never spans it."""
    text = re.sub(r"^[ \t]*(?:>[ \t]*)+", "", text, flags=re.M)
    paras = re.split(r"\n[ \t]*\n\s*", text)
    return NL_SENTINEL.join(re.sub(r"\s+", " ", p) for p in paras)


def check_card(card: str) -> list[str]:
    """The HF card source (export_huggingface.CARD) ships to Hugging Face verbatim: any
    release-tense phrase in it is an error (no baseline; the card starts clean)."""
    c = findings_for_text(card, is_notes=True)
    return [f"scripts/export_huggingface.py CARD: release-tense phrase {k.split(':', 1)[1]!r} x{n}"
            for k, n in sorted(c.items()) if k.startswith("phrase:")]


def collect(root: Path = ROOT) -> dict[str, dict[str, int]]:
    out = {}
    sp = root / "data" / "stats.json"
    stats = json.loads(sp.read_text(encoding="utf-8")) if sp.is_file() else None
    for rel, is_notes in live_files(root):
        c = findings_for_text((root / rel).read_text(encoding="utf-8"), is_notes, stats)
        if c:
            out[rel] = dict(sorted(c.items()))
    return out


def compare(found: dict[str, dict[str, int]], baseline: dict[str, dict[str, int]]) -> list[str]:
    errors = []
    for rel in sorted(set(found) | set(baseline)):
        f, b = found.get(rel, {}), baseline.get(rel, {})
        for tok in sorted(set(f) | set(b)):
            n, w = f.get(tok, 0), b.get(tok, 0)
            kind, _, val = tok.partition(":")
            if n > w:
                if kind == "phrase":
                    errors.append(f"{rel}: release-tense phrase {val!r} x{n} (baseline allows {w}) in prose or in "
                                  f"a stats span whose value is not the generated one -- re-tense it, or "
                                  f"re-render the span with render_docs_stats.py")
                    continue
                what = {"group": "hardcoded total", "bare": "unseparated total",
                        "phrase": "release-tense phrase"}[kind]
                errors.append(f"{rel}: {what} {val!r} x{n} (baseline allows {w}) outside any "
                              f"<!-- stats:KEY --> marker -- derive it from data/stats.json, drop it, or re-tense it")
            elif n < w:
                errors.append(f"{rel}: {tok!r} x{n} but the baseline pins {w} -- violation fixed; "
                              f"lower tests/baselines/live_docs_baseline.json")
    return errors


def check(root: Path = ROOT, baseline: dict | None = None) -> list[str]:
    base = baseline if baseline is not None else json.loads((root / BASELINE).read_text(encoding="utf-8"))
    return compare(collect(root), base)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--print-baseline", action="store_true")
    a = ap.parse_args(argv)
    if a.print_baseline:
        print(json.dumps(collect(a.root), indent=2, ensure_ascii=True))
        return 0
    errors = check(a.root)
    if errors:
        print("::error::live-doc sweep (invariant 6 / release tense):")
        for e in errors:
            print(f"  - {e}")
        return 1
    n = len(live_files(a.root))
    print(f"[live-docs] clean: {n} live surfaces swept; no total or release-tense phrase beyond the pinned baseline")
    return 0


if __name__ == "__main__":
    sys.exit(main())
