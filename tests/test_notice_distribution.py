"""D172 (licence-notice compliance): every distributed copy of the dataset ships
NOTICE-DATA, LICENSE-DATA, LICENSES/Apache-2.0.txt and LICENSES/CC-BY-4.0.txt, byte-identical to the
repo root, and lists them in its checksums where it has any.

Each surface that can be built offline is built here and checked per file for
presence AND byte equality (never an aggregate). The `*_fires_*` tests are the
inputs that make the checks fail (working agreement 6): a build that skips the
copy step, a missing source, an altered copy.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

import export_huggingface as hf
import export_integrity as ei
import export_misp as misp
import export_stix as stix
import export_taxii as taxii
import package_release_assets as pra

ROOT = Path(__file__).resolve().parents[1]
NOTICES = ei.NOTICE_FILES
SHA = "0123456789abcdef0123456789abcdef01234567"
BUILT = ("2026-10-09T12:00:00Z", "commit-date")
STATS = json.loads((ROOT / "data" / "stats.json").read_text(encoding="utf-8"))
ROWS = [{"id": "INC-00001", "title": "Example", "description": "A flaw.", "date": "2026-01-02",
         "year": 2026, "severity": "High", "attack_vector": "rce", "corpus": "security", "tier": "feed",
         "cve_ids": ["CVE-2026-0001"], "references": [{"url": "https://example.com/a", "type": "advisory"}],
         "added": "2026-01-03", "updated": "2026-01-04"}]


def _equal(tree: Path, rel: str, name: str | None = None) -> None:
    p = tree / (name or rel)
    assert p.is_file(), f"{p} missing"
    assert p.read_bytes() == (ROOT / rel).read_bytes(), f"{p} differs from repo-root {rel}"


def test_the_three_source_files_exist_and_the_apache_text_is_the_licence():
    for rel in NOTICES:
        assert (ROOT / rel).stat().st_size > 0, rel
    apache = (ROOT / "LICENSES" / "Apache-2.0.txt").read_text(encoding="utf-8")
    assert "Apache License" in apache and "Version 2.0, January 2004" in apache
    assert "TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION" in apache
    # reuse lint's complaint: used SPDX ids need their texts
    for lic in ("MIT", "CC-BY-4.0", "CC-BY-SA-4.0", "Apache-2.0"):
        assert (ROOT / "LICENSES" / f"{lic}.txt").is_file(), lic


# --- Hugging Face bundle ---------------------------------------------------------


def test_huggingface_bundle_ships_the_notices_byte_identical_and_lists_them(tmp_path):
    hf.build(tmp_path)
    listed = ei.parse_sums((tmp_path / "SHA256SUMS").read_text(encoding="utf-8"))
    for rel in NOTICES:
        _equal(tmp_path, rel)
        assert rel in listed, rel
        assert listed[rel] == ei.sha256_of(ROOT / rel)
    card = (tmp_path / "README.md").read_text(encoding="utf-8")
    for rel in NOTICES:
        assert rel in card, f"card does not name {rel}"


def test_huggingface_build_fires_when_a_notice_source_is_missing(tmp_path, monkeypatch):
    fake_root = tmp_path / "root"
    (fake_root / "LICENSES").mkdir(parents=True)
    (fake_root / "NOTICE-DATA").write_text("x", encoding="utf-8")
    (fake_root / "LICENSE-DATA").write_text("y", encoding="utf-8")   # Apache text deliberately absent
    monkeypatch.setattr(ei, "ROOT", fake_root)
    with pytest.raises(SystemExit, match="Apache-2.0.txt is missing"):
        hf.build(tmp_path / "out")


def test_huggingface_build_fires_without_the_copy_step(tmp_path, monkeypatch):
    """Input that makes the byte-equality check fail: the copy step removed."""
    monkeypatch.setattr(ei, "copy_notices", lambda *a, **k: [])
    hf.build(tmp_path)
    assert ei.notice_errors(tmp_path), "notice_errors must fire on a bundle without the notices"
    with pytest.raises(AssertionError):
        _equal(tmp_path, "NOTICE-DATA")


# --- served trees (docs/data incl. STIX, docs/taxii2, docs/misp) and release assets ----


@pytest.fixture
def site(tmp_path, monkeypatch):
    docs = tmp_path / "docs"
    (docs / "data").mkdir(parents=True)
    (docs / "data" / "incidents.stix.json").write_text(json.dumps(stix.build_bundle(ROWS)) + "\n", encoding="utf-8")
    (docs / "data" / "incidents.min.json").write_text('{"incidents": []}', encoding="utf-8")
    monkeypatch.setattr(taxii, "OUT", docs / "taxii2")
    taxii.build(ROWS)
    monkeypatch.setattr(misp, "OUT", docs / "misp")
    misp.build(ROWS)
    ei.gen_all(tmp_path, stats=STATS, commit=SHA, built=BUILT, dirty=False)
    return tmp_path


@pytest.mark.parametrize("tree", ["data", "taxii2", "misp"])
def test_each_served_tree_ships_the_notices_and_lists_them(site, tree):
    d = site / "docs" / tree
    listed = ei.parse_sums((d / "SHA256SUMS").read_text(encoding="utf-8"))
    for rel in NOTICES:
        _equal(d, rel)
        assert rel in listed, f"{tree}/SHA256SUMS does not list {rel}"
    assert ei.verify_all(site) == []


def test_stix_download_has_the_notices_beside_it(site):
    assert (site / "docs" / "data" / "incidents.stix.json").is_file()
    for rel in NOTICES:
        _equal(site / "docs" / "data", rel)


def test_release_assets_ship_flat_notices_and_zips_carry_them(site, tmp_path):
    assets = [("incidents.stix.json", site / "docs" / "data" / "incidents.stix.json"),
              ("incidents.min.json", site / "docs" / "data" / "incidents.min.json"),
              ("taxii2.zip", site / "docs" / "taxii2"), ("misp-feed.zip", site / "docs" / "misp")]
    out = tmp_path / "rel"
    lines = pra.package(out, assets, stats=STATS, commit=SHA, built=BUILT, dirty=False)
    listed = {l.split("  ", 1)[1] for l in lines}
    for rel, name in ei.RELEASE_NOTICE_NAMES.items():
        _equal(out, rel, name)
        assert name in listed, name
    assert ei.notice_errors(out, flat=True) == []
    for z_name in ("taxii2.zip", "misp-feed.zip"):
        with zipfile.ZipFile(out / z_name) as z:
            for rel in NOTICES:
                assert z.read(rel) == (ROOT / rel).read_bytes(), f"{z_name}:{rel}"


def test_release_package_fires_when_a_zipped_tree_lacks_the_notices(site, tmp_path):
    (site / "docs" / "misp" / "NOTICE-DATA").unlink()
    assets = [("misp-feed.zip", site / "docs" / "misp")]
    with pytest.raises(SystemExit, match="misp-feed.zip/NOTICE-DATA: licence notice file missing"):
        pra.package(tmp_path / "rel", assets, stats=STATS, commit=SHA, built=BUILT, dirty=False)


def test_verify_fires_on_a_missing_or_altered_notice_in_a_served_tree(site):
    p = site / "docs" / "taxii2" / "NOTICE-DATA"
    p.write_bytes(p.read_bytes() + b" ")
    ei.write_sums(site / "docs" / "taxii2")            # sums agree; only the byte-equality check can see it
    errs = ei.verify_all(site)
    assert len(errs) == 1 and "taxii2/NOTICE-DATA" in errs[0] and "not byte-identical" in errs[0], errs
    p.unlink()
    ei.write_sums(site / "docs" / "taxii2")
    assert any("taxii2/NOTICE-DATA: licence notice file missing" in e for e in ei.verify_all(site))


# --- Pages root ---------------------------------------------------------------------


def test_pages_root_notices_come_from_the_cli_step_the_workflow_runs(tmp_path):
    out = tmp_path / "docs"
    cli = [sys.executable, str(ROOT / "scripts" / "export_integrity.py")]
    r = subprocess.run(cli + ["notices", "--out", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    for rel in NOTICES:
        _equal(out, rel)
    v = cli + ["verify-notices", "--out", str(out)]
    assert subprocess.run(v, capture_output=True).returncode == 0
    (out / "NOTICE-DATA").write_bytes(b"stale")
    assert subprocess.run(v, capture_output=True).returncode == 1


def _live_lines(text: str) -> list[str]:
    out = []
    for l in text.splitlines():
        l = l.strip()
        if l and not l.startswith("#"):
            out.append(l[len("run: "):] if l.startswith("run: ") else l)
    return out


PAGES_REQUIRED = ("python scripts/export_integrity.py notices --out docs",
                  "python scripts/export_integrity.py verify-notices --out _site",
                  'python scripts/export_integrity.py verify-notices --out "_site/$d"')


def _missing_live(text: str) -> list[str]:
    live = _live_lines(text)
    return [r for r in PAGES_REQUIRED if r not in live]


def test_pages_workflow_copies_and_verifies_the_notices_and_footers_link_relatively():
    wf = (ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
    assert _missing_live(wf) == []
    # prove it fires: comment out each required line / delete it
    for r in PAGES_REQUIRED:
        assert _missing_live(wf.replace(r, "# " + r)) == [r], r
        assert _missing_live(wf.replace(r, "")) == [r], r
    rel = (ROOT / ".github" / "workflows" / "release-assets.yml").read_text(encoding="utf-8")
    assert "verify-notices --out dist/release --flat" in rel
    index = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    shard = (ROOT / "docs" / "_layouts" / "incident-shard.html").read_text(encoding="utf-8")
    assert index.count('href="NOTICE-DATA"') == 2
    assert 'href="../NOTICE-DATA"' in shard
    for html in (index, shard):
        assert "blob/main/NOTICE-DATA" not in html


def test_docs_copies_of_the_notices_are_build_products_not_second_sources():
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    for g in ("docs/NOTICE-DATA", "docs/LICENSE-DATA", "docs/LICENSES/"):
        assert g in ignored, g
    tracked = subprocess.run(["git", "ls-files", "docs/NOTICE-DATA", "docs/LICENSE-DATA", "docs/LICENSES"],
                             cwd=ROOT, capture_output=True, text=True).stdout.strip()
    assert tracked == ""


# --- package metadata ----------------------------------------------------------------


def test_pyproject_declares_apache_and_cc_by_sa_and_ships_the_apache_text():
    tomllib = pytest.importorskip("tomllib")              # Python 3.11+
    proj = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert proj["license"] == "Apache-2.0 AND CC-BY-SA-4.0"
    assert "NOTICE-DATA" in proj["license-files"] and "LICENSES/Apache-2.0.txt" in proj["license-files"]
    assert not any(c.startswith("License ::") for c in proj["classifiers"])


# --- live notice text must stay true at head (gate-d172 bounce #1) -----------------------


def _flat(path: str) -> str:
    return " ".join((ROOT / path).read_text(encoding="utf-8").split())


BANNED_PHRASES = ("ships with every copy", "distributed from this project's own channels",
                  "the zenodo record, the hugging face")   # lowercase literals; compared lowercased on both sides
REQUIRED_PHRASES = ("the notice duty is met only for copies that carry the notices", "from this change on include")


def _published_claim_errors(text: str) -> list[str]:
    t = " ".join(text.split()).lower()
    errs = [f"missing: {r}" for r in REQUIRED_PHRASES if r.lower() not in t]
    errs += [f"banned: {b}" for b in BANNED_PHRASES if b.lower() in t]
    return errs


@pytest.mark.parametrize("path", ["NOTICE-DATA", ".reuse/dep5"])
def test_notice_text_makes_no_claim_about_already_published_copies(path):
    text = (ROOT / path).read_text(encoding="utf-8")
    assert _published_claim_errors(text) == []
    # prove it fires: reinsert each banned phrase (as written, capitalised) into a copy
    for bad in BANNED_PHRASES:
        assert _published_claim_errors(text + " " + bad.capitalize()) == [f"banned: {bad}"], bad
    assert _published_claim_errors(" ".join(text.split()).replace("from this change on include", "x")) != []


NUMBERS = {"three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
           "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16}
AIM_GROUP_NAMES = {"AIAAIC", "AIID", "AIM"}   # the group the AIM paragraph says AIM belongs to


def _aim_group(text: str) -> tuple[int, set[str]]:
    """(the number word's value, the names) from 'With X and Y, it is one of the <N> whose row text';
    AIM itself is the third name. Read from the text, never a constant."""
    flat = " ".join(text.split())
    m = re.search(r"With (\w+) and (\w+), it is one of the (\w+) whose row text", flat)
    assert m, "AIM-group sentence not found"
    return NUMBERS[m.group(3)], {m.group(1), m.group(2), "AIM"}


def _count_enumerated_sources(notice: str) -> int:
    """Count the items of the 'detailed in full below:' enumeration, parsed not
    string-matched: strip parentheticals, protect the two names that contain
    'and', split on commas and 'and'."""
    flat = " ".join(notice.split())
    m = re.search(r"obligation detailed in full below: (.*?)\(CC BY 4\.0, attribution; facts and links only\)", flat)
    assert m, "enumeration not found"
    seg = re.sub(r"\([^)]*\)", "", m.group(1))
    seg = seg.replace("Risks and Mitigations", "Risks_and_Mitigations").replace("Incidents and Hazards", "Incidents_and_Hazards")
    items = [x.strip() for x in re.split(r",|\band\b", seg) if x.strip() and x.strip() != "the"]
    return len(items)


def _count_errors(notice: str, dep5: str) -> list[str]:
    flat = " ".join(notice.split())
    n = _count_enumerated_sources(notice)
    errs = []
    word = re.search(r"As of this writing, (\w+) upstream sources carry an obligation", flat).group(1)
    if NUMBERS[word] != n:
        errs.append(f"NOTICE-DATA says {word} but the enumeration has {n} items")
    for pat in (r"enumeration of the (\w+) above", r"one of the (\w+) sources above"):
        w = re.search(pat, flat).group(1)
        if NUMBERS[w] != n:
            errs.append(f"NOTICE-DATA '{pat}' says {w}, enumeration has {n}")
    m = re.search(r"For (\w+) of the other (\w+) \(", flat)
    some, other = NUMBERS[m.group(1)], NUMBERS[m.group(2)]
    for label, txt in (("NOTICE-DATA", notice), ("dep5", dep5)):
        size, names = _aim_group(txt)
        if names != AIM_GROUP_NAMES:
            errs.append(f"{label}: the AIM group names {sorted(names)}, expected {sorted(AIM_GROUP_NAMES)}")
        if size != len(names):
            errs.append(f"{label}: 'one of the' group word says {size} but names {len(names)} sources")
    group = _aim_group(notice)[0]
    if other != n - group:
        errs.append(f"'the other {m.group(2)}' is not {n} minus the group of {group}")
    if some != other - 1:
        errs.append(f"'{m.group(1)} of the other {m.group(2)}' leaves {other - some} exceptions; the text names one (the round-ups)")
    d = " ".join(dep5.split())
    dw = re.search(r"the (\w+) sources NOTICE-DATA names", d).group(1)
    if NUMBERS[dw] != n:
        errs.append(f"dep5 says {dw}, enumeration has {n}")
    m2 = re.search(r"For (\w+) of the other (\w+) named there", d)
    if (m2.group(1), m2.group(2)) != (m.group(1), m.group(2)):
        errs.append("dep5 'N of the other M' differs from NOTICE-DATA")
    return errs


def test_source_counts_are_arithmetically_consistent():
    notice = (ROOT / "NOTICE-DATA").read_text(encoding="utf-8")
    dep5 = (ROOT / ".reuse" / "dep5").read_text(encoding="utf-8")
    assert _count_enumerated_sources(notice) == 15
    assert _count_errors(notice, dep5) == []
    assert "fourteen" not in " ".join(notice.split()).lower()


def test_source_count_check_fires_when_a_source_is_dropped_from_the_list():
    notice = (ROOT / "NOTICE-DATA").read_text(encoding="utf-8")
    dep5 = (ROOT / ".reuse" / "dep5").read_text(encoding="utf-8")
    flat_drop = notice.replace("the GitHub Advisory Database (CC BY 4.0 notice and credit),", "")
    assert flat_drop != notice
    assert _count_enumerated_sources(flat_drop) == 14
    assert any("says fifteen but the enumeration has 14" in e for e in _count_errors(flat_drop, dep5))
    # adding an item without updating the words fires too
    added = notice.replace("and the swarmproof/agent-postmortems", "the Example Source, and the swarmproof/agent-postmortems")
    assert added != notice and _count_enumerated_sources(added) == 16
    assert _count_errors(added, dep5)
    # the group word: three -> four must fire in NOTICE-DATA and in dep5
    four = notice.replace("it is one of the three", "it is one of the four")
    assert four != notice and any("group word says 4 but names 3" in e for e in _count_errors(four, dep5))
    four_d = dep5.replace("it is one of the three", "it is one of the four")
    assert four_d != dep5 and any("dep5: 'one of the' group word says 4" in e for e in _count_errors(notice, four_d))
    wrong_name = notice.replace("With AIAAIC and AIID, it is", "With AIAAIC and OECD, it is")
    assert wrong_name != notice and any("AIM group names" in e for e in _count_errors(wrong_name, dep5))
    # and dropping one of the three breaks the "other twelve" arithmetic
    assert any("the other" in e for e in _count_errors(notice.replace("For eleven of the other twelve", "For eleven of the other eleven"), dep5))


STALE_REWRITE_PHRASES = ("next release", "scheduled to be rewritten as the", "has not happened yet",
                         "and has not been yet", "it has not been yet")
FIVE_SURFACES = ("README.md", "docs/TAXONOMIES.md", "docs/DATASHEET.md", "NOTICE-DATA", ".reuse/dep5")
# The one dated ruling string kept on purpose under agreement 4 (SOURCE_LICENSES 3.7 Action cell).
D96_RULING = "RULED D96 (user, 2026-10-13): carve out now, rewrite next release."


def _stale_rewrite_errors(path: str, text: str) -> list[str]:
    """Whitespace-flattened, lowercased. On the five surfaces: the bare phrase 'next release' and
    the other stale phrases are banned, and 'planned for the release after v2.13.0' and 'has not been
    done' are required. docs/SOURCE_LICENSES.md: 'next release' (and the other stale phrases) are
    banned after removing the one exact D96 ruling string above; no required phrase."""
    flat = " ".join(text.split())
    if path == "docs/SOURCE_LICENSES.md":
        flat = flat.replace(D96_RULING, "")
    t = flat.lower()
    errs = [f"{path}: banned {b!r}" for b in STALE_REWRITE_PHRASES if b in t]
    if path in FIVE_SURFACES:
        errs += [f"{path}: missing {r!r}" for r in ("planned for the release after v2.13.0", "has not been done")
                 if r not in t]
    return errs


def test_live_surfaces_do_not_promise_the_llm_rewrite_for_the_next_release():
    """D175/D177. Checks, as whitespace-flattened lowercase text: README.md, docs/TAXONOMIES.md,
    docs/DATASHEET.md, NOTICE-DATA and .reuse/dep5 contain no 'next release' and none of the other
    stale phrases, and do contain 'planned for the release after v2.13.0' and 'has not been done';
    docs/SOURCE_LICENSES.md contains no 'next release' once the one exact dated D96 ruling string
    is removed. Not checked: dated records (CORRECTIONS.md, audits, PROGRESS.md, CHANGELOG).
    The mutation half inserts three stale wordings into in-memory copies and requires failure."""
    texts = {p: (ROOT / p).read_text(encoding="utf-8") for p in (*FIVE_SURFACES, "docs/SOURCE_LICENSES.md")}
    for path, text in texts.items():
        assert _stale_rewrite_errors(path, text) == [], path
    assert D96_RULING in " ".join(texts["docs/SOURCE_LICENSES.md"].split()), "the kept ruling string moved"

    # (a) README: a promise after "stays on these files as described here." in the OWASP LLM bullet
    readme = " ".join(texts["README.md"].split())
    a = "the OWASP attribution stays on these files as described here."   # D191: README no longer says "See NOTICE-DATA" after it
    assert a in readme
    mut = readme.replace(a, a + " The rewrite will land in the next release.", 1)
    assert any("next release" in e for e in _stale_rewrite_errors("README.md", mut))
    # (b) dep5: the OWASP LLM stanza
    dep5 = " ".join(texts[".reuse/dep5"].split())
    b = "described here. See NOTICE-DATA,"
    assert b in dep5
    mut = dep5.replace(b, "described here. it is to be rewritten in the next release. See NOTICE-DATA,", 1)
    assert any("next release" in e for e in _stale_rewrite_errors(".reuse/dep5", mut))
    # (c) SOURCE_LICENSES: the 3.7 summary row reverted to the old wording
    sl = " ".join(texts["docs/SOURCE_LICENSES.md"].split())
    c = "rewrite owed (planned for the release after v2.13.0, not done; user ruling D175)"
    assert c in sl
    mut = sl.replace(c, "rewrite owed next release", 1)
    assert any("next release" in e for e in _stale_rewrite_errors("docs/SOURCE_LICENSES.md", mut))
    # the exemption is exact: another 'next release' next to the kept string still fires
    mut = sl.replace(D96_RULING, D96_RULING + " It lands in the next release.", 1)
    assert any("next release" in e for e in _stale_rewrite_errors("docs/SOURCE_LICENSES.md", mut))
    # and the required phrases are required
    for path in FIVE_SURFACES:
        flat = " ".join(texts[path].split())
        assert _stale_rewrite_errors(path, flat.replace("has not been done", "x")), path
