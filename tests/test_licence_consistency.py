"""D191 licence-consistency checks (relicence from the release after v2.14.0:
data CC-BY-SA-4.0, code Apache-2.0).

Three checks, each with a `*_fires_*` partner that feeds it the input that makes
it fail (working agreement 6):

1. the root licence files are the SPDX texts, byte for byte;
2. every SPDX id in the pyproject expression has a stanza in .reuse/dep5;
3. every machine-readable surface states the same dataset licence.
"""

from __future__ import annotations

import hashlib
import json
import re
import zipfile
from pathlib import Path

import pytest

import check_wheel_licences as cwl
import export_huggingface as hf
import export_misp as misp

ROOT = Path(__file__).resolve().parents[1]
DATA_LICENCE = "CC-BY-SA-4.0"
CODE_LICENCE = "Apache-2.0"


# --- 1. licence texts ---------------------------------------------------------------


# FD-5: LICENSE-DATA and LICENSES/CC-BY-SA-4.0.txt are Creative Commons' official legal code,
# https://creativecommons.org/licenses/by-sa/4.0/legalcode.txt (fetched 2026-12-15).
CC_BY_SA_SHA256 = "28a9529c7d0bb4dc51f4bf5c116a3d16ef247a052f7591466768ddf563fd1cf5"


def test_licence_files_are_the_spdx_texts_byte_for_byte():
    assert (ROOT / "LICENSE").read_bytes() == (ROOT / "LICENSES" / "Apache-2.0.txt").read_bytes()
    assert (ROOT / "LICENSE-DATA").read_bytes() == (ROOT / "LICENSES" / "CC-BY-SA-4.0.txt").read_bytes()


def test_data_licence_is_the_official_creative_commons_text():
    b = (ROOT / "LICENSE-DATA").read_bytes()
    assert hashlib.sha256(b).hexdigest() == CC_BY_SA_SHA256
    assert b.startswith(b"Attribution-ShareAlike 4.0 International\n")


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


def _dep5_stanza_licence(text: str, files_line: str) -> str | None:
    """The License of the stanza whose Files: field is exactly `files_line`."""
    for block in re.split(r"\r?\n\r?\n", text):
        m = re.search(r"^Files:[ \t]*(.*?)[ \t]*\r?$", block, flags=re.M)
        if m and m.group(1) == files_line:
            lic = re.search(r"^License:[ \t]*(\S+)", block, flags=re.M)
            return lic.group(1) if lic else None
    return None


def test_dep5_code_stanza_is_apache():
    text = (ROOT / ".reuse" / "dep5").read_text(encoding="utf-8")
    assert _dep5_stanza_licence(text, "scripts/* schema/* Makefile *.py") == CODE_LICENCE


def test_dep5_data_stanza_is_cc_by_sa():
    text = (ROOT / ".reuse" / "dep5").read_text(encoding="utf-8")
    assert _dep5_stanza_licence(text, "data/* INCIDENTS.md mappings/*") == DATA_LICENCE


def test_dep5_stanza_lookup_fires_on_a_single_stanza_change():
    text = (ROOT / ".reuse" / "dep5").read_text(encoding="utf-8")
    code = re.sub(r"(Files: scripts/\* schema/\* Makefile \*\.py\r?\nCopyright: .*\r?\nLicense: )Apache-2\.0", r"\1MIT", text)
    data = re.sub(r"(Files: data/\* INCIDENTS\.md mappings/\*\r?\nCopyright: .*\r?\nLicense: )CC-BY-SA-4\.0", r"\1CC-BY-4.0", text)
    assert code != text and data != text
    assert _dep5_stanza_licence(code, "scripts/* schema/* Makefile *.py") != CODE_LICENCE
    assert _dep5_stanza_licence(code, "data/* INCIDENTS.md mappings/*") == DATA_LICENCE
    assert _dep5_stanza_licence(data, "data/* INCIDENTS.md mappings/*") != DATA_LICENCE
    assert _dep5_stanza_licence(data, "scripts/* schema/* Makefile *.py") == CODE_LICENCE


