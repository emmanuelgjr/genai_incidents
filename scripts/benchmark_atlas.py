"""scripts/benchmark_atlas.py -- WS2-T1: score the repo's HEURISTIC MITRE ATLAS
mappings against MITRE's own case-study technique labels.

Ground truth
    The pinned ATLAS release committed under ``ingest/atlas/`` (named by
    ``ingest/atlas/ATLAS.provenance.json``). For each case study, the gold set is
    every ``AML.T*`` target of its ``relationships.<CS>.employs`` steps -- the
    procedure steps MITRE itself labelled.

Evaluated case studies ("the overlap")
    Case studies that are BOTH in the pinned release AND ingested into the
    corpus: rows of ``ingest/atlas_full.json`` (the case-study text) whose
    ``ATLAS-AML.CSxxxx`` source id also appears on exactly one published row of
    ``data/incidents.json``. Case studies in the release but not ingested are
    listed as excluded, never silently dropped.

Systems scored (every ATLAS field is withheld from every heuristic input; see
"Input independence" below for what that does and does not guarantee)
    merge_text         merge_and_dedupe heuristics from the case-study TEXT only:
                       normalize_entry() on the atlas_full.json row with every
                       label field blanked (mitre_atlas, tactics, owasp_*, nist,
                       attack_vector) -> seed_frameworks_from_vector() ->
                       fill_taxonomy(). Exercises classify_attack_vector,
                       _VECTOR_TO_OWASP_LLM, _VECTOR_TO_ATLAS_SEED, LLM_TO_ATLAS
                       and the pinned-id translation table.          [GATED]
    merge_owasp        merge_and_dedupe step 4c on the PUBLISHED row with
                       mitre_atlas/mitre_atlas_tactics withheld (owasp_llm,
                       owasp_asi, nist_ai_rmf, attack_vector kept):
                       seed_frameworks_from_vector() -> fill_taxonomy().
                       Exercises LLM_TO_ATLAS / ASI_TO_ATLAS as applied.  [GATED]
    legacy_owasp       parse_existing.derive_atlas_and_nist() on the same inputs,
                       then merge_and_dedupe.fill_taxonomy() (the path legacy
                       rows take through `make merge`).               [GATED]
    merge_as_ingested  context: merge heuristics on the atlas_full.json row as
                       ingested (its constant attack_vector kept), ATLAS
                       withheld -- what the pipeline does with that source row.
    published          context: the mitre_atlas actually shipped on the row
                       (union of every merged source + heuristics). Not a
                       heuristic; reported so readers see shipped quality.
    naive_top_k        context: predict the k most frequent gold techniques of
                       the overlap for every case study (k = median gold-set
                       size; in-sample, so an optimistic baseline).

    Input independence. merge_text sees only MITRE's case-study title and
    description (ingest/atlas_full.json, which carries no technique ids) with
    every label field blanked: it is independent of the gold labels.
    merge_owasp and legacy_owasp see no ATLAS id either, but their OWASP codes
    and attack_vector come from the PUBLISHED row, which was built largely from
    the hand-curated ingest/atlas_incidents.json (whose rows also carry curated
    ATLAS ids, not MITRE's verbatim). Those curators may have read MITRE's
    pages, so these two systems share `published`'s curator dependency. The
    generated block quantifies it (curator-dependency line).
    tests/test_benchmark_atlas.py::test_no_gold_id_reaches_a_heuristic_input
    checks that no gold technique id appears in any heuristic input.

    Every heuristic is CALLED, never reimplemented, so a change to the merge
    heuristics moves these numbers. merge_and_dedupe's step 4b (inline in
    main()) adds only a CWE fallback on top of normalize_entry()'s own
    classify_attack_vector call; case-study rows carry no cwe_ids (asserted),
    so 4b cannot change a merge_text prediction.

Matching levels: ``exact`` (ids compared verbatim) and ``parent`` (every
sub-technique AML.Txxxx.yyy rolled up to AML.Txxxx on both sides).
Micro P/R/F1 sum TP/FP/FN over (case study, technique) pairs. Macro F1 is the
unweighted mean of per-technique F1 over the UNION of gold and predicted
techniques (a technique only ever predicted, never gold, scores 0 -- the
sklearn ``average='macro'`` convention). Deterministic: no randomness, no
network, no model calls.

Usage
    python scripts/benchmark_atlas.py                  # print summary
    python scripts/benchmark_atlas.py --write-docs     # regenerate docs/LABEL_QUALITY.md block
    python scripts/benchmark_atlas.py --check          # CI: invariant-8 gate + doc drift
    python scripts/benchmark_atlas.py --write-baseline # re-baseline (reviewed change only)
    python scripts/benchmark_atlas.py --corpus-impact  # corpus rows carrying each mapping-table key

Exit codes: 0 ok; 1 gate/drift failure; 2 cannot run (missing/corrupt input).
"""

