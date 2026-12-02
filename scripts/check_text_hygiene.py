#!/usr/bin/env python3
"""Text-hygiene guard (W2 / audit R12 + RESULT row 6): control bytes and mojibake.

Two checks, both offline and read-only:

1. **Control bytes** -- every git-tracked text file must contain no C0 byte other
   than TAB, LF, CR (and no DEL). Raw bytes are scanned, so a BEL or a backspace
   that an escape sequence collapsed into is found wherever it sits. The same
   set is also checked in the DECODED string values of data/incidents.json
   (a JSON file can carry U+0007 as a six-character escape the raw scan cannot see).
2. **Mojibake** -- shipped row text (data/incidents.json) is scanned with an
   independent round-trip detector: a run of cp1252/latin-1 characters that
   re-encodes to bytes which decode as strict UTF-8 into different text (the
   "OpenVINO + a-circumflex + euro + TM" shape), or a run of >=4 latin-1 letters
   that decodes as strict GBK into CJK.

Existing occurrences are NOT fixed here (data/*.json is never hand-edited; source
files are reported as follow-ups). They are pinned in
``tests/baselines/text_hygiene_baseline.json`` so only NEW ones fail:
  * control bytes: {path: {byte value: count}}; fails if any (path, byte value) count rises or appears (a count that FALLS also fails, so the baseline stays tight);
  * mojibake / corpus control chars: the exact sorted list of "ROW-ID:field".

This file contains no typed escape sequences on purpose: every special character
is built numerically (escapes have collapsed into real bytes in this repo before).

Run: python scripts/check_text_hygiene.py [--root DIR] [--print-baseline]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = Path("tests") / "baselines" / "text_hygiene_baseline.json"

# C0 minus TAB(9) LF(10) CR(13), plus DEL(127).
BAD_CODES = list(range(0, 9)) + [11, 12] + list(range(14, 32)) + [127]
BAD_BYTE_RE = re.compile(b"[" + b"".join(re.escape(bytes([c])) for c in BAD_CODES) + b"]")
BAD_CHAR_RE = re.compile("[" + "".join(re.escape(chr(c)) for c in BAD_CODES) + "]")

BINARY_EXT = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".webp", ".pdf", ".zip", ".gz", ".whl",
              ".woff", ".woff2", ".ttf", ".otf", ".parquet", ".bin", ".pyc"}


def tracked_files(root: Path) -> list[str]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True).stdout
    return [p for p in out.decode("utf-8").split(chr(0)) if p]


def control_byte_counts(root: Path) -> dict[str, dict[str, int]]:
    """{path: {byte value (decimal string): count}}. Keyed by byte value so swapping one
    forbidden byte for another (0x08 out, 0x0c in) is a change, not an invisible no-op."""
    counts: dict[str, dict[str, int]] = {}
    for rel in tracked_files(root):
        p = root / rel
        if p.suffix.lower() in BINARY_EXT or not p.is_file():
            continue
        per: dict[str, int] = {}
        for m in BAD_BYTE_RE.finditer(p.read_bytes()):
            k = str(m.group(0)[0])
            per[k] = per.get(k, 0) + 1
        if per:
            counts[rel] = dict(sorted(per.items(), key=lambda kv: int(kv[0])))
    return counts


def _strings(o, path=""):
    if isinstance(o, str):
        yield path, o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from _strings(v, f"{path}.{k}" if path else k)
    elif isinstance(o, list):
        for v in o:
            yield from _strings(v, path)


# Characters a utf-8-read-as-cp1252 run is made of: U+0080..U+00FF plus the cp1252 specials.
_SPECIALS = [0x152, 0x153, 0x160, 0x161, 0x178, 0x17D, 0x17E, 0x192, 0x2C6, 0x2DC,
             0x2013, 0x2014, 0x2018, 0x2019, 0x201A, 0x201C, 0x201D, 0x201E,
             0x2020, 0x2021, 0x2022, 0x2026, 0x2030, 0x2039, 0x203A, 0x20AC, 0x2122]
_RUN = re.compile("[" + chr(0x80) + "-" + chr(0xFF) + "".join(chr(c) for c in _SPECIALS) + "]{2,}")
_LAT = re.compile("[" + chr(0xA1) + "-" + chr(0xFF) + "]{4,}")
_CJK = re.compile("[" + chr(0x4E00) + "-" + chr(0x9FFF) + "]")


def _to_bytes(run: str) -> bytes | None:
    out = bytearray()
    for ch in run:
        try:
            out += ch.encode("cp1252")
        except UnicodeEncodeError:
            if ord(ch) < 256:
                out.append(ord(ch))
            else:
                return None
    return bytes(out)


def mojibake_kind(s: str) -> str | None:
    """'utf8-as-cp1252' / 'gbk-as-latin1' / None. Round-trip test, not a character
    list: correctly encoded accented text re-encodes to invalid UTF-8 and passes."""
    for m in _RUN.finditer(s):
        b = _to_bytes(m.group(0))
        if b is None:
            continue
        try:
            t = b.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if t != m.group(0):
            return "utf8-as-cp1252"
    for m in _LAT.finditer(s):
        try:
            t = m.group(0).encode("latin-1").decode("gbk")
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
        if _CJK.search(t):
            return "gbk-as-latin1"
    return None


def corpus_findings(root: Path) -> tuple[list[str], list[str]]:
    """(mojibake 'ID:field' pairs, control-char 'ID:field' pairs) over data/incidents.json."""
    rows = json.loads((root / "data" / "incidents.json").read_text(encoding="utf-8"))["incidents"]
    moji, ctrl = set(), set()
    for e in rows:
        for path, s in _strings({k: v for k, v in e.items() if k != "id"}):
            top = path.split(".")[0]
            if mojibake_kind(s):
                moji.add(f"{e['id']}:{top}")
            if BAD_CHAR_RE.search(s):
                ctrl.add(f"{e['id']}:{top}")
    return sorted(moji), sorted(ctrl)


def load_baseline(root: Path) -> dict:
    return json.loads((root / BASELINE).read_text(encoding="utf-8"))


def check(root: Path = ROOT, baseline: dict | None = None) -> list[str]:
    base = baseline if baseline is not None else load_baseline(root)
    errors = []
    want = base["control_bytes"]
    got = control_byte_counts(root)
    for rel in sorted(set(got) | set(want)):
        gp, wp = got.get(rel, {}), want.get(rel, {})
        for k in sorted(set(gp) | set(wp), key=int):
            g, w = gp.get(k, 0), wp.get(k, 0)
            if g > w:
                errors.append(f"{rel}: {g} control byte(s) 0x{int(k):02x}, baseline allows {w} -- a C0 byte other "
                              f"than TAB/LF/CR (or DEL) was committed (an escape sequence collapsed?)")
            elif g < w:
                errors.append(f"{rel}: {g} control byte(s) 0x{int(k):02x} but the baseline pins {w} -- violation "
                              f"fixed; lower tests/baselines/text_hygiene_baseline.json")
    moji, ctrl = corpus_findings(root)
    for key, found, label in (("mojibake_fields", moji, "mojibake"),
                              ("corpus_control_chars", ctrl, "control character")):
        allowed = set(base[key])
        for x in sorted(set(found) - allowed):
            errors.append(f"data/incidents.json {x}: new {label} (not in the pinned baseline)")
        for x in sorted(allowed - set(found)):
            errors.append(f"data/incidents.json {x}: pinned {label} no longer present -- shrink the baseline")
    return errors


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--print-baseline", action="store_true", help="print current findings as baseline JSON")
    a = ap.parse_args(argv)
    if a.print_baseline:
        moji, ctrl = corpus_findings(a.root)
        print(json.dumps({"control_bytes": control_byte_counts(a.root), "mojibake_fields": moji,
                          "corpus_control_chars": ctrl}, indent=2, ensure_ascii=True))
        return 0
    errors = check(a.root)
    if errors:
        print("::error::text hygiene (control bytes / mojibake):")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("[text-hygiene] clean: no control bytes beyond the pinned baseline, no new mojibake")
    return 0


if __name__ == "__main__":
    sys.exit(main())