# --- 3. dataset licence across the machine-readable surfaces (FD-6) ------------------
#
# Release metadata describes the PUBLISHED release it names: CITATION.cff and .zenodo.json carry
# the licence of their `version` (<= v2.14.0 -> CC-BY-4.0, later -> CC-BY-SA-4.0). The surfaces
# that describe the files being shipped (HF card, MISP README, pyproject) carry CC-BY-SA-4.0.

LAST_CC_BY = (2, 14, 0)


def _vtuple(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.match(r"\d+\.\d+\.\d+", v.strip().strip('"')).group(0).split("."))


def _release_licence(version: str) -> str:
    return "CC-BY-4.0" if _vtuple(version) <= LAST_CC_BY else DATA_LICENCE


def _meta_errors(cff_version: str, cff_licence: str, zen_version: str, zen_licence: str) -> list[str]:
    errs = []
    for name, ver, lic in (("CITATION.cff", cff_version, cff_licence), (".zenodo.json", zen_version, zen_licence)):
        want = _release_licence(ver)
        if _norm(lic) != _norm(want):
            errs.append(f"{name}: version {ver} must carry {want}, has {lic}")
    return errs


def _norm(s: str) -> str:
    return s.strip().upper()


def _release_meta() -> tuple[str, str, str, str]:
    cff = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    cv = re.search(r"^version:\s*(\S+)\s*$", cff, flags=re.M).group(1).strip('"')
    cl = re.search(r"^license:\s*(\S+)\s*$", cff, flags=re.M).group(1)
    z = json.loads((ROOT / ".zenodo.json").read_text(encoding="utf-8"))
    return cv, cl, z["version"], z["license"]


def _shipped_surfaces(misp_dir: Path) -> dict[str, str]:
    card_lic = re.search(r"\A---\n(?:.*\n)*?license:\s*(\S+)\n", hf.CARD).group(1)
    misp.OUT = misp_dir
    misp._write_readme(0)
    misp_lic = re.search(r"The dataset is (CC-BY[A-Z-]*-\d\.\d)",
                         (misp_dir / "README.md").read_text(encoding="utf-8")).group(1)
    py = sorted(_spdx_ids(_pyproject_expr()) - {CODE_LICENCE})
    assert len(py) == 1, py
    return {"hf-card": card_lic, "misp-readme": misp_lic, "pyproject": py[0]}


def _drift(surfaces: dict[str, str]) -> list[str]:
    return [f"{k}={v}" for k, v in surfaces.items() if _norm(v) != _norm(DATA_LICENCE)]


def test_shipped_surfaces_state_the_same_dataset_licence(tmp_path, monkeypatch):
    monkeypatch.setattr(misp, "OUT", tmp_path)
    s = _shipped_surfaces(tmp_path)
    assert set(s) == {"hf-card", "misp-readme", "pyproject"}
    assert _drift(s) == [], s


def test_release_metadata_carries_the_licence_of_the_version_it_names():
    assert _meta_errors(*_release_meta()) == [], _release_meta()
    cv, _, zv, _ = _release_meta()
    assert cv == zv, "CITATION.cff and .zenodo.json name different versions"


def test_release_metadata_rule_fires_both_ways_and_on_each_file():
    assert _meta_errors("2.14.0", "CC-BY-4.0", "2.14.0", "CC-BY-4.0") == []
    assert _meta_errors("2.15.0", "CC-BY-SA-4.0", "2.15.0", "CC-BY-SA-4.0") == []
    # the old licence on a later version, and the new licence on a published one
    assert len(_meta_errors("2.15.0", "CC-BY-4.0", "2.15.0", "CC-BY-4.0")) == 2
    assert len(_meta_errors("2.14.0", "CC-BY-SA-4.0", "2.14.0", "CC-BY-SA-4.0")) == 2
    # one file only
    assert [e.split(":")[0] for e in _meta_errors("2.14.0", "CC-BY-SA-4.0", "2.14.0", "CC-BY-4.0")] == ["CITATION.cff"]
    assert [e.split(":")[0] for e in _meta_errors("2.14.0", "CC-BY-4.0", "2.14.0", "CC-BY-SA-4.0")] == [".zenodo.json"]


def test_shipped_surface_check_fires_when_any_single_surface_drifts(tmp_path, monkeypatch):
    monkeypatch.setattr(misp, "OUT", tmp_path)
    s = _shipped_surfaces(tmp_path)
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


