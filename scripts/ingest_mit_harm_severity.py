"""Fetch the MIT AI Incident Tracker's harm-severity ratings (plan U6, ruling D210).

    python scripts/ingest_mit_harm_severity.py --fetch     # network; about three hours; can be stopped and re-run
    python scripts/ingest_mit_harm_severity.py --build     # offline; writes ingest/mit_harm_severity.json

One request per AIID incident id that a published entry cites. Only the direct severity ratings, the
upstream highest score and four provenance fields are kept. The payload's narrative text (summaries,
justifications, "HarmCaused" fields) is never written to disk or printed.

The first three records are a layout check: if a payload does not look as expected, nothing else is
fetched and the script prints the field names and types it saw, without any text values.

It stops at once if the host answers 401, 403 or 429. Not part of `make build`, `make ingest-all` or the
weekly refresh. Conduct and licence: docs/INGESTION_CONDUCT.md, docs/SOURCE_LICENSES.md section 1.12.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
import harm_severity  # noqa: E402

API = "https://airi-echarts-visualizations.vercel.app/api/data/incidents"
UPSTREAM_SET = "incidents-arcola"
CAPTURE = ROOT / "ingest" / "_cache" / "mit_harm_severity" / "captures.jsonl"
CORPUS = ROOT / "data" / "incidents.json"

INTERVAL = 2.0            # seconds between requests to the host
LAYOUT_CHECK = 3          # records that must look right before the full run
MAX_BAD_IN_A_ROW = 5      # then stop: the host or the layout has changed
RATING = re.compile(r"SeverityDirect$")
MIN_RATINGS = 10          # the older upstream set has 10 categories, the current one 13
ID_KEYS = ("incidentId", "incident_id", "incidentID", "aiidId", "aiid_id", "id")
META = ("highestSeverityScore", "model", "promptVersion", "classifiedAt", "confidence")
SHORT = 100               # a kept string longer than this is text, not a label

# upstream rating field -> our category name. `build` refuses a field that is not listed, and a list
# that does not cover all 13 categories.
FIELD_MAP = {
    "physicalSeverityDirect": "physical_harm",
    "psychologicalSeverityDirect": "psychological_harm",
    "infrastructureSeverityDirect": "infrastructure_damage",
    "propertySeverityDirect": "property_damage",
    "financialSeverityDirect": "financial_loss",
    "environmentalSeverityDirect": "environmental_damage",
    "maliciousContentSeverityDirect": "toxic_or_malicious_content",
    "differentialTreatmentSeverityDirect": "differential_treatment",
    "civilRightsSeverityDirect": "human_and_civil_rights",
    "democracySeverityDirect": "democratic_norms",
    "epistemicSeverityDirect": "epistemic_harm",
    "privacySeverityDirect": "privacy",
    "cseaSeverityDirect": "child_sexual_exploitation_and_abuse",
}
CATEGORIES = ("physical_harm", "psychological_harm", "infrastructure_damage", "property_damage", "financial_loss",
              "environmental_damage", "toxic_or_malicious_content", "differential_treatment",
              "human_and_civil_rights", "democratic_norms", "epistemic_harm", "privacy",
              "child_sexual_exploitation_and_abuse")


class Layout(Exception):
    """The payload is not shaped as expected."""


def wanted_ids(rows: list[dict]) -> list[int]:
    return sorted({int(m.group(1)) for r in rows for s in r.get("source_ids") or []
                   if (m := re.fullmatch(r"AIID-(\d+)", s))})


def _dicts(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from _dicts(v)
    elif isinstance(node, list):
        for v in node:
            yield from _dicts(v)


def shape(node, path: str = "$", depth: int = 0) -> list[str]:
    """Field names and types only. Strings are shown as their length, never their text."""
    if isinstance(node, dict) and depth < 6:
        return [ln for k, v in node.items() for ln in shape(v, f"{path}.{str(k)[:60]}", depth + 1)]
    if isinstance(node, list) and depth < 6:
        return [f"{path}: list of {len(node)}"] + (shape(node[0], path + "[0]", depth + 1) if node else [])
    if node is None or isinstance(node, (bool, int, float)):
        return [f"{path}: {json.dumps(node)}"]
    return [f"{path}: {type(node).__name__} of length {len(node)}"]


def capture(payload, aiid: int) -> dict:
    """The kept fields of one incident, under their upstream names. Raises Layout."""
    found = [d for d in _dicts(payload) if sum(bool(RATING.search(str(k))) for k in d) >= MIN_RATINGS]
    if len(found) != 1:
        raise Layout(f"expected one record with ratings, found {len(found)}")
    rec = found[0]
    ids = [rec[k] for k in ID_KEYS if k in rec]
    if not any(str(v) == str(aiid) for v in ids):
        raise Layout(f"the record does not say it is incident {aiid}")
    missing = [k for k in META if k not in rec]
    if missing:
        raise Layout(f"missing fields: {', '.join(missing)}")
    out = {k: rec[k] for k in sorted(rec) if RATING.search(str(k))} | {k: rec[k] for k in META}
    for k, v in out.items():
        number = v is None or (isinstance(v, int) and not isinstance(v, bool))
        label = k in META[1:] and isinstance(v, str) and len(v) <= SHORT
        if not (number or label):
            raise Layout(f"{k} is {type(v).__name__}, not a whole number, null or short label")
    return out


@contextlib.contextmanager
def only_one(path: Path):
    """Refuse to run beside another fetch: the pacing works within one process only. The system releases the
    lock when the process ends, however it ends."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a+b") as fh:
        try:
            fh.seek(0)
            if sys.platform == "win32":
                import msvcrt
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise SystemExit("[mit-harm] another fetch is already running; not starting a second one.")
        yield