from __future__ import annotations

import argparse
import copy
import json
import statistics
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import atlas_pin  # noqa: E402
import merge_and_dedupe as mad  # noqa: E402
import parse_existing as pe  # noqa: E402

DATA_PATH = ROOT / "data" / "incidents.json"
ATLAS_FULL_PATH = ROOT / "ingest" / "atlas_full.json"
PIN_PATH = ROOT / "mappings" / "mitre_atlas.json"
DOC_PATH = ROOT / "docs" / "LABEL_QUALITY.md"
BASELINE_PATH = ROOT / "docs" / "benchmark_atlas_baseline.json"

BEGIN = "<!-- benchmark_atlas:begin (generated by scripts/benchmark_atlas.py --write-docs; do not hand-edit) -->"
END = "<!-- benchmark_atlas:end -->"

GATED = ("merge_text", "merge_owasp", "legacy_owasp")
SYSTEMS = ("merge_text", "merge_owasp", "legacy_owasp", "merge_as_ingested", "published", "naive_top_k")
LEVELS = ("exact", "parent")
TOLERANCE_POINTS = 2.0
CS_PREFIX = "ATLAS-"
LABEL_FIELDS_BLANK = ("mitre_atlas", "mitre_atlas_tactics", "owasp_llm", "owasp_asi", "nist_ai_rmf")


class BenchmarkInputError(RuntimeError):
    pass


# --------------------------------------------------------------------------- inputs

def _load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BenchmarkInputError(f"{path}: {exc}") from exc


def parent(tid: str) -> str:
    return tid.rsplit(".", 1)[0] if tid.count(".") >= 2 else tid


def load_gold() -> tuple[dict[str, set[str]], dict]:
    """case-study id -> set of AML.T* ids MITRE labels it with; plus pin meta."""
    path = atlas_pin.snapshot_path()
    release = atlas_pin.load_release(path)
    rel = release.get("relationships") or {}
    gold: dict[str, set[str]] = {}
    for cs_id in sorted(release.get("case-studies") or {}):
        steps = (rel.get(cs_id) or {}).get("employs") or []
        ids = {s.get("target") or "" for s in steps}
        gold[cs_id] = {t for t in ids if t.startswith("AML.T") and not t.startswith("AML.TA")}
    prov = _load_json(atlas_pin.PROVENANCE_PATH)
    meta = {
        "atlas_version": str((release.get("collection") or {}).get("version") or prov.get("collection_version")),
        "snapshot_file": prov.get("file"),
        "snapshot_sha256": prov.get("sha256"),
    }
    return gold, meta


def load_inputs(gold: dict[str, set[str]]):
    """Return (overlap ids, text rows by cs, published rows by cs, exclusions)."""
    full = _load_json(ATLAS_FULL_PATH)
    text_rows = {}
    for r in full:
        sid = r.get("source_id") or ""
        if sid.startswith(CS_PREFIX + "AML.CS"):
            text_rows[sid[len(CS_PREFIX):]] = r
    data = _load_json(DATA_PATH)
    pub_rows: dict[str, list[dict]] = {}
    for e in data.get("incidents") or []:
        for sid in e.get("source_ids") or []:
            if sid.startswith(CS_PREFIX + "AML.CS"):
                pub_rows.setdefault(sid[len(CS_PREFIX):], []).append(e)
    excluded = {}
    overlap = []
    for cs in sorted(gold):
        if cs not in text_rows:
            excluded[cs] = "in the pinned release but not in ingest/atlas_full.json (not ingested)"
        elif cs not in pub_rows:
            excluded[cs] = "ingested but no published row carries its source id"
        elif len(pub_rows[cs]) != 1:
            excluded[cs] = f"{len(pub_rows[cs])} published rows carry its source id (ambiguous)"
        elif not gold[cs]:
            excluded[cs] = "MITRE labels no technique for it"
        else:
            overlap.append(cs)
    for cs in sorted(set(text_rows) - set(gold)):
        excluded[cs] = "ingested but absent from the pinned release (retired upstream?)"
    return overlap, text_rows, {cs: pub_rows[cs][0] for cs in overlap}, excluded


