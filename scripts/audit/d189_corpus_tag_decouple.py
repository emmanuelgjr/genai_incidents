"""D189-F1: measure how `corpus` depends on tag text (label-scientist, 2026-12-14).

Evidence script for docs/audits/D189-F1-corpus-tag-decouple-2026-12-14.md. Every
build runs inside a throw-away detached git worktree under --scratch (removed
afterwards); the repository tree is only read. No network, no model calls.

    python scripts/audit/d189_corpus_tag_decouple.py dryrun --variant V --scratch DIR [--ref REF] --json OUT
        V = base   unchanged classifier (reproducibility control: must give an empty delta)
            probe  unchanged decisions, plus a per-entry attribution log (OUT.probe.jsonl)
            a      classifier text excludes `mit-risk-domain:*` tags
            b      classifier text excludes every tag
            emptypin  (refs with the D189-F1 pin only) the pin emptied: must reproduce variant a's moves
    python scripts/audit/d189_corpus_tag_decouple.py report --dir DIR [--ref REF]
    python scripts/audit/d189_corpus_tag_decouple.py sample --dir DIR --variant a [--seed 20261214 --n 24] [--exclude-prior] --out CSV
    python scripts/audit/d189_corpus_tag_decouple.py prior  --dir DIR --variant a
    python scripts/audit/d189_corpus_tag_decouple.py replay141 [--before 3698b289^1 --after 3698b289]
    python scripts/audit/d189_corpus_tag_decouple.py tagswap --ref REF --scratch DIR --json OUT [--old-tags-ref 3698b289^1]

`dryrun` patches the scratch copy of scripts/merge_and_dedupe.py (the classifier text
expression only) and rebuilds with parse_existing.py + merge_and_dedupe.py, the same
offline path as `make merge`; it then diffs data/incidents.json per entity against REF.
`tagswap` is the build-level fire test: it rewrites the scratch copy of ingest/aiid_full.json so
every row's `mit-risk-domain:*` tags are the ones that row had at --old-tags-ref (before #141),
rebuilds with REF's code, and diffs per entity against REF. Old code moves corpus; pinned code must not.
`report` reads the JSON files that `dryrun` wrote into --dir. `replay141` re-scores refresh
#141's 57 corpus flips under each variant's classifier text, from the published rows.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import os
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REF = "origin/main"
DEFAULT_SEED = 20261214
MIT = "mit-risk-domain:"

# The exact classifier-text expression at origin/main ae16b9b8 (merge_and_dedupe.py:817-823).
_TEXT_OLD = '''    text = (
        (entry.get("title") or "")
        + " "
        + desc_text
        + " "
        + " ".join(entry.get("tags") or [])
    ).lower()
'''
_TAGS_EXPR = {
    "a": '[t for t in (entry.get("tags") or []) if not str(t).startswith("mit-risk-domain:")]',
    "b": "[]",
}
# Probe: decisions unchanged; logs, per classified entry, the decision under each variant's
# text and which tags carry a keyword. Appended after the function body's first line.
_PROBE_HOOK = '''
def _d189_decide(text):
    if any(kw in text for kw in _SECURITY_KEYWORDS_FOR_CORPUS):
        return "security", "rule"
    if any(kw in text for kw in _AI_HARM_KEYWORDS):
        return "ai-harm", "rule"
    return "security", "default"


def _d189_probe(entry, base_text):
    import json as _j
    tags = [str(t) for t in (entry.get("tags") or [])]
    def txt(ts):
        return (base_text + " " + " ".join(ts)).lower()
    rec = {
        "key": sorted(str(s) for s in (entry.get("source_ids") or [])),
        "cve": bool(entry.get("cve_ids")),
        "seed": entry.get("description_source") == "aiaaic",
        "all": _d189_decide(txt(tags)),
        "a": _d189_decide(txt([t for t in tags if not t.startswith("mit-risk-domain:")])),
        "b": _d189_decide(txt([])),
        "tag_sec": {t: [k for k in _SECURITY_KEYWORDS_FOR_CORPUS if k in t.lower()] for t in tags},
        "tag_harm": {t: [k for k in _AI_HARM_KEYWORDS if k in t.lower()] for t in tags},
        "nontag_sec": [k for k in _SECURITY_KEYWORDS_FOR_CORPUS if k in base_text.lower()],
        "nontag_harm": [k for k in _AI_HARM_KEYWORDS if k in base_text.lower()],
    }
    rec["tag_sec"] = {t: v for t, v in rec["tag_sec"].items() if v}
    rec["tag_harm"] = {t: v for t, v in rec["tag_harm"].items() if v}
    with open(os.environ["D189_PROBE_LOG"], "a", encoding="utf-8") as fh:
        fh.write(_j.dumps(rec, sort_keys=True) + "\\n")

'''
_PROBE_CALL = '''    if not entry.get("cve_ids"):
        _d189_probe(entry, (entry.get("title") or "") + " " + desc_text)
'''


def git_show(ref: str, path: str) -> bytes:
    return subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, check=True,
                          capture_output=True).stdout


def load_rows(ref: str) -> list[dict]:
    return json.loads(git_show(ref, "data/incidents.json").decode("utf-8"))["incidents"]


def family(r: dict) -> str:
    """Source family of a row: the set of source-id prefixes, e.g. 'AIID' or 'AIID+OECD'."""
    fams = set()
    for s in r.get("source_ids") or []:
        s = str(s)
        fams.add(s.split("-", 1)[0] if "-" in s else s)
    return "+".join(sorted(fams)) or "-"


def _patch(path: Path, old: str, new: str) -> None:
    src = path.read_text(encoding="utf-8")
    if src.count(old) != 1:
        sys.exit(f"patch anchor not found exactly once in {path}")
    path.write_text(src.replace(old, new), encoding="utf-8")


def entity_delta(before: list[dict], after: list[dict]) -> dict:
    b = {e["id"]: e for e in before}
    a = {e["id"]: e for e in after}
    fields = collections.defaultdict(dict)
    for i in sorted(set(a) & set(b)):
        if a[i] == b[i]:
            continue
        for k in sorted(set(a[i]) | set(b[i])):
            if a[i].get(k, "<absent>") != b[i].get(k, "<absent>"):
                fields[k][i] = [b[i].get(k, "<absent>"), a[i].get(k, "<absent>")]
    return {"rows_before": len(b), "rows_after": len(a),
            "ids_added": sorted(set(a) - set(b)), "ids_removed": sorted(set(b) - set(a)),
            "id_order_equal": [e["id"] for e in before] == [e["id"] for e in after],
            "fields": {k: v for k, v in sorted(fields.items())}}


def _registered_worktrees() -> list[Path]:
    out = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=ROOT, check=True,
                         capture_output=True, text=True).stdout
    return [Path(x[len("worktree "):]).resolve() for x in out.splitlines() if x.startswith("worktree ")]


def _fresh_worktree(scratch_arg: str, name: str, ref: str) -> Path:
    """Add a throw-away worktree at scratch/name. Refuses (never force-removes) when the scratch
    path is inside the repo or inside/equal to any registered worktree, or when the target
    already exists: a stale target from a crashed run is the user's to inspect and remove."""
    scratch = Path(scratch_arg).resolve()
    wt = scratch / name
    for reg in [ROOT] + _registered_worktrees():
        if scratch == reg or reg in scratch.parents or wt == reg:
            sys.exit(f"refusing: --scratch {scratch} is (inside) the registered worktree {reg}")
    if wt.exists():
        sys.exit(f"refusing: {wt} already exists; inspect it, then `git worktree remove` it yourself")
    scratch.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "worktree", "add", "--detach", str(wt), ref], cwd=ROOT, check=True,
                   capture_output=True)
    return wt


