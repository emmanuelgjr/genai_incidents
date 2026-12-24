"""Measure attack-vector and severity labels on the landmark entries (plan U8).

    python scripts/label_check.py draw                  # sample.json and label.html
    python scripts/label_check.py score labels.json     # results.json and the LABEL_QUALITY.md block

``draw`` takes a simple random sample of active landmark rows from a pinned commit: rows are
ordered by sha256(seed + id) and the first SIZE are kept, so the draw does not depend on a
library's random generator. ``label.html`` never contains the published labels. ``score``
compares a person's answers with the labels published at that same commit. No network, no model.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from wilson_ci import wilson  # noqa: E402

OUT = ROOT / "docs" / "audits" / "label-check-2026-12"
DOC = ROOT / "docs" / "LABEL_QUALITY.md"
COMMIT = "b77b0a42e8f4dfe6b4dc4983584a2ba48cde9ece"  # v2.15.0
SEED, SIZE = "u8-2026-12", 100
START, END = "<!-- label_check:start -->", "<!-- label_check:end -->"
CANT = "cant-tell"

VECTORS = [
    {"group": "Harm from how AI was used, or what it said", "items": [
        ["deepfake", "Fake or altered image, audio or video of a person or event."],
        ["misinformation", "False content made or spread with AI, other than a deepfake."],
        ["hallucination", "The AI made something up and someone relied on it."],
        ["unsafe-advice", "The AI encouraged self-harm, violence or another dangerous act."],
        ["algorithmic-bias", "Unfair treatment of a group by an AI decision."],
        ["privacy-violation", "Personal data collected, used or shown without a right to it."],
        ["csam-generation", "Sexual content about children made with AI."]]},
    {"group": "Attack on an AI system or agent", "items": [
        ["prompt-injection", "Instructions typed to the AI that override its rules."],
        ["indirect-prompt-injection", "Instructions hidden in content the AI reads."],
        ["jailbreak", "Getting a model to produce what its safety rules forbid."],
        ["agent-hijack", "Taking control of an agent's goal or actions."],
        ["tool-abuse", "An agent's tools used for harm, by an attacker or by the agent's own mistake."],
        ["memory-poisoning", "Planting false content in an agent's memory."],
        ["model-poisoning", "Tampering with training data or model weights."],
        ["backdoor", "A hidden trigger or access path left in a model or product."],
        ["adversarial-input", "Input crafted to make a model misread it."],
        ["evasion", "Getting past an AI detector or filter."],
        ["model-theft", "Stealing a model's files."],
        ["model-extraction", "Copying a model by querying it."],
        ["model-inversion", "Recovering training data from a model's outputs."],
        ["membership-inference", "Finding out whether a record was in the training data."]]},
    {"group": "Software flaw", "items": [
        ["rce", "An attacker can run their own code."],
        ["command-injection", "Input reaches a system shell."],
        ["sql-injection", "Input reaches a database query."],
        ["xss", "Input runs as script in another user's browser."],
        ["ssrf", "The server is made to fetch an address the attacker picks."],
        ["path-traversal", "Reading or writing files outside the allowed folder."],
        ["deserialization", "Loading a crafted object or model file runs code."],
        ["auth-bypass", "Missing or broken login or permission checks."],
        ["sandbox-escape", "Code gets out of the box meant to hold it."],
        ["info-disclosure", "A flaw reveals data it should not."],
        ["dos", "The service can be crashed or exhausted."]]},
    {"group": "Theft, fraud or other", "items": [
        ["data-exfiltration", "Data was taken or leaked out."],
        ["phishing", "Tricking people into giving access, money or data."],
        ["malware", "Malicious software made, spread or helped by AI."],
        ["supply-chain", "A package, model or supplier was compromised."],
        ["insider", "Someone with legitimate access caused it."],
        ["other", "None of these fits, for example a self-driving car crash."],
        [CANT, "Not clear, even from the sources."]]},
]
SEVERITIES = [
    ["Critical", "Death, serious injury, or very large or lasting harm; or full takeover of a widely used system without a login."],
    ["High", "Serious harm to people or a business, sensitive data exposed, or an attacker gains control."],
    ["Medium", "Real but limited harm that can be put right."],
    ["Low", "Minor harm or inconvenience."],
    ["Info", "No harm: research, a demonstration, a policy story or a warning."],
    [CANT, "Not clear, even from the sources."],
]
VECTOR_IDS = {v for g in VECTORS for v, _ in g["items"]}
SEVERITY_IDS = {v for v, _ in SEVERITIES}


def published_rows(commit: str = COMMIT) -> list[dict]:
    r = subprocess.run(["git", "show", f"{commit}:data/incidents.json"], cwd=ROOT, capture_output=True)
    if r.returncode != 0:
        raise SystemExit(f"[label-check] commit {commit} is not in this clone; fetch full history")
    return json.loads(r.stdout.decode("utf-8"))["incidents"]


def in_frame(row: dict) -> bool:
    return row["tier"] == "landmark" and row.get("status", "active") == "active"


def draw(rows: list[dict], seed: str = SEED, size: int = SIZE) -> list[str]:
    ids = [r["id"] for r in rows if in_frame(r)]
    return sorted(ids, key=lambda i: hashlib.sha256(f"{seed}:{i}".encode()).hexdigest())[:size]


def sample_record(rows: list[dict]) -> dict:
    return {"sample_id": SEED, "commit": COMMIT, "frame": "active landmark rows",
            "frame_size": sum(in_frame(r) for r in rows), "ids": draw(rows)}


def page(rows: list[dict], sample: dict) -> str:
    by_id = {r["id"]: r for r in rows}
    entries = [{"id": i, "title": by_id[i]["title"], "date": by_id[i].get("date"),
                "affected": by_id[i].get("affected"), "description": by_id[i]["description"],
                "references": [x["url"] for x in by_id[i].get("references", []) if x.get("url")][:6]}
               for i in sample["ids"]]
    data = json.dumps({"sample_id": sample["sample_id"], "vectors": VECTORS, "severities": SEVERITIES,
                       "entries": entries}, ensure_ascii=False)
    for ch, esc in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026"), ("\u2028", "\\u2028"), ("\u2029", "\\u2029")):
        data = data.replace(ch, esc)
    template = (ROOT / "scripts" / "label_check.html").read_text(encoding="utf-8")
    assert template.count("/*DATA*/null") == 1
    return template.replace("/*DATA*/null", data)


LABELLERS = {"person": "One person labelled", "ai-assisted": "One person, helped by an AI tool, labelled",
             "ai": "An AI tool, not a person, labelled"}
RANK = {"Info": 0, "Low": 1, "Medium": 2, "High": 3, "Critical": 4}


def gives_away_type(row: dict) -> bool:
    """Reduced OECD descriptions state the label: "Classified attack vector: deepfake."."""
    return "classified attack vector" in row["description"].lower()


def score(rows: list[dict], sample: dict, answers: dict, labelled_by: str) -> dict:
    """Agreement of the published labels with a person's. Refuses anything but a full set."""
    if answers.get("sample_id") != sample["sample_id"]:
        raise SystemExit("[label-check] these answers belong to another sample")
    labels, by_id = answers.get("labels") or {}, {r["id"]: r for r in rows}
    if not isinstance(labels, dict) or not all(isinstance(v, dict) for v in labels.values()):
        raise SystemExit("[label-check] the labels are not in the format the page saves")
    extra = set(labels) - set(sample["ids"])
    bad = [i for i in sample["ids"] if (labels.get(i) or {}).get("attack_vector") not in VECTOR_IDS
           or labels[i].get("severity") not in SEVERITY_IDS
           or labels[i].get("also", "other") not in VECTOR_IDS - {CANT}]
    if extra or bad:
        raise SystemExit(f"[label-check] {len(bad)} entries missing or invalid {bad[:5]}, {len(extra)} not in the sample")
    out = {"sample_id": sample["sample_id"], "commit": sample["commit"], "frame_size": sample["frame_size"],
           "labelled_by": labelled_by}
    for field in ("attack_vector", "severity"):
        used = [i for i in sample["ids"] if labels[i][field] != CANT]
        hit = [i for i in used if by_id[i][field] == labels[i][field]]
        method = {i: (by_id[i].get("label_method") or {}).get(field, "unknown") for i in used}
        common = Counter(labels[i][field] for i in used).most_common(1)
        lo, hi = wilson(len(hit), len(used)) if used else (0.0, 1.0)
        out[field] = {
            "judged": len(used), "cant_tell": len(sample["ids"]) - len(used), "correct": len(hit),
            "low": round(lo, 4), "high": round(hi, 4),
            "always_guess": {"label": common[0][0], "correct": common[0][1]} if common else None,
            "by_method": {m: {"judged": sum(method[i] == m for i in used), "correct": sum(method[i] == m for i in hit)}
                          for m in sorted(set(method.values()))},
            "errors": [{"id": i, "published": by_id[i][field], "person": labels[i][field]} for i in used if i not in set(hit)],
        }
        if field == "attack_vector":
            out[field]["correct_with_second"] = sum(by_id[i][field] in (labels[i][field], labels[i].get("also")) for i in used)
            blind = [i for i in used if not gives_away_type(by_id[i])]
            out[field]["blind"] = {"judged": len(blind), "correct": sum(i in hit for i in blind)}
        else:
            gap = [RANK[by_id[i][field]] - RANK[labels[i][field]] for i in used]
            out[field].update(published_higher=sum(g > 0 for g in gap), published_lower=sum(g < 0 for g in gap))
    return out


