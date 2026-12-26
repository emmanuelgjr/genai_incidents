"""Plan U12: the check of MIT's ratings is reproducible, blind, and refuses partial answers."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import rating_check as rc  # noqa: E402


@pytest.fixture(scope="module")
def rows():
    return rc.published_rows(rc.COMMIT)


@pytest.fixture(scope="module")
def sample():
    return json.loads((rc.OUT / "sample.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def ratings(rows):
    return {k: x for k, _, x in rc.frame(rows)}


@pytest.fixture()
def right(sample, ratings):
    def answer(x):
        top = max(x["ratings"], key=x["ratings"].get)
        return {"severity": str(x["highest_severity_score"]), "attack_vector": top}
    return {"sample_id": sample["sample_id"], "labels": {k: answer(ratings[k]) for k in sample["ids"]}}


def test_committed_sample_and_page_are_what_the_script_draws(rows, sample):
    assert rc.sample_record(rows) == sample
    assert len(set(sample["ids"])) == rc.SIZE
    assert rc.page(rows, sample) == (rc.OUT / "label.html").read_text(encoding="utf-8")


def test_page_does_not_carry_the_ratings(rows, sample):
    html = rc.page(rows, sample)
    data, _ = json.JSONDecoder().raw_decode(html[html.index("const D=") + len("const D="):])
    assert {k for e in data["entries"] for k in e} == {"id", "title", "date", "affected", "description", "references"}
    for word in ("highest_severity", "arcola", "gemini-3.5-flash", "airi-navigator", "mit-risk-domain"):
        assert word not in html.lower()


def test_every_category_can_be_chosen(rows, ratings):
    assert {c for x in ratings.values() for c in x["ratings"]} == rc.KIND_IDS - {rc.NONE, rc.CANT}


def test_perfect_answers_score_full_marks(rows, sample, right):
    r = rc.score(rows, sample, right, "person")
    assert (r["same"], r["within_one"], r["judged"], r["mit_higher"], r["mit_lower"], r["differences"]) == (50, 50, 50, 0, 0, [])
    assert r["kind_same"] == r["kind_judged"] == 50


def test_one_wrong_answer_and_one_unclear_are_counted(rows, sample, right, ratings):
    a, b = sample["ids"][:2]
    mit = ratings[a]["highest_severity_score"]
    right["labels"][a]["severity"] = "5" if mit < 4 else "1"
    right["labels"][b]["severity"] = rc.CANT
    r = rc.score(rows, sample, right, "person")
    assert (r["judged"], r["cant_tell"], r["same"]) == (49, 1, 48)
    assert r["mit_lower"] + r["mit_higher"] == 1 and [d["key"] for d in r["differences"]] == [a]


@pytest.mark.parametrize("break_it", [
    lambda s, ids: s["labels"].pop(ids[0]),
    lambda s, ids: s["labels"][ids[0]].update(severity="6"),
    lambda s, ids: s["labels"][ids[0]].update(attack_vector="deepfake"),
    lambda s, ids: s["labels"].update({"INC-00001:1": {"severity": "1", "attack_vector": "privacy"}}),
    lambda s, ids: s.update(sample_id="u8-2026-12"),
])
def test_partial_or_foreign_answers_are_refused(rows, sample, right, break_it):
    break_it(right, sample["ids"])
    with pytest.raises(SystemExit):
        rc.score(rows, sample, right, "person")