# Vendored CFF 1.2.0 schema: tests/fixtures/cff/schema-1.2.0.json, fetched once from
# https://raw.githubusercontent.com/citation-file-format/citation-file-format/1.2.0/schema.json
# sha256 0b8d22140da702d766df318dcff3a91af2f39521298dcf36d76315fd99cc169b (CC BY 4.0, see .reuse/dep5).
CFF_SCHEMA = ROOT / "tests" / "fixtures" / "cff" / "schema-1.2.0.json"
CFF_SCHEMA_SHA256 = "0b8d22140da702d766df318dcff3a91af2f39521298dcf36d76315fd99cc169b"


def _cff_errors(text: str) -> list[str]:
    import jsonschema
    import yaml
    schema = json.loads(CFF_SCHEMA.read_text(encoding="utf-8"))
    doc = yaml.safe_load(text)
    v = jsonschema.Draft7Validator(schema)
    return sorted(f"{'/'.join(map(str, e.absolute_path))}: {e.message[:80]}" for e in v.iter_errors(doc))


def test_vendored_cff_schema_is_the_pinned_one():
    assert hashlib.sha256(CFF_SCHEMA.read_bytes()).hexdigest() == CFF_SCHEMA_SHA256


def test_citation_cff_validates_against_cff_1_2_0():
    """No skip, no new dependency: jsonschema and PyYAML are already in requirements.txt."""
    assert _cff_errors((ROOT / "CITATION.cff").read_text(encoding="utf-8")) == []


def test_cff_validation_fires_on_the_dataset_type():
    text = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    bad = re.sub(r"^(preferred-citation:\n  type: )\S+", r"\1dataset", text, flags=re.M)
    assert bad != text
    errs = _cff_errors(bad)
    assert errs and any(e.startswith("preferred-citation/type") for e in errs), errs


# --- the wheel carries every licence file NOTICE-DATA points at -----------------------


def _referenced_licence_files() -> set[str]:
    return set(cwl.REF_RE.findall((ROOT / "NOTICE-DATA").read_text(encoding="utf-8")))


def test_pyproject_license_files_cover_every_licence_file_notice_data_names():
    tomllib = pytest.importorskip("tomllib")
    lf = set(tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["license-files"])
    refs = _referenced_licence_files()
    assert "LICENSES/CC-BY-4.0.txt" in refs      # the GHSA rows' legal code
    assert refs <= lf, sorted(refs - lf)
    assert set(cwl.ALWAYS) <= lf


def _fake_wheel(path: Path, files: set[str]) -> Path:
    with zipfile.ZipFile(path, "w") as z:
        for rel in files:
            body = (ROOT / rel).read_bytes() if (ROOT / rel).is_file() else b"x"
            z.writestr(f"genai_incidents-0.dist-info/licenses/{rel}", body)
    return path


def test_wheel_licence_checker_passes_when_everything_ships_and_fires_when_one_file_is_missing(tmp_path):
    full = set(cwl.ALWAYS) | _referenced_licence_files()
    assert cwl.check_wheel(_fake_wheel(tmp_path / "ok.whl", full)) == []
    errs = cwl.check_wheel(_fake_wheel(tmp_path / "bad.whl", full - {"LICENSES/CC-BY-4.0.txt"}))
    assert errs == ["bad.whl: LICENSES/CC-BY-4.0.txt is missing from dist-info/licenses"]
    assert cwl.main([str(tmp_path / "bad.whl")]) == 1 and cwl.main([str(tmp_path / "ok.whl")]) == 0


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


# --- NOTICE: the Apache-2.0 section 4(d) notice for the code ----------------------------


def _notice_errors(text: str) -> list[str]:
    errs = []
    if "Emmanuel G. Jr." not in text:
        errs.append("NOTICE does not name the rights-holder 'Emmanuel G. Jr.'")
    if "Apache License, Version 2.0" not in text or "LICENSE" not in text.replace("LICENSE-DATA", ""):
        errs.append("NOTICE does not point at LICENSE as Apache-2.0")
    return errs