def cmd_dryrun(a) -> int:
    wt = _fresh_worktree(a.scratch, f"wt-d189-{a.variant}", a.ref)
    probe_log = Path(a.json).resolve().with_suffix(".probe.jsonl")
    try:
        mad = wt / "scripts" / "merge_and_dedupe.py"
        if a.variant in _TAGS_EXPR:
            _patch(mad, _TEXT_OLD, _TEXT_OLD.replace('(entry.get("tags") or [])', "(" + _TAGS_EXPR[a.variant] + ")"))
        elif a.variant == "emptypin":
            pin = wt / "ingest" / "pins" / "aiid_mit_domain.json"
            if not pin.exists():
                sys.exit(f"{a.ref} has no D189-F1 pin")
            pin.write_text('{"schema": 1, "count": 0, "domains": {}}\n', encoding="utf-8")
        elif a.variant == "probe":
            _patch(mad, "def _classify_corpus(entry: dict) -> str:\n",
                   _PROBE_HOOK + "def _classify_corpus(entry: dict) -> str:\n")
            _patch(mad, _TEXT_OLD, _PROBE_CALL + _TEXT_OLD)
            probe_log.unlink(missing_ok=True)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", D189_PROBE_LOG=str(probe_log))
        for s in ("parse_existing.py", "merge_and_dedupe.py"):
            p = subprocess.run([sys.executable, f"scripts/{s}"], cwd=wt, env=env, capture_output=True,
                               text=True, encoding="utf-8", errors="replace")
            if p.returncode:
                sys.exit(f"{s} failed:\n{p.stdout[-3000:]}\n{p.stderr[-3000:]}")
        before = load_rows(a.ref)
        after = json.loads((wt / "data" / "incidents.json").read_text(encoding="utf-8"))["incidents"]
        d = entity_delta(before, after)
        changed = subprocess.run(["git", "status", "--porcelain"], cwd=wt, capture_output=True,
                                 text=True).stdout.splitlines()
        d["files_changed"] = sorted(x[3:] for x in changed if x.strip())
        d["variant"] = a.variant
        d["ref"] = subprocess.run(["git", "rev-parse", a.ref], cwd=ROOT, capture_output=True,
                                  text=True).stdout.strip()
        Path(a.json).write_bytes((json.dumps(d, indent=1, sort_keys=True) + "\n").encode("utf-8"))
        print(f"== dryrun {a.variant} on {d['ref'][:8]}: rows {d['rows_before']}->{d['rows_after']}, "
              f"added {len(d['ids_added'])}, removed {len(d['ids_removed'])}, id order equal {d['id_order_equal']}")
        for k, ids in d["fields"].items():
            print(f"   field {k:<22} {len(ids):>5} rows")
        print(f"   files changed by the build {d['files_changed']}")
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=ROOT, capture_output=True)
    return 0