def block(res: dict) -> str:
    def pct(k: int, n: int) -> str:
        return f"{100 * k / n:.0f}%" if n else "-"

    lines = [START, "## Attack type and severity on landmark entries", "",
             f"{LABELLERS[res['labelled_by']]} 100 randomly chosen landmark entries, as published in v2.15.0. This table counts how "
             "often the published label is the same.", "",
             "| Label | Same | 95% interval | Always guessing the commonest answer | Can't tell |", "|---|---|---|---|---|"]
    for field, name in (("attack_vector", "Attack type"), ("severity", "Severity")):
        r = res[field]
        g = r["always_guess"] or {"label": "-", "correct": 0}
        lines.append(f"| {name} | {r['correct']} of {r['judged']} ({pct(r['correct'], r['judged'])}) | {100 * r['low']:.0f}% to "
                     f"{100 * r['high']:.0f}% | {pct(g['correct'], r['judged'])} (`{g['label']}`) | {r['cant_tell']} |")
    n, blind = res["attack_vector"]["judged"], res["attack_vector"]["blind"]
    lines += ["", f"Counting a second acceptable attack type, {res['attack_vector']['correct_with_second']} of "
              f"{res['attack_vector']['judged']} match.",
              f"The labelling page hid the published labels, but the text of {n - blind['judged']} entries stated the attack type. "
              f"Without them, {blind['correct']} of {blind['judged']} match.",
              f"Where severity differs, the published label is higher on {res['severity']['published_higher']} entries and lower on "
              f"{res['severity']['published_lower']}.", "", "| Label | How it was set | Same |", "|---|---|---|"]
    for field, name in (("attack_vector", "Attack type"), ("severity", "Severity")):
        for m, c in res[field]["by_method"].items():
            lines.append(f"| {name} | `{m}` | {c['correct']} of {c['judged']} |")
    who = {"person": "one annotator, who maintains the dataset",
           "ai-assisted": "one annotator, who maintains the dataset; how far the AI tool shaped the answers was not "
                          "recorded",
           "ai": "no person checked these labels"}[res["labelled_by"]]
    lines += ["", f"**Limits:** {who}; landmark entries only; and the severity meanings were "
              "written for this check, while many published severities come from sources with their own scales.",
              f"Sample, guide and every disagreement: [`docs/audits/{OUT.name}/`](audits/{OUT.name}/).", END]
    return "\n".join(lines) + "\n"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"[label-check] wrote {path.relative_to(ROOT).as_posix()}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("draw")
    sc = sub.add_parser("score")
    sc.add_argument("labels", type=Path)
    sc.add_argument("--labelled-by", choices=LABELLERS, required=True, help="published with the result")
    args = ap.parse_args(argv)
    rows = published_rows()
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
    doc = DOC.read_text(encoding="utf-8")
    if START in doc:
        doc = doc[:doc.index(START)] + block(res) + "\n" + doc[doc.index(END) + len(END):].lstrip("\n")
    else:
        at = doc.index("## ATLAS benchmark")
        doc = doc[:at] + block(res) + "\n" + doc[at:]
    write(DOC, doc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
