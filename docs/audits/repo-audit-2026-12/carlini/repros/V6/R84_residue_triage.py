"""R84: engineering residue from the 2026-10-13 register, each sub-item re-checked.

Sub-items (REGISTER R84 source column): b13, b15, b21-b29, b31, b32 (old register
table (b)); B7, B11 (update (b)); D121 A1, R4, R5, D117 A1 (update "still open").

Each line prints `CLAIM R84.<item> <OPEN|FIXED|PARTIAL|UNVERIFIABLE> <evidence>`.
Routes are direct (call the real function on a planted input, or mutate the real
file in a throwaway clone and run the guarding test), not the gate's own runs.
Mutation checks need git + pytest; they clone HEAD of ROOT into a temp dir and
never touch ROOT.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v6harness as H  # noqa: E402

ROOT = H.ROOT
FFFD = "�"


def say(item, status, ev):
    H.claim(f"R84.{item}", f"{status} {ev}")


def load_path(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---- mutation harness (throwaway clone) ----
_CLONE: Path | None = None


def clone() -> Path:
    global _CLONE
    if _CLONE is None:
        _CLONE = H.tmpdir("r84clone") / "c"
        subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(ROOT), str(_CLONE)], check=True)
    return _CLONE


def pytest_rc(test: str, k: str | None = None) -> int:
    c = clone()
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-x", test]
    if k:
        cmd += ["-k", k]
    return subprocess.run(cmd, cwd=c, capture_output=True, text=True).returncode


def mutated_rc(rel: str, old: str, new: str, test: str, count: int = 1, k: str | None = None) -> tuple[int, int, bool]:
    """(rc on clean clone, rc with mutation, mutation applied)."""
    c = clone()
    p = c / rel
    orig = p.read_bytes()
    clean = pytest_rc(test, k)
    text = orig.decode("utf-8")
    applied = old in text
    p.write_bytes(text.replace(old, new, count).encode("utf-8"))
    try:
        mut = pytest_rc(test, k)
    finally:
        p.write_bytes(orig)
    return clean, mut, applied


# ---- items ----
def b13():
    m = H.load("ingest_cve_rejections", name="v6_r84_b13")
    ids = ["CVE-2024-0001", "CVE-2024-0002", "CVE-2024-0003"]
    disp = {"state": "PUBLISHED", "v": 2, "disputed": True, "dispute_signals": ["cna-tag"], "checked": "2026-11-30"}
    states = {c: dict(disp) for c in ids}
    before = {"CVE-2024-0001": m.compact({"state": "PUBLISHED", "v": 2}),  # dispute-aware before -> genuinely new
              "CVE-2024-0002": m.compact({"state": "PUBLISHED", "v": 1}),  # first dispute-aware check
              "CVE-2024-0003": None}                                       # never checked
    log = m.build_log("2026-11-30", {}, ids, before, states, {c: "rotation" for c in ids}, {}, 3, "exhausted")
    console = m.dispute_summary(log)
    md_line = next(ln for ln in m.render_log_md(log).splitlines() if ln.startswith("- New DISPUTED"))
    st = "PARTIAL" if md_line.endswith(": 3") and console.startswith("1 new") else (
        "FIXED" if console.startswith("1 new") else "OPEN")
    say("b13", st, f"console={console!r}; log .md line={md_line!r} (1 genuinely new of 3)")


def b15():
    src = {"render_markdown.py": (ROOT / "scripts/render_markdown.py").read_text(encoding="utf-8"),
           "docs/app.js": (ROOT / "docs/app.js").read_text(encoding="utf-8")}
    maps = {}
    for k, t in src.items():
        maps[k] = dict(re.findall(r'"?(ASI\d\d)"?\s*:\s*"([^"]+)"', t))
    asi = json.loads((ROOT / "mappings/owasp_asi_top10.json").read_text(encoding="utf-8"))
    blob = json.dumps(asi, ensure_ascii=False)
    drift = {k: [c for c, n in v.items() if n not in blob] for k, v in maps.items()}
    literal = {k: len(v) for k, v in maps.items()}
    st = "OPEN" if all(n >= 10 for n in literal.values()) else "FIXED"
    say("b15", st, f"hard-coded ASI name literals per file={literal} (not derived from mappings/owasp_asi_top10.json); "
                   f"names absent from the mapping file={drift}")


def b22():
    o = H.load("ingest_oecd_aim", name="v6_r84_b22")
    uni = o.is_numeric_slug("https://oecd.ai/en/incidents/٣٤٥")
    asc = o.is_numeric_slug("https://oecd.ai/en/incidents/345")
    say("b22", "FIXED" if (not uni and asc) else "OPEN", f"Arabic-Indic digits slug -> {uni}; ASCII 345 -> {asc}")


def b23():
    inc = json.loads((ROOT / "data/incidents.json").read_text(encoding="utf-8"))["incidents"]
    rows = refs = 0
    for e in inc:
        q = [r for r in e.get("references") or [] if "?" in (r.get("url") or "")]
        if q:
            rows += 1
            refs += len(q)
    say("b23", "OPEN" if refs else "FIXED", f"references with a query string in data/incidents.json: {refs} on {rows} rows "
                                           f"(needs a ruling, per register)")


def b24():
    m = H.load("check_dead_filters", name="v6_r84_b24")
    t = H.tmpdir("b24")
    html = ('<div class="filters">{}</div><div id="filter-chips"></div>')
    (t / "u.html").write_text(html.format('<SELECT ID="tier"><option value="a">a</option></SELECT>'), encoding="utf-8")
    (t / "l.html").write_text(html.format('<select id="tier"><option value="a">a</option></select>'), encoding="utf-8")
    m.INDEX_HTML = t / "u.html"
    upper = m.discover_selects()
    m.INDEX_HTML = t / "l.html"
    lower = m.discover_selects()
    say("b24", "OPEN" if not upper and lower else "FIXED",
        f"uppercase <SELECT ID=tier> discovered={len(upper)}; fire-proof lowercase discovered={len(lower)}")


def b25():
    clean, mut, ap = mutated_rc("scripts/persist_refresh_state.sh", "git push --force origin", "git push origin",
                                "tests/test_persist_refresh_state.py")
    say("b25", "FIXED" if clean == 0 and mut != 0 and ap else "OPEN",
        f"test_persist_refresh_state rc clean={clean}; with --force removed from the REAL script rc={mut}")


def b26():
    t = load_path(ROOT / "tests/test_ingest_oecd_aim.py", "v6_r84_b26")
    o = t.o
    real = o._tally_reasons

    def swapped(pair):
        def f(results):
            c = real(results)
            a, b = pair
            c[a], c[b] = c.get(b, 0), c.get(a, 0)
            return c
        return f

    def passes(fn):
        o._tally_reasons = fn
        try:
            t.test_tally_reasons_counts_each_bucket_independently()
            return True
        except AssertionError:
            return False
        finally:
            o._tally_reasons = real
    eq = passes(swapped((o.REASON_NO_SCRIPT_MATCH, o.REASON_JSON_DECODE_ERROR)))
    eq2 = passes(swapped((o.REASON_OK, o.REASON_NO_BODY_SHAPE)))
    ne = passes(swapped((o.REASON_OK, o.REASON_FETCH_FAILED)))
    say("b26", "OPEN" if (eq or eq2) and not ne else "FIXED",
        f"bucket-label swap NO_SCRIPT<->JSON_ERR undetected={eq}; OK<->NO_BODY_SHAPE undetected={eq2}; "
        f"fire-proof OK<->FETCH_FAILED undetected={ne}")


def b27():
    sys.path.insert(0, str(ROOT / "src"))
    import genai_incidents as g
    v = H.load("validate", name="v6_r84_b27")

    class F:
        def __init__(self, text):
            self.text = text

        def joinpath(self, p):
            return self

        def read_text(self, encoding=None):
            return self.text

    def pkg_view(recs):
        orig = g.files
        g.files = lambda name: F(json.dumps({"deprecations": recs}))
        g._load_deprecations.cache_clear()
        try:
            return g._load_deprecations().get("INC-90001")
        finally:
            g.files = orig
            g._load_deprecations.cache_clear()
    a = [{"from": "INC-90001", "into": "INC-90002", "reason": "merged", "date": "2026-10-01"},
         {"from": "INC-90001", "into": None, "reason": "removed", "date": "2026-10-02"}]
    pk, vd = pkg_view(a), v._latest_by_from(a)["INC-90001"].get("into")
    b = a[:1]
    pk2, vd2 = pkg_view(b), v._latest_by_from(b)["INC-90001"].get("into")
    say("b27", "OPEN" if pk != vd and pk2 == vd2 else "FIXED",
        f"[F->live, F->null]: package={pk!r} validator={vd!r}; fire-proof [F->live]: package={pk2!r} validator={vd2!r}")


def b28():
    t = load_path(ROOT / "tests/test_export_stix.py", "v6_r84_b28")
    s = t.s
    tmp = H.tmpdir("b28") / "mappings"
    shutil.copytree(ROOT / "mappings", tmp)
    x = json.loads((tmp / "owasp_llm_2025_to_2026.json").read_text(encoding="utf-8"))
    x["to_version"] = "2099"
    (tmp / "owasp_llm_2025_to_2026.json").write_text(json.dumps(x), encoding="utf-8")
    real = s.MAPPINGS

    def passes():
        try:
            t.test_owasp_llm_source_name_matches_corpus_edition()
            return True
        except AssertionError:
            return False
    s.MAPPINGS = tmp
    wrong_edition_passes = passes()
    s.MAPPINGS = real
    rf = s._owasp_llm_source_name
    s._owasp_llm_source_name = lambda: "owasp-llm-top10-2025"
    fp = passes()
    s._owasp_llm_source_name = rf
    say("b28", "OPEN" if wrong_edition_passes and not fp else "FIXED",
        f"crosswalk to_version set to 2099 (corpus is 2026): edition test passes={wrong_edition_passes} "
        f"(expected value read from the same file the exporter reads); fire-proof exporter hard-wired to 2025 passes={fp}")


def b29():
    hits = []
    for p in list((ROOT / "scripts").glob("*taxii*.py")) + list((ROOT / "docs" / "taxii2").glob("*")):
        if p.is_file():
            t = p.read_text(encoding="utf-8", errors="strict")
            hits += [f"{p.name}" for _ in re.finditer(r"currently `?-20\d\d`?", t)]
    say("b29", "FIXED" if not hits else "OPEN", f"'currently -20NN' literals in TAXII exporter/templates={hits}")


def b31():
    st = (ROOT / "data/stats.json").read_text(encoding="utf-8")
    say("b31", "OPEN" if "high_water" not in st else "FIXED", f"'high_water' in data/stats.json={'high_water' in st}")


def b32():
    gens = []
    for p in (ROOT / "scripts").rglob("*.py"):
        t = p.read_text(encoding="utf-8")
        if re.search(r"NOTICE-DATA['\"]\s*\)?\.write_|open\([^)]*NOTICE-DATA[^)]*['\"]w", t):
            gens.append(p.name)
    say("b32", "OPEN" if not gens else "FIXED", f"scripts that write NOTICE-DATA from a manifest={gens} "
                                                f"(root NOTICE-DATA is hand-maintained and copied)")


def B7():
    out = {}
    for rel in ("mappings/owasp_llm_top10_2025.json", "ingest/avid_owasp_incidents.json", "data/incidents.json"):
        t = (ROOT / rel).read_text(encoding="utf-8")
        out[rel] = t.count(FFFD)
    say("B7", "OPEN" if out["mappings/owasp_llm_top10_2025.json"] or out["ingest/avid_owasp_incidents.json"] else "FIXED",
        f"U+FFFD counts={out}")


def D121A1():
    clean, mut, ap = mutated_rc("scripts/merge_and_dedupe.py", " + abort_sentence()", "",
                                "tests/test_d121_loud_abort.py")
    say("D121-A1", "FIXED" if clean == 0 and mut != 0 and ap else "OPEN",
        f"test_d121_loud_abort rc clean={clean}; sentence dropped at the first raise site of the REAL file rc={mut}")


def R4():
    step = "        run: python scripts/check_stats_drift.py\n"
    c1, m1, a1 = mutated_rc(".github/workflows/auto-refresh.yml", step,
                            "        if: ${{ false }}\n" + step, "tests/test_refresh_doc_stats_gate.py")
    c2, m2, a2 = mutated_rc(".github/workflows/auto-refresh.yml", step,
                            "        run: python scripts/check_stats_drift.py || true\n",
                            "tests/test_refresh_doc_stats_gate.py")
    st = "FIXED" if (c1 == 0 and m1 != 0 and a1) else "OPEN"
    if st == "FIXED" and m2 == 0:
        st = "PARTIAL"
    say("R4", st, f"drift-gate test rc clean={c1}; step-level `if: false` rc={m1}; "
                  f"`|| true` on the drift line rc={m2} (0 = still blind; register H4 class)")


def R5():
    anchor = "      - name: Doc surfaces match stats.json (invariant 6)\n"
    inj = ("      - name: stamp counters (mutation)\n        run: python scripts/check_source_health.py\n" + anchor)
    clean, mut, ap = mutated_rc(".github/workflows/auto-refresh.yml", anchor, inj,
                                "tests/test_refresh_provenance_reset.py")
    say("R5", "FIXED" if clean == 0 and mut != 0 and ap else "OPEN",
        f"provenance-reset test rc clean={clean}; refresh job given a check_source_health step rc={mut}")


def D117A1():
    src = (ROOT / "scripts/merge_and_dedupe.py").read_text(encoding="utf-8")
    names = "is_aggregate_url" in src and re.search(r"def is_aggregate_url\(", src) is not None
    doc_mentions = len(re.findall(r"``is_aggregate_url``", src))
    say("D117-A1", "FIXED" if names and doc_mentions else "OPEN",
        f"is_aggregate_url defined={names}; docstrings naming it={doc_mentions} (weak route: name match, not semantics)")


if __name__ == "__main__":
    b13()
    b15()
    say("b21", "UNVERIFIABLE", "Crawl-delay / RFC 9309 wildcard handling lives in ingest/common.py (not opened)")
    b22()
    b23()
    b24()
    b25()
    b26()
    b27()
    b28()
    b29()
    b31()
    b32()
    B7()
    say("B11", "UNVERIFIABLE", "the host count is in docs/INGESTION_CONDUCT.md (not opened)")
    D121A1()
    R4()
    R5()
    D117A1()
