"""Merge-input shrink guard (audit 2026-12, W1 section 4.1; closes R08/H1-C2/H1-C3/V6-N1).

Every committed input the merge/validate path consumes is compared with its
previous COMMITTED version. A WELL-FORMED SHORT file (valid JSON, fewer keys or
rows) is the silent failure class: parse errors already fail closed, but a
truncated-yet-valid lookup passes every schema gate and the test suite while
quietly regressing rows. A shrink is therefore refused unless it is
acknowledged in the committed, reviewable ledger ``data/input_shrink_acks.json``.

Baseline (the "previous committed version"), named per context. It is the same
revision the D140/D141 retained-row check uses, read from the same variable:

  * local build ........ unset -> HEAD (the working tree is compared with the
                         last commit, so uncommitted truncation is caught).
  * PR CI .............. GENAI_OVERRIDE_BASELINE=HEAD^1 (the PR base). HEAD would
                         be vacuous: the checkout already contains the change.
  * weekly refresh ..... unset -> HEAD: the refresh job's checkout is the
                         pre-refresh commit and the ingest steps edit the tree.

Failure modes (all loud, none silent):
  * variable set but unresolvable, or the repository is shallow so "absent in
    the baseline" cannot be told from "unreadable": FATAL (fail closed).
  * no git metadata at all (sdist, a test's tmp tree): the comparison cannot
    run; a WARNING is printed and the guard is skipped. This is the only skip.
  * a file absent from the baseline is a NEW input: nothing to compare, noted.

Acknowledgement: an entry in ``data/input_shrink_acks.json`` must name the file,
the measured collection, the baseline count AND the new count, plus a reason.
It matches only that exact transition, so it cannot be reused to excuse a later,
different shrink, and it is visible in the PR diff. Zero tolerance otherwise:
history shows 0 shrinks in 60 commits for nearly every input, so a floor would
only hide small silent regressions.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import subprocess
import sys
from pathlib import Path

BASELINE_ENV = "GENAI_OVERRIDE_BASELINE"
ACKS_REL = "data/input_shrink_acks.json"
ROW_KEYS = ("incidents", "entries", "data")  # mirrors merge_and_dedupe.INGEST_ROW_KEYS
MIN_REASON = 15

# rel path -> ((collection key, kind), ...). kind: "len" or "sumlen" (sum of the
# lengths of list values, i.e. the number of pairs in a key -> [values] map).
STATIC: dict[str, tuple[tuple[str, str], ...]] = {
    "data/curation_overrides.json": (("overrides", "len"),),
    "data/id_deprecations.json": (("deprecations", "len"),),
    "data/issue88_remediation.json": (("exclude", "len"), ("split", "len"),
                                      ("exclude_suppress_source_ids", "len")),
    "data/source_freshness.json": (("sources", "len"), ("coverage", "len")),
    "mappings/cwe_capec.json": (("cwe_to_capec", "len"), ("cwe_to_capec", "sumlen")),
    "mappings/cwe_attack_vector.json": (("cwe_to_vector", "len"),),
    "ingest/cisa_kev.json": (("vulnerabilities", "len"),),
    "ingest/cve_rejections.json": (("states", "len"),),
    "ingest/mit_harm_severity.json": (("records", "len"),),
    "docs/audits/ID-silent-ids-appends-2026-10-09.json": (("entries", "len"),),
    "docs/audits/ID-group-ids-appends-2026-10-10.json": (("entries", "len"),),
    "docs/audits/WS4-T19-authorized-splits-2026-09-18.json": (("entries", "len"),),
}
ATTACH_MEASURES = (("attachments", "len"), ("fold_exempt_urls", "len"))


class GuardError(SystemExit):
    """Fatal, fail-closed condition (not a shrink)."""


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True)


def resolve_baseline(root: Path, explicit: str | None = None) -> str | None:
    """Revision to compare against, or None when there is no git metadata."""
    has_git = (root / ".git").exists()
    rev = explicit if explicit is not None else os.environ.get(BASELINE_ENV)
    if rev is None:
        return "HEAD" if has_git else None
    ok = has_git and _git(root, "rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}").returncode == 0
    if not ok:
        raise GuardError(
            f"[FATAL] input guard: {BASELINE_ENV}={rev!r} does not resolve to a commit (or there is no "
            "git metadata), so merge inputs cannot be compared with their previous committed version. "
            "Unset it to use HEAD, or fix the revision (never falls back to HEAD).")
    return rev


def _baseline_blobs(root: Path, rev: str, rels: list[str]) -> dict[str, bytes | None]:
    """``<rev>:<rel>`` for every rel via ONE ``git cat-file --batch`` process. None = absent
    from the baseline. In a shallow or unreadable repository 'absent' cannot be told from
    'unreadable', so any miss there is FATAL (fail closed), as in the D140 baseline reader."""
    req = "".join(f"{rev}:{r}\n" for r in rels).encode()
    proc = subprocess.run(["git", "-C", str(root), "cat-file", "--batch"], input=req, capture_output=True)
    out: dict[str, bytes | None] = {}
    buf, pos = proc.stdout, 0
    for rel in rels:
        nl = buf.index(b"\n", pos)
        head = buf[pos:nl].decode("utf-8", "replace").split()
        pos = nl + 1
        if len(head) == 3 and head[1] == "blob":
            size = int(head[2])
            out[rel] = buf[pos:pos + size]
            pos += size + 1
        else:
            out[rel] = None
    if any(v is None for v in out.values()):
        shallow = _git(root, "rev-parse", "--is-shallow-repository")
        if shallow.returncode != 0 or shallow.stdout.strip() != b"false":
            miss = [r for r, v in out.items() if v is None][0]
            raise GuardError(
                f"[FATAL] input guard: git cannot show {rev}:{miss} in a shallow (or unreadable) repository, "
                "so 'new input' cannot be told from 'unreadable'. Fetch full history (fetch-depth: 0).")
    return out


def _count(doc, key: str, kind: str) -> int:
    if key == "":
        val = doc
    elif isinstance(doc, dict):
        val = doc.get(key)
    else:
        val = None
    if not isinstance(val, (list, dict)):
        return 0
    if kind == "sumlen":
        vals = val.values() if isinstance(val, dict) else val
        return sum(len(v) for v in vals if isinstance(v, (list, dict)))
    return len(val)


def _label(key: str, kind: str) -> str:
    base = key or "(rows)"
    return base if kind == "len" else f"{base}[{kind}]"


def _generic(doc) -> tuple[tuple[str, str], ...]:
    """Every top-level container value of a hand-maintained dict, or the rows of a list."""
    if isinstance(doc, list):
        return (("", "len"),)
    if isinstance(doc, dict):
        return tuple((k, "len") for k, v in doc.items() if isinstance(v, (list, dict)))
    return ()


def _ingest_measures(doc) -> tuple[tuple[str, str], ...]:
    if isinstance(doc, list):
        return (("", "len"),)
    if isinstance(doc, dict):
        return tuple((k, "len") for k in ROW_KEYS if k in doc)
    return ()


def enumerate_inputs(root: Path, rev: str | None = None) -> list[tuple[str, str]]:
    """(rel path, mode) for every guarded file in the tree UNION the baseline, so a file
    deleted from the tree (the ultimate shrink) is still enumerated and compared.
    mode: 'static' | 'generic' (mappings) | 'ingest' | 'attach'."""
    names = {Path(p).relative_to(root).as_posix()
             for pat in ("mappings", "ingest") for p in glob.glob(str(root / pat / "*.json"))}
    if rev is not None:
        ls = _git(root, "ls-tree", "-r", "--name-only", rev, "--", "mappings", "ingest")
        if ls.returncode == 0:
            names |= {n for n in ls.stdout.decode("utf-8", "replace").split() if n.endswith(".json")
                      and n.count("/") == 1}
    out: dict[str, str] = {rel: "static" for rel in STATIC}
    for rel in sorted(names):
        name = rel.split("/")[-1]
        if rel in out or name.endswith(".provenance.json"):
            continue
        if rel.startswith("mappings/"):
            out[rel] = "generic"
        else:
            out[rel] = "attach" if name.endswith(".attach.json") else "ingest"
    return sorted(out.items())


def _measures_for(rel: str, mode: str, doc) -> tuple[tuple[str, str], ...]:
    if mode == "static":
        return STATIC[rel]
    if mode == "attach":
        return ATTACH_MEASURES
    if mode == "ingest":
        return _ingest_measures(doc)
    return _generic(doc)


def _load_acks(root: Path) -> list[dict]:
    p = root / ACKS_REL
    if not p.exists():
        return []
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        raise GuardError(f"[FATAL] input guard: {ACKS_REL} is unreadable ({type(exc).__name__}); "
                         "refusing to build rather than ignore the acknowledgement ledger.") from exc
    acks = doc.get("acks") if isinstance(doc, dict) else None
    if not isinstance(acks, list):
        raise GuardError(f"[FATAL] input guard: {ACKS_REL} must be an object with an 'acks' list.")
    return [a for a in acks if isinstance(a, dict)]


def _acked(acks: list[dict], rel: str, label: str, old: int, new: int) -> bool:
    for a in acks:
        reason = a.get("reason")
        if (a.get("path") == rel and a.get("measure") == label and a.get("baseline_count") == old
                and a.get("new_count") == new and isinstance(reason, str) and len(reason.strip()) >= MIN_REASON):
            return True
    return False


def check_inputs(root: Path, rev: str | None = None, *, use_env: bool = True) -> dict:
    """Compare every guarded input with its baseline. Returns a result dict:
    {'rev', 'skipped', 'violations': [str], 'acked': [str], 'new': [rel], 'checked': int}."""
    root = Path(root)
    if rev is not None or use_env:
        rev = resolve_baseline(root, rev)
    res = {"rev": rev, "skipped": rev is None, "violations": [], "acked": [], "new": [], "checked": 0}
    if rev is None:
        print("[input-guard] WARNING: no git metadata under "
              f"{root}; merge-input shrink comparison SKIPPED (sdist or scratch tree).", file=sys.stderr)
        return res
    acks = _load_acks(root)
    inputs = enumerate_inputs(root, rev)
    blobs = _baseline_blobs(root, rev, [r for r, _ in inputs])
    for rel, mode in inputs:
        path = root / rel
        raw_old = blobs[rel]
        if raw_old is None:
            if path.exists():
                res["new"].append(rel)
            continue  # absent from baseline and tree: nothing to guard
        try:
            old_doc = json.loads(raw_old.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise GuardError(f"[FATAL] input guard: baseline {rev}:{rel} is unparseable "
                             f"({type(exc).__name__}); cannot compare.") from exc
        new_doc = None
        if path.exists():
            try:
                new_doc = json.loads(path.read_text(encoding="utf-8"))
            except (ValueError, OSError) as exc:
                raise GuardError(f"[FATAL] input guard: {rel} is unparseable ({type(exc).__name__}: {exc}); "
                                 "refusing to build on a corrupt committed input.") from exc
        res["checked"] += 1
        measures = _measures_for(rel, mode, old_doc)
        if mode == "ingest" and not measures:
            raise GuardError(f"[FATAL] input guard: {rel} is a snapshot at {rev} with no row collection "
                             f"(a bare list, or a dict with one of {'/'.join(ROW_KEYS)}); it would be "
                             "guarded by nothing. Fix its shape or add it to STATIC.")
        for key, kind in measures:
            old_n, new_n = _count(old_doc, key, kind), _count(new_doc, key, kind)
            if new_n >= old_n:
                continue
            label = _label(key, kind)
            msg = f"{rel} [{label}]: {old_n} -> {new_n} vs {rev}" + ("" if path.exists() else " (file missing)")
            if _acked(acks, rel, label, old_n, new_n):
                res["acked"].append(msg)
            else:
                res["violations"].append(msg)
    return res


def format_failure(res: dict) -> str:
    lines = [f"[FATAL] input guard: {len(res['violations'])} merge input(s) SHRANK vs {res['rev']} "
             "(a well-formed short file passes every other gate):"]
    lines += [f"  - {v}" for v in res["violations"]]
    lines.append(f"If the shrink is intended, commit an entry per line to {ACKS_REL}, e.g.:")
    lines.append('  {"path": "<file>", "measure": "<collection>", "baseline_count": <old>, '
                 '"new_count": <new>, "reason": "<why, >=15 chars>"}')
    return "\n".join(lines)


def enforce(root: Path, rev: str | None = None, *, use_env: bool = True, suffix: str = "") -> dict:
    """check_inputs + raise SystemExit on any unacknowledged shrink."""
    res = check_inputs(root, rev, use_env=use_env)
    if res["violations"]:
        raise GuardError(format_failure(res) + (("\n" + suffix) if suffix else ""))
    if not res["skipped"]:
        print(f"[input-guard] {res['checked']} inputs vs {res['rev']}: no unacknowledged shrink"
              f"; {len(res['acked'])} acknowledged; {len(res['new'])} new")
        for a in res["acked"]:
            print(f"[input-guard]   acknowledged: {a}")
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    ap.add_argument("--base", default=None, help=f"baseline revision (default: ${BASELINE_ENV} or HEAD)")
    a = ap.parse_args(argv)
    try:
        enforce(Path(a.root), a.base, use_env=a.base is None)
    except GuardError as e:
        print(e.code if isinstance(e.code, str) else e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
