#!/usr/bin/env python3
"""Every licence file the wheel's NOTICE-DATA points at must ship in the wheel.

NOTICE-DATA names legal-code files under ``LICENSES/`` (for example the
CC BY 4.0 text for the GitHub Advisory rows). A wheel that carries NOTICE-DATA
but not the file it points to hands the reader a dangling reference (D191
bounce #1). This reads the NOTICE-DATA *inside* the wheel, so it checks the
shipped bytes, not the repo.

    python scripts/check_wheel_licences.py dist/*.whl

Exit 1 and one line per missing file on failure. Network-free; stdlib only.
"""

from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path

REF_RE = re.compile(r"LICENSES/[A-Za-z0-9._-]+\.txt")
ALWAYS = ("LICENSE", "LICENSE-DATA", "NOTICE", "NOTICE-DATA")


def check_wheel(path: Path) -> list[str]:
    """Return one error per licence file missing from ``path``'s dist-info/licenses."""
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        lic = sorted({n for n in names if ".dist-info/licenses/" in n})
        notice = [n for n in lic if n.endswith("/NOTICE-DATA")]
        if len(notice) != 1:
            return [f"{path.name}: expected exactly one NOTICE-DATA under dist-info/licenses, found {len(notice)}"]
        root = notice[0][: -len("NOTICE-DATA")]
        text = z.read(notice[0]).decode("utf-8")
    wanted = sorted(set(REF_RE.findall(text)) | set(ALWAYS))
    return [f"{path.name}: {rel} is missing from dist-info/licenses" for rel in wanted if root + rel not in names]


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: check_wheel_licences.py WHEEL...", file=sys.stderr)
        return 2
    errs = [e for a in argv for e in check_wheel(Path(a))]
    for e in errs:
        print(f"::error::{e}")
    if not errs:
        print(f"[wheel-licences] ok: {len(argv)} wheel(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
