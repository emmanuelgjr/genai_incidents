"""D200 delta tool: per-entity, all-field comparison of a CONTROL rebuild of the base tree vs the
branch rebuild (working agreement 2 and 6(d)). Read-only. Emits the audit's .json and .md.

    python -I docs/audits/D200-swarmproof-ingest-delta-2026-12-23.py \
        --control CONTROL/incidents.json --after data/incidents.json --base-hwm 17623 \
        --build-date 2026-12-23 --out-json X.json --out-md X.md [--selftest]

CONTROL = `git show <base>:data/incidents.json`, which is also what a clean rebuild of the base tree
produces (verified: build of the base tree, git status clean). The expected change set on existing rows is
derived INDEPENDENTLY from ingest/wave14_swarmproof.attach.json with this file's own URL normaliser (not
merge_and_dedupe.normalize_url), so an agreement between the two is not the merger confirming itself.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ALLOWED_EXISTING_FIELDS = {"references", "updated", "last_seen"}
PREFIX = "SWARMPROOF-"


def nurl(u: str) -> str:
    """Independent normaliser: scheme and www stripped, fragment dropped, host+path lower-cased, trailing
    slash dropped, query kept verbatim."""
    u = re.sub(r"^https?://(www\.)?", "", (u or "").strip(), flags=re.I).split("#", 1)[0]
    path, _, q = u.partition("?")
    return path.lower().rstrip("/") + (("?" + q) if q else "")


def expected_refs(base_row: dict, attachments: list[dict]) -> list[dict]:
    """base references followed by every attached reference whose normalised URL is not yet present, in
    attachment-file order (the order the merger applies them: sorted file name, file order)."""
    refs = [dict(r) for r in base_row.get("references") or []]
    seen = {nurl(r.get("url", "")) for r in refs}
    for a in attachments:
        for r in a["references"]:
            u = nurl(r["url"])
            if u and u not in seen:
                seen.add(u)
                refs.append({k: r[k] for k in ("title", "url", "type") if r.get(k)})
    return refs


def check(control: dict, after: dict, wave_rows: list[dict], attach: dict, hwm: int, build_date: str,
          suppress: set[str]) -> tuple[dict, list[str]]:
    """-> (report, errors). errors is empty only if every delta is declared by the ingest outputs."""
    errors: list[str] = []
    B = {e["id"]: e for e in control["incidents"]}
    A = {e["id"]: e for e in after["incidents"]}
    removed = sorted(set(B) - set(A))
    added = sorted(set(A) - set(B))
    if removed:
        errors.append(f"REMOVED rows (invariant 3): {removed[:5]}")
    # ---- IDs (invariant 9): appended after the base high-water mark, contiguous, no reuse
    nums = [int(i.split("-")[1]) for i in added]
    if nums and (min(nums) <= hwm or nums != list(range(min(nums), min(nums) + len(nums)))):
        errors.append(f"new ids not contiguous after high-water {hwm}: {added[:3]}..{added[-3:]}")
    # ---- which wave rows are in the corpus
    by_src = {}
    for e in after["incidents"]:
        for s in e.get("source_ids") or []:
            if s.startswith(PREFIX):
                by_src.setdefault(s, []).append(e["id"])
    dup = {s: v for s, v in by_src.items() if len(v) > 1}
    if dup:
        errors.append(f"a wave source id is held by two rows: {dup}")
    wave_ids = [r["source_id"] for r in wave_rows]
    absent = [s for s in wave_ids if s not in by_src]
    expected_absent = [r["source_id"] for r in wave_rows if ({r["source_id"]} | set(r.get("cve_ids") or [])) & suppress]
    if sorted(absent) != sorted(expected_absent):
        errors.append(f"wave rows missing from the corpus {sorted(absent)} != rows the #88 suppress list drops {sorted(expected_absent)}")
    new_from_wave = sorted(i for ids in by_src.values() for i in ids)
    if new_from_wave != added:
        errors.append(f"rows added ({len(added)}) are not exactly the wave rows present ({len(new_from_wave)}): "
                      f"{sorted(set(added) ^ set(new_from_wave))[:5]}")
    # ---- existing rows: per-entity, every field
    atts_by_target = defaultdict(list)
    for a in attach["attachments"]:
        atts_by_target[a["target"]["inc_id"]].append(a)
    changed_fields: dict[str, set[str]] = defaultdict(set)
    per_row = {}
    for i in sorted(set(A) & set(B)):
        old, new = B[i], A[i]
        if old == new:
            if i in atts_by_target and expected_refs(old, atts_by_target[i]) != old.get("references"):
                errors.append(f"{i}: an attachment targets this row but its references did not change")
            continue
        fs = {f for f in set(old) | set(new) if old.get(f) != new.get(f)}
        for f in fs:
            changed_fields[f].add(i)
        und = fs - ALLOWED_EXISTING_FIELDS
        if und:
            errors.append(f"{i}: UNDECLARED field change(s) {sorted(und)}")
        if i not in atts_by_target:
            errors.append(f"{i}: changed ({sorted(fs)}) but no attachment targets it")
            continue
        exp = expected_refs(old, atts_by_target[i])
        if new.get("references") != exp:
            errors.append(f"{i}: references differ from base + attached (expected {len(exp)}, got {len(new.get('references') or [])})")
        if (new.get("references") or [])[: len(old.get("references") or [])] != (old.get("references") or []):
            errors.append(f"{i}: base references are not an exact prefix of the new list")
        if new.get("updated") != build_date or new.get("last_seen") != build_date:
            errors.append(f"{i}: updated/last_seen {new.get('updated')}/{new.get('last_seen')} != build date {build_date}")
        if old.get("added") != new.get("added"):
            errors.append(f"{i}: `added` changed {old.get('added')} -> {new.get('added')} (invariant 4)")
        per_row[i] = {"refs_before": len(old.get("references") or []), "refs_after": len(new.get("references") or []),
                      "updated": [old.get("updated"), new.get("updated")], "last_seen": [old.get("last_seen"), new.get("last_seen")],
                      "attached_from": [a["from"][len(PREFIX):] for a in atts_by_target[i]],
                      "urls_added": [r["url"] for r in new["references"][len(old.get("references") or []):]]}
    # every attachment target that exists must have changed unless every URL was already present
    for t, atts in atts_by_target.items():
        if t not in B:
            errors.append(f"attachment target {t} is not a base row")
        elif t not in per_row and expected_refs(B[t], atts) != (B[t].get("references") or []):
            errors.append(f"{t}: attachments expected to add references but the row is unchanged")
    # ---- new rows
    wave_by_sid = {r["source_id"]: r for r in wave_rows}
    new_summary = []
    fields_set_by_build = Counter()
    for i in added:
        e = A[i]
        sid = next(s for s in e["source_ids"] if s.startswith(PREFIX))
        w = wave_by_sid.get(sid)
        if w is None:
            errors.append(f"{i}: no wave row for {sid}")
            continue
        if e["source_ids"] != [sid] and sorted(e["source_ids"]) != sorted([sid]):
            errors.append(f"{i}: source_ids {e['source_ids']} != [{sid}] (the row absorbed another source's key)")
        for f in ("title", "date", "year", "category", "description", "affected", "references", "tags", "quality_tier",
                  "description_provenance", "description_source", "content_license"):
            if e.get(f) != w.get(f):
                errors.append(f"{i}: field {f} differs from the wave row")
        if (e.get("cve_ids") or []) != (w.get("cve_ids") or []) or (e.get("cwe_ids") or []) != (w.get("cwe_ids") or []):
            errors.append(f"{i}: cve_ids/cwe_ids differ from the wave row")
        if e.get("added") != build_date:
            errors.append(f"{i}: added {e.get('added')} != build date {build_date}")
        for f in e:
            if f not in w:
                fields_set_by_build[f] += 1
        new_summary.append(i)
    dist = {f: dict(Counter(str(A[i].get(f)) for i in added).most_common()) for f in
            ("corpus", "severity", "category", "attack_vector", "tier", "quality_tier", "year")}
    dist["incident_type"] = dict(Counter(("hazard" if "swarmproof-hazard" in A[i]["tags"] else "incident") for i in added))
    stats_note = {"incident_count": [control.get("incident_count"), after.get("incident_count")]}
    report = {
        "rows": {"control": len(B), "after": len(A), "delta": len(A) - len(B)},
        "incident_count": stats_note["incident_count"],
        "new_ids": {"first": added[0] if added else None, "last": added[-1] if added else None, "count": len(added),
                    "base_high_water": hwm, "contiguous_after_high_water": not any("contiguous" in e for e in errors)},
        "removed_ids": removed,
        "wave_rows_total": len(wave_rows),
        "wave_rows_not_in_corpus_dropped_by_issue88_suppress": sorted(absent),
        "existing_rows_changed": len(per_row),
        "existing_rows_changed_fields": {f: len(v) for f, v in sorted(changed_fields.items())},
        "existing_rows_unchanged": len(set(A) & set(B)) - len(per_row),
        "references_added_total": sum(len(v["urls_added"]) for v in per_row.values()),
        "per_changed_row": per_row,
        "new_row_distribution": dist,
        "fields_present_on_new_rows_set_by_the_build_not_the_wave_file": dict(fields_set_by_build),
        "errors": errors,
    }
    return report, errors


def selftest(control, after, wave_rows, attach, hwm, build_date, suppress) -> list[dict]:
    """Deliberately corrupt the AFTER side in six ways; each must be reported, the clean copy must not."""
    clean_errs = check(control, after, wave_rows, attach, hwm, build_date, suppress)[1]
    out = [{"mutation": "none (control: the unmutated AFTER file must report 0 errors)", "errors": len(clean_errs),
            "fired": len(clean_errs) == 0}]
    changed = sorted(i for i in {e["id"] for e in after["incidents"]} & {e["id"] for e in control["incidents"]}
                     if {e["id"]: e for e in after["incidents"]}[i] != {e["id"]: e for e in control["incidents"]}[i])
    ids = [e["id"] for e in control["incidents"]]
    untouched = next(i for i in ids if i not in set(changed))

    def mutate(fn):
        a = copy.deepcopy(after)
        idx = {e["id"]: e for e in a["incidents"]}
        fn(a, idx)
        return check(control, a, wave_rows, attach, hwm, build_date, suppress)[1]
    cases = {
        "severity changed on an untouched existing row": lambda a, ix: ix[untouched].__setitem__("severity", "Critical" if ix[untouched].get("severity") != "Critical" else "Low"),
        "title changed on an attached row": lambda a, ix: ix[changed[0]].__setitem__("title", ix[changed[0]]["title"] + " X"),
        "attached row's references reordered": lambda a, ix: ix[changed[0]]["references"].reverse(),
        "`added` changed on an attached row": lambda a, ix: ix[changed[0]].__setitem__("added", "2020-01-01"),
        "`updated` bumped on an untouched row": lambda a, ix: ix[untouched].__setitem__("updated", build_date),
        "an existing row removed": lambda a, ix: a["incidents"].remove(ix[untouched]),
        "a new row's title changed": lambda a, ix: next(e for e in a["incidents"] if PREFIX in "".join(e.get("source_ids") or [])).__setitem__("title", "tampered"),
        "a new row given a reused (low) id": lambda a, ix: next(e for e in a["incidents"] if PREFIX in "".join(e.get("source_ids") or [])).__setitem__("id", "INC-00001"),
    }
    for name, fn in cases.items():
        errs = mutate(fn)
        out.append({"mutation": name, "errors": len(errs), "fired": bool(errs), "first_error": errs[0] if errs else None})
    return out


def to_md(r: dict, st: list[dict] | None) -> str:
    L = ["# D200 delta tool output (machine-generated; see the audit for the reading)", ""]
    L.append(f"- rows control {r['rows']['control']} -> after {r['rows']['after']} ({r['rows']['delta']:+d}); removed ids {len(r['removed_ids'])}")
    L.append(f"- new ids {r['new_ids']['first']}..{r['new_ids']['last']} ({r['new_ids']['count']}), base high-water {r['new_ids']['base_high_water']}")
    L.append(f"- existing rows changed {r['existing_rows_changed']}; fields: {r['existing_rows_changed_fields']}; unchanged {r['existing_rows_unchanged']}")
    L.append(f"- references added {r['references_added_total']}; wave rows dropped by the #88 suppress list: {r['wave_rows_not_in_corpus_dropped_by_issue88_suppress']}")
    L.append(f"- errors: {len(r['errors'])}")
    L += [f"  - {e}" for e in r["errors"][:20]]
    if st:
        L += ["", "Self-test (mutations of the AFTER file; each must be reported):"]
        L += [f"- {s['mutation']}: {'OK' if s['fired'] else 'FAILED'} ({s['errors']} error(s))" for s in st]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--control", required=True)
    ap.add_argument("--after", default=str(ROOT / "data" / "incidents.json"))
    ap.add_argument("--wave", default=str(ROOT / "ingest" / "wave14_swarmproof.json"))
    ap.add_argument("--attach", default=str(ROOT / "ingest" / "wave14_swarmproof.attach.json"))
    ap.add_argument("--suppress", default=str(ROOT / "data" / "issue88_remediation.json"))
    ap.add_argument("--base-hwm", type=int, required=True)
    ap.add_argument("--build-date", required=True)
    ap.add_argument("--out-json")
    ap.add_argument("--out-md")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731
    control, after, wave, attach = load(a.control), load(a.after), load(a.wave), load(a.attach)
    suppress = set(load(a.suppress).get("exclude_suppress_source_ids") or [])
    report, errors = check(control, after, wave, attach, a.base_hwm, a.build_date, suppress)
    st = selftest(control, after, wave, attach, a.base_hwm, a.build_date, suppress) if a.selftest else None
    if st:
        report["selftest"] = st
    if a.out_json:
        Path(a.out_json).write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    if a.out_md:
        Path(a.out_md).write_text(to_md(report, st), encoding="utf-8", newline="\n")
    print(to_md(report, st))
    if st and any(not s["fired"] for s in st[1:]):
        print("SELFTEST FAILED: a mutation was not reported", file=sys.stderr)
        return 2
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