# --------------------------------------------------------------------------- heuristics (called, never reimplemented)

def _strip_all_labels(raw: dict, keep_vector: bool) -> dict:
    r = copy.deepcopy(raw)
    for f in LABEL_FIELDS_BLANK:
        r[f] = []
    r.pop("mitre_atlas_tactic", None)
    if not keep_vector:
        r["attack_vector"] = ""
    return r


def merge_text_input(raw: dict, keep_vector: bool = False) -> dict:
    """The exact object merge_text hands to normalize_entry()."""
    return _strip_all_labels(raw, keep_vector)


def merge_owasp_input(row: dict) -> dict:
    """The exact object merge_owasp (and legacy_owasp) start from: the published
    row with its ATLAS fields withheld."""
    e = copy.deepcopy(row)
    e["mitre_atlas"] = []
    e["mitre_atlas_tactics"] = []
    return e


def run_merge_text(raw: dict, keep_vector: bool = False) -> dict:
    e = mad.normalize_entry(merge_text_input(raw, keep_vector))
    if e is None:
        raise BenchmarkInputError(f"normalize_entry rejected {raw.get('source_id')}")
    if e.get("cwe_ids"):  # step 4b's CWE fallback would apply; not modelled here
        raise BenchmarkInputError(f"{raw.get('source_id')} carries cwe_ids; benchmark assumption broken")
    mad.seed_frameworks_from_vector(e)
    mad.fill_taxonomy(e)
    return e


def run_merge_owasp(row: dict) -> dict:
    e = merge_owasp_input(row)
    mad.seed_frameworks_from_vector(e)
    mad.fill_taxonomy(e)
    return e


def run_legacy_owasp(row: dict) -> dict:
    e = merge_owasp_input(row)
    atlas, _nist = pe.derive_atlas_and_nist(e.get("owasp_llm") or [], e.get("owasp_asi") or [],
                                            e.get("attack_vector") or "")
    e["mitre_atlas"] = list(atlas)
    e["mitre_atlas_tactics"] = []
    mad.fill_taxonomy(e)
    return e


def predictions(overlap, text_rows, pub_rows, gold) -> dict[str, dict[str, set[str]]]:
    preds = {s: {} for s in SYSTEMS}
    for cs in overlap:
        preds["merge_text"][cs] = set(run_merge_text(text_rows[cs])["mitre_atlas"])
        preds["merge_as_ingested"][cs] = set(run_merge_text(text_rows[cs], keep_vector=True)["mitre_atlas"])
        preds["merge_owasp"][cs] = set(run_merge_owasp(pub_rows[cs])["mitre_atlas"])
        preds["legacy_owasp"][cs] = set(run_legacy_owasp(pub_rows[cs])["mitre_atlas"])
        preds["published"][cs] = set(pub_rows[cs].get("mitre_atlas") or [])
    return preds


def naive_top_k(overlap, gold, level) -> tuple[int, list[str]]:
    sets = [_lvl(gold[cs], level) for cs in overlap]
    k = int(statistics.median(len(s) for s in sets))
    freq = Counter(t for s in sets for t in s)
    top = [t for t, _ in sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))[:k]]
    return k, top


# --------------------------------------------------------------------------- metrics

def _lvl(ids, level: str) -> set[str]:
    return {parent(t) for t in ids} if level == "parent" else set(ids)


