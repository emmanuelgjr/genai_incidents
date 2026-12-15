"""Export integrity (v2.13.0 item 8): SHA256SUMS over every served tree and a
``build_manifest.json`` on every distribution channel.

Two artifacts, one module, so the producers cannot drift apart:

* ``build_manifest.json`` -- which build this copy of the data came from::

      {"commit", "built_at", "built_at_basis", "dirty", "version",
       "incident_count", "retracted_count", "unverified_count",
       "disputed_count", "landmark_count", "taxonomy_versions"}

  Every count and the taxonomy versions are copied from ``data/stats.json``
  (invariant 6: the one count source); only ``commit``/``built_at``/``dirty``
  come from outside it. Schema: ``schema/build_manifest.schema.json``.

* ``SHA256SUMS`` -- standard ``sha256sum -c`` format, one per served tree,
  covering the STIX bundle (docs/data/incidents.stix.json), the TAXII
  collection files (docs/taxii2/) and the MISP feed (docs/misp/) as well as
  the site data. The manifest is written into the tree BEFORE its sums are
  computed, so the sums cover it too.

DETERMINISM. ``built_at`` is NOT wall-clock time. It is the committer date of
``commit`` (or ``SOURCE_DATE_EPOCH`` when set), with ``built_at_basis`` saying
which. A rebuild of the same commit therefore yields a byte-identical manifest
and byte-identical SHA256SUMS, which is what the byte-exact drift gates need.
The manifest is written only in the export/release steps (Pages deploy,
release-assets, publish, the HF export, ``make integrity``), never by
``make build``: it would otherwise put the commit hash (which cannot contain
itself) into committed files and fail the drift check on every commit.

Usage::

    python scripts/export_integrity.py gen            # every existing served tree
    python scripts/export_integrity.py verify         # fail on any mismatch
    python scripts/export_integrity.py manifest --out PATH
    python scripts/export_integrity.py notices --out DIR        # D172: licence notices
    python scripts/export_integrity.py verify-notices --out DIR
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATS_PATH = ROOT / "data" / "stats.json"
SCHEMA_PATH = ROOT / "schema" / "build_manifest.schema.json"

MANIFEST_NAME = "build_manifest.json"
SUMS_NAME = "SHA256SUMS"

# D172 (licence-notice compliance): every distributed copy of the dataset ships
# these four files, byte-identical to the repo root. Paths are relative to the
# repo root AND to each tree that carries them (HF bundle, docs/data, docs/taxii2,
# docs/misp, the Pages root); the GitHub release assets are a flat upload, so
# there the Apache and CC BY 4.0 texts are bare names in RELEASE_NOTICE_NAMES.
NOTICE_FILES: tuple[str, ...] = ("NOTICE-DATA", "LICENSE-DATA", "LICENSES/Apache-2.0.txt",
                                    "LICENSES/CC-BY-4.0.txt")  # D191: NOTICE-DATA points GHSA rows here
RELEASE_NOTICE_NAMES: dict[str, str] = {
    "NOTICE-DATA": "NOTICE-DATA", "LICENSE-DATA": "LICENSE-DATA",
    "LICENSES/Apache-2.0.txt": "Apache-2.0.txt", "LICENSES/CC-BY-4.0.txt": "CC-BY-4.0.txt",
}


def copy_notices(dest: Path, flat: bool = False, src_root: Path | None = None) -> list[str]:
    """Copy the four notice files from the repo root into ``dest`` unchanged.
    A missing source is a build failure, never a silent skip. Returns the
    relative names written (sorted)."""
    import shutil
    src_root = src_root or ROOT
    written = []
    for rel in NOTICE_FILES:
        src = src_root / rel
        if not src.is_file():
            raise SystemExit(f"notice file {rel} is missing from {src_root} -- cannot ship a copy of the dataset without it")
        name = RELEASE_NOTICE_NAMES[rel] if flat else rel
        out = dest / name
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, out)
        written.append(name)
    return sorted(written)


def notice_errors(tree: Path, flat: bool = False, label: str | None = None) -> list[str]:
    """Per-file errors: a notice file absent from ``tree`` or not byte-equal to
    the repo-root original."""
    label = label or tree.name
    errs = []
    for rel in NOTICE_FILES:
        name = RELEASE_NOTICE_NAMES[rel] if flat else rel
        p = tree / name
        if not p.is_file():
            errs.append(f"{label}/{name}: licence notice file missing (D172) -- run scripts/export_integrity.py gen")
        elif p.read_bytes() != (ROOT / rel).read_bytes():
            errs.append(f"{label}/{name}: not byte-identical to the repo-root {rel} (D172)")
    return errs


# Served trees and which files each SHA256SUMS covers. docs/data keeps its
# historical "*.json only" rule (the site fetches JSON); the TAXII and MISP
# trees are hashed whole (JSON, csv, README) because a subscriber pulls all of it.
TREES: dict[str, str] = {
    "docs/data": "*.json",
    "docs/taxii2": "*",
    "docs/misp": "*",
}

MANIFEST_KEYS = (
    "commit", "built_at", "built_at_basis", "dirty", "version",
    "incident_count", "retracted_count", "unverified_count", "disputed_count",
    "landmark_count", "taxonomy_versions",
)
# Copied verbatim from data/stats.json (everything in the manifest but the
# three build-origin fields).
STATS_KEYS = ("version", "incident_count", "retracted_count", "unverified_count",
              "disputed_count", "landmark_count", "taxonomy_versions")


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# --- build_manifest.json ----------------------------------------------------


def _git(*args: str) -> str | None:
    try:
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def git_commit() -> str | None:
    return _git("rev-parse", "HEAD") or os.environ.get("GITHUB_SHA")


def git_dirty() -> bool:
    """True when a TRACKED file differs from HEAD. Untracked/ignored files are
    the build artifacts themselves, so they do not count."""
    out = _git("status", "--porcelain", "--untracked-files=no")
    return bool(out)


def built_at() -> tuple[str, str]:
    """(RFC 3339 UTC timestamp, basis). Never the wall clock."""
    sde = os.environ.get("SOURCE_DATE_EPOCH")
    if sde:
        ts = dt.datetime.fromtimestamp(int(sde), dt.timezone.utc)
        return ts.strftime("%Y-%m-%dT%H:%M:%SZ"), "source-date-epoch"
    ct = _git("show", "-s", "--format=%ct", "HEAD")
    if ct:
        ts = dt.datetime.fromtimestamp(int(ct), dt.timezone.utc)
        return ts.strftime("%Y-%m-%dT%H:%M:%SZ"), "commit-date"
    raise RuntimeError("cannot determine built_at: no SOURCE_DATE_EPOCH and no git history")


def build_manifest(stats: dict | None = None, commit: str | None = None,
                   built: tuple[str, str] | None = None, dirty: bool | None = None) -> dict:
    stats = stats if stats is not None else json.loads(STATS_PATH.read_text(encoding="utf-8"))
    commit = commit or git_commit()
    if not commit:
        raise RuntimeError("cannot determine commit: not a git checkout and GITHUB_SHA unset")
    ts, basis = built or built_at()
    m = {"commit": commit, "built_at": ts, "built_at_basis": basis,
         "dirty": git_dirty() if dirty is None else dirty}
    for k in STATS_KEYS:
        m[k] = stats[k]
    return {k: m[k] for k in MANIFEST_KEYS}


def write_manifest(path: Path, **kw) -> dict:
    """Write ``build_manifest.json`` (to ``path``, or ``path/build_manifest.json``
    when ``path`` is a directory or has no suffix)."""
    if path.is_dir() or path.suffix == "":
        path.mkdir(parents=True, exist_ok=True)
        path = path / MANIFEST_NAME
    m = build_manifest(**kw)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8", newline="\n")
    return m


def validate_manifest(m: dict) -> list[str]:
    import jsonschema
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    v = jsonschema.Draft202012Validator(schema)
    return [f"{'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}"
            for e in sorted(v.iter_errors(m), key=lambda e: list(map(str, e.absolute_path)))]


# --- SHA256SUMS -------------------------------------------------------------


def covered_files(tree: Path, pattern: str) -> list[Path]:
    """Files matching ``pattern`` plus, always, the D172 notice files (so a
    ``*.json``-only tree such as docs/data lists them in its SHA256SUMS too)."""
    files = {p for p in tree.rglob(pattern) if p.is_file() and p.name != SUMS_NAME}
    files |= {tree / rel for rel in NOTICE_FILES if (tree / rel).is_file()}
    return sorted(files)


def write_sums(tree: Path, pattern: str = "*") -> list[str]:
    files = covered_files(tree, pattern)
    if not files:
        raise SystemExit(f"no files matching {pattern!r} under {tree} -- nothing to hash")
    lines = [f"{sha256_of(f)}  {f.relative_to(tree).as_posix()}" for f in files]
    (tree / SUMS_NAME).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return lines


def parse_sums(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if line:
            digest, rel = line.split(None, 1)
            out[rel.lstrip("*")] = digest
    return out


def verify_sums(tree: Path, pattern: str = "*") -> list[str]:
    """Per-file errors (never an aggregate): a mismatching digest, a listed file
    that is missing, or a served file the sums do not list."""
    sums = tree / SUMS_NAME
    if not sums.exists():
        return [f"{tree.name}/{SUMS_NAME} does not exist -- run scripts/export_integrity.py gen"]
    listed = parse_sums(sums.read_text(encoding="utf-8"))
    on_disk = {p.relative_to(tree).as_posix() for p in covered_files(tree, pattern)}
    errors = []
    for rel, want in sorted(listed.items()):
        p = tree / rel
        if not p.is_file():
            errors.append(f"{tree.name}/{rel}: listed in {SUMS_NAME} but the file is missing")
        elif (got := sha256_of(p)) != want:
            errors.append(f"{tree.name}/{rel}: SHA-256 mismatch -- sums say {want}, file hashes to {got}")
    for rel in sorted(on_disk - set(listed)):
        errors.append(f"{tree.name}/{rel}: served but not listed in {SUMS_NAME} -- run scripts/export_integrity.py gen")
    return errors


# --- orchestration ----------------------------------------------------------


def existing_trees(root: Path = ROOT) -> list[tuple[Path, str]]:
    return [(root / rel, pat) for rel, pat in TREES.items() if (root / rel).is_dir()]


def gen_all(root: Path = ROOT, **manifest_kw) -> dict[str, int]:
    """Manifest then sums for every served tree that exists. Returns files hashed per tree."""
    out = {}
    for tree, pat in existing_trees(root):
        copy_notices(tree)
        write_manifest(tree, **manifest_kw)
        out[tree.relative_to(root).as_posix()] = len(write_sums(tree, pat))
    if not out:
        raise SystemExit("none of docs/data, docs/taxii2, docs/misp exists -- run the export steps first")
    return out


STIX_REL = "docs/data/incidents.stix.json"
TAXII_OBJECTS_GLOB = "docs/taxii2/api/collections/*/objects.json"
INCIDENT_TAG_PREFIX = 'genai-incidents:incident-id="'


def _standing_ids_and_cves(root: Path) -> tuple[set[str], set[str], int]:
    """(standing incident ids, non-rejected CVE ids of standing rows, stats incident_count),
    derived from the committed corpus rows -- NOT from the exports or their sums."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from entry_status import stands
    rows = json.loads((root / "data" / "incidents.json").read_text(encoding="utf-8"))["incidents"]
    ids, cves = set(), set()
    for e in rows:
        if stands(e):
            ids.add(e["id"])
            cves |= set(e.get("cve_ids") or []) - set(e.get("rejected_cve_ids") or [])
    stats = json.loads((root / "data" / "stats.json").read_text(encoding="utf-8"))
    return ids, cves, stats["incident_count"]


