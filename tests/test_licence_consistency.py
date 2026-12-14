"""D191 licence-consistency checks (relicence from the release after v2.14.0:
data CC-BY-SA-4.0, code Apache-2.0).

Three checks, each with a `*_fires_*` partner that feeds it the input that makes
it fail (working agreement 6):

1. the root licence files are the SPDX texts, byte for byte;
2. every SPDX id in the pyproject expression has a stanza in .reuse/dep5;
3. every machine-readable surface states the same dataset licence.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

import export_huggingface as hf
import export_misp as misp

ROOT = Path(__file__).resolve().parents[1]
DATA_LICENCE = "CC-BY-SA-4.0"
CODE_LICENCE = "Apache-2.0"


# --- 1. licence texts ---------------------------------------------------------------


def _differs(a: bytes, b: bytes) -> bool:
    return a != b


def test_licence_files_are_the_spdx_texts_byte_for_byte():
    assert (ROOT / "LICENSE").read_bytes() == (ROOT / "LICENSES" / "Apache-2.0.txt").read_bytes()
    assert (ROOT / "LICENSE-DATA").read_bytes() == (ROOT / "LICENSES" / "CC-BY-SA-4.0.txt").read_bytes()


def test_licence_text_comparison_fires_on_a_one_byte_change():
    for root_name, spdx in (("LICENSE", "Apache-2.0"), ("LICENSE-DATA", "CC-BY-SA-4.0")):
        good = (ROOT / "LICENSES" / f"{spdx}.txt").read_bytes()
        assert not _differs((ROOT / root_name).read_bytes(), good)
        bad = bytearray((ROOT / root_name).read_bytes())
        bad[len(bad) // 2] ^= 0x01
        assert _differs(bytes(bad), good), root_name


# --- 2. pyproject ids vs .reuse/dep5 -------------------------------------------------


def _spdx_ids(expr: str) -> set[str]:
    return {t for t in re.split(r"\s+|[()]", expr) if t and t not in ("AND", "OR", "WITH")}


def _dep5_licences(text: str) -> set[str]:
    return set(re.findall(r"^License:\s*(\S+)\s*$", text, flags=re.M))


def _pyproject_expr() -> str:
    tomllib = pytest.importorskip("tomllib")              # Python 3.11+
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["license"]


def test_every_pyproject_spdx_id_has_a_dep5_stanza_and_a_licence_text():
    ids = _spdx_ids(_pyproject_expr())
    assert ids == {CODE_LICENCE, DATA_LICENCE}, ids
    have = _dep5_licences((ROOT / ".reuse" / "dep5").read_text(encoding="utf-8"))
    assert ids <= have, f"no dep5 stanza for {sorted(ids - have)}"
    for i in ids:
        assert (ROOT / "LICENSES" / f"{i}.txt").is_file(), i


def test_dep5_check_fires_when_a_stanza_is_dropped():
    text = (ROOT / ".reuse" / "dep5").read_text(encoding="utf-8")
    mutated = re.sub(r"^License: Apache-2\.0\s*$", "License: MIT", text, flags=re.M)
    assert CODE_LICENCE in _dep5_licences(text)
    assert CODE_LICENCE not in _dep5_licences(mutated)


# --- 3. one dataset licence across the machine-readable surfaces ---------------------


def _norm(s: str) -> str:
    return s.strip().upper()


def _surfaces(misp_dir: Path) -> dict[str, str]:
    card_lic = re.search(r"\A---\n(?:.*\n)*?license:\s*(\S+)\n", hf.CARD).group(1)
    misp.OUT = misp_dir
    misp._write_readme(0)
    misp_lic = re.search(r"The dataset is (CC-BY[A-Z-]*-\d\.\d)",
                         (misp_dir / "README.md").read_text(encoding="utf-8")).group(1)
    cff = re.search(r"^license:\s*(\S+)\s*$", (ROOT / "CITATION.cff").read_text(encoding="utf-8"), flags=re.M).group(1)
    zen = json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"))["license"]
    py = sorted(_spdx_ids(_pyproject_expr()) - {CODE_LICENCE})
    assert len(py) == 1, py
    return {"hf-card": card_lic, "misp-readme": misp_lic, "pyproject": py[0],
            "CITATION.cff": cff, ".zenodo.json": zen}


def _drift(surfaces: dict[str, str]) -> list[str]:
    return [f"{k}={v}" for k, v in surfaces.items() if _norm(v) != _norm(DATA_LICENCE)]


def test_every_surface_states_the_same_dataset_licence(tmp_path, monkeypatch):
    monkeypatch.setattr(misp, "OUT", tmp_path)
    s = _surfaces(tmp_path)
    assert set(s) == {"hf-card", "misp-readme", "pyproject", "CITATION.cff", ".zenodo.json"}
    assert _drift(s) == [], s


def test_surface_check_fires_when_any_single_surface_drifts(tmp_path, monkeypatch):
    monkeypatch.setattr(misp, "OUT", tmp_path)
    s = _surfaces(tmp_path)
    for k in s:
        bad = dict(s, **{k: "CC-BY-4.0"})
        assert _drift(bad) == [f"{k}=CC-BY-4.0"], k


def test_built_card_states_the_cc_by_release_boundary(tmp_path):
    hf.build(tmp_path)
    card = " ".join((tmp_path / "README.md").read_text(encoding="utf-8").split())
    assert "Releases up to and including v2.14.0 were published under CC BY 4.0 and stay under it." in card
    assert "{last_cc_by_release}" not in card
    assert "Data is released under **CC BY-SA 4.0** overall (`license: cc-by-sa-4.0` above" in card


# --- AIAAIC rows: same licence as the dataset, attribution obligation kept ---------------


def _aiaaic_errors(card: str, notice: str) -> list[str]:
    card, notice = " ".join(card.split()), " ".join(notice.split())
    errs = []
    for needle in ("is under the same licence as the dataset (CC BY-SA 4.0) and keeps its attribution obligation to AIAAIC",
                   "AIAAIC-derived rows are under the same licence as the dataset and keep their attribution obligation to AIAAIC"):
        if needle not in card:
            errs.append(f"card lacks: {needle}")
    if "additional, row-level" in card or "with exceptions that travel with specific rows" in card:
        errs.append("card still presents AIAAIC's CC BY-SA 4.0 as an exception")
    # NOTICE-DATA says the same thing (D191)
    if "the licence of the AIAAIC-derived rows are now the same licence" not in notice:
        errs.append("NOTICE-DATA lost the same-licence statement")
    if "does not remove the attribution obligation to AIAAIC" not in notice:
        errs.append("NOTICE-DATA lost the kept-attribution statement")
    return errs


def test_hf_card_and_notice_data_say_the_same_about_aiaaic_rows(tmp_path):
    hf.build(tmp_path)
    card = (tmp_path / "README.md").read_text(encoding="utf-8")
    notice = (ROOT / "NOTICE-DATA").read_text(encoding="utf-8")
    assert _aiaaic_errors(card, notice) == []
    # the inputs that make it fail
    assert _aiaaic_errors(card.replace("is under the same licence as the dataset (CC BY-SA 4.0)", "carries an additional, row-level"), notice)
    assert _aiaaic_errors(card, " ".join(notice.split()).replace("does not remove the attribution obligation", "removes the attribution obligation"))


def test_citation_cff_types_are_in_the_cff_1_2_0_enum():
    """Skipped where cffconvert (which ships the 1.2.0 schema, and pins jsonschema<4) is not installed."""
    import importlib.util
    spec = importlib.util.find_spec("cffconvert")
    if spec is None or not spec.submodule_search_locations:
        pytest.skip("cffconvert not installed")
    schema = json.loads((Path(next(iter(spec.submodule_search_locations))) / "schemas" / "1.2.0" / "schema.json")
                        .read_text(encoding="utf-8"))
    ref = schema["properties"]["preferred-citation"]["$ref"].rsplit("/", 1)[1]
    enum = schema["definitions"][ref]["properties"]["type"]["enum"]
    cff = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    m = re.search(r"^preferred-citation:\n  type: (\S+)", cff, flags=re.M)
    assert m and m.group(1) in enum, (m and m.group(1))
    assert "dataset" not in enum   # the value that was wrong before D191 part B


# --- README's note on GitHub's licence badge (D193) -------------------------------------


def test_readme_github_detector_note_matches_pyproject_and_licence_files():
    tomllib = pytest.importorskip("tomllib")
    expr = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["license"]
    readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
    assert 'shows this dual-licensed repository as "Other"' in readme
    assert f"the machine-readable SPDX expression, `{expr}`, is the `license` field in" in readme
    assert (ROOT / "LICENSE").read_text(encoding="utf-8").lstrip().startswith("Apache License")
    assert "Attribution-ShareAlike 4.0 International" in (ROOT / "LICENSE-DATA").read_text(encoding="utf-8")[:200]
    assert "data is CC BY-SA 4.0" in readme and "code is Apache-2.0" in readme