def _prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def score(gold_sets: dict[str, set[str]], pred_sets: dict[str, set[str]]) -> dict:
    tp, fp, fn = Counter(), Counter(), Counter()
    for cs, g in gold_sets.items():
        p = pred_sets.get(cs, set())
        for t in g & p:
            tp[t] += 1
        for t in p - g:
            fp[t] += 1
        for t in g - p:
            fn[t] += 1
    labels = sorted(set(tp) | set(fp) | set(fn))
    per = {}
    for t in labels:
        P, R, F = _prf(tp[t], fp[t], fn[t])
        per[t] = {"support": tp[t] + fn[t], "predicted": tp[t] + fp[t], "tp": tp[t], "p": P, "r": R, "f1": F}
    mP, mR, mF = _prf(sum(tp.values()), sum(fp.values()), sum(fn.values()))
    macro = statistics.fmean(v["f1"] for v in per.values()) if per else 0.0
    return {
        "micro": {"p": mP, "r": mR, "f1": mF},
        "macro_f1": macro,
        "n_labels": len(labels),
        "tp": sum(tp.values()), "fp": sum(fp.values()), "fn": sum(fn.values()),
        "empty_predictions": sum(1 for cs in gold_sets if not pred_sets.get(cs)),
        "mean_pred_size": statistics.fmean(len(pred_sets.get(cs, ())) for cs in gold_sets),
        "per_technique": per,
    }


# --------------------------------------------------------------------------- mapping-table cells

def _cells():
    """(table, key, emitted id, translated id, kind) for every heuristic cell that emits an ATLAS id."""
    tr = mad._ATLAS_TRANSLATIONS
    out = []
    for name, table, kind in (
        ("merge_and_dedupe.LLM_TO_ATLAS", mad.LLM_TO_ATLAS, "owasp_llm"),
        ("merge_and_dedupe.ASI_TO_ATLAS", mad.ASI_TO_ATLAS, "owasp_asi"),
        ("merge_and_dedupe._VECTOR_TO_ATLAS_SEED", mad._VECTOR_TO_ATLAS_SEED, "seed_vector"),
        ("parse_existing.LLM_TO_ATLAS", pe.LLM_TO_ATLAS, "owasp_llm"),
        ("parse_existing.ASI_TO_ATLAS", pe.ASI_TO_ATLAS, "owasp_asi"),
        ("parse_existing.ATTACK_VECTOR_HINTS", {k: v[0] for k, v in pe.ATTACK_VECTOR_HINTS.items()}, "hint_vector"),
    ):
        for key in sorted(table):
            for t in table[key]:
                out.append((name, key, t, tr.get(t, t), kind))
    return out


def _cell_fires(kind: str, key: str, inp: dict) -> bool:
    if kind in ("owasp_llm", "owasp_asi"):
        return key in (inp.get(kind) or [])
    if kind == "hint_vector":
        return (inp.get("attack_vector") or "").lower().strip() == key
    # seed_vector: seed_frameworks_from_vector only fires with no framework at all
    if inp.get("owasp_llm") or inp.get("owasp_asi") or inp.get("nist_ai_rmf"):
        return False
    return (inp.get("attack_vector") or "").strip() == key


def cell_table(overlap, text_rows, pub_rows, gold) -> list[dict]:
    """For each cell: on how many overlap case studies it fires (per input regime)
    and how often its translated target is in MITRE's gold set."""
    text_inputs = {}
    for cs in overlap:
        e = mad.normalize_entry(_strip_all_labels(text_rows[cs], keep_vector=False))
        # inputs AS SEEN by fill_taxonomy in merge_text: seeded OWASP + vector
        pre = copy.deepcopy(e)
        pre["mitre_atlas"] = []
        mad.seed_frameworks_from_vector(pre)
        text_inputs[cs] = {"owasp_llm": pre.get("owasp_llm") or [], "owasp_asi": pre.get("owasp_asi") or [],
                           "attack_vector": e.get("attack_vector"), "nist_ai_rmf": []}
    rows = []
    for name, key, emitted, target, kind in _cells():
        rec = {"table": name, "key": key, "emitted": emitted, "target": target,
               "gold_support_exact": sum(1 for cs in overlap if target in gold[cs]),
               "gold_support_parent": sum(1 for cs in overlap if parent(target) in _lvl(gold[cs], "parent"))}
        for regime, inputs in (("pub", {cs: pub_rows[cs] for cs in overlap}), ("text", text_inputs)):
            if name.startswith("parse_existing") and regime == "text":
                continue  # legacy path never sees case-study text
            fired = [cs for cs in overlap if _cell_fires(kind, key, inputs[cs])]
            rec[f"fires_{regime}"] = len(fired)
            rec[f"hits_exact_{regime}"] = sum(1 for cs in fired if target in gold[cs])
            rec[f"hits_parent_{regime}"] = sum(1 for cs in fired if parent(target) in _lvl(gold[cs], "parent"))
        rows.append(rec)
    return rows