def test_notice_names_rights_holder_and_points_at_license():
    text = (ROOT / "NOTICE").read_text(encoding="utf-8")
    assert _notice_errors(text) == []
    for ref in ("LICENSE-DATA", "NOTICE-DATA", "TRADEMARK.md"):
        assert ref in text and (ROOT / ref).is_file(), ref
    # the check fires on a NOTICE that drops the holder or the licence pointer
    assert _notice_errors(text.replace("Emmanuel G. Jr.", "Someone Else"))
    assert _notice_errors(text.replace("Apache License, Version 2.0", "MIT"))


def test_notice_is_in_pyproject_license_files_sdist_and_wheel_check():
    tomllib = pytest.importorskip("tomllib")
    cfg = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "NOTICE" in cfg["project"]["license-files"]
    assert "NOTICE" in cfg["tool"]["hatch"]["build"]["targets"]["sdist"]["include"]
    assert "NOTICE" in cwl.ALWAYS


def test_wheel_licence_checker_fires_when_notice_is_missing(tmp_path):
    full = set(cwl.ALWAYS) | _referenced_licence_files()
    errs = cwl.check_wheel(_fake_wheel(tmp_path / "nonotice.whl", full - {"NOTICE"}))
    assert errs == ["nonotice.whl: NOTICE is missing from dist-info/licenses"]


def test_notice_is_code_only_and_not_in_the_data_bundle_notice_set():
    """Deliberate split (D196, foreman-accepted): NOTICE rides with copies of the CODE
    (wheel, sdist, GitHub source archives). The data bundles (HF, Pages, STIX, TAXII, MISP,
    release assets) carry only data, under LICENSE-DATA/NOTICE-DATA, so NOTICE is NOT in
    export_integrity.NOTICE_FILES. Do not 'fix' this by adding it there."""
    import export_integrity as ei
    assert "NOTICE" not in ei.NOTICE_FILES
    assert "NOTICE-DATA" in ei.NOTICE_FILES


# --- NOTICE hardening (gate-d196 bounce 1) ------------------------------------------------


def _ws(s: str) -> str:
    return re.sub(r"\s+", " ", s)


def _gitattributes_pins_notice_lf(text: str) -> bool:
    return any(ln.split()[:1] == ["NOTICE"] and "eol=lf" in ln.split() for ln in text.splitlines())


def test_gitattributes_pins_notice_to_lf_like_its_sibling_licence_files():
    text = (ROOT / ".gitattributes").read_text(encoding="utf-8")
    for sibling in ("NOTICE-DATA", "LICENSE-DATA", "LICENSE"):
        assert any(ln.split()[:1] == [sibling] and "eol=lf" in ln.split() for ln in text.splitlines()), sibling
    assert _gitattributes_pins_notice_lf(text)
    assert not _gitattributes_pins_notice_lf(text.replace("NOTICE          text eol=lf\n", ""))  # fires


def _dep5_notice_stanza_errors(dep5: str) -> list[str]:
    stanzas = [s for s in re.split(r"\r?\n\r?\n", dep5) if re.match(r"Files: NOTICE\s*\r?\n", s)]
    if len(stanzas) != 1:
        return [f"expected one 'Files: NOTICE' stanza, found {len(stanzas)}"]
    s = stanzas[0]
    errs = []
    if not re.search(r"^License: Apache-2\.0\s*$", s, re.M):
        errs.append("NOTICE stanza is not License: Apache-2.0")
    if not re.search(r"^Copyright: 2026 Emmanuel G\. Jr\.\s*$", s, re.M):
        errs.append("NOTICE stanza lacks 'Copyright: 2026 Emmanuel G. Jr.'")
    return errs


