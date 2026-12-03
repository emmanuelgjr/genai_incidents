"""Published-ID contract guard (audit 2026-12, RESULT section 4 item 3; closes R06, R20,
V1-N01 and the J1 ``next_id=1`` path, and records the R17 published-id merge).

An INC-id that was ever published is a citable identifier. The contract:

  (a) TAG CONTINUITY. Every id that appears in ANY ``v*`` release tag's
      ``data/incidents.json`` (the UNION over all tags, not only the latest), or live at the
      baseline, is, now,
      either live in ``data/incidents.json`` or tombstoned in ``data/id_deprecations.json``.
  (b) NO DUPLICATES. ``data/incidents.json`` carries each id once.
  (c) HIGH-WATER MARK. ``data/id_high_water.json`` holds the largest INC number ever
      issued. The BUILD maintains it (never hand-edited); it only rises; it is never
      below any live, tombstoned or published id; and a NEWLY minted id (one the
      baseline did not know) must be strictly above the baseline's mark, so a vanished
      maximum id can never be re-issued. ``merge_and_dedupe`` also mints above it.
  (d) PUBLISHED-ID MERGES ARE ACKNOWLEDGED. A NEW ``reason: merged`` tombstone whose
      ``from`` is a published id is a citation redirect created by the build. It is
      refused unless ``data/id_merge_acks.json`` names that exact ``from`` -> ``into``
      with a reason (same shape as ``data/input_shrink_acks.json``). Why a gate and not
      a log line: ingest-file order alone can cause it (R17: swapping the two AIAAIC
      files merged published INC-04572 into INC-04571 with rc 0), and 289 of the 1,065
      tombstones are merges, so a human should see each new one. Merges of ids that were
      never published (minted since the baseline) need no acknowledgement.

Baseline = the same revision the D140/D141/W1-4.1 checks use: ``$GENAI_OVERRIDE_BASELINE``,
else HEAD (PR CI sets HEAD^1). Degradation, all loud:
  * no git metadata at all (sdist, a test's tmp tree): WARNING, the git-dependent parts
    ((a), (c) vs baseline, (d)) are skipped; (b) and the mark's internal consistency still run.
  * a git repository that is shallow, has no ``v*`` tags, or whose tag lacks the file:
    FATAL with the fix (``fetch-depth: 0``). A depth-1 checkout never passes silently.
Offline and deterministic: no network, no model call.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

try:
    import input_guard
except ImportError:  # pragma: no cover - script path fallback
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import input_guard

INC_RE = re.compile(r"^INC-(\d+)$")
HWM_REL = "data/id_high_water.json"
ACKS_REL = "data/id_merge_acks.json"
INC_REL = "data/incidents.json"
DEP_REL = "data/id_deprecations.json"
MIN_REASON = 15


class ContractError(SystemExit):
    """Fatal contract violation (exit code is the message)."""


def num(i) -> int | None:
    m = INC_RE.match(i) if isinstance(i, str) else None
    return int(m.group(1)) if m else None


def max_num(ids) -> int:
    return max((n for n in map(num, ids) if n is not None), default=0)


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True)


def _read_json(root: Path, rel: str, what: str):
    p = root / rel
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        raise ContractError(f"[FATAL] id contract: {rel} is unreadable ({type(exc).__name__}: {exc}); "
                            f"refusing to treat {what} as empty.") from exc


def live_ids_from_doc(doc) -> list[str]:
    rows = doc.get("incidents", []) if isinstance(doc, dict) else []
    return [e.get("id") for e in rows if isinstance(e, dict)]  # None kept: a row without an id is a finding


def keys_of(row: dict) -> set[str]:
    """The identity keys of a row: its source ids and CVE ids."""
    return set(row.get("source_ids") or []) | set(row.get("cve_ids") or [])


def live_keys_from_rows(rows) -> dict[str, set[str]]:
    return {e["id"]: keys_of(e) for e in rows if isinstance(e, dict) and e.get("id")}


def deprecations_from_doc(doc) -> list[dict]:
    recs = doc.get("deprecations", []) if isinstance(doc, dict) else []
    return [d for d in recs if isinstance(d, dict)]


def read_hwm(root: Path) -> int | None:
    """The committed mark, or None when the file does not exist yet (first build)."""
    doc = _read_json(root, HWM_REL, "the ID high-water mark")
    if doc is None:
        return None
    v = doc.get("high_water") if isinstance(doc, dict) else None
    if not isinstance(v, int) or isinstance(v, bool) or v < 0:
        raise ContractError(f"[FATAL] id contract: {HWM_REL} must be an object with a non-negative "
                            "integer 'high_water'; refusing to ignore the mark.")
    return v


def hwm_text(value: int) -> str:
    return json.dumps({
        "_doc": "Largest INC number ever issued (id_contract.py). Written by the build "
                "(merge_and_dedupe.py); never hand-edited. It only rises.",
        "high_water": value,
    }, indent=2) + "\n"


def read_acks(root: Path) -> list[dict]:
    doc = _read_json(root, ACKS_REL, "the merge acknowledgement ledger")
    if doc is None:
        return []
    acks = doc.get("acks") if isinstance(doc, dict) else None
    if not isinstance(acks, list):
        raise ContractError(f"[FATAL] id contract: {ACKS_REL} must be an object with an 'acks' list.")
    return acks


def _is_full_history(root: Path) -> bool:
    r = _git(root, "rev-parse", "--is-shallow-repository")
    return r.returncode == 0 and r.stdout.strip() == b"false"


def tag_ids(root: Path) -> tuple[dict[str, set[str]] | None, str | None]:
    """``{tag: ids}`` for every ``v*`` tag, or ``(None, warning)`` when there is no git metadata.
    Raises ContractError for a shallow repository, no tags, or a tag without the file.
    The per-id union of identity keys over all tags is left in ``tag_ids.keys`` (id -> keys)."""
    tag_ids.keys = {}  # type: ignore[attr-defined]
    if not (root / ".git").exists():
        return None, "no git metadata; tag continuity cannot be checked"
    if not _is_full_history(root):
        raise ContractError("[FATAL] id contract: shallow (or unreadable) git history; release-tag ids "
                            "cannot be resolved. Fix: actions/checkout with `fetch-depth: 0` (full history AND tags), "
                            "or locally `git fetch --unshallow --tags`.")
    tags = _git(root, "tag", "-l", "v*").stdout.decode().split()
    if not tags:
        raise ContractError("[FATAL] id contract: this git repository has no v* release tags, so published "
                            "ids cannot be resolved. Fetch tags (git fetch --tags; fetch-depth: 0).")
    out: dict[str, set[str]] = {}
    for t in sorted(tags):
        r = _git(root, "show", f"refs/tags/{t}:{INC_REL}")
        if r.returncode != 0:
            raise ContractError(f"[FATAL] id contract: tag {t} has no readable {INC_REL}; cannot resolve its ids.")
        rows = json.loads(r.stdout).get("incidents", [])
        out[t] = {e.get("id") for e in rows if isinstance(e, dict)} - {None}
        for i, ks in live_keys_from_rows(rows).items():
            tag_ids.keys.setdefault(i, set()).update(ks)  # type: ignore[attr-defined]
    return out, None


def baseline_state(root: Path, rev: str | None) -> dict | None:
    """Baseline live ids, tombstone records and mark at ``rev`` (None when rev is None)."""
    if rev is None:
        return None
    blobs = input_guard._baseline_blobs(root, rev, [INC_REL, DEP_REL, HWM_REL])
    live = set(live_ids_from_doc(json.loads(blobs[INC_REL]))) if blobs[INC_REL] else set()
    deps = deprecations_from_doc(json.loads(blobs[DEP_REL])) if blobs[DEP_REL] else []
    hwm = None
    if blobs[HWM_REL]:
        v = json.loads(blobs[HWM_REL]).get("high_water")
        hwm = v if isinstance(v, int) else None
    return {"rev": rev, "live": live, "deps": deps, "hwm": hwm}


def _canon(d: dict) -> str:
    return json.dumps(d, sort_keys=True, ensure_ascii=False)


def check(live_ids: list[str], deps: list[dict], published: set[str] | None, hwm: int | None,
          base: dict | None, acks: list[dict], live_keys: dict | None = None,
          published_keys: dict | None = None) -> list[str]:
    """Pure: the list of violations (empty = contract holds). ``published`` is the union over
    release tags (None = unknown), ``base`` the baseline state (None = unknown)."""
    bad: list[str] = []
    noid = sum(1 for i in live_ids if not i)
    if noid:
        bad.append(f"(b) {noid} row(s) in {INC_REL} carry no id.")
    live_ids = [i for i in live_ids if i]
    live = set(live_ids)
    tomb = {d.get("from") for d in deps if d.get("from")}

    # (b) duplicates
    seen: set[str] = set()
    dups = sorted({i for i in live_ids if i in seen or seen.add(i)})
    if dups:
        bad.append(f"(b) duplicate id(s) in {INC_REL}: {', '.join(dups[:10])}"
                   + (f" (+{len(dups) - 10} more)" if len(dups) > 10 else ""))

    # (a) tag continuity
    # The baseline's live ids join the set: an id minted since the last tag and dropped by this
    # build with no tombstone is the same loss (R20 keyless churn; R06 M02b), just unpublished yet.
    if published is not None:
        gone = sorted((published | (base["live"] if base else set())) - live - tomb)
        if gone:
            bad.append(f"(a) {len(gone)} id(s) published in a release tag or live at the baseline "
                       "are neither live nor tombstoned: "
                       f"{', '.join(gone[:10])}" + (" ..." if len(gone) > 10 else ""))

    # (c) high-water mark
    everything = live | tomb | (published or set()) | (base["live"] if base else set())
    top = max_num(everything)
    if hwm is None:
        bad.append(f"(c) {HWM_REL} is missing; the build writes it (high-water would be {top}).")
    else:
        if hwm < top:
            bad.append(f"(c) high-water mark {hwm} is below the largest id ever seen, INC-{top:05d}.")
        if base and base["hwm"] is not None and hwm < base["hwm"]:
            bad.append(f"(c) high-water mark fell from {base['hwm']} to {hwm}; it only rises.")
    # (c2) id re-issue by CONTENT: a published id whose row now shares NO source/CVE id with what
    #      it carried in any release tag was handed to a different incident. Measured: 0 such ids
    #      across all 15 consecutive tag pairs, so no false positive on the release history.
    if live_keys and published_keys:
        swapped = sorted(i for i, ks in live_keys.items()
                         if ks and published_keys.get(i) and not (ks & published_keys[i]))
        if swapped:
            bad.append(f"(c) {len(swapped)} published id(s) now identify a DIFFERENT incident (no source/CVE "
                       f"id in common with any release tag): {', '.join(swapped[:10])}")
    if base is not None:
        floor = max(base["hwm"] or 0, max_num(base["live"] | {d.get("from") for d in base["deps"]}
                                              | (published or set())))
        known = base["live"] | {d.get("from") for d in base["deps"]} | (published or set())
        reused = sorted(i for i in live - known if (num(i) or 0) <= floor)
        if reused:
            bad.append(f"(c) {len(reused)} newly minted id(s) are at or below the high-water mark {floor} "
                       f"(id reuse): {', '.join(reused[:10])}")

        # (d) new merges of published ids
        old = {_canon(d) for d in base["deps"]}
        pub = known
        for d in deps:
            if _canon(d) in old or d.get("reason") != "merged" or d.get("from") not in pub:
                continue
            if not any(a.get("from") == d.get("from") and a.get("into") == d.get("into")
                       and isinstance(a.get("reason"), str) and len(a["reason"].strip()) >= MIN_REASON
                       for a in acks if isinstance(a, dict)):
                bad.append(f"(d) published id {d.get('from')} was newly merged into {d.get('into')} with no "
                           f"acknowledgement; add {{from, into, reason>={MIN_REASON} chars}} to {ACKS_REL} "
                           "if intended (ingest-file order alone can cause this, R17).")
    return bad


def format_failure(bad: list[str]) -> str:
    return "[FATAL] id contract violated:\n  " + "\n  ".join(bad)


AUTO = "auto"


def evaluate(root: Path, live_ids: list[str], deps: list[dict], rev: str | None, hwm,
             live_keys: dict | None = None) -> tuple[list[str], dict]:
    """Gather published/baseline/acks for ``root`` and run :func:`check`. rev None = no baseline.
    ``hwm=AUTO`` (the build, which WRITES the mark) proposes max(committed mark, every id seen)
    instead of judging the committed file; the standalone check passes the committed value."""
    published_by_tag, warn = tag_ids(root)
    published = set().union(*published_by_tag.values()) if published_by_tag else None
    base = baseline_state(root, rev) if published_by_tag is not None else None
    if hwm == AUTO:
        hwm = max(max_num(set(live_ids) | {d.get("from") for d in deps} | (published or set())
                          | (base["live"] if base else set())),
                  read_hwm(root) or 0, (base or {}).get("hwm") or 0)
    bad = check(live_ids, deps, published, hwm, base, read_acks(root), live_keys,
                getattr(tag_ids, "keys", None))
    info = {"tags": len(published_by_tag or {}), "published": len(published or ()), "live": len({i for i in live_ids if i}),
            "tombstoned": len({d.get("from") for d in deps if d.get("from")}), "hwm": hwm,
            "baseline": base["rev"] if base else None, "warning": warn,
            "mark": max(max_num(set(live_ids) | {d.get("from") for d in deps} | (published or set())
                                | (base["live"] if base else set())), hwm or 0, (base or {}).get("hwm") or 0)}
    return bad, info


def enforce(root: Path, rev: str | None, live_ids: list[str], deps: list[dict], hwm,
            suffix: str = "", live_keys: dict | None = None) -> dict:
    bad, info = evaluate(root, live_ids, deps, rev, hwm, live_keys)
    if bad:
        raise ContractError(format_failure(bad) + (("\n" + suffix) if suffix else ""))
    if info["warning"]:
        print(f"[id-contract] WARNING: {info['warning']}; skipped (a), (c) vs baseline and (d).", file=sys.stderr)
    else:
        print(f"[id-contract] ok: {info['published']} ids across {info['tags']} tags, {info['live']} live, "
              f"{info['tombstoned']} tombstoned, high-water {info['hwm']}, baseline {info['baseline']}")
    return info


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    ap.add_argument("--base", default=None, help=f"baseline revision (default: ${input_guard.BASELINE_ENV} or HEAD)")
    a = ap.parse_args(argv)
    root = Path(a.root)
    try:
        rev = input_guard.resolve_baseline(root, a.base)
        inc = _read_json(root, INC_REL, "the corpus")
        if inc is None:
            raise ContractError(f"[FATAL] id contract: {INC_REL} is missing.")
        deps = deprecations_from_doc(_read_json(root, DEP_REL, "the tombstones"))
        enforce(root, rev, live_ids_from_doc(inc), deps, read_hwm(root),
                live_keys=live_keys_from_rows(inc.get("incidents", [])))
    except SystemExit as e:
        print(e.code if isinstance(e.code, str) else e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