def _standing_holdings(root: Path) -> tuple[dict[str, tuple[set[str], set[str]]], set[str]]:
    """({standing incident id: (ATLAS techniques it holds, non-rejected CVE ids it holds)}, union of
    the techniques), read straight from data/incidents.json. FU-CODE PGFIX-F1: this is the
    independent route for the relationship / attack-pattern check -- it uses none of export_stix's
    id scheme or emission logic."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from entry_status import stands
    rows = json.loads((root / "data" / "incidents.json").read_text(encoding="utf-8"))["incidents"]
    held: dict[str, tuple[set[str], set[str]]] = {}
    for e in rows:
        if stands(e):
            held[e["id"]] = (set(e.get("mitre_atlas") or []),
                             set(e.get("cve_ids") or []) - set(e.get("rejected_cve_ids") or []))
    return held, set().union(*(t for t, _ in held.values())) if held else set()


def _mapping_errors(label: str, live: list[dict], held: dict[str, tuple[set[str], set[str]]],
                    techniques: set[str]) -> list[str]:
    """Every LIVE relationship / attack-pattern must be re-derivable from the CURRENT corpus.

    Checking only ``ledger ids - live ids`` mirrors the exporter's own skip-if-live rule, so a
    withdrawn mapping whose ``revoked`` marker was stripped (live again, same id) passed (gate-pgfix2:
    1,971 tombstones stripped, 0 errors). Here:
      * a live attack-pattern's ATLAS technique must be carried by some standing row;
      * a live relationship's source_ref must be a live x-genai-incident SDO of a STANDING row, and its
        target must be a live attack-pattern (type "uses") / vulnerability (type "exploits") whose
        technique / CVE that standing row actually holds in data/incidents.json."""
    errs: list[str] = []
    inc_of = {o["id"]: o.get("x_incident_id") for o in live if o.get("type") == "x-genai-incident" and o.get("id")}
    tech_of = {}
    for o in live:
        if o.get("type") == "attack-pattern" and o.get("id"):
            ext = [r.get("external_id") for r in o.get("external_references") or []
                   if r.get("source_name") == "mitre-atlas"]
            tech_of[o["id"]] = ext[0] if ext else None
    cve_of = {o["id"]: o.get("name") for o in live if o.get("type") == "vulnerability" and o.get("id")}
    bad_ap = sorted(str(t) for t in tech_of.values() if t not in techniques)
    if bad_ap:
        errs.append(f"{label}: {len(bad_ap)} live attack-pattern(s) for technique(s) no standing row carries "
                    f"(withdrawn mapping live again?): {bad_ap[:3]}")
    bad: list[str] = []
    for o in live:
        if o.get("type") != "relationship":
            continue
        rtype, src, tgt = o.get("relationship_type"), o.get("source_ref"), o.get("target_ref")
        iid = inc_of.get(src)
        if iid not in held:
            bad.append(f"{o.get('id')}: source {src} is not a live SDO of a standing incident")
        elif rtype == "uses" and tech_of.get(tgt) not in held[iid][0]:
            bad.append(f"{o.get('id')}: {iid} does not hold technique {tech_of.get(tgt)!r} ({tgt})")
        elif rtype == "exploits" and cve_of.get(tgt) not in held[iid][1]:
            bad.append(f"{o.get('id')}: {iid} does not hold CVE {cve_of.get(tgt)!r} ({tgt})")
        elif rtype not in ("uses", "exploits"):
            bad.append(f"{o.get('id')}: unknown relationship_type {rtype!r}")
    if bad:
        errs.append(f"{label}: {len(bad)} live relationship(s) the current corpus does not re-derive "
                    f"(withdrawn mapping live again?): {bad[:3]}")
    return errs


def _ledger(root: Path) -> list[dict]:
    """Every object the committed withdrawal ledger tombstones (data/feed_withdrawals.json).
    A synthetic root without the file has an empty ledger."""
    p = root / "data" / "feed_withdrawals.json"
    if not p.is_file():
        return []
    return [o for w in json.loads(p.read_text(encoding="utf-8")).get("withdrawals", []) for o in w["objects"]]


def _sdo_errors(label: str, objects: list[dict], ids: set[str], cves: set[str], n: int,
                ledger: list[dict] | None = None,
                holdings: tuple[dict, set[str]] | None = None) -> list[str]:
    """Live (non-revoked) objects are checked against the corpus; ``revoked: true`` tombstones
    (R02/D184 RU-08, scripts/export_stix.py _tombstones) are checked separately against the ledger:
    the revoked ids must be exactly the ledger's ids minus any that are live again, and no
    incident may be both revoked and standing."""
    ledger = ledger or []
    live = [o for o in objects if not o.get("revoked")]
    dead = [o for o in objects if o.get("revoked")]
    inc = [o.get("x_incident_id") for o in live if o.get("type") == "x-genai-incident"]
    vul = {o.get("name") for o in live if o.get("type") == "vulnerability"}
    errs = []
    if len(inc) != n or set(inc) != ids or len(set(inc)) != len(inc):
        errs.append(f"{label}: {len(inc)} x-genai-incident SDO(s) ({len(set(inc))} distinct, non-revoked) but "
                    f"data/stats.json incident_count is {n} and the corpus has {len(ids)} standing rows "
                    f"(missing {sorted(ids - set(inc))[:3]}, extra {sorted(set(inc) - ids, key=str)[:3]})")
    if vul != cves:
        errs.append(f"{label}: vulnerability SDO set differs from the non-rejected CVE ids of standing rows "
                    f"({len(vul)} vs {len(cves)}; missing {sorted(cves - vul)[:3]}, extra {sorted(vul - cves)[:3]})")
    # tombstones vs the ledger (STIX ids, every type: incident, relationship, attack-pattern, ...)
    live_stix = {o.get("id") for o in live}
    want = {o["id"] for o in ledger} - live_stix
    got = [o.get("id") for o in dead]
    if set(got) != want or len(set(got)) != len(got):
        errs.append(f"{label}: {len(got)} revoked object(s) ({len(set(got))} distinct) but the withdrawal ledger "
                    f"expects {len(want)} (missing {sorted(want - set(got))[:3]}, "
                    f"not in ledger {sorted(set(got) - want, key=str)[:3]})")
    if holdings is not None:
        errs += _mapping_errors(label, live, *holdings)
    rev_inc = {o.get("x_incident_id") for o in dead if o.get("type") == "x-genai-incident"}
    both = sorted(rev_inc & ids, key=str)
    if both:
        errs.append(f"{label}: incident id(s) both revoked and standing: {both[:3]}")
    return errs


def export_content_errors(root: Path = ROOT, require: frozenset | set = frozenset()) -> list[str]:
    """R22 / audit M21: SHA256SUMS prove a file is the one that was generated, not that it is the
    RIGHT file (sums regenerated over a bundle with an SDO removed still verify). Re-derive the
    expected content from the committed corpus + stats.json and compare with what the exports hold:
      * STIX bundle: non-revoked x-genai-incident SDO ids == standing ids == stats incident_count; the
        vulnerability SDO set == the non-rejected CVE ids of standing rows
      * TAXII collection objects.json: the same two checks
      * MISP feed: the set of incident-id tags over all attributes == standing ids
      * every live relationship / attack-pattern re-derives from the corpus's standing rows (a withdrawn
        mapping whose `revoked` was stripped does not)
      * revoked tombstones (STIX/TAXII only; MISP has none): revoked ids == the ledger's ids, and no
        incident is both revoked and standing
    A tree that exists is always checked; a file belonging to a REQUIRED tree must exist."""
    errors: list[str] = []
    ids, cves, n = _standing_ids_and_cves(root)
    ledger = _ledger(root)
    holdings = _standing_holdings(root)
    stix = root / STIX_REL
    if stix.is_file():
        errors += _sdo_errors(STIX_REL, json.loads(stix.read_text(encoding="utf-8"))["objects"], ids, cves, n, ledger, holdings)
    elif "docs/data" in require:
        errors.append(f"{STIX_REL}: missing although docs/data is required -- run scripts/export_stix.py")
    taxii = sorted(root.glob(TAXII_OBJECTS_GLOB))
    if (root / "docs/taxii2").is_dir() or "docs/taxii2" in require:
        if not taxii:
            errors.append("docs/taxii2: no collection objects.json -- run scripts/export_taxii.py")
        for t in taxii:
            objs = json.loads(t.read_text(encoding="utf-8")).get("objects", [])
            errors += _sdo_errors(t.relative_to(root).as_posix(), objs, ids, cves, n, ledger, holdings)
    misp_dir = root / "docs" / "misp"
    if misp_dir.is_dir() or "docs/misp" in require:
        seen: set[str] = set()
        files = ([p for p in misp_dir.glob("*.json") if p.name not in ("manifest.json", MANIFEST_NAME)]
                 if misp_dir.is_dir() else [])
        if not files:
            errors.append("docs/misp: no event files -- run scripts/export_misp.py")
        for p in files:
            for a in json.loads(p.read_text(encoding="utf-8")).get("Event", {}).get("Attribute", []):
                for t in a.get("Tag", []):
                    nm = t.get("name", "")
                    if nm.startswith(INCIDENT_TAG_PREFIX):
                        seen.add(nm[len(INCIDENT_TAG_PREFIX):-1])
        if files and seen != ids:
            errors.append(f"docs/misp: incident-id set has {len(seen)} ids but the corpus has {len(ids)} standing rows "
                          f"(missing {sorted(ids - seen)[:3]}, extra {sorted(seen - ids)[:3]})")
    return errors


def verify_all(root: Path = ROOT, require: tuple[str, ...] = ()) -> list[str]:
    """``require``: trees (keys of TREES) that MUST exist. Without it the check passes on whichever
    subset exists (a11y builds only docs/data) -- which let a missing TAXII/MISP tree ship (M20)."""
    errors = []
    for r in require:
        if r not in TREES:
            errors.append(f"--require {r!r}: unknown tree (known: {', '.join(TREES)})")
        elif not (root / r).is_dir():
            errors.append(f"{r}: required tree is missing -- run the export steps before verifying")
    trees = existing_trees(root)
    if not trees:
        return errors + ["none of docs/data, docs/taxii2, docs/misp exists -- run the export steps first"]
    for tree, pat in trees:
        errors.extend(verify_sums(tree, pat))
        errors.extend(notice_errors(tree))
        mp = tree / MANIFEST_NAME
        if not mp.exists():
            errors.append(f"{tree.name}/{MANIFEST_NAME} does not exist")
        else:
            m = json.loads(mp.read_text(encoding="utf-8"))
            errors.extend(f"{tree.name}/{MANIFEST_NAME}: {e}" for e in validate_manifest(m))
            errors.extend(f"{tree.name}/{MANIFEST_NAME}: {e}" for e in manifest_vs_stats(m))
    # Content re-derivation needs the corpus. At the real repo root a missing corpus raises (never
    # skips); only a synthetic root (unit-test site trees) with no data/incidents.json is exempt.
    if root == ROOT or (root / "data" / "incidents.json").is_file():
        errors.extend(export_content_errors(root, set(require)))
    return errors


def manifest_vs_stats(m: dict, stats: dict | None = None) -> list[str]:
    """A shipped manifest's counts and taxonomy versions must equal data/stats.json
    (invariant 6). Sums prove the file is the one that was generated; this proves
    what was generated still says what stats.json says."""
    stats = stats if stats is not None else json.loads(STATS_PATH.read_text(encoding="utf-8"))
    return [f"{k} is {m.get(k)!r} but data/stats.json says {stats.get(k)!r}"
            for k in STATS_KEYS if m.get(k) != stats.get(k)]


def summary(root: Path = ROOT) -> str:
    return ", ".join(
        f"{t.relative_to(root).as_posix()} ({len(parse_sums((t / SUMS_NAME).read_text(encoding='utf-8')))} files)"
        for t, _ in existing_trees(root))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("gen")
    vf = sub.add_parser("verify")
    vf.add_argument("--require", default="", help="comma-separated trees that must exist")
    np_ = sub.add_parser("notices", help="copy the D172 licence notices into a directory (the Pages root)")
    np_.add_argument("--out", required=True, type=Path)
    np_.add_argument("--flat", action="store_true")
    vp = sub.add_parser("verify-notices", help="fail unless a directory carries the notices byte-identically")
    vp.add_argument("--out", required=True, type=Path)
    vp.add_argument("--flat", action="store_true")
    mp = sub.add_parser("manifest")
    mp.add_argument("--out", required=True, type=Path)
    args = ap.parse_args(argv)
    if args.cmd == "gen":
        for tree, n in gen_all().items():
            print(f"[export-integrity] {tree}: {MANIFEST_NAME} + {SUMS_NAME} over {n} file(s)")
        return 0
    if args.cmd == "notices":
        print(f"[export-integrity] notices -> {args.out}: " + ", ".join(copy_notices(args.out, flat=args.flat)))
        return 0
    if args.cmd == "verify-notices":
        errs = notice_errors(args.out, flat=args.flat, label=str(args.out))
        for e in errs:
            print(f"::error::{e}")
        if not errs:
            print(f"[export-integrity] {args.out}: notice files present and byte-identical")
        return 1 if errs else 0
    if args.cmd == "manifest":
        m = write_manifest(args.out)
        print(f"[export-integrity] wrote {args.out}: commit {m['commit'][:12]} built_at {m['built_at']}")
        return 0
    errors = verify_all(require=tuple(x for x in args.require.split(",") if x))
    if errors:
        print("::error::export integrity check failed:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("[export-integrity] clean: " + summary())
    return 0


if __name__ == "__main__":
    sys.exit(main())