# --------------------------------------------------------------------------- input provenance

CURATED_PATH = ROOT / "ingest" / "atlas_incidents.json"


def curator_dependency(overlap, pub_rows, gold, preds) -> dict:
    """How much of merge_owasp / legacy_owasp rests on OWASP codes a curator wrote:
    overlap rows whose published row carries OWASP codes, how many of those have a
    hand-curated ingest/atlas_incidents.json row that itself carries OWASP codes,
    and the exact TPs of each OWASP-input system on that curated subset."""
    curated = {}
    for r in _load_json(CURATED_PATH):
        sid = r.get("source_id") or ""
        if sid.startswith(CS_PREFIX + "AML.CS"):
            curated[sid[len(CS_PREFIX):]] = r
    with_pub = [cs for cs in overlap if pub_rows[cs].get("owasp_llm") or pub_rows[cs].get("owasp_asi")]
    cur_sub = [cs for cs in with_pub
               if cs in curated and (curated[cs].get("owasp_llm") or curated[cs].get("owasp_asi"))]
    out = {"overlap_with_curated_row": sum(1 for cs in overlap if cs in curated),
           "with_published_owasp": len(with_pub), "curated_owasp": len(cur_sub)}
    for s in ("merge_owasp", "legacy_owasp"):
        out[s] = {"tp": sum(len(preds[s][cs] & gold[cs]) for cs in overlap),
                  "tp_on_curated": sum(len(preds[s][cs] & gold[cs]) for cs in cur_sub)}
    return out


# --------------------------------------------------------------------------- run

def run() -> dict:
    gold, meta = load_gold()
    overlap, text_rows, pub_rows, excluded = load_inputs(gold)
    if not overlap:
        raise BenchmarkInputError("empty overlap: no case study is both pinned and ingested")
    preds = predictions(overlap, text_rows, pub_rows, gold)
    results = {}
    naive = {}
    for level in LEVELS:
        gl = {cs: _lvl(gold[cs], level) for cs in overlap}
        k, top = naive_top_k(overlap, gold, level)
        naive[level] = {"k": k, "techniques": top}
        for s in SYSTEMS:
            ps = ({cs: set(top) for cs in overlap} if s == "naive_top_k"
                  else {cs: _lvl(preds[s][cs], level) for cs in overlap})
            results.setdefault(s, {})[level] = score(gl, ps)
    return {
        "meta": meta,
        "n_release": len(gold),
        "overlap": overlap,
        "excluded": excluded,
        "gold_sizes": [len(gold[cs]) for cs in overlap],
        "gold_distinct": len({t for cs in overlap for t in gold[cs]}),
        "results": results,
        "naive": naive,
        "cells": cell_table(overlap, text_rows, pub_rows, gold),
        "curator": curator_dependency(overlap, pub_rows, gold, preds),
        "gold": {cs: sorted(gold[cs]) for cs in overlap},
        "preds": {s: {cs: sorted(v) for cs, v in preds[s].items()} for s in preds if preds[s]},
    }


def gated_metrics(res: dict) -> dict:
    return {s: {lv: {"micro_f1": round(res["results"][s][lv]["micro"]["f1"], 4),
                     "macro_f1": round(res["results"][s][lv]["macro_f1"], 4)} for lv in LEVELS}
            for s in GATED}