def test_dep5_covers_notice_as_apache_with_the_holder():
    dep5 = (ROOT / ".reuse" / "dep5").read_text(encoding="utf-8")
    assert _dep5_notice_stanza_errors(dep5) == []
    assert _dep5_notice_stanza_errors(dep5.replace("Files: NOTICE\r\n", "Files: NOTICEX\r\n").replace("Files: NOTICE\n", "Files: NOTICEX\n"))
    i = dep5.index("Files: NOTICE")
    j = dep5.index("License: Apache-2.0", i)
    assert _dep5_notice_stanza_errors(dep5[:j] + "License: CC-BY-SA-4.0" + dep5[j + len("License: Apache-2.0"):])
    assert _dep5_notice_stanza_errors(dep5.replace("Copyright: 2026 Emmanuel G. Jr.\r\nLicense: Apache-2.0\r\nComment: Apache-2.0 section 4(d)",
                                                  "Copyright: 2026 Someone\r\nLicense: Apache-2.0\r\nComment: Apache-2.0 section 4(d)")
                                      .replace("Copyright: 2026 Emmanuel G. Jr.\nLicense: Apache-2.0\nComment: Apache-2.0 section 4(d)",
                                               "Copyright: 2026 Someone\nLicense: Apache-2.0\nComment: Apache-2.0 section 4(d)"))


def _notice_copyright_line_ok(text: str) -> bool:
    return any(ln.startswith("Copyright ") and "Emmanuel G. Jr." in ln for ln in text.splitlines())


def test_notice_has_a_copyright_line_for_the_holder():
    text = (ROOT / "NOTICE").read_text(encoding="utf-8")
    assert _notice_copyright_line_ok(text)
    assert not _notice_copyright_line_ok(text.replace("Copyright 2026 Emmanuel G. Jr.\n", ""))  # name survives elsewhere


def test_notice_quotes_license_4d_verbatim_and_scopes_the_bundled_data():
    notice = _ws((ROOT / "NOTICE").read_text(encoding="utf-8"))
    lic = _ws((ROOT / "LICENSE").read_text(encoding="utf-8"))
    quoted = re.search(r'"(include a readable copy[^"]*)"', notice)
    assert quoted and quoted.group(1) in lic
    assert "src/genai_incidents/data/" in notice and "not of the code" in notice
    # the directory the clause names exists and holds the dataset copies
    bundled = ROOT / "src" / "genai_incidents" / "data"
    assert (bundled / "incidents.min.json").is_file()
    # fires: an altered quotation is no longer in LICENSE
    assert quoted.group(1).replace("readable copy", "readable duplicate") not in lic


# --- D196-F: pins left as advisories by gate-d196 --------------------------------------


def _git_check_attr(cwd: Path) -> dict[str, str]:
    import subprocess
    out = subprocess.run(["git", "check-attr", "eol", "text", "--", "NOTICE"], cwd=cwd, check=True,
                         capture_output=True, text=True).stdout
    return {ln.split(":")[1].strip(): ln.split(":")[2].strip() for ln in out.splitlines()}


def test_git_check_attr_resolves_notice_to_text_eol_lf_and_an_override_is_caught(tmp_path):
    import subprocess
    assert _git_check_attr(ROOT) == {"eol": "lf", "text": "set"}
    # fire: a later overriding line (the text-level test passes on this input; check-attr does not)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    ga = (ROOT / ".gitattributes").read_text(encoding="utf-8")
    (tmp_path / ".gitattributes").write_text(ga + "NOTICE text eol=crlf\n", encoding="utf-8", newline="\n")
    assert _gitattributes_pins_notice_lf((tmp_path / ".gitattributes").read_text(encoding="utf-8"))
    assert _git_check_attr(tmp_path) == {"eol": "crlf", "text": "set"}


def test_notice_code_sentence_excludes_data_dir_and_bundled_dataset_files_are_dataset():
    import json
    notice = _ws((ROOT / "NOTICE").read_text(encoding="utf-8"))
    assert "src/genai_incidents/ apart from its data/ directory" in notice
    assert "The dataset files bundled inside the package (src/genai_incidents/data/)" in notice
    bundled = ROOT / "src" / "genai_incidents" / "data"
    stats = json.loads((ROOT / "data" / "stats.json").read_text(encoding="utf-8"))
    files = sorted(p.name for p in bundled.iterdir() if p.is_file())
    assert files == ["id_deprecations.json", "incidents.min.json", "taxonomy_versions.json"], files
    for name in ("id_deprecations.json", "incidents.min.json"):
        assert (bundled / name).read_bytes() == (ROOT / "data" / name).read_bytes(), name
    assert json.loads((bundled / "taxonomy_versions.json").read_text(encoding="utf-8")) == stats["taxonomy_versions"]