def cmd_tagswap(a) -> int:
    wt = _fresh_worktree(a.scratch, "wt-d189-tagswap", a.ref)
    try:
        old = {str(r.get("source_id")): [t for t in r.get("tags") or [] if str(t).startswith(MIT)]
               for r in json.loads(git_show(a.old_tags_ref, "ingest/aiid_full.json").decode("utf-8"))}
        src = wt / "ingest" / "aiid_full.json"
        rows = json.loads(src.read_text(encoding="utf-8"))
        swapped = 0
        for r in rows:
            sid = str(r.get("source_id"))
            if sid not in old:
                continue
            live = [t for t in r.get("tags") or [] if str(t).startswith(MIT)]
            if live != old[sid]:
                r["tags"] = [t for t in r.get("tags") or [] if not str(t).startswith(MIT)] + old[sid]
                swapped += 1
        src.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        for s in ("parse_existing.py", "merge_and_dedupe.py"):
            p = subprocess.run([sys.executable, f"scripts/{s}"], cwd=wt, env=env, capture_output=True,
                               text=True, encoding="utf-8", errors="replace")
            if p.returncode:
                sys.exit(f"{s} failed:\n{p.stdout[-3000:]}\n{p.stderr[-3000:]}")
        d = entity_delta(load_rows(a.ref),
                         json.loads((wt / "data" / "incidents.json").read_text(encoding="utf-8"))["incidents"])
        d["ref"] = subprocess.run(["git", "rev-parse", a.ref], cwd=ROOT, capture_output=True,
                                  text=True).stdout.strip()
        d["rows_tag_swapped_in_ingest"] = swapped
        Path(a.json).write_bytes((json.dumps(d, indent=1, sort_keys=True) + "\n").encode("utf-8"))
        mv = d["fields"].get("corpus", {})
        print(f"== tagswap on {d['ref'][:8]} (MIT tags from {a.old_tags_ref}): ingest rows swapped {swapped}; "
              f"corpus moves {len(mv)} {dict(collections.Counter(f'{o}->{n}' for o, n in mv.values()))}")
        for k, ids in d["fields"].items():
            print(f"   field {k:<22} {len(ids):>5} rows")
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=ROOT, capture_output=True)
    return 0


def _probe_by_id(dirp: Path, rows: list[dict]) -> dict[str, dict]:
    """Map probe records (keyed by sorted source_ids at classification time) to INC ids."""
    by_key = collections.defaultdict(list)
    for r in rows:
        by_key[tuple(sorted(str(s) for s in r.get("source_ids") or []))].append(r["id"])
    out, unmatched, ambiguous = {}, 0, 0
    for line in (dirp / "probe.probe.jsonl").read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        ids = by_key.get(tuple(rec["key"]), [])
        if len(ids) != 1:
            unmatched += not ids
            ambiguous += len(ids) > 1
            continue
        out[ids[0]] = rec
    print(f"probe records mapped to ids: {len(out)} (unmatched {unmatched}, ambiguous {ambiguous})")
    return out