def check_gate(res: dict, baseline: dict) -> list[str]:
    errs = []
    if baseline.get("atlas_version") != res["meta"]["atlas_version"]:
        errs.append(f"baseline is for ATLAS {baseline.get('atlas_version')!r} but the pin is "
                    f"{res['meta']['atlas_version']!r}: the ground truth changed. Re-baseline in the same PR "
                    f"(python scripts/benchmark_atlas.py --write-baseline --write-docs) and justify the delta.")
    if baseline.get("case_studies") != res["overlap"]:
        errs.append("evaluated case-study set differs from the baseline's "
                    f"(baseline n={len(baseline.get('case_studies') or [])}, now n={len(res['overlap'])}); "
                    "re-baseline in a reviewed PR.")
    cur = gated_metrics(res)
    tol = float(baseline.get("tolerance_points", TOLERANCE_POINTS))
    for s in GATED:
        for lv in LEVELS:
            for m in ("micro_f1", "macro_f1"):
                b = (((baseline.get("gated") or {}).get(s) or {}).get(lv) or {}).get(m)
                if b is None:
                    errs.append(f"baseline has no {s}/{lv}/{m}")
                    continue
                c = cur[s][lv][m]
                if (b - c) * 100 > tol + 1e-9:
                    errs.append(f"invariant 8: {s} {lv} {m} regressed {b:.4f} -> {c:.4f} "
                                f"({(b - c) * 100:.2f} points > {tol} allowed)")
    return errs


# --------------------------------------------------------------------------- rendering

def _f(x: float) -> str:
    return f"{x:.3f}"


def _names() -> dict[str, str]:
    pin = _load_json(PIN_PATH)
    return {k: (v.get("name") or "") for k, v in (pin.get("techniques") or {}).items() if isinstance(v, dict)}


