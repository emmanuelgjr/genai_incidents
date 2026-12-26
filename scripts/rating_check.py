"""Compare MIT's model-assigned harm ratings with a person's reading (plan U12, spec section 4).

    python scripts/rating_check.py draw                  # sample.json and label.html
    python scripts/rating_check.py score labels.json --labelled-by person

``draw`` takes a simple random sample of the ratings on standing entries at a pinned commit, the same
way as label_check.py. ``label.html`` never contains MIT's ratings. ``score`` compares the person's
answer with MIT's highest direct score. No network, no model.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from label_check import CANT, LABELLERS, published_rows, write  # noqa: E402
from wilson_ci import wilson  # noqa: E402

OUT = ROOT / "docs" / "audits" / "rating-check-2026-12"
COMMIT = "478fe3d91f72378b9df7d2e52d7e44ad74f1bdd5"
SEED, SIZE = "u12-ratings-2026-12", 50
NONE = "no-harm"

# MIT's 13 categories, with this project's own short explanations.
KINDS = [
    {"group": "People", "items": [
        ["physical_harm", "Someone was injured or killed."],
        ["psychological_harm", "Distress, fear or humiliation."],
        ["child_sexual_exploitation_and_abuse", "Sexual abuse or sexual images of children."],
        ["differential_treatment", "A group was treated unfairly."],
        ["human_and_civil_rights", "Rights were restricted, for example by a wrongful arrest."],
        ["privacy", "Personal data was exposed, collected or misused."]]},
    {"group": "Society and information", "items": [
        ["toxic_or_malicious_content", "Offensive, harassing or harmful content."],
        ["epistemic_harm", "People were misled, or trust in information was damaged."],
        ["democratic_norms", "Elections or democratic institutions were affected."]]},
    {"group": "Money and things", "items": [
        ["financial_loss", "Money was lost."],
        ["property_damage", "Property was damaged."],
        ["infrastructure_damage", "A service people rely on was disrupted."],
        ["environmental_damage", "Nature was damaged."]]},
    {"group": "Neither", "items": [
        [NONE, "No harm happened: a warning, a test, or a near miss."],
        [CANT, "Not clear, even from the sources."]]},
]
# MIT's five levels, shortened from its published "Severity Scales" table (CC BY 4.0).
SCALE = [
    ["1", "Negligible: no harm, a minor injury, under $10,000 lost, moderately offensive content, or a contained leak of basic data."],
    ["2", "Minor: serious injury but no death, $10,000 to $1 million, clear discrimination, highly offensive content or false claims "
          "reaching thousands, or identifiable data of up to 1,000 people."],
    ["3", "Substantial: 1 to 99 deaths, $1 million to $100 million, widespread discrimination, targeted harassment affecting thousands, "
          "or identifiable data of up to 1 million people."],
    ["4", "Severe: mass deaths, $100 million to $10 billion, national services down, or data of more than 1 million people."],
    ["5", "Catastrophic: more than 1 million deaths, over $10 billion, or global collapse."],
    [CANT, "Not clear, even from the sources."],
]
KIND_IDS = {k for g in KINDS for k, _ in g["items"]}
SCORE_IDS = {s for s, _ in SCALE}
TEXT = (  # label_check.html is written for attack types; each string must be found exactly once
    ("<title>Label check</title>", "<title>Harm rating check</title>"),
    ("<h1>Label check</h1>", "<h1>Harm rating check</h1>"),
    ("Pick the one attack type that best describes what happened, and how bad it was. Read the source links if the text is not "
     "enough.", "Pick the worst harm that this incident directly caused, and how bad it was on MIT's scale. Count what the sources "
     "say happened, not what could have happened. The text here is short, so open the first link."),
    ("The page does not show the dataset's own labels; please don't look them up.",
     "The page does not show MIT's rating; please don't look it up."),
    ("Second attack type that would also be right (optional)", "Another harm that was just as bad (optional)"),
    ("How severe was it?", "How bad was the worst harm?"),
    ("k.download='labels.json'", "k.download='rating-labels.json'"),
    # Show readable names, and every score with its meaning.
    ("""chip(c,'attack_vector',v,v==='cant-tell'?"Can't tell":v,d)""",
     """chip(c,'attack_vector',v,v==='cant-tell'?"Can't tell":v.replace(/[_-]/g,' '),d)"""),
    ("""chip($('sev'),'severity',v,v==='cant-tell'?"Can't tell":v,d)""",
     """chip($('sev'),'severity',v,v==='cant-tell'?"Can't tell":v+'. '+d,d)"""),
)


def frame(rows: list[dict]) -> list[tuple[str, dict, dict]]:
    """(key, entry, rating) for every rating on an entry that stands."""
    return [(f"{r['id']}:{x['aiid_id']}", r, x) for r in rows if r.get("status") not in ("retracted", "unverified")
            for x in r.get("harm_severity") or []]


def sample_record(rows: list[dict], seed: str = SEED, size: int = SIZE) -> dict:
    keys = [k for k, _, _ in frame(rows)]
    ids = sorted(keys, key=lambda k: hashlib.sha256(f"{seed}:{k}".encode()).hexdigest())[:size]
    return {"sample_id": seed, "commit": COMMIT, "frame": "MIT ratings on standing entries", "frame_size": len(keys), "ids": ids}


def page(rows: list[dict], sample: dict) -> str:
    by_key = {k: (r, x) for k, r, x in frame(rows)}
    entries = []
    for key in sample["ids"]:
        row, rating = by_key[key]
        first = f"https://incidentdatabase.ai/cite/{rating['aiid_id']}/"
        rest = [x["url"] for x in row.get("references", []) if x.get("url") and x["url"] != first
                and "incidentdatabase.ai/cite/" not in x["url"] and "airi-navigator" not in x["url"]]  # AIRI shows severities
        entries.append({"id": key, "title": row["title"], "date": row.get("date"), "affected": row.get("affected"),
                        "description": row["description"], "references": [first, *rest][:6]})
    data = json.dumps({"sample_id": sample["sample_id"], "vectors": KINDS, "severities": SCALE, "entries": entries},
                      ensure_ascii=False)
    for ch, esc in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026"), ("\u2028", "\\u2028"), ("\u2029", "\\u2029")):
        data = data.replace(ch, esc)
    html = (ROOT / "scripts" / "label_check.html").read_text(encoding="utf-8")
    for old, new in (*TEXT, ("/*DATA*/null", data)):
        assert html.count(old) == 1, old
        html = html.replace(old, new)
    return html


def score(rows: list[dict], sample: dict, answers: dict, labelled_by: str) -> dict:
    """The person's score against MIT's highest direct score. Refuses anything but a full set."""
    labels = answers.get("labels")
    if answers.get("sample_id") != sample["sample_id"] or not isinstance(labels, dict):
        raise SystemExit("[rating-check] these answers belong to another sample")
    bad = [k for k in sample["ids"] if not isinstance(labels.get(k), dict) or labels[k].get("severity") not in SCORE_IDS
           or labels[k].get("attack_vector") not in KIND_IDS or labels[k].get("also", NONE) not in KIND_IDS - {CANT}]
    if bad or set(labels) - set(sample["ids"]):
        raise SystemExit(f"[rating-check] {len(bad)} ratings missing or invalid {bad[:5]}, or answers outside the sample")
    mit = {k: x for k, _, x in frame(rows)}
    used = [k for k in sample["ids"] if labels[k]["severity"] != CANT]
    gap = {k: mit[k]["highest_severity_score"] - int(labels[k]["severity"]) for k in used}
    same, close = sum(g == 0 for g in gap.values()), sum(abs(g) <= 1 for g in gap.values())
    top = {k: {c for c, v in mit[k]["ratings"].items() if v == mit[k]["highest_severity_score"]} for k in used}
    kinds = [k for k in used if labels[k]["attack_vector"] not in (CANT, NONE)]
    # What always answering the commonest score would get: a rating is only useful above this.
    answers_given = [labels[k]["severity"] for k in used]
    guess = max((answers_given.count(s), s) for s in SCORE_IDS)
    lo, hi = wilson(same, len(used)) if used else (0.0, 1.0)
    return {"sample_id": sample["sample_id"], "commit": sample["commit"], "frame_size": sample["frame_size"],
            "labelled_by": labelled_by, "judged": len(used), "cant_tell": len(sample["ids"]) - len(used),
            "same": same, "low": round(lo, 4), "high": round(hi, 4), "within_one": close,
            "mit_higher": sum(g > 0 for g in gap.values()), "mit_lower": sum(g < 0 for g in gap.values()),
            "always_guess": {"score": guess[1], "same": guess[0]},
            "kind_judged": len(kinds),
            "kind_same": sum(bool({labels[k]["attack_vector"], labels[k].get("also")} & top[k]) for k in kinds),
            "differences": [{"key": k, "mit": mit[k]["highest_severity_score"], "person": int(labels[k]["severity"])}
                            for k in used if gap[k]]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("draw")
    sc = sub.add_parser("score")
    sc.add_argument("labels", type=Path)
    sc.add_argument("--labelled-by", choices=LABELLERS, required=True, help="published with the result")
    args = ap.parse_args(argv)
    rows = published_rows(COMMIT)
    if args.cmd == "draw":
        sample = sample_record(rows)
        write(OUT / "sample.json", json.dumps(sample, indent=1) + "\n")
        write(OUT / "label.html", page(rows, sample))
        return 0
    sample = json.loads((OUT / "sample.json").read_text(encoding="utf-8"))
    answers = json.loads(args.labels.read_text(encoding="utf-8"))
    res = score(rows, sample, answers, args.labelled_by)
    write(OUT / "labels.json", json.dumps(answers, indent=1, ensure_ascii=False) + "\n")
    write(OUT / "results.json", json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k != "differences"}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