def load_captures(path: Path) -> dict[int, dict]:
    if not path.exists():
        return {}
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue  # a line cut short by an interrupted run; that id is fetched again
        out[row["aiid_id"]] = row
    return out


def _get(aiid: int, fetch) -> object:
    url = f"{API}?src={UPSTREAM_SET}&chartType=incident-detail&incidentId={aiid}"
    for attempt in range(3):
        try:
            return json.loads(fetch(url, min_interval=INTERVAL)[0])
        except PermissionError as exc:
            raise SystemExit(f"[mit-harm] refused by the robots check; stopping. {exc}")
        except (OSError, ValueError) as exc:  # an HTTP error is an OSError with a code
            code = getattr(exc, "code", None)
            if code in (401, 403, 429):
                raise SystemExit(f"[mit-harm] the host answered {code}; stopping. Records fetched so far are kept.")
            if code == 404:
                return None
            err = exc
        if attempt < 2:
            time.sleep(5 * (attempt + 1))
    raise Layout(f"no usable answer after 3 tries ({type(err).__name__})")


def run(ids: list[int], fetch, path: Path = CAPTURE) -> dict[int, dict]:
    done = load_captures(path)
    todo = [i for i in ids if i not in done]
    print(f"[mit-harm] {len(ids)} incidents wanted, {len(ids) - len(todo)} already here, {len(todo)} to fetch")
    path.parent.mkdir(parents=True, exist_ok=True)
    good = sum(1 for r in done.values() if r["fields"])
    bad_in_a_row = 0
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        for n, aiid in enumerate(todo, 1):
            payload = None
            try:
                payload = _get(aiid, fetch)
                fields = None if payload is None else capture(payload, aiid)
            except Layout as exc:
                print(f"[mit-harm] incident {aiid}: {exc}")
                bad_in_a_row += 1
                if good < LAYOUT_CHECK or bad_in_a_row >= MAX_BAD_IN_A_ROW:
                    print("[mit-harm] stopping. Fields seen (names and types only):")
                    print("\n".join("  " + ln for ln in shape(payload)[:200]))
                    raise SystemExit(1)
                continue  # not recorded, so a re-run tries it again
            bad_in_a_row = 0
            good += fields is not None
            row = {"aiid_id": aiid, "upstream_set": UPSTREAM_SET, "fields": fields,
                   "retrieved": datetime.now(timezone.utc).strftime("%Y-%m-%d")}
            fh.write(json.dumps(row, sort_keys=True) + "\n")
            fh.flush()
            done[aiid] = row
            if n % 100 == 0:
                print(f"[mit-harm] {n} of {len(todo)}", flush=True)
    return done


def build(captures: dict[int, dict], field_map: dict[str, str] | None = None) -> dict:
    """The committed file: one record per rated incident, in the shape of the `harm_severity` schema field."""
    field_map = FIELD_MAP if field_map is None else field_map
    if sorted(field_map.values()) != sorted(CATEGORIES):
        raise ValueError(f"FIELD_MAP does not cover the 13 categories once each: {sorted(field_map.values())}")
    records = {}
    for aiid, cap in sorted(captures.items()):
        f = cap["fields"]
        if not f:
            continue
        unknown = [k for k in f if RATING.search(k) and k not in field_map]
        if unknown:
            raise ValueError(f"incident {aiid}: rating fields not in FIELD_MAP: {unknown}")
        ratings = {c: None for c in CATEGORIES} | {field_map[k]: v for k, v in f.items() if k in field_map}
        if all(v is None for v in ratings.values()):
            continue
        records[str(aiid)] = {
            "aiid_id": aiid, "upstream_set": cap["upstream_set"], "retrieved": cap["retrieved"], "model": f["model"],
            "prompt_version": f["promptVersion"], "classified_at": f["classifiedAt"], "confidence": f["confidence"],
            "highest_severity_score": f["highestSeverityScore"], "ratings": ratings}
    return {"source": "MIT AI Incident Tracker, https://airisk.mit.edu/ai-incident-tracker",
            "note": "Model-generated upstream ratings, copied without review. Written by "
                    "scripts/ingest_mit_harm_severity.py --build; do not edit by hand.",
            "records": records}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--fetch", action="store_true", help="fetch the ratings (network)")
    mode.add_argument("--build", action="store_true", help="write the committed file from what was fetched")
    if ap.parse_args().build:
        caps = load_captures(CAPTURE)
        out = build(caps)
        harm_severity.SNAPSHOT.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
        recs = out["records"].values()
        differs = sum(1 for r in recs if r["highest_severity_score"] != max(v for v in r["ratings"].values() if v is not None))
        print(f"[mit-harm] wrote {len(out['records'])} records from {len(caps)} fetched; the upstream highest score "
              f"differs from the highest direct rating on {differs}")
        return 0
    from ingest.common import fetch_once

    ids = wanted_ids(json.loads(CORPUS.read_text(encoding="utf-8"))["incidents"])
    with only_one(CAPTURE.with_suffix(".lock")):
        done = run(ids, fetch_once)
    have = [done[i]["fields"] for i in ids if i in done and done[i]["fields"]]
    keys = sorted({k for f in have for k in f if RATING.search(k)})
    values = sorted({json.dumps(f[k]) for f in have for k in keys if k in f})
    print(f"[mit-harm] {len(have)} rated, {sum(1 for i in ids if i in done and not done[i]['fields'])} not in the "
          f"upstream set, {sum(1 for i in ids if i not in done)} failed (re-run to retry)")
    print(f"[mit-harm] {len(keys)} rating fields: {', '.join(keys)}")
    print(f"[mit-harm] rating values seen: {', '.join(values)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