def render_block(res: dict) -> str:
    names = _names()
    n = len(res["overlap"])
    L = [BEGIN, ""]
    L.append(f"Ground truth: MITRE ATLAS **{res['meta']['atlas_version']}** "
             f"(`ingest/atlas/{res['meta']['snapshot_file']}`, sha256 `{res['meta']['snapshot_sha256'][:16]}...`), "
             f"{res['n_release']} case studies in the release.")
    L.append(f"Evaluated (overlap): **n = {n}** case studies; {res['gold_distinct']} distinct gold techniques; "
             f"gold-set size median {statistics.median(res['gold_sizes']):g}, "
             f"min {min(res['gold_sizes'])}, max {max(res['gold_sizes'])}.")
    L.append(f"Excluded: {len(res['excluded'])} (listed at the end of this block).")
    c = res["curator"]
    L.append(f"Curator dependency (merge_owasp, legacy_owasp, published): {c['overlap_with_curated_row']} of the "
             f"{n} have a hand-curated `ingest/atlas_incidents.json` row; {c['with_published_owasp']} published rows "
             f"carry OWASP codes, and on {c['curated_owasp']} of those the curated row itself carries OWASP codes. "
             f"Those {c['curated_owasp']} hold {c['merge_owasp']['tp_on_curated']} of merge_owasp's "
             f"{c['merge_owasp']['tp']} exact TPs and {c['legacy_owasp']['tp_on_curated']} of legacy_owasp's "
             f"{c['legacy_owasp']['tp']}. merge_text has no such dependency.")
    L.append("")
    for level in LEVELS:
        L.append(f"#### Headline, `{level}` matching")
        L.append("")
        L.append("| system | gated | micro P | micro R | micro F1 | macro F1 | labels | TP | FP | FN | empty preds | mean pred size |")
        L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for s in SYSTEMS:
            r = res["results"][s][level]
            label = s if s != "naive_top_k" else f"naive_top_k (k={res['naive'][level]['k']})"
            L.append(f"| {label} | {'yes' if s in GATED else 'no'} | {_f(r['micro']['p'])} | {_f(r['micro']['r'])} | "
                     f"{_f(r['micro']['f1'])} | {_f(r['macro_f1'])} | {r['n_labels']} | {r['tp']} | {r['fp']} | "
                     f"{r['fn']} | {r['empty_predictions']} | {r['mean_pred_size']:.2f} |")
        L.append("")
        L.append(f"naive_top_k techniques ({level}): " + ", ".join(f"`{t}`" for t in res["naive"][level]["techniques"]))
        L.append("")
    if BASELINE_PATH.exists():
        base = _load_json(BASELINE_PATH)
        tol = float(base.get("tolerance_points", TOLERANCE_POINTS))
        cur = gated_metrics(res)
        L.append(f"#### Regression gate (invariant 8): baseline ATLAS {base.get('atlas_version')}, "
                 f"measured {base.get('measured')}, tolerance {tol:g} points")
        L.append("")
        L.append("`armed` = the baseline exceeds the tolerance, so a regression CAN exceed it. An unarmed "
                 "metric cannot fail the gate even if it falls to 0. It is still published, but it guards "
                 "nothing.")
        L.append("")
        L.append("| system | level | metric | baseline | current | armed |")
        L.append("|---|---|---|---|---|---|")
        for s in GATED:
            for lv in LEVELS:
                for m in ("micro_f1", "macro_f1"):
                    b = (((base.get("gated") or {}).get(s) or {}).get(lv) or {}).get(m)
                    armed = "yes" if b is not None and b * 100 > tol else "**no**"
                    L.append(f"| {s} | {lv} | {m} | {b if b is None else f'{b:.4f}'} | {cur[s][lv][m]:.4f} | {armed} |")
        L.append("")
    L.append("#### Mapping-table cells")
    L.append("")
    L.append("`fires` = overlap case studies whose heuristic input carries the key (and, for seed cells, has no "
             "framework mapping at all, the only time the seed applies); `hits` = of those, how many MITRE labels "
             "with the cell's target (exact / parent). `pub` input = the published row's OWASP codes and "
             "attack_vector; `text` input = what merge_text derives from the case-study text. `-` = regime not "
             "applicable. Gold support = overlap case studies MITRE labels with the target (exact / parent); "
             "a cell can only be scored on the case studies where it fires.")
    L.append("")
    L.append("| table | key | emits | target (pinned) | gold support | fires pub | hits pub | fires text | hits text |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for c in res["cells"]:
        tx = (f"{c['fires_text']} | {c['hits_exact_text']} / {c['hits_parent_text']}"
              if "fires_text" in c else "- | -")
        emitted = c["emitted"] if c["emitted"] == c["target"] else f"{c['emitted']} ->"
        L.append(f"| `{c['table']}` | {c['key']} | {emitted} | `{c['target']}` {names.get(c['target'], '')} | "
                 f"{c['gold_support_exact']} / {c['gold_support_parent']} | {c['fires_pub']} | "
                 f"{c['hits_exact_pub']} / {c['hits_parent_pub']} | {tx} |")
    L.append("")
    L.append("#### Per-technique, `exact` matching (gold support >= 1 or predicted by a gated system)")
    L.append("")
    L.append("Columns per system: P / R / F1 (predicted count).")
    L.append("")
    shown = ("merge_text", "merge_owasp", "legacy_owasp", "published")
    L.append("| technique | name | support | " + " | ".join(shown) + " |")
    L.append("|---|---|---|" + "---|" * len(shown))
    techs = set()
    for s in shown:
        techs |= set(res["results"][s]["exact"]["per_technique"])
    sup = {}
    for s in shown:
        for t, v in res["results"][s]["exact"]["per_technique"].items():
            sup[t] = v["support"]
    for t in sorted(techs, key=lambda t: (-sup.get(t, 0), t)):
        if sup.get(t, 0) == 0 and not any(t in res["results"][s]["exact"]["per_technique"]
                                          and res["results"][s]["exact"]["per_technique"][t]["predicted"]
                                          for s in GATED):
            continue
        cells = []
        for s in shown:
            v = res["results"][s]["exact"]["per_technique"].get(t)
            cells.append("-" if v is None else f"{_f(v['p'])} / {_f(v['r'])} / {_f(v['f1'])} ({v['predicted']})")
        L.append(f"| `{t}` | {names.get(t, '')} | {sup.get(t, 0)} | " + " | ".join(cells) + " |")
    L.append("")
    L.append("#### Excluded case studies")
    L.append("")
    reasons = Counter(res["excluded"].values())
    for reason, cnt in sorted(reasons.items()):
        ids = [cs for cs, r in sorted(res["excluded"].items()) if r == reason]
        L.append(f"- {cnt}: {reason}: " + ", ".join(ids))
    L.append("")
    L.append(END)
    return "\n".join(L)


def splice(doc: str, block: str) -> str:
    i, j = doc.find(BEGIN), doc.find(END)
    if i < 0 or j < 0 or j < i:
        raise BenchmarkInputError(f"{DOC_PATH}: generated-block markers missing or out of order")
    return doc[:i] + block + doc[j + len(END):]


def summary(res: dict) -> str:
    out = [f"ATLAS {res['meta']['atlas_version']}: n={len(res['overlap'])} evaluated of {res['n_release']} "
           f"case studies; {len(res['excluded'])} excluded"]
    for lv in LEVELS:
        for s in SYSTEMS:
            r = res["results"][s][lv]
            out.append(f"  {lv:6s} {s:18s} micro P={r['micro']['p']:.3f} R={r['micro']['r']:.3f} "
                       f"F1={r['micro']['f1']:.3f} macro F1={r['macro_f1']:.3f}")
    return "\n".join(out)


def corpus_impact() -> str:
    data = _load_json(DATA_PATH)
    rows = data.get("incidents") or []
    out = ["corpus rows carrying each mapping-table key (data/incidents.json; changes with every refresh):"]
    for name, key, emitted, target, kind in _cells():
        if kind in ("owasp_llm", "owasp_asi"):
            n = sum(1 for e in rows if key in (e.get(kind) or []))
        else:
            n = sum(1 for e in rows if (e.get("attack_vector") or "") == key)
        m = sum(1 for e in rows if target in (e.get("mitre_atlas") or []))
        out.append(f"  {name} {key} -> {target}: {n} rows carry the key; {m} rows carry the target")
        if kind in ("owasp_llm", "owasp_asi"):
            vec = Counter(e.get("attack_vector") or "" for e in rows if key in (e.get(kind) or []))
            out.append("      top attack_vectors: " + ", ".join(f"{v}={c}" for v, c in vec.most_common(6)))
    return "\n".join(out)


def _rel(p: Path) -> str:
    try:
        return p.relative_to(ROOT).as_posix()
    except ValueError:
        return str(p)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--write-docs", action="store_true")
    ap.add_argument("--write-baseline", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--corpus-impact", action="store_true")
    ap.add_argument("--json", action="store_true", help="dump the full result as JSON")
    a = ap.parse_args(argv)
    try:
        res = run()
        if a.corpus_impact:
            print(corpus_impact())
            return 0
        if a.json:
            print(json.dumps({k: v for k, v in res.items()}, indent=1, sort_keys=True, default=sorted))
            return 0
        print(summary(res))
        if a.write_baseline:
            base = {
                "$comment": "WS2-T1 / invariant 8 baseline. Written only by `python scripts/benchmark_atlas.py "
                            "--write-baseline`; a change to this file is a reviewed re-baseline, never a fix for "
                            "a red gate.",
                "atlas_version": res["meta"]["atlas_version"],
                "measured": date.today().isoformat(),
                "tolerance_points": TOLERANCE_POINTS,
                "case_studies": res["overlap"],
                "gated": gated_metrics(res),
            }
            BASELINE_PATH.write_text(json.dumps(base, indent=2) + "\n", encoding="utf-8", newline="\n")
            print(f"wrote {_rel(BASELINE_PATH)}")
        # Rendered AFTER any baseline write: the block embeds the baseline's gate
        # table, so rendering first published the OLD baseline (RCF-F2).
        block = render_block(res)
        if a.write_docs:
            doc = DOC_PATH.read_text(encoding="utf-8")
            new = splice(doc, block)
            if new != doc:
                DOC_PATH.write_text(new, encoding="utf-8", newline="\n")
            print(f"wrote {_rel(DOC_PATH)}")
        if a.check:
            errs = check_gate(res, _load_json(BASELINE_PATH))
            doc = DOC_PATH.read_text(encoding="utf-8")
            if splice(doc, block) != doc:
                errs.append(f"{_rel(DOC_PATH)}: generated block is stale; run "
                            "`python scripts/benchmark_atlas.py --write-docs` and commit")
            if errs:
                for e in errs:
                    print(f"FAIL: {e}")
                return 1
            print("benchmark_atlas: gate OK (no gated F1 more than "
                  f"{TOLERANCE_POINTS:g} points below baseline); doc block current")
        return 0
    except BenchmarkInputError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