def _moves(d: dict) -> dict[str, list]:
    return d["fields"].get("corpus", {})


def cmd_report(a) -> int:
    dirp = Path(a.dir)
    rows = load_rows(a.ref)
    byid = {r["id"]: r for r in rows}
    probe = _probe_by_id(dirp, rows)
    standing = lambda r: r.get("status") not in ("retracted", "unverified")  # noqa: E731
    print(f"classified (non-CVE, corpus not source-set) rows seen by the probe: {len(probe)}")
    for v in ("base", "probe", "a", "b"):
        f = dirp / f"{v}.json"
        if not f.exists():
            print(f"[{v}] missing {f}")
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        mv = _moves(d)
        print(f"\n[{v}] ref {d['ref'][:8]}  rows {d['rows_before']}->{d['rows_after']}  "
              f"added {len(d['ids_added'])} removed {len(d['ids_removed'])}  files {d['files_changed']}")
        for k, ids in d["fields"].items():
            print(f"   field {k:<18} {len(ids):>5}")
        if not mv:
            continue
        dirs = collections.Counter(f"{o}->{n}" for o, n in mv.values())
        print(f"   corpus moves by direction {dict(dirs)}")
        print(f"   ... standing rows only {sum(1 for i in mv if standing(byid[i]))}")
        print(f"   corpus moves by source family {dict(collections.Counter(family(byid[i]) for i in mv).most_common())}")
        lm = d["fields"].get("label_method", {})
        lmc = collections.Counter(
            f"{(o or {}).get('corpus')}->{(n or {}).get('corpus')}" for o, n in lm.values()
            if (o or {}).get("corpus") != (n or {}).get("corpus"))
        print(f"   label_method.corpus changes {dict(lmc)} (rows with corpus label_method changed: {sum(lmc.values())})")
        other_lm = [i for i, (o, n) in lm.items()
                    if {k: v for k, v in (o or {}).items() if k != "corpus"}
                    != {k: v for k, v in (n or {}).items() if k != "corpus"}]
        print(f"   label_method changes on fields other than corpus: {len(other_lm)}")
        # Different-route check (agreement 6): the probe predicted each row's decision under this
        # variant from build-time inputs; the built output must move exactly those rows.
        if v in ("a", "b"):
            pred = {i for i, rec in probe.items() if rec[v][0] != rec["all"][0]}
            built = set(mv)
            print(f"   probe-predicted corpus moves {len(pred)}; built {len(built)}; "
                  f"predicted-not-built {sorted(pred - built)[:10]}; built-not-predicted {sorted(built - pred)[:10]}")
            predm = {i for i, rec in probe.items() if rec[v] != rec["all"]}
            print(f"   probe-predicted (corpus, method) changes {len(predm)} "
                  f"(corpus moves {len(pred)} + method-only {len(predm - pred)})")
            if v == "b":
                fam = collections.Counter()
                for i in mv:
                    rec = probe.get(i, {})
                    hits = set(rec.get("tag_sec", {})) | set(rec.get("tag_harm", {}))
                    fams = sorted({t.split(":")[0] + (":*" if ":" in t else "") for t in hits}) or ["(cross-boundary)"]
                    for t in fams:
                        fam[(f"{mv[i][0]}->{mv[i][1]}", t)] += 1
                print("   deciding tag (family) for variant-b moves (a row may count under several):")
                for (dirn, t), n in sorted(fam.items(), key=lambda x: (-x[1], x[0])):
                    print(f"      {dirn:<22} {t:<45} {n}")
                kw = collections.Counter()
                for i in mv:
                    rec = probe.get(i, {})
                    for t, ks in list(rec.get("tag_sec", {}).items()) + list(rec.get("tag_harm", {}).items()):
                        for k in ks:
                            kw[(t, k)] += 1
                print("   tag -> keyword hits on variant-b moved rows (top 25):")
                for (t, k), n in kw.most_common(25):
                    print(f"      {t:<55} {k!r:<14} {n}")
    if a.summary:
        out = {}
        for f in sorted(dirp.glob("*.json")):
            d = json.loads(f.read_text(encoding="utf-8"))
            if "fields" not in d:
                continue
            out[f.stem] = {
                "ref": d["ref"], "rows_before": d["rows_before"], "rows_after": d["rows_after"],
                "ids_added": d["ids_added"], "ids_removed": d["ids_removed"],
                "id_order_equal": d.get("id_order_equal"),
                "rows_tag_swapped_in_ingest": d.get("rows_tag_swapped_in_ingest"),
                "fields_changed": {k: sorted(v) for k, v in d["fields"].items()},
                "corpus": {i: v for i, v in sorted(d["fields"].get("corpus", {}).items())},
                "label_method_corpus": {i: [(o or {}).get("corpus"), (n or {}).get("corpus")]
                                        for i, (o, n) in sorted(d["fields"].get("label_method", {}).items())},
            }
        Path(a.summary).write_bytes((json.dumps(out, indent=1, sort_keys=True) + "\n").encode("utf-8"))
        print(f"\nsummary of {sorted(out)} -> {a.summary}")
    return 0


