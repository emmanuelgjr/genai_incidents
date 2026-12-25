"""Plan U8: the landmark label check is reproducible, blind, and refuses partial answers."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import label_check as lc  # noqa: E402


@pytest.fixture(scope="module")
def rows():
    return lc.published_rows()


@pytest.fixture(scope="module")
def sample():
    return json.loads((lc.OUT / "sample.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def right(rows, sample):
    by_id = {r["id"]: r for r in rows}
    return {"sample_id": sample["sample_id"],
            "labels": {i: {k: by_id[i][k] for k in ("attack_vector", "severity")} for i in sample["ids"]}}


def test_committed_sample_and_page_are_what_the_script_draws(rows, sample):
    assert lc.sample_record(rows) == sample
    assert len(set(sample["ids"])) == lc.SIZE
    assert lc.page(rows, sample) == (lc.OUT / "label.html").read_text(encoding="utf-8")


def test_page_entries_do_not_carry_the_published_labels(rows, sample):
    html = lc.page(rows, sample)
    start = html.index("const D=") + len("const D=")
    data, _ = json.JSONDecoder().raw_decode(html[start:])
    assert len(data["entries"]) == lc.SIZE
    for e in data["entries"]:
        assert set(e) == {"id", "title", "date", "affected", "description", "references"}


def test_entry_text_cannot_break_out_of_the_script():
    row = {"id": "INC-00001", "title": "</script><script>x", "description": "a & b", "references": [{"url": "https://a.test"}]}
    html = lc.page([row], {"sample_id": "t", "ids": ["INC-00001"]})
    assert "</script><script>x" not in html and html.count("</script>") == 1


def test_every_published_landmark_label_can_be_chosen(rows):
    frame = [r for r in rows if lc.in_frame(r)]
    assert {r["attack_vector"] for r in frame} <= lc.VECTOR_IDS and {r["severity"] for r in frame} <= lc.SEVERITY_IDS


def test_score_counts_agreement_and_leaves_out_cant_tell(rows, sample, right):
    res = lc.score(rows, sample, right, "person")
    assert res["attack_vector"]["correct"] == res["severity"]["correct"] == lc.SIZE
    ans = json.loads(json.dumps(right))
    by_id = {r["id"]: r for r in rows}
    a, b = sample["ids"][:2]
    real = by_id[a]["attack_vector"]
    ans["labels"][a].update(attack_vector="ssrf" if real != "ssrf" else "xss", also=real)
    ans["labels"][b]["severity"] = lc.CANT
    res = lc.score(rows, sample, ans, "person")
    assert res["attack_vector"]["correct"] == 99 and res["attack_vector"]["correct_with_second"] == 100
    assert [e["id"] for e in res["attack_vector"]["errors"]] == [a]
    assert res["severity"]["judged"] == 99 and res["severity"]["cant_tell"] == 1
    assert "99 of 100 (99%)" in lc.block(res)


@pytest.mark.parametrize("change", ["missing", "unknown", "extra", "other-sample", "not-an-object"])
def test_score_refuses_bad_answers(rows, sample, right, change):
    ans = json.loads(json.dumps(right))
    first = sample["ids"][0]
    if change == "missing":
        del ans["labels"][first]["severity"]
    elif change == "unknown":
        ans["labels"][first]["attack_vector"] = "made-up"
    elif change == "not-an-object":
        ans["labels"][first] = "deepfake"
    elif change == "extra":
        ans["labels"]["INC-99999"] = ans["labels"][first]
    else:
        ans["sample_id"] = "x"
    with pytest.raises(SystemExit):
        lc.score(rows, sample, ans, "person")


def test_the_result_says_who_labelled_and_what_was_not_blind(rows, sample, right):
    by_id = {r["id"]: r for r in rows}
    given = [i for i in sample["ids"] if "Classified attack vector" in by_id[i]["description"]]
    assert given, "the sample no longer has an entry whose text states its attack type"
    ans = json.loads(json.dumps(right))
    for i in given:
        ans["labels"][i]["attack_vector"] = "ssrf"
    ans["labels"][next(i for i in sample["ids"] if by_id[i]["severity"] == "High")]["severity"] = "Low"
    res = lc.score(rows, sample, ans, "ai-assisted")
    left = lc.SIZE - len(given)
    assert res["attack_vector"]["blind"] == {"judged": left, "correct": left}
    assert (res["severity"]["published_higher"], res["severity"]["published_lower"]) == (1, 0)
    text = lc.block(res)
    assert "helped by an AI tool" in text and f"Without them, {left} of {left} match" in text
    assert "helped by an AI tool" not in lc.block(lc.score(rows, sample, right, "person"))
    only_ai = lc.block(lc.score(rows, sample, right, "ai"))
    assert "not a person" in only_ai and "one annotator" not in only_ai


def test_scoring_must_be_told_who_labelled(capsys):
    with pytest.raises(SystemExit):
        lc.main(["score", "labels.json"])
    assert "--labelled-by" in capsys.readouterr().err


def test_site_quotes_the_published_result():
    res = json.loads((ROOT / "docs/audits/label-check-2026-12/results.json").read_text(encoding="utf-8"))
    page = (ROOT / "docs/index.html").read_text(encoding="utf-8")
    m = re.search(r"checker's answer on (\d+) of (\d+) and the severity on (\d+) of (\d+)", page)
    assert m, "the site no longer states the label-check result"
    a, s = res["attack_vector"], res["severity"]
    assert [int(x) for x in m.groups()] == [a["correct"], a["judged"], s["correct"], s["judged"]]