def cmd_sample(a) -> int:
    rows = {r["id"]: r for r in load_rows(a.ref)}
    d = json.loads((Path(a.dir) / f"{a.variant}.json").read_text(encoding="utf-8"))
    mv = _moves(d)
    prior = prior_adjudicated()
    ids = sorted(i for i in mv if not (a.exclude_prior and i in prior))
    rng = random.Random(a.seed)
    # Stratify by direction so the smaller direction is represented (half each, or all of it).
    by_dir = collections.defaultdict(list)
    for i in ids:
        by_dir[f"{mv[i][0]}->{mv[i][1]}"].append(i)
    pick = []
    per = max(1, a.n // max(1, len(by_dir)))
    for k in sorted(by_dir):
        pool = by_dir[k]  # id-sorted, so the draw depends only on the seed and the move set
        pick += sorted(rng.sample(pool, min(per, len(pool))))
    with open(a.out, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["id", "direction", "population_in_direction", "source_ids", "title", "description",
                    "mit_tag", "r1_corpus", "r2_corpus", "r1_move_right", "r2_move_right", "note"])
        for i in pick:
            r = rows[i]
            mit = ";".join(t for t in r.get("tags") or [] if str(t).startswith(MIT))
            dirn = f"{mv[i][0]}->{mv[i][1]}"
            w.writerow([i, dirn, len(by_dir[dirn]), " ".join(r.get("source_ids") or []),
                        r.get("title"), r.get("description"), mit, "", "", "", "", ""])
    print(f"wrote {len(pick)} rows (seed {a.seed}; pool {len(ids)}, excluded as prior-adjudicated "
          f"{len(mv) - len(ids)}; strata {dict((k, len(v)) for k, v in by_dir.items())}) -> {a.out}")
    return 0


PRIOR_DIR = ROOT / "docs" / "audits" / "aiid-corpus-classifier-2026-11-24"


def prior_adjudicated() -> dict[str, tuple[str, str]]:
    """id -> (R1, R2) corpus from the 2026-11-24 audit's adjudications (made before D189-F1
    existed, so blind to which rows this task's options move)."""
    import io
    out: dict[str, tuple[str, str]] = {}
    for f in ("adjudication.csv", "holdout_adjudication.csv", "new24.csv"):
        lines = [x for x in (PRIOR_DIR / f).read_text(encoding="utf-8").splitlines(True)
                 if not x.startswith("#")]
        for r in csv.DictReader(io.StringIO("".join(lines))):
            out.setdefault(r["id"], (r["adjudicated_corpus"], r["r2_corpus"]))
    return out


def cmd_prior(a) -> int:
    """Score a variant's moves against the 2026-11-24 adjudications (the independent route)."""
    d = json.loads((Path(a.dir) / f"{a.variant}.json").read_text(encoding="utf-8"))
    mv = _moves(d)
    prior = prior_adjudicated()
    hit = {i: prior[i] for i in sorted(mv) if i in prior}
    print(f"variant {a.variant}: {len(mv)} corpus moves; {len(hit)} were adjudicated on 2026-11-24")
    for k, name in ((0, "R1"), (1, "R2")):
        right = sum(1 for i, v in hit.items() if v[k] == mv[i][1])
        print(f"   {name}: move right {right}, move wrong {len(hit) - right}  "
              f"(right = adjudicated corpus equals the variant's new value)")
    for i, (r1, r2) in hit.items():
        print(f"   {i}  {mv[i][0]}->{mv[i][1]}  R1 {r1:<8} R2 {r2}")
    return 0


def _decide(text: str) -> str:
    sys.path.insert(0, str(ROOT / "scripts"))
    import merge_and_dedupe as m  # noqa: E402
    if any(kw in text for kw in m._SECURITY_KEYWORDS_FOR_CORPUS):
        return "security"
    if any(kw in text for kw in m._AI_HARM_KEYWORDS):
        return "ai-harm"
    return "security"


def cmd_replay141(a) -> int:
    """#141's corpus flips, re-scored from the published rows (AIID rows: title + template
    description; no AIAAIC seed involved) with each variant's tag set, before and after."""
    b = {r["id"]: r for r in load_rows(a.before)}
    af = {r["id"]: r for r in load_rows(a.after)}
    flips = sorted(i for i in set(b) & set(af) if b[i].get("corpus") != af[i].get("corpus"))
    print(f"#141 corpus flips ({a.before} -> {a.after}): {len(flips)}")
    tally = collections.Counter()
    for i in flips:
        x, y = b[i], af[i]
        other = sorted(k for k in set(x) | set(y)
                       if x.get(k) != y.get(k) and k not in ("tags", "corpus", "label_method", "updated",
                                                              "last_seen", "history"))
        def t(r, keep):
            tags = [str(s) for s in r.get("tags") or [] if keep(str(s))]
            return ((r.get("title") or "") + " " + (r.get("description") or "") + " " + " ".join(tags)).lower()
        res = {}
        for v, keep in (("all", lambda s: True), ("a", lambda s: not s.startswith(MIT)), ("b", lambda s: False)):
            res[v] = (_decide(t(x, keep)), _decide(t(y, keep)))
        mit_b = [s for s in x.get("tags") or [] if str(s).startswith(MIT)]
        mit_a = [s for s in y.get("tags") or [] if str(s).startswith(MIT)]
        dirn = f"{x.get('corpus')}->{y.get('corpus')}"
        tally[(dirn, "published-reproduced", res["all"] == (x.get("corpus"), y.get("corpus")))] += 1
        tally[(dirn, "a-holds", res["a"][0] == res["a"][1])] += 1
        tally[(dirn, "b-holds", res["b"][0] == res["b"][1])] += 1
        tally[(dirn, "other-content-fields-changed", bool(other))] += 1
        tally[(dirn, f"mit {'|'.join(mit_b) or '(none)'} -> {'|'.join(mit_a) or '(none)'}", True)] += 1
    for k, n in sorted(tally.items()):
        print(f"   {k[0]:<20} {k[1]:<95} {k[2]!s:<6} {n}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("dryrun")
    p.add_argument("--variant", choices=["base", "probe", "a", "b", "emptypin"], required=True)
    p.add_argument("--scratch", required=True)
    p.add_argument("--ref", default=DEFAULT_REF)
    p.add_argument("--json", required=True)
    p.set_defaults(fn=cmd_dryrun)
    p = sub.add_parser("report")
    p.add_argument("--dir", required=True)
    p.add_argument("--ref", default=DEFAULT_REF)
    p.add_argument("--summary", help="write a compact per-entity summary of every dryrun/tagswap JSON in --dir")
    p.set_defaults(fn=cmd_report)
    p = sub.add_parser("sample")
    p.add_argument("--dir", required=True)
    p.add_argument("--variant", default="a")
    p.add_argument("--ref", default=DEFAULT_REF)
    p.add_argument("--seed", type=int, default=DEFAULT_SEED)
    p.add_argument("--n", type=int, default=24)
    p.add_argument("--out", required=True)
    p.add_argument("--exclude-prior", action="store_true",
                   help="draw only from moved rows NOT adjudicated by the 2026-11-24 audit")
    p.set_defaults(fn=cmd_sample)
    p = sub.add_parser("prior")
    p.add_argument("--dir", required=True)
    p.add_argument("--variant", default="a")
    p.set_defaults(fn=cmd_prior)
    p = sub.add_parser("tagswap")
    p.add_argument("--ref", required=True)
    p.add_argument("--scratch", required=True)
    p.add_argument("--json", required=True)
    p.add_argument("--old-tags-ref", default="3698b289^1")
    p.set_defaults(fn=cmd_tagswap)
    p = sub.add_parser("replay141")
    p.add_argument("--before", default="3698b289^1")
    p.add_argument("--after", default="3698b289")
    p.set_defaults(fn=cmd_replay141)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
